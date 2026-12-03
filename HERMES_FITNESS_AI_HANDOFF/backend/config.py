# ============================================================================
# backend/config.py — Application Configuration
# ============================================================================
# Settings from environment variables via pydantic-settings.
# Loads .env file at startup. All secrets from .env, not hardcoded.

import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration from environment."""

    # FastAPI
    APP_NAME: str = "Telegram Fitness AI"
    APP_VERSION: str = "0.1.0"
    APP_DEBUG: bool = False  # Read from environment via pydantic
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    @property
    def DEBUG(self) -> bool:
        """Alias for APP_DEBUG for backward compatibility."""
        return self.APP_DEBUG

    # Database
    DATABASE_URL: str = "postgresql://app:changeme@localhost:5432/fitness_ai"
    # For local development, support sqlite:///./test.db
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Telegram
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_ADMIN_IDS: str = os.getenv("TELEGRAM_ADMIN_IDS", "")
    
    @property
    def telegram_admin_ids_list(self) -> list[int]:
        """Parse TELEGRAM_ADMIN_IDS into list of integers."""
        if not self.TELEGRAM_ADMIN_IDS:
            return []
        return [int(uid.strip()) for uid in self.TELEGRAM_ADMIN_IDS.split(",") if uid.strip()]

    # OmniRoute
    OMNIROUTE_BASE_URL: str = os.getenv("OMNIROUTE_BASE_URL", "http://localhost:20128/v1")
    OMNIROUTE_API_KEY: str = os.getenv("OMNIROUTE_API_KEY", "")
    OMNIROUTE_MODEL_TEXT: str = os.getenv("OMNIROUTE_MODEL_TEXT", "auto/best-fast")
    OMNIROUTE_MODEL_VISION: str = os.getenv("OMNIROUTE_MODEL_VISION", "auto/best-vision")
    OMNIROUTE_TIMEOUT_SECONDS: int = int(os.getenv("OMNIROUTE_TIMEOUT_SECONDS", "90"))
    OMNIROUTE_MAX_RETRIES: int = int(os.getenv("OMNIROUTE_MAX_RETRIES", "2"))
    
    # Security
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 24 * 60  # 24 hours

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore extra env variables


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()
