"""
SmartHome — Database Configuration
SQLAlchemy engine, session management, and Base model.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from typing import Generator

from app.config import settings

# ── Primary Engine ──
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

# ── Replica Engine (read-only, optional) ──
replica_engine = None
if settings.DATABASE_URL_REPLICA:
    replica_engine = create_engine(
        settings.DATABASE_URL_REPLICA,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
        echo=settings.DEBUG,
    )

# ── Session Factories ──
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

ReplicaSessionLocal = None
if replica_engine:
    ReplicaSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=replica_engine
    )

# ── Declarative Base ──
Base = declarative_base()


# ── Dependency: get DB session ──
def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_replica_db() -> Generator[Session, None, None]:
    """Prefer the read replica, falling back to primary if it is unavailable."""
    session_factory = SessionLocal
    if replica_engine is not None and ReplicaSessionLocal is not None:
        try:
            with replica_engine.connect() as connection:
                connection.exec_driver_sql("SELECT 1")
            session_factory = ReplicaSessionLocal
        except Exception as exc:
            print(f"  [DB] Read replica unavailable; routing this request to primary: {exc}")

    db = session_factory()
    try:
        yield db
    finally:
        db.close()
