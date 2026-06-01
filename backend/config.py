"""
AtlasASM Configuration Module.

Loads settings from environment variables and .env.local file using
pydantic-settings. All configuration is centralized here.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Attributes:
        MONGODB_URL: MongoDB connection string.
        MONGODB_DB: Database name to use.
        REDIS_URL: Redis connection string.
        TELEGRAM_BOT_TOKEN: Telegram bot token for alert notifications.
        TELEGRAM_CHAT_ID: Telegram chat ID for alert notifications.
        SHODAN_API_KEY: Shodan API key for enrichment.
        SECRET_KEY: Secret key for JWT/session signing.
        CORS_ORIGINS: Comma-separated list of allowed CORS origins.
    """

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "atlasasm"
    REDIS_URL: str = "redis://localhost:6379/0"
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    SHODAN_API_KEY: str = ""
    SECRET_KEY: str = "dev-secret-key-not-secure"
    CORS_ORIGINS: str = "http://localhost:3000"

    model_config = {"env_file": ".env.local", "env_file_encoding": "utf-8"}


settings = Settings()
