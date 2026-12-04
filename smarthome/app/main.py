"""
SmartHome Real Estate Marketplace — FastAPI Entry Point
Integrates PostgreSQL (with Primary/Replica read routing), JWT Auth,
ML Price Prediction (reusing api/model.pkl), AI Price Advisor (with SHAP),
Idempotent Demo Seeding, and SOAP/XML Bridge.
"""

import time
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.config import settings
from app.database import engine, replica_engine, SessionLocal
from app.ml.predictor import predictor
from app.seed.seeder import seed_demo_data
from app.routers import auth, properties, predictions, advisor, favorites, enquiries, soap


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup & shutdown lifecycle."""
    print("=" * 60)
    print(f"  {settings.APP_NAME} v{settings.APP_VERSION} — Starting up")
    print("=" * 60)

    # Schema changes are applied explicitly with Alembic before the server starts.
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    print("  [DB] ✓ Primary database reachable")

    # 2. Load existing ML model
    predictor.load()

    # 3. Run idempotent demo data seeder
    if settings.SEED_ON_STARTUP:
        db = SessionLocal()
        try:
            seed_demo_data(db)
        finally:
            db.close()

    print("=" * 60)
    print(f"  Swagger UI : http://localhost:{settings.PORT}/docs")
    print(f"  ReDoc      : http://localhost:{settings.PORT}/redoc")
    print("=" * 60)

    yield

    print(f"  {settings.APP_NAME} — Shutting down")


app = FastAPI(
    title="SmartHome Real Estate Marketplace API",
    description=(
        "Complete Real Estate Marketplace backend with PostgreSQL (Primary/Replica), "
        "JWT Authentication, ML Price Prediction (Random Forest), AI Price Advisor (SHAP), "
        "and SOAP/XML SOA Integration."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS Middleware ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


# ── Request Logging & Timing Middleware ──
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Process-Time-Ms"] = str(duration_ms)
    return response


# ── Global Exception Handler ──
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": str(exc) if settings.DEBUG else "An unexpected error occurred.",
            "path": str(request.url.path),
        },
    )


# ── Include Routers ──
app.include_router(auth.router)
app.include_router(properties.router)
app.include_router(predictions.router)
app.include_router(advisor.router)
app.include_router(favorites.router)
app.include_router(enquiries.router)
app.include_router(soap.router)


# ── Health & System Endpoints ──
@app.get("/", tags=["System"])
def root():
    """API root & service overview."""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "ml_model_loaded": predictor.is_loaded,
        "replica_configured": replica_engine is not None,
        "docs": "/docs",
    }


@app.get("/health", tags=["System"])
def health_check():
    """Check primary DB, replica DB, and ML model health."""
    primary_ok = False
    replica_ok = None

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        primary_ok = True
    except Exception:
        primary_ok = False

    if replica_engine is not None:
        try:
            with replica_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            replica_ok = True
        except Exception:
            replica_ok = False

    overall = "healthy" if primary_ok and predictor.is_loaded else "degraded"
    return {
        "status": overall,
        "database_primary": "UP" if primary_ok else "DOWN",
        "database_replica": (
            "UP" if replica_ok is True else ("DOWN" if replica_ok is False else "NOT_CONFIGURED")
        ),
        "ml_model": "LOADED" if predictor.is_loaded else "NOT_LOADED",
    }
