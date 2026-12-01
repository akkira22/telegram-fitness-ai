# ============================================================================
# bot/handlers/basic.py — Basic Bot Commands
# ============================================================================
"""Basic bot command handlers: /start, /help, /stats."""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ContextTypes

from bot.client import backend_client
from bot.config import config

logger = logging.getLogger(__name__)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    user = update.effective_user
    logger.info(f"/start from user {user.id} (@{user.username})")
    
    try:
        # Authenticate user with backend
        auth_data = await backend_client.authenticate_telegram(
            telegram_id=user.id,
            username=user.username
        )
        logger.info(f"User authenticated: {auth_data.get('user_id')}")
        
        # Create Mini App button
        # In production, replace with your Mini App URL
        mini_app_url = "https://your-mini-app.com"  # TODO: Replace with actual URL
        
        keyboard = [
            [InlineKeyboardButton(
                "🚀 Open Mini App",
                web_app=WebAppInfo(url=mini_app_url)
            )],
            [InlineKeyboardButton("❓ Help", callback_data="help")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        welcome_text = (
            f"👋 Привет, {user.first_name}!\n\n"
            "🤖 Я твой фитнес-ассистент с AI.\n\n"
            "**Что я умею:**\n"
            "📸 Распознаю еду по фото\n"
            "💧 Отслеживаю воду\n"
            "⚖️ Веду дневник веса\n"
            "📊 Показываю статистику\n\n"
            "**Быстрые команды:**\n"
            "/addwater [мл] — добавить воду\n"
            "/weight [кг] — записать вес\n"
            "/stats — статистика за сегодня\n"
            "/help — все команды\n\n"
            "🚀 Открой Mini App для полного функционала!"
        )
        
        await update.message.reply_text(
            welcome_text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    
    except Exception as e:
        logger.error(f"Error in /start: {e}")
        await update.message.reply_text(
            "❌ Ошибка при запуске. Попробуй позже или обратись к администратору."
        )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    help_text = (
        "**📋 Доступные команды:**\n\n"
        
        "**Основные:**\n"
        "/start — начать работу\n"
        "/help — эта справка\n"
        "/stats — статистика за сегодня\n\n"
        
        "**Быстрое добавление:**\n"
        "/addwater [мл] — добавить воду\n"
        "Пример: `/addwater 250`\n\n"
        
        "/weight [кг] — записать вес\n"
        "Пример: `/weight 75.5`\n\n"
        
        "**Еда:**\n"
        "📸 Отправь фото еды — я распознаю\n"
        "🎤 Отправь голосовое — я добавлю\n\n"
        
        "**Mini App:**\n"
        "Открой Mini App для полного функционала:\n"
        "• Подробная статистика\n"
        "• История записей\n"
        "• Графики прогресса\n"
        "• Настройки целей\n"
    )
    
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stats command."""
    user = update.effective_user
    logger.info(f"/stats from user {user.id}")
    
    try:
        # Authenticate
        await backend_client.authenticate_telegram(user.id, user.username)
        
        # Get today's dashboard
        from datetime import date
        today = date.today().isoformat()
        dashboard = await backend_client.get_dashboard(date=today)
        
        # Format stats
        calories_consumed = dashboard.get("calories_consumed", 0)
        calories_target = dashboard.get("calories_target", 2000)
        calories_remaining = calories_target - calories_consumed
        
        water_consumed = dashboard.get("water_consumed_ml", 0)
        water_target = dashboard.get("water_target_ml", 2000)
        
        weight = dashboard.get("current_weight_kg")
        
        stats_text = (
            f"📊 **Статистика на {today}**\n\n"
            
            f"🍽 **Калории:**\n"
            f"Съедено: {calories_consumed} ккал\n"
            f"Цель: {calories_target} ккал\n"
            f"Осталось: {calories_remaining} ккал\n\n"
            
            f"💧 **Вода:**\n"
            f"Выпито: {water_consumed} мл\n"
            f"Цель: {water_target} мл\n\n"
        )
        
        if weight:
            stats_text += f"⚖️ **Вес:** {weight} кг\n\n"
        
        stats_text += "📱 Открой Mini App для подробной статистики!"
        
        await update.message.reply_text(stats_text, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in /stats: {e}")
        await update.message.reply_text(
            "❌ Ошибка при получении статистики. Попробуй позже."
        )
