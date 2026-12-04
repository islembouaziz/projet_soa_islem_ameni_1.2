"""
SmartHome — Application Configuration
Loads settings from environment variables / .env file.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # ── Application ──
    APP_NAME: str = "SmartHome"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # ── Database ──
    DATABASE_URL: str = "postgresql://smarthome:smarthome@localhost:5432/smarthome"
    DATABASE_URL_REPLICA: Optional[str] = None  # For read replicas

    # ── JWT Authentication ──
    SECRET_KEY: str = "smarthome-super-secret-key-change-in-production-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── ML Model Paths (reuse existing) ──
    ML_MODEL_PATH: str = ""
    ML_COLUMNS_PATH: str = ""
    ML_TRAINING_DATA_PATH: str = ""

    # ── SOAP Service ──
    SOAP_SERVICE_URL: str = "http://localhost:7000/HousePriceService"
    REST_LEGACY_URL: str = "http://localhost:8000"

    # ── Seeding ──
    SEED_ON_STARTUP: bool = True
    SEED_PROPERTY_COUNT: int = 25

    # ── Server ──
    HOST: str = "0.0.0.0"
    PORT: int = 8001  # Different port from existing REST service

    CORS_ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5500,http://127.0.0.1:5500"
    UPLOAD_DIR: str = ""
    MAX_IMAGE_SIZE_BYTES: int = 10 * 1024 * 1024

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    def resolve_ml_paths(self):
        """Resolve ML model paths relative to the SOA project root."""
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        api_dir = os.path.join(base, "api")
        if not self.ML_MODEL_PATH:
            self.ML_MODEL_PATH = os.path.join(api_dir, "model.pkl")
        if not self.ML_COLUMNS_PATH:
            self.ML_COLUMNS_PATH = os.path.join(api_dir, "columns.pkl")
        if not self.ML_TRAINING_DATA_PATH:
            self.ML_TRAINING_DATA_PATH = os.path.join(api_dir, "training_data.pkl")
        if not self.UPLOAD_DIR:
            self.UPLOAD_DIR = str(Path(base) / "smarthome" / "uploads")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]


settings = Settings()
settings.resolve_ml_paths()
