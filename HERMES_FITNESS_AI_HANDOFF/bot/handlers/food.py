# ============================================================================
# bot/handlers/food.py — Food Recognition Handlers
# ============================================================================
"""Handlers for food photo and voice message recognition."""

import logging
import asyncio
from telegram import Update
from telegram.ext import ContextTypes

from bot.client import backend_client

logger = logging.getLogger(__name__)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle photo messages (food recognition)."""
    user = update.effective_user
    logger.info(f"Photo from user {user.id}")
    
    try:
        # Authenticate
        await backend_client.authenticate_telegram(user.id, user.username)
        
        # Get the largest photo
        photo = update.message.photo[-1]
        
        # Send processing message
        status_msg = await update.message.reply_text(
            "📸 Анализирую фото...\n"
            "Это может занять 10-30 секунд."
        )
        
        # Download photo
        file = await context.bot.get_file(photo.file_id)
        image_bytes = await file.download_as_bytearray()
        
        # Send to backend for analysis
        result = await backend_client.analyze_food_image(bytes(image_bytes))
        
        job_id = result.get("job_id")
        if not job_id:
            await status_msg.edit_text("❌ Ошибка: не получен job_id от сервера.")
            return
        
        # Poll job status
        max_attempts = 60  # 60 seconds
        for attempt in range(max_attempts):
            await asyncio.sleep(1)
            
            job_status = await backend_client.get_job_status(job_id)
            status = job_status.get("status")
            
            if status == "completed":
                # Success - show results
                recognized_items = job_status.get("result", {}).get("recognized_items", [])
                total_calories = sum(item.get("calories", 0) for item in recognized_items)
                
                if not recognized_items:
                    await status_msg.edit_text(
                        "🤔 Не удалось распознать еду на фото.\n"
                        "Попробуй сфотографировать чётче или добавь вручную через Mini App."
                    )
                    return
                
                # Format results
                result_text = "✅ **Распознано:**\n\n"
                for item in recognized_items[:5]:
                    name = item.get("name", "Неизвестно")
                    calories = item.get("calories", 0)
                    portion = item.get("portion_grams", 0)
                    result_text += f"• {name}\n"
                    result_text += f"  {portion}г, {calories} ккал\n\n"
                
                result_text += f"**Всего:** {total_calories} ккал\n\n"
                result_text += "📱 Открой Mini App, чтобы подтвердить или отредактировать."
                
                await status_msg.edit_text(result_text, parse_mode="Markdown")
                return
            
            elif status == "failed":
                error = job_status.get("error", "Неизвестная ошибка")
                await status_msg.edit_text(
                    f"❌ Ошибка при распознавании:\n{error}\n\n"
                    "Попробуй другое фото или добавь вручную через Mini App."
                )
                return
            
            # Update status every 10 seconds
            if attempt % 10 == 0 and attempt > 0:
                await status_msg.edit_text(
                    f"📸 Анализирую фото... ({attempt}с)"
                )
        
        # Timeout
        await status_msg.edit_text(
            "⏱ Анализ занял слишком много времени.\n"
            "Проверь результат позже в Mini App или попробуй снова."
        )
    
    except Exception as e:
        logger.error(f"Error in handle_photo: {e}")
        await update.message.reply_text(
            "❌ Ошибка при обработке фото. Попробуй позже."
        )


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle voice messages (food text recognition)."""
    user = update.effective_user
    logger.info(f"Voice message from user {user.id}")
    
    # TODO: Implement voice-to-text and food parsing
    await update.message.reply_text(
        "🎤 Распознавание голосовых сообщений появится скоро!\n\n"
        "Пока используй:\n"
        "📸 Фото еды\n"
        "✍️ Текстовое описание в Mini App"
    )
