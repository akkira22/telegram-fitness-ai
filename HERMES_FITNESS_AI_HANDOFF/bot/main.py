# ============================================================================
# bot/main.py — Telegram Bot Main Entry Point
# ============================================================================
"""Main bot application with handlers and polling/webhook setup."""

import logging
import sys
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
)

from bot.config import config
from bot.handlers.basic import cmd_start, cmd_help, cmd_stats
from bot.handlers.quick_actions import cmd_addwater, cmd_weight
from bot.handlers.food import handle_photo, handle_voice

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
)
logger = logging.getLogger(__name__)


def main():
    """Start the bot."""
    
    # Validate configuration
    try:
        config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    
    logger.info("Starting Fitness AI Bot...")
    logger.info(f"Backend URL: {config.BACKEND_URL}")
    logger.info(f"Use webhook: {config.USE_WEBHOOK}")
    
    # Create application
    application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()
    
    # Register command handlers
    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("help", cmd_help))
    application.add_handler(CommandHandler("stats", cmd_stats))
    application.add_handler(CommandHandler("addwater", cmd_addwater))
    application.add_handler(CommandHandler("weight", cmd_weight))
    
    # Register message handlers
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.VOICE, handle_voice))
    
    # Start bot
    if config.USE_WEBHOOK:
        logger.info(f"Starting webhook on {config.WEBHOOK_URL}{config.WEBHOOK_PATH}")
        application.run_webhook(
            listen="0.0.0.0",
            port=config.WEBHOOK_PORT,
            url_path=config.WEBHOOK_PATH,
            webhook_url=f"{config.WEBHOOK_URL}{config.WEBHOOK_PATH}",
        )
    else:
        logger.info("Starting polling...")
        application.run_polling(
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=True
        )


if __name__ == "__main__":
    main()
