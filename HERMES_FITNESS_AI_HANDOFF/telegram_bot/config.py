# ============================================================================
# telegram_bot/config.py — Bot Configuration
# ============================================================================
"""Bot settings and constants."""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class BotSettings(BaseSettings):
    """Telegram bot configuration."""

    # Telegram
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    TELEGRAM_BOT_SECRET: str = os.getenv("TELEGRAM_BOT_SECRET", "dev-bot-secret")
    
    # Backend API
    BACKEND_API_URL: str = os.getenv("BACKEND_API_URL", "http://localhost:8000")
    BACKEND_API_TIMEOUT: int = 10
    
    # Bot behavior
    BOT_POLLING_TIMEOUT: int = 30
    BOT_SKIP_UPDATES: bool = True
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


@lru_cache()
def get_bot_settings() -> BotSettings:
    """Get cached bot settings."""
    return BotSettings()


# Bot command descriptions
BOT_COMMANDS = {
    "start": "🚀 Start using the bot",
    "app": "📱 Open mini app",
    "today": "📊 Today's stats",
    "add": "➕ Add food entry",
    "water": "💧 Log water intake",
    "weight": "⚖️ Log weight",
    "report": "📈 Get report",
    "settings": "⚙️ Settings",
    "help": "❓ Get help",
}

# Meal types
MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]

# Water entry units
WATER_UNITS = ["ml", "l", "cup"]
