"""Application configuration (pydantic-settings)."""
from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Application ---
    APP_NAME: str = "AI Crime Intelligence & Hotspot Prediction System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # --- Security (demo auth) ---
    JWT_SECRET: str = "change-me-in-production-crime-intel-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 12  # 12h sessions

    # --- Database ---
    # SQLite for dev; swap for a PostgreSQL DSN in production.
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'crime_intel.db'}"

    # --- Storage paths ---
    DATA_DIR: Path = BASE_DIR / "app" / "data"
    MODEL_DIR: Path = BASE_DIR / "models_store"
    UPLOAD_DIR: Path = BASE_DIR / "uploads"

    # --- CORS ---
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # --- ML defaults ---
    DBSCAN_EPS: float = 0.004         # ~0.45km in degrees
    DBSCAN_MIN_SAMPLES: int = 8
    KMEANS_CLUSTERS: int = 6
    MAX_ROWS_PROCESS: int = 200_000   # cap for large uploads


settings = Settings()

# Ensure runtime directories exist.
for _path in (settings.DATA_DIR, settings.MODEL_DIR, settings.UPLOAD_DIR):
    Path(_path).mkdir(parents=True, exist_ok=True)
