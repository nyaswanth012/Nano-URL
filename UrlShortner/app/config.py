import os
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_base_url() -> str:
    render_url = os.getenv("RENDER_EXTERNAL_URL")
    if render_url:
        return f"{render_url.rstrip('/')}/r/"
    return "http://localhost:8080/r/"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    app_name: str = "Production URL Shortener API"
    app_version: str = "1.0.0"

    # Database: SQLite out of the box (dev mode). Override with MySQL/PostgreSQL URL in prod.
    # Example MySQL: mysql+pymysql://root:password@localhost:3306/url_shortener
    database_url: str = "sqlite:///./url_shortener.db"

    # Public redirect base URL (must include trailing slash)
    base_url: str = _default_base_url()

    # JWT configuration (Base64-encoded HS256 secret)
    jwt_secret: str = (
        "MTIzNDU2Nzg5MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTI="
    )
    jwt_algorithm: str = "HS256"
    jwt_expiration_ms: int = 900_000  # 15 minutes
    jwt_refresh_expiration_ms: int = 604_800_000  # 7 days

    # Snowflake distributed ID generator settings (0..31)
    snowflake_worker_id: int = 1
    snowflake_datacenter_id: int = 1

    # CORS origins (supports existing React/Vite dev servers + same-origin)
    cors_origins: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
    ]

    # Optional seed admin account created on startup if both are provided
    admin_email: str = ""
    admin_password: str = ""

    # Server (127.0.0.1 so Windows browsers can click the printed URL directly)
    host: str = "127.0.0.1"
    port: int = 8080

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
