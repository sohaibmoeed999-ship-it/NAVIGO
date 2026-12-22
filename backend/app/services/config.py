"""Application configuration for NAVIGO backend."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "NAVIGO API"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("NAVIGO_ENV", "development")

    # Security & JWT
    JWT_SECRET_KEY: str = os.getenv(
        "NAVIGO_JWT_SECRET", "navigo-dev-secret-change-in-production-min-32-bytes"
    )
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    COOKIE_NAME: str = "navigo_access_token"
    COOKIE_SECURE: bool = os.getenv("NAVIGO_COOKIE_SECURE", "false").lower() == "true"

    # Vault AES-256 Encryption (32-byte base64 or hex or derived key)
    VAULT_MASTER_KEY: str = os.getenv(
        "NAVIGO_VAULT_KEY", "navigo-dev-vault-master-key-32b!"
    )
    VAULT_STORAGE_DIR: str = os.getenv(
        "NAVIGO_VAULT_DIR", str(BASE_DIR / "data" / "vault")
    )
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024  # 10 MB

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Auth policies
    OTP_TTL_MINUTES: int = 10
    OTP_MAX_REQUESTS_PER_HOUR: int = 3
    MAX_FAILED_LOGINS: int = 5
    LOCKOUT_MINUTES: int = 15
    PASSWORD_HISTORY_LIMIT: int = 3

    class Config:
        env_prefix = "NAVIGO_"
        case_sensitive = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
