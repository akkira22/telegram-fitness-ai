# ============================================================================
# telegram_bot/bot.py — Main Bot Entry Point (aiogram 3.3.0)
# ============================================================================
"""MVP-BOT-CORE: Main bot application with aiogram 3.3.0 structure."""

import asyncio
import logging
import sys
from typing import Optional

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeDefault

from telegram_bot.config import get_bot_settings, BOT_COMMANDS
from telegram_bot.handlers import router
from telegram_bot.api_client import close_api_client

logger = logging.getLogger(__name__)
settings = get_bot_settings()


class FitnessBotCore:
    """MVP-BOT-CORE: Telegram Fitness AI Bot."""

    def __init__(self):
        """Initialize the bot."""
        self.bot: Optional[Bot] = None
        self.dp: Optional[Dispatcher] = None
        self.settings = settings

    async def setup(self):
        """Setup bot and dispatcher."""
        if not self.settings.BOT_TOKEN:
            raise ValueError("BOT_TOKEN environment variable is not set")

        # Initialize bot and dispatcher
        self.bot = Bot(token=self.settings.BOT_TOKEN)
        storage = MemoryStorage()
        self.dp = Dispatcher(storage=storage)

        # Include routers
        self.dp.include_router(router)

        logger.info("✓ Bot setup complete")

    async def set_bot_commands(self):
        """Set bot commands menu."""
        if not self.bot:
            raise RuntimeError("Bot not initialized")

        commands = [
            BotCommand(command=cmd, description=desc)
            for cmd, desc in BOT_COMMANDS.items()
        ]

        await self.bot.set_my_commands(commands, scope=BotCommandScopeDefault())
        logger.info(f"✓ Set {len(commands)} bot commands")

    async def start_polling(self):
        """Start bot polling."""
        if not self.bot or not self.dp:
            raise RuntimeError("Bot not initialized")

        try:
            logger.info("🚀 Starting bot polling...")
            
            # Set bot commands
            await self.set_bot_commands()

            # Start polling
            await self.dp.start_polling(
                self.bot,
                allowed_updates=self.dp.resolve_used_update_types(),
                skip_updates=self.settings.BOT_SKIP_UPDATES,
            )
        except KeyboardInterrupt:
            logger.info("⏹️ Polling stopped by user")
        except Exception as e:
            logger.error(f"❌ Polling error: {e}", exc_info=True)
        finally:
            await self.shutdown()

    async def shutdown(self):
        """Graceful shutdown."""
        logger.info("Shutting down bot...")
        
        if self.bot:
            await self.bot.session.close()
        
        await close_api_client()
        
        logger.info("✓ Bot shutdown complete")


async def main():
    """Main entry point."""
    # Configure logging
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
        ]
    )

    logger.info("=" * 60)
    logger.info("MVP-BOT-CORE - Telegram Fitness AI Bot")
    logger.info(f"Backend API: {settings.BACKEND_API_URL}")
    logger.info("=" * 60)

    # Create and run bot
    bot = FitnessBotCore()
    await bot.setup()
    await bot.start_polling()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⏹️ Bot stopped")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)
