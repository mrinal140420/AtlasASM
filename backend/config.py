"""
AtlasASM Configuration Module.

Loads settings from environment variables and .env.local file using
pydantic-settings. All configuration is centralized here.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "atlasasm"
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    SECRET_KEY: str = "dev-secret-key-not-secure"
    CORS_ORIGINS: str = "http://localhost:3000"

    model_config = {"env_file": ".env.local", "env_file_encoding": "utf-8"}


settings = Settings()
