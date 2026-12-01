# ============================================================================
# telegram_bot/handlers_food.py — Advanced Food Input Handlers
# ============================================================================
"""Bot handlers for barcode scanning, voice input, restaurant search."""

import logging
from io import BytesIO
from typing import Optional
from decimal import Decimal
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from telegram_bot.api_client import get_api_client, BackendAPIError
from telegram_bot.config import MEAL_TYPES

logger = logging.getLogger(__name__)
router = Router()


# ============================================================================
# FSM States for Food Recognition
# ============================================================================

class BarcodeStates(StatesGroup):
    """FSM states for barcode scanning."""
    waiting_for_barcode = State()
    confirming_food = State()


class OCRStates(StatesGroup):
    """FSM states for image recognition."""
    waiting_for_image = State()
    confirming_items = State()


class VoiceStates(StatesGroup):
    """FSM states for voice recipe input."""
    waiting_for_voice = State()
    confirming_recipe = State()


class RestaurantStates(StatesGroup):
    """FSM states for restaurant search."""
    waiting_for_query = State()
    selecting_restaurant = State()


# ============================================================================
# Barcode Scanner Commands
# ============================================================================

@router.message(Command("scan"))
async def cmd_barcode_scan(message: Message, state: FSMContext):
    """Start barcode scanning flow.
    
    Usage: /scan <barcode>
    or: /scan (then send barcode)
    """
    args = message.text.split(maxsplit=1)
    
    if len(args) > 1:
        # Barcode provided in command
        barcode = args[1].strip()
        await _process_barcode(message, state, barcode)
    else:
        # Ask user for barcode
        await message.answer(
            "📱 Send me the barcode (EAN-13, EAN-8, or UPC)\n"
            "You can:\n"
            "• Type the barcode number\n"
            "• Send it as text\n"
            "• Use /cancel to quit",
            reply_markup=_get_cancel_keyboard()
        )
        await state.set_state(BarcodeStates.waiting_for_barcode)


@router.message(BarcodeStates.waiting_for_barcode)
async def handle_barcode_input(message: Message, state: FSMContext):
    """Process barcode input."""
    barcode = message.text.strip()
    
    if barcode.lower() == "/cancel":
        await state.clear()
        await message.answer("❌ Cancelled")
        return
    
    # Validate barcode format (basic)
    if not barcode.isdigit() or len(barcode) < 8:
        await message.answer(
            "❌ Invalid barcode format\n"
            "Barcode should be 8-13 digits (EAN-8/EAN-13) or 12 digits (UPC)"
        )
        return
    
    await _process_barcode(message, state, barcode)


async def _process_barcode(message: Message, state: FSMContext, barcode: str):
    """Process barcode lookup."""
    try:
        api_client = get_api_client()
        
        # Show processing indicator
        status_msg = await message.answer("🔍 Looking up barcode...")
        
        # Call backend
        response = await api_client.barcode_lookup(
            access_token=getattr(message, "_access_token", None),
            barcode=barcode,
            barcode_type="ean13" if len(barcode) == 13 else "upc",
        )
        
        await status_msg.delete()
        
        if not response.get("found"):
            await message.answer(
                f"❌ Barcode {barcode} not found in database\n"
                "Try:\n"
                "• /ocr to use image recognition\n"
                "• /voice to describe the food\n"
                "• /restaurant to search restaurants"
            )
            await state.clear()
            return
        
        # Store in state for confirmation
        await state.update_data(barcode_result=response)
        await state.set_state(BarcodeStates.confirming_food)
        
        # Show food info
        food_info = (
            f"✅ Found food:\n\n"
            f"<b>{response.get('name', 'Unknown')}</b>\n"
        )
        
        if response.get("brand"):
            food_info += f"Brand: {response['brand']}\n"
        
        food_info += f"Confidence: {int(response.get('confidence', 0) * 100)}%\n"
        
        # Show nutrients preview
        if response.get("nutrients"):
            food_info += "\n📊 Nutrition (per 100g):\n"
            for nut in response["nutrients"][:4]:
                code = nut.get("nutrient_code", "")
                amount = nut.get("amount_per_100g", 0)
                unit = nut.get("unit", "")
                
                if code == "ENERC_KCAL":
                    food_info += f"🔥 {amount} {unit}\n"
                elif code == "PROCNT":
                    food_info += f"💪 Protein: {amount}g\n"
        
        # Confirmation keyboard
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Confirm", callback_data="barcode_confirm"),
                InlineKeyboardButton(text="❌ Cancel", callback_data="barcode_cancel"),
            ]
        ])
        
        await message.answer(food_info, reply_markup=keyboard, parse_mode="HTML")
        
    except BackendAPIError as e:
        logger.error(f"Barcode lookup error: {e}")
        await message.answer("❌ Lookup failed. Try again later.")
        await state.clear()


@router.callback_query(BarcodeStates.confirming_food, F.data == "barcode_confirm")
async def confirm_barcode(query: CallbackQuery, state: FSMContext):
    """Confirm barcode and add to food entry."""
    data = await state.get_data()
    barcode_result = data.get("barcode_result", {})
    
    # Show meal type selection
    keyboard = _get_meal_type_keyboard()
    await query.message.answer(
        f"Which meal is this?\n\n"
        f"Food: <b>{barcode_result.get('name', 'Unknown')}</b>",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    
    await query.answer()
    await state.clear()


@router.callback_query(BarcodeStates.confirming_food, F.data == "barcode_cancel")
async def cancel_barcode(query: CallbackQuery, state: FSMContext):
    """Cancel barcode confirmation."""
    await query.message.edit_text("❌ Cancelled")
    await query.answer()
    await state.clear()


# ============================================================================
# Image OCR Commands
# ============================================================================

@router.message(Command("ocr"))
async def cmd_ocr_image(message: Message, state: FSMContext):
    """Start image recognition flow.
    
    Usage: /ocr (then send image)
    """
    await message.answer(
        "📷 Send me a food image\n\n"
        "I can recognize:\n"
        "• Plated meals\n"
        "• Packaged foods\n"
        "• Nutrition labels\n"
        "• Food in containers\n\n"
        "Use /cancel to quit",
        reply_markup=_get_cancel_keyboard()
    )
    await state.set_state(OCRStates.waiting_for_image)


@router.message(OCRStates.waiting_for_image, F.photo)
async def handle_ocr_image(message: Message, state: FSMContext):
    """Process food image."""
    try:
        api_client = get_api_client()
        
        # Download image
        file_info = await message.bot.get_file(message.photo[-1].file_id)
        image_data = await message.bot.download_file(file_info.file_path)
        
        # Show processing
        status_msg = await message.answer("🔍 Analyzing image...")
        
        # Call backend OCR
        response = await api_client.ocr_food_image(
            access_token=getattr(message, "_access_token", None),
            image_data=image_data,
        )
        
        await status_msg.delete()
        
        if not response.get("success"):
            await message.answer(
                "❌ Could not recognize food from image\n"
                "Try:\n"
                "• /scan to scan a barcode\n"
                "• /voice to describe the food"
            )
            await state.clear()
            return
        
        # Store in state
        await state.update_data(ocr_result=response)
        await state.set_state(OCRStates.confirming_items)
        
        # Show detected items
        ocr_info = (
            f"✅ Detected food:\n\n"
            f"<b>{response.get('name', 'Unknown')}</b>\n"
            f"Confidence: {int(response.get('confidence', 0) * 100)}%\n\n"
        )
        
        if response.get("detected_items"):
            ocr_info += "Items found:\n"
            for item in response["detected_items"]:
                ocr_info += f"• {item}\n"
        
        # Confirmation keyboard
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Confirm", callback_data="ocr_confirm"),
                InlineKeyboardButton(text="❌ Cancel", callback_data="ocr_cancel"),
            ]
        ])
        
        await message.answer(ocr_info, reply_markup=keyboard, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"OCR error: {e}")
        await message.answer("❌ Image processing failed")
        await state.clear()


@router.message(OCRStates.waiting_for_image)
async def invalid_ocr_input(message: Message):
    """Handle non-image input in OCR state."""
    await message.answer(
        "❌ Please send an image\n"
        "Use /cancel to quit"
    )


@router.callback_query(OCRStates.confirming_items, F.data == "ocr_confirm")
async def confirm_ocr(query: CallbackQuery, state: FSMContext):
    """Confirm OCR results."""
    # Show meal type selection
    keyboard = _get_meal_type_keyboard()
    await query.message.answer(
        "Which meal is this?",
        reply_markup=keyboard
    )
    await query.answer()
    await state.clear()


@router.callback_query(OCRStates.confirming_items, F.data == "ocr_cancel")
async def cancel_ocr(query: CallbackQuery, state: FSMContext):
    """Cancel OCR."""
    await query.message.edit_text("❌ Cancelled")
    await query.answer()
    await state.clear()


# ============================================================================
# Voice Recipe Commands
# ============================================================================

@router.message(Command("voice"))
async def cmd_voice_recipe(message: Message, state: FSMContext):
    """Start voice/text recipe input.
    
    Usage: /voice (then send voice or text)
    """
    await message.answer(
        "🎤 Describe the food you ate\n\n"
        "Examples:\n"
        "• \"2 cups of pasta with tomato sauce\"\n"
        "• \"grilled chicken breast with rice\"\n"
        "• \"1 slice of pizza and a coke\"\n\n"
        "Use /cancel to quit",
        reply_markup=_get_cancel_keyboard()
    )
    await state.set_state(VoiceStates.waiting_for_voice)


@router.message(VoiceStates.waiting_for_voice)
async def handle_voice_recipe(message: Message, state: FSMContext):
    """Process voice recipe input."""
    try:
        api_client = get_api_client()
        
        # Get text from voice or message
        text = message.text
        if message.voice:
            # In production: transcribe voice file
            await message.answer("🎤 Voice feature coming soon!")
            return
        
        if not text or text.lower() == "/cancel":
            await state.clear()
            await message.answer("❌ Cancelled")
            return
        
        # Show processing
        status_msg = await message.answer("🔍 Parsing recipe...")
        
        # Call backend
        response = await api_client.parse_voice_recipe(
            access_token=getattr(message, "_access_token", None),
            text=text,
        )
        
        await status_msg.delete()
        
        if not response.get("success") or not response.get("items"):
            await message.answer(
                "❌ Could not parse recipe\n"
                "Try:\n"
                "• Be more specific: '2 cups pasta, 1 chicken breast'\n"
                "• /scan to scan a barcode\n"
                "• /ocr to use image recognition"
            )
            await state.clear()
            return
        
        # Store in state
        await state.update_data(voice_result=response)
        await state.set_state(VoiceStates.confirming_recipe)
        
        # Show parsed items
        recipe_info = "✅ Parsed items:\n\n"
        for item in response.get("items", []):
            recipe_info += (
                f"• <b>{item['food_name']}</b> - "
                f"{item['portion_value']} {item['portion_unit']}\n"
            )
        
        # Confidence indicator
        recipe_info += f"\nConfidence: 📊 {int(response.get('confidence', 0.7) * 100)}%"
        
        # Confirmation keyboard
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Confirm", callback_data="voice_confirm"),
                InlineKeyboardButton(text="❌ Cancel", callback_data="voice_cancel"),
            ]
        ])
        
        await message.answer(recipe_info, reply_markup=keyboard, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Voice recipe error: {e}")
        await message.answer("❌ Recipe parsing failed")
        await state.clear()


@router.callback_query(VoiceStates.confirming_recipe, F.data == "voice_confirm")
async def confirm_voice(query: CallbackQuery, state: FSMContext):
    """Confirm voice recipe."""
    keyboard = _get_meal_type_keyboard()
    await query.message.answer(
        "Which meal is this?",
        reply_markup=keyboard
    )
    await query.answer()
    await state.clear()


@router.callback_query(VoiceStates.confirming_recipe, F.data == "voice_cancel")
async def cancel_voice(query: CallbackQuery, state: FSMContext):
    """Cancel voice recipe."""
    await query.message.edit_text("❌ Cancelled")
    await query.answer()
    await state.clear()


# ============================================================================
# Restaurant Search Commands
# ============================================================================

@router.message(Command("restaurant"))
async def cmd_restaurant_search(message: Message, state: FSMContext):
    """Start restaurant search.
    
    Usage: /restaurant <query>
    or: /restaurant (then send query)
    """
    args = message.text.split(maxsplit=1)
    
    if len(args) > 1:
        query = args[1].strip()
        await _search_restaurants(message, state, query)
    else:
        await message.answer(
            "🍽️ Search for restaurants or food\n\n"
            "Examples:\n"
            "• Pizza\n"
            "• Sushi near me\n"
            "• Italian restaurants\n\n"
            "Use /cancel to quit",
            reply_markup=_get_cancel_keyboard()
        )
        await state.set_state(RestaurantStates.waiting_for_query)


@router.message(RestaurantStates.waiting_for_query)
async def handle_restaurant_query(message: Message, state: FSMContext):
    """Process restaurant search query."""
    query = message.text.strip()
    
    if query.lower() == "/cancel":
        await state.clear()
        await message.answer("❌ Cancelled")
        return
    
    await _search_restaurants(message, state, query)


async def _search_restaurants(message: Message, state: FSMContext, query: str):
    """Search restaurants."""
    try:
        api_client = get_api_client()
        
        # Show processing
        status_msg = await message.answer("🔍 Searching restaurants...")
        
        # Call backend
        response = await api_client.search_restaurants(
            access_token=getattr(message, "_access_token", None),
            query=query,
        )
        
        await status_msg.delete()
        
        restaurants = response.get("restaurants", [])
        if not restaurants:
            await message.answer(
                f"❌ No restaurants found for: {query}\n"
                "Try a different search"
            )
            await state.clear()
            return
        
        # Show first restaurant
        rest = restaurants[0]
        rest_info = (
            f"🍽️ <b>{rest.get('name', 'Unknown')}</b>\n"
            f"Cuisine: {rest.get('cuisine', 'Mixed')}\n"
        )
        
        if rest.get("distance_km"):
            rest_info += f"Distance: {rest['distance_km']:.1f} km\n"
        
        # Show menu items
        rest_info += "\nMenu:\n"
        for item in rest.get("menu_items", [])[:5]:
            cal = item.get("calories", "?")
            rest_info += f"• {item.get('name', 'Item')} ({cal} cal)\n"
        
        await message.answer(rest_info, parse_mode="HTML")
        await state.clear()
        
    except Exception as e:
        logger.error(f"Restaurant search error: {e}")
        await message.answer("❌ Search failed")
        await state.clear()


# ============================================================================
# Helper Functions
# ============================================================================

def _get_meal_type_keyboard() -> InlineKeyboardMarkup:
    """Get meal type selection keyboard."""
    buttons = []
    for meal in ["breakfast", "lunch", "dinner", "snack"]:
        buttons.append([InlineKeyboardButton(
            text=meal.capitalize(),
            callback_data=f"meal_{meal}"
        )])
    buttons.append([InlineKeyboardButton(text="Cancel", callback_data="meal_cancel")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def _get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Get cancel button keyboard."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Cancel", callback_data="cancel")]
    ])
