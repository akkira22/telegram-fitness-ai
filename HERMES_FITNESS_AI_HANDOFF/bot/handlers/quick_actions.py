# ============================================================================
# bot/handlers/quick_actions.py — Quick Action Commands
# ============================================================================
"""Quick action handlers: /addwater, /weight."""

import logging
import re
from telegram import Update
from telegram.ext import ContextTypes

from bot.client import backend_client

logger = logging.getLogger(__name__)


async def cmd_addwater(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /addwater [ml] command."""
    user = update.effective_user
    logger.info(f"/addwater from user {user.id}")
    
    # Parse amount
    text = update.message.text
    match = re.search(r'/addwater\s+(\d+)', text)
    
    if not match:
        await update.message.reply_text(
            "💧 **Добавить воду**\n\n"
            "Использование: `/addwater [мл]`\n"
            "Пример: `/addwater 250`",
            parse_mode="Markdown"
        )
        return
    
    amount_ml = int(match.group(1))
    
    if amount_ml <= 0 or amount_ml > 5000:
        await update.message.reply_text(
            "❌ Некорректное значение. Укажи от 1 до 5000 мл."
        )
        return
    
    try:
        # Authenticate
        await backend_client.authenticate_telegram(user.id, user.username)
        
        # Add water
        result = await backend_client.add_water(amount_ml)
        
        # Get updated stats
        dashboard = await backend_client.get_dashboard()
        water_consumed = dashboard.get("water_consumed_ml", 0)
        water_target = dashboard.get("water_target_ml", 2000)
        water_remaining = max(0, water_target - water_consumed)
        
        progress_percent = min(100, int((water_consumed / water_target) * 100))
        progress_bar = "🟦" * (progress_percent // 10) + "⬜" * (10 - progress_percent // 10)
        
        response_text = (
            f"💧 **Добавлено {amount_ml} мл!**\n\n"
            f"{progress_bar} {progress_percent}%\n\n"
            f"Выпито: {water_consumed} мл / {water_target} мл\n"
            f"Осталось: {water_remaining} мл"
        )
        
        await update.message.reply_text(response_text, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in /addwater: {e}")
        await update.message.reply_text(
            "❌ Ошибка при добавлении воды. Попробуй позже."
        )


async def cmd_weight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /weight [kg] command."""
    user = update.effective_user
    logger.info(f"/weight from user {user.id}")
    
    # Parse weight
    text = update.message.text
    match = re.search(r'/weight\s+([\d.]+)', text)
    
    if not match:
        await update.message.reply_text(
            "⚖️ **Записать вес**\n\n"
            "Использование: `/weight [кг]`\n"
            "Пример: `/weight 75.5`",
            parse_mode="Markdown"
        )
        return
    
    try:
        weight_kg = float(match.group(1))
    except ValueError:
        await update.message.reply_text(
            "❌ Некорректное значение. Укажи вес в кг (например: 75.5)."
        )
        return
    
    if weight_kg <= 0 or weight_kg > 500:
        await update.message.reply_text(
            "❌ Некорректное значение. Укажи вес от 0 до 500 кг."
        )
        return
    
    try:
        # Authenticate
        await backend_client.authenticate_telegram(user.id, user.username)
        
        # Add weight
        result = await backend_client.add_weight(weight_kg)
        
        response_text = (
            f"⚖️ **Вес записан!**\n\n"
            f"Текущий вес: {weight_kg} кг\n\n"
            "📊 Открой Mini App, чтобы увидеть график изменения веса."
        )
        
        await update.message.reply_text(response_text, parse_mode="Markdown")
    
    except Exception as e:
        logger.error(f"Error in /weight: {e}")
        await update.message.reply_text(
            "❌ Ошибка при записи веса. Попробуй позже."
        )
