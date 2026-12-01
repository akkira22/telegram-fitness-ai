# ============================================================================
# telegram_bot/handlers.py — Command and Message Handlers
# ============================================================================
"""Telegram bot handlers for all commands and user interactions."""

import logging
from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import uuid4

from aiogram import Router, F
from aiogram.types import Message, User as TelegramUser, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from telegram_bot.api_client import get_api_client, BackendAPIError
from telegram_bot.config import MEAL_TYPES, WATER_UNITS

logger = logging.getLogger(__name__)
router = Router()

# ============================================================================
# State Management for Multi-Step Commands
# ============================================================================


class FoodEntryStates(StatesGroup):
    """FSM states for food entry flow."""
    waiting_for_meal_type = State()
    waiting_for_food_name = State()
    waiting_for_portion = State()
    waiting_for_portion_unit = State()
    waiting_for_confirmation = State()


class WeightEntryStates(StatesGroup):
    """FSM states for weight entry flow."""
    waiting_for_weight = State()
    waiting_for_confirmation = State()


class WaterEntryStates(StatesGroup):
    """FSM states for water entry flow."""
    waiting_for_amount = State()
    waiting_for_unit = State()
    waiting_for_confirmation = State()


# ============================================================================
# Helper Functions
# ============================================================================


def get_main_keyboard() -> ReplyKeyboardMarkup:
    """Get main menu keyboard."""
    buttons = [
        [KeyboardButton(text="📊 Today's Stats"), KeyboardButton(text="➕ Add Food")],
        [KeyboardButton(text="💧 Water"), KeyboardButton(text="⚖️ Weight")],
        [KeyboardButton(text="📈 Report"), KeyboardButton(text="⚙️ Settings")],
        [KeyboardButton(text="❓ Help")],
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def get_meal_type_keyboard() -> ReplyKeyboardMarkup:
    """Get meal type selection keyboard."""
    buttons = [[KeyboardButton(text=meal.capitalize())] for meal in MEAL_TYPES]
    buttons.append([KeyboardButton(text="Cancel")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def get_unit_keyboard() -> ReplyKeyboardMarkup:
    """Get unit selection keyboard."""
    buttons = [[KeyboardButton(text=unit.upper())] for unit in WATER_UNITS]
    buttons.append([KeyboardButton(text="Cancel")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


async def authenticate_user(telegram_user: TelegramUser) -> Optional[str]:
    """Authenticate user with backend and return access token."""
    try:
        api_client = get_api_client()
        result = await api_client.authenticate_telegram(
            telegram_id=telegram_user.id,
            username=telegram_user.username,
            first_name=telegram_user.first_name,
        )
        return result.get("access_token")
    except BackendAPIError as e:
        logger.error(f"Authentication failed: {e}")
        return None


# ============================================================================
# Command Handlers
# ============================================================================


@router.message(Command("start"))
async def handle_start(message: Message, state: FSMContext):
    """Handle /start command."""
    await state.clear()
    
    telegram_user = message.from_user
    access_token = await authenticate_user(telegram_user)
    
    if not access_token:
        await message.answer(
            "❌ Failed to authenticate. Please try again.",
            reply_markup=get_main_keyboard()
        )
        return
    
    # Store token in FSM context for this user
    await state.update_data(access_token=access_token)
    
    await message.answer(
        f"🚀 Welcome, {telegram_user.first_name or 'User'}!\n\n"
        "I'm your Fitness AI assistant. I'll help you track:\n"
        "🍎 Food intake\n"
        "💧 Water consumption\n"
        "⚖️ Weight progress\n"
        "📊 Daily nutrition stats\n\n"
        "Use the menu below to get started!",
        reply_markup=get_main_keyboard()
    )


@router.message(Command("app"))
async def handle_app(message: Message):
    """Handle /app command - open mini app."""
    await message.answer(
        "📱 Mini App\n\n"
        "Open the full fitness app here (integration with mini app launcher).\n"
        "For now, use the menu to manage your data."
    )


@router.message(Command("today"))
async def handle_today(message: Message, state: FSMContext):
    """Handle /today command - show today's stats."""
    data = await state.get_data()
    access_token = data.get("access_token")
    
    if not access_token:
        await message.answer("❌ Not authenticated. Use /start first.")
        return
    
    try:
        api_client = get_api_client()
        dashboard = await api_client.get_dashboard(access_token)
        
        today = dashboard.get("today", {})
        stats = (
            f"📊 Today's Stats\n\n"
            f"🍎 Calories: {today.get('total_calories', 0)}\n"
            f"🥚 Protein: {today.get('protein_g', 0)}g\n"
            f"🌾 Carbs: {today.get('carbs_g', 0)}g\n"
            f"🧈 Fat: {today.get('fat_g', 0)}g\n"
            f"🍽️ Meals logged: {today.get('meals_logged', 0)}\n"
        )
        
        await message.answer(stats, reply_markup=get_main_keyboard())
    except BackendAPIError as e:
        await message.answer(f"❌ Failed to fetch stats: {e}")


@router.message(Command("add"))
async def handle_add(message: Message, state: FSMContext):
    """Handle /add command - start food entry flow."""
    data = await state.get_data()
    access_token = data.get("access_token")
    
    if not access_token:
        await message.answer("❌ Not authenticated. Use /start first.")
        return
    
    await state.set_state(FoodEntryStates.waiting_for_meal_type)
    await message.answer(
        "➕ Add Food Entry\n\n"
        "Select meal type:",
        reply_markup=get_meal_type_keyboard()
    )


@router.message(FoodEntryStates.waiting_for_meal_type)
async def process_meal_type(message: Message, state: FSMContext):
    """Process meal type selection."""
    if message.text.lower() == "cancel":
        await state.clear()
        await message.answer("❌ Cancelled.", reply_markup=get_main_keyboard())
        return
    
    meal_type = message.text.lower()
    if meal_type not in MEAL_TYPES:
        await message.answer(
            "❌ Invalid meal type. Please select from the menu:",
            reply_markup=get_meal_type_keyboard()
        )
        return
    
    await state.update_data(meal_type=meal_type)
    await state.set_state(FoodEntryStates.waiting_for_food_name)
    await message.answer(
        f"Selected: {meal_type}\n\n"
        "What did you eat? (food name or description)"
    )


@router.message(FoodEntryStates.waiting_for_food_name)
async def process_food_name(message: Message, state: FSMContext):
    """Process food name input."""
    food_name = message.text
    
    await state.update_data(food_name=food_name)
    await state.set_state(FoodEntryStates.waiting_for_portion)
    await message.answer(
        f"Food: {food_name}\n\n"
        "How much did you eat? (portion size, e.g., 150)"
    )


@router.message(FoodEntryStates.waiting_for_portion)
async def process_portion(message: Message, state: FSMContext):
    """Process portion size input."""
    try:
        portion = Decimal(message.text)
        await state.update_data(portion_value=portion)
        await state.set_state(FoodEntryStates.waiting_for_portion_unit)
        await message.answer(
            f"Portion: {portion}\n\n"
            "Unit? (g, ml, cup, etc.)"
        )
    except (ValueError, TypeError):
        await message.answer("❌ Invalid number. Please enter portion size:")


@router.message(FoodEntryStates.waiting_for_portion_unit)
async def process_portion_unit(message: Message, state: FSMContext):
    """Process portion unit input."""
    unit = message.text.strip()
    
    await state.update_data(portion_unit=unit)
    await state.set_state(FoodEntryStates.waiting_for_confirmation)
    
    data = await state.get_data()
    summary = (
        f"📝 Confirm Food Entry\n\n"
        f"Meal: {data['meal_type']}\n"
        f"Food: {data['food_name']}\n"
        f"Portion: {data['portion_value']} {unit}\n\n"
        f"Reply: Yes to confirm, No to cancel"
    )
    await message.answer(summary)


@router.message(FoodEntryStates.waiting_for_confirmation)
async def process_confirmation(message: Message, state: FSMContext):
    """Process food entry confirmation."""
    if message.text.lower() not in ["yes", "y"]:
        await state.clear()
        await message.answer("❌ Cancelled.", reply_markup=get_main_keyboard())
        return
    
    data = await state.get_data()
    access_token = data.get("access_token")
    
    try:
        api_client = get_api_client()
        
        # Create food entry (simplified - in production would search food DB first)
        # For MVP, we'll create a basic entry
        entry_data = {
            "eaten_at": datetime.utcnow().isoformat(),
            "meal_type": data["meal_type"],
            "items": [
                {
                    "food_id": str(uuid4()),  # Placeholder - would look up real food_id
                    "portion_value": float(data["portion_value"]),
                    "portion_unit": data["portion_unit"],
                    "ai_confidence": "manual",
                }
            ],
            "notes": f"Manual entry: {data['food_name']}",
        }
        
        # Idempotent processing - use user_id + timestamp as key
        idempotency_key = f"{message.from_user.id}_{int(datetime.utcnow().timestamp())}"
        
        result = await api_client.create_food_entry(
            access_token=access_token,
            eaten_at=datetime.utcnow(),
            meal_type=data["meal_type"],
            items=entry_data["items"],
            notes=entry_data["notes"],
            idempotency_key=idempotency_key,
        )
        
        await state.clear()
        await message.answer(
            f"✅ Food entry saved!\n\n"
            f"Meal: {data['meal_type'].capitalize()}\n"
            f"Food: {data['food_name']}\n"
            f"Portion: {data['portion_value']} {data['portion_unit']}",
            reply_markup=get_main_keyboard()
        )
    except BackendAPIError as e:
        await message.answer(f"❌ Failed to save entry: {e}")


@router.message(Command("water"))
async def handle_water(message: Message, state: FSMContext):
    """Handle /water command - log water intake."""
    data = await state.get_data()
    access_token = data.get("access_token")
    
    if not access_token:
        await message.answer("❌ Not authenticated. Use /start first.")
        return
    
    await state.set_state(WaterEntryStates.waiting_for_amount)
    await message.answer("💧 How much water did you drink? (amount, e.g., 500)")


@router.message(WaterEntryStates.waiting_for_amount)
async def process_water_amount(message: Message, state: FSMContext):
    """Process water amount input."""
    try:
        amount = Decimal(message.text)
        await state.update_data(water_amount=amount)
        await state.set_state(WaterEntryStates.waiting_for_unit)
        await message.answer(
            f"Amount: {amount}\n\n"
            "Unit?",
            reply_markup=get_unit_keyboard()
        )
    except (ValueError, TypeError):
        await message.answer("❌ Invalid number. Please enter amount:")


@router.message(WaterEntryStates.waiting_for_unit)
async def process_water_unit(message: Message, state: FSMContext):
    """Process water unit input."""
    if message.text.lower() == "cancel":
        await state.clear()
        await message.answer("❌ Cancelled.", reply_markup=get_main_keyboard())
        return
    
    unit = message.text.strip().lower()
    if unit not in WATER_UNITS:
        await message.answer("❌ Invalid unit. Please select from the menu:", reply_markup=get_unit_keyboard())
        return
    
    data = await state.get_data()
    access_token = data.get("access_token")
    
    try:
        # Note: Water as food entry (simplified)
        api_client = get_api_client()
        
        idempotency_key = f"{message.from_user.id}_water_{int(datetime.utcnow().timestamp())}"
        
        await api_client.create_food_entry(
            access_token=access_token,
            eaten_at=datetime.utcnow(),
            meal_type="drink",
            items=[
                {
                    "food_id": str(uuid4()),
                    "portion_value": float(data["water_amount"]),
                    "portion_unit": unit,
                    "ai_confidence": "manual",
                }
            ],
            notes=f"Water intake: {data['water_amount']} {unit}",
            idempotency_key=idempotency_key,
        )
        
        await state.clear()
        await message.answer(
            f"✅ Water logged!\n💧 {data['water_amount']} {unit}",
            reply_markup=get_main_keyboard()
        )
    except BackendAPIError as e:
        await message.answer(f"❌ Failed to log water: {e}")


@router.message(Command("weight"))
async def handle_weight(message: Message, state: FSMContext):
    """Handle /weight command - log weight."""
    data = await state.get_data()
    access_token = data.get("access_token")
    
    if not access_token:
        await message.answer("❌ Not authenticated. Use /start first.")
        return
    
    await state.set_state(WeightEntryStates.waiting_for_weight)
    await message.answer("⚖️ What's your current weight? (in kg, e.g., 75.5)")


@router.message(WeightEntryStates.waiting_for_weight)
async def process_weight(message: Message, state: FSMContext):
    """Process weight input."""
    try:
        weight = Decimal(message.text)
        if weight <= 0 or weight > 500:
            raise ValueError("Weight must be between 0 and 500 kg")
        
        await state.update_data(weight=weight)
        await state.set_state(WeightEntryStates.waiting_for_confirmation)
        await message.answer(f"⚖️ Weight: {weight} kg\n\nConfirm? (Yes/No)")
    except (ValueError, TypeError):
        await message.answer("❌ Invalid weight. Please enter a valid number (e.g., 75.5):")


@router.message(WeightEntryStates.waiting_for_confirmation)
async def process_weight_confirmation(message: Message, state: FSMContext):
    """Process weight confirmation."""
    if message.text.lower() not in ["yes", "y"]:
        await state.clear()
        await message.answer("❌ Cancelled.", reply_markup=get_main_keyboard())
        return
    
    data = await state.get_data()
    access_token = data.get("access_token")
    
    try:
        api_client = get_api_client()
        
        idempotency_key = f"{message.from_user.id}_weight_{int(datetime.utcnow().timestamp())}"
        
        await api_client.create_weight_entry(
            access_token=access_token,
            measured_at=datetime.utcnow(),
            weight_kg=data["weight"],
            source="telegram_bot",
            notes="Manual entry via bot",
            idempotency_key=idempotency_key,
        )
        
        await state.clear()
        await message.answer(
            f"✅ Weight logged!\n⚖️ {data['weight']} kg",
            reply_markup=get_main_keyboard()
        )
    except BackendAPIError as e:
        await message.answer(f"❌ Failed to log weight: {e}")


@router.message(Command("report"))
async def handle_report(message: Message, state: FSMContext):
    """Handle /report command - get detailed report."""
    data = await state.get_data()
    access_token = data.get("access_token")
    
    if not access_token:
        await message.answer("❌ Not authenticated. Use /start first.")
        return
    
    try:
        api_client = get_api_client()
        
        # Get user profile
        profile = await api_client.get_user_profile(access_token)
        
        # Get dashboard
        dashboard = await api_client.get_dashboard(access_token)
        
        report = (
            f"📈 Your Report\n\n"
            f"👤 User: {profile.get('first_name', 'N/A')}\n"
            f"📅 Created: {profile.get('created_at', 'N/A')}\n\n"
            f"Today's Stats:\n"
        )
        
        today = dashboard.get("today", {})
        report += (
            f"🍎 Calories: {today.get('total_calories', 0)}\n"
            f"🥚 Protein: {today.get('protein_g', 0)}g\n"
            f"🌾 Carbs: {today.get('carbs_g', 0)}g\n"
            f"🧈 Fat: {today.get('fat_g', 0)}g\n"
            f"🍽️ Meals: {today.get('meals_logged', 0)}\n"
        )
        
        latest_weight = dashboard.get("latest_weight")
        if latest_weight:
            report += f"\n⚖️ Latest weight: {latest_weight.get('weight_kg')} kg"
        
        await message.answer(report, reply_markup=get_main_keyboard())
    except BackendAPIError as e:
        await message.answer(f"❌ Failed to fetch report: {e}")


@router.message(Command("settings"))
async def handle_settings(message: Message):
    """Handle /settings command."""
    await message.answer(
        "⚙️ Settings\n\n"
        "Settings management coming soon.\n"
        "Current features:\n"
        "• Unit preferences (kg/lbs, ml/cup)\n"
        "• Daily goal customization\n"
        "• Notification preferences\n\n"
        "Use /help for more info.",
        reply_markup=get_main_keyboard()
    )


@router.message(Command("help"))
async def handle_help(message: Message):
    """Handle /help command."""
    help_text = (
        "❓ Help\n\n"
        "Available commands:\n"
        "/start - Start using the bot\n"
        "/app - Open mini app\n"
        "/today - View today's stats\n"
        "/add - Add food entry\n"
        "/water - Log water intake\n"
        "/weight - Log weight\n"
        "/report - Get detailed report\n"
        "/settings - Manage settings\n"
        "/help - Show this message\n\n"
        "Or use the menu buttons below!"
    )
    await message.answer(help_text, reply_markup=get_main_keyboard())


# ============================================================================
# Text Message Handler (Menu Buttons)
# ============================================================================


@router.message(F.text == "📊 Today's Stats")
async def button_today_stats(message: Message, state: FSMContext):
    """Handle 'Today's Stats' button."""
    await handle_today(message, state)


@router.message(F.text == "➕ Add Food")
async def button_add_food(message: Message, state: FSMContext):
    """Handle 'Add Food' button."""
    await handle_add(message, state)


@router.message(F.text == "💧 Water")
async def button_water(message: Message, state: FSMContext):
    """Handle 'Water' button."""
    await handle_water(message, state)


@router.message(F.text == "⚖️ Weight")
async def button_weight(message: Message, state: FSMContext):
    """Handle 'Weight' button."""
    await handle_weight(message, state)


@router.message(F.text == "📈 Report")
async def button_report(message: Message, state: FSMContext):
    """Handle 'Report' button."""
    await handle_report(message, state)


@router.message(F.text == "⚙️ Settings")
async def button_settings(message: Message):
    """Handle 'Settings' button."""
    await handle_settings(message)


@router.message(F.text == "❓ Help")
async def button_help(message: Message):
    """Handle 'Help' button."""
    await handle_help(message)


@router.message()
async def handle_unknown_message(message: Message):
    """Handle unknown messages."""
    await message.answer(
        "❌ I didn't understand that. Use /help for available commands or the menu below.",
        reply_markup=get_main_keyboard()
    )
