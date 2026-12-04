"""
SmartHome — Integration Test Suite
Tests Auth, Properties CRUD, Idempotent Seeding, ML Prediction,
AI Price Advisor, Favorites, and Enquiries using an isolated SQLite DB.
"""

import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure smarthome/ is on sys.path
SMARTHOME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SMARTHOME_DIR not in sys.path:
    sys.path.insert(0, SMARTHOME_DIR)

from app.database import Base, get_db, get_replica_db
from app.main import app
from app.ml.predictor import predictor
from app.seed.seeder import seed_demo_data

SQLALCHEMY_TEST_URL = "sqlite:///./test_smarthome.db"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_replica_db] = override_get_db


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    predictor.load()
    db = TestingSessionLocal()
    try:
        seed_demo_data(db)
        # Run a second time to verify idempotency
        seed_demo_data(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
    if os.path.exists("test_smarthome.db"):
        os.remove("test_smarthome.db")


client = TestClient(app)


def test_root_and_health():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["service"] == "SmartHome"
    assert r.json()["ml_model_loaded"] is True


def test_idempotent_seeding_count():
    r = client.get("/api/v1/properties?page_size=50")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 25
    assert len(data["items"]) == 25
    assert all(len(item["images"]) == 3 for item in data["items"])


def test_filter_properties():
    r = client.get("/api/v1/properties?property_type=VILLA&min_bedrooms=4")
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) > 0
    assert all(p["property_type"] == "VILLA" and p["bedrooms"] >= 4 for p in items)


def test_auth_login_and_profile():
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "seller@smarthome.ai", "password": "SellerPassword123!"},
    )
    assert r.status_code == 200
    tokens = r.json()
    assert "access_token" in tokens

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["role"] == "SELLER"


def test_ml_prediction_and_history():
    r = client.post(
        "/api/v1/predictions/predict",
        json={
            "OverallQual": 7,
            "GrLivArea": 1800,
            "TotalBsmtSF": 900,
            "YearBuilt": 2005,
            "Neighborhood": "CollgCr",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["predicted_price"] > 50000
    assert data["model_name"] == "RandomForest"

    hist = client.get("/api/v1/predictions/history")
    assert hist.status_code == 200
    assert hist.json()["total"] >= 26


def test_ai_price_advisor():
    r = client.post(
        "/api/v1/advisor/evaluate",
        json={
            "property_id": 1,
            "asking_price": 450000,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["evaluation"] in ("BELOW_MARKET", "AT_MARKET", "ABOVE_MARKET")
    assert data["predicted_price"] > 0
    assert "disclaimer" in data


def test_favorites_and_enquiries():
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "buyer@smarthome.ai", "password": "BuyerPassword123!"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Add favorite
    fav = client.post("/api/v1/favorites", json={"property_id": 1}, headers=headers)
    assert fav.status_code == 201

    my_favs = client.get("/api/v1/favorites/my", headers=headers)
    assert my_favs.status_code == 200
    assert len(my_favs.json()) == 1

    # Send enquiry
    enq = client.post(
        "/api/v1/enquiries",
        json={
            "property_id": 1,
            "subject": "Tour request",
            "message": "Hello, is this property still available for a visit?",
        },
        headers=headers,
    )
    assert enq.status_code == 201
    assert enq.json()["property_id"] == 1
