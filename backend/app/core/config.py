
import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings:
    APP_NAME = os.getenv("APP_NAME", "Lens Search Engine")
    APP_ENV = os.getenv("APP_ENV", "development")
    DEBUG = os.getenv("DEBUG", "true").lower() == "true"

    BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
    BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    ALLOWED_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ]

    try:
        DISCOVERY_CACHE_TTL_SECONDS = int(
            os.getenv("DISCOVERY_CACHE_TTL_SECONDS", "86400")
        )
        if not 300 <= DISCOVERY_CACHE_TTL_SECONDS <= 604800:
            DISCOVERY_CACHE_TTL_SECONDS = 86400
    except (TypeError, ValueError):
        DISCOVERY_CACHE_TTL_SECONDS = 86400

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "sqlite:///../data/db/lens.db",
    )


settings = Settings()
