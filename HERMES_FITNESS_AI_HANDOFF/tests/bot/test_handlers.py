# ============================================================================
# tests/bot/test_handlers.py — Handler Tests with Mock Updates
# ============================================================================
"""Tests for Telegram bot handlers with mock Telegram updates."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from aiogram.types import Message, User as TelegramUser, Chat


@pytest.fixture
def mock_telegram_user():
    """Create mock Telegram user."""
    return TelegramUser(
        id=123456789,
        is_bot=False,
        first_name="TestUser",
        username="testuser",
        language_code="en",
    )


@pytest.fixture
def mock_message(mock_telegram_user):
    """Create mock Telegram message."""
    chat = Chat(id=123456789, type="private")
    message = Message(
        message_id=1,
        date=datetime.utcnow(),
        chat=chat,
        from_user=mock_telegram_user,
        text="/start",
    )
    return message


@pytest.fixture
def mock_state():
    """Create mock FSM state."""
    state = AsyncMock()
    state.clear = AsyncMock()
    state.set_state = AsyncMock()
    state.update_data = AsyncMock()
    state.get_data = AsyncMock(return_value={})
    return state


@pytest.mark.asyncio
async def test_start_command_authentication_success(mock_message, mock_state):
    """Test /start command with successful authentication."""
    from telegram_bot.handlers import handle_start
    from telegram_bot.api_client import BackendAPIClient
    
    mock_message.answer = AsyncMock()
    
    with patch('telegram_bot.handlers.authenticate_user') as mock_auth:
        mock_auth.return_value = "test-access-token"
        
        await handle_start(mock_message, mock_state)
        
        # Verify authentication was called
        mock_auth.assert_called_once()
        
        # Verify message was sent
        mock_message.answer.assert_called()
        call_args = mock_message.answer.call_args
        assert "Welcome" in call_args[0][0]


@pytest.mark.asyncio
async def test_start_command_authentication_failure(mock_message, mock_state):
    """Test /start command with authentication failure."""
    from telegram_bot.handlers import handle_start
    
    mock_message.answer = AsyncMock()
    
    with patch('telegram_bot.handlers.authenticate_user') as mock_auth:
        mock_auth.return_value = None
        
        await handle_start(mock_message, mock_state)
        
        # Verify error message was sent
        mock_message.answer.assert_called()
        call_args = mock_message.answer.call_args
        assert "Failed" in call_args[0][0]


@pytest.mark.asyncio
async def test_today_command_no_token(mock_message, mock_state):
    """Test /today command without authentication token."""
    from telegram_bot.handlers import handle_today
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {}
    
    await handle_today(mock_message, mock_state)
    
    # Verify error message
    mock_message.answer.assert_called()
    call_args = mock_message.answer.call_args
    assert "Not authenticated" in call_args[0][0]


@pytest.mark.asyncio
async def test_today_command_with_token(mock_message, mock_state):
    """Test /today command with valid token."""
    from telegram_bot.handlers import handle_today
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {"access_token": "valid-token"}
    
    with patch('telegram_bot.handlers.get_api_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get_dashboard.return_value = {
            "today": {
                "total_calories": 1500,
                "protein_g": 100,
                "carbs_g": 150,
                "fat_g": 50,
                "meals_logged": 3,
            }
        }
        mock_get_client.return_value = mock_client
        
        await handle_today(mock_message, mock_state)
        
        # Verify dashboard API was called
        mock_client.get_dashboard.assert_called_once_with("valid-token")
        
        # Verify message contains stats
        mock_message.answer.assert_called()
        call_args = mock_message.answer.call_args
        assert "1500" in call_args[0][0]  # calories


@pytest.mark.asyncio
async def test_add_command_no_token(mock_message, mock_state):
    """Test /add command without token."""
    from telegram_bot.handlers import handle_add
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {}
    
    await handle_add(mock_message, mock_state)
    
    mock_message.answer.assert_called()
    call_args = mock_message.answer.call_args
    assert "Not authenticated" in call_args[0][0]


@pytest.mark.asyncio
async def test_add_command_with_token(mock_message, mock_state):
    """Test /add command flow starts correctly."""
    from telegram_bot.handlers import handle_add, FoodEntryStates
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {"access_token": "valid-token"}
    
    await handle_add(mock_message, mock_state)
    
    # Verify state was set
    mock_state.set_state.assert_called_once_with(FoodEntryStates.waiting_for_meal_type)
    
    # Verify meal type request
    mock_message.answer.assert_called()
    call_args = mock_message.answer.call_args
    assert "meal type" in call_args[0][0].lower()


@pytest.mark.asyncio
async def test_weight_entry_flow(mock_message, mock_state):
    """Test weight entry flow."""
    from telegram_bot.handlers import (
        handle_weight, process_weight, WeightEntryStates
    )
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {"access_token": "valid-token"}
    
    # Step 1: Start weight command
    await handle_weight(mock_message, mock_state)
    mock_state.set_state.assert_called_with(WeightEntryStates.waiting_for_weight)
    
    # Step 2: User enters weight
    mock_message.text = "75.5"
    await process_weight(mock_message, mock_state)
    
    # Verify state progressed
    assert mock_state.set_state.call_count >= 1


@pytest.mark.asyncio
async def test_water_entry_flow(mock_message, mock_state):
    """Test water entry flow."""
    from telegram_bot.handlers import (
        handle_water, process_water_amount, WaterEntryStates
    )
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {"access_token": "valid-token"}
    
    # Step 1: Start water command
    await handle_water(mock_message, mock_state)
    mock_state.set_state.assert_called_with(WaterEntryStates.waiting_for_amount)
    
    # Step 2: User enters amount
    mock_message.text = "500"
    await process_water_amount(mock_message, mock_state)
    
    # Verify state progressed
    assert mock_state.set_state.call_count >= 1


@pytest.mark.asyncio
async def test_report_command_success(mock_message, mock_state):
    """Test /report command."""
    from telegram_bot.handlers import handle_report
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {"access_token": "valid-token"}
    
    with patch('telegram_bot.handlers.get_api_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get_user_profile.return_value = {
            "first_name": "TestUser",
            "created_at": "2026-12-01T12:00:00Z",
        }
        mock_client.get_dashboard.return_value = {
            "today": {
                "total_calories": 1500,
                "protein_g": 100,
                "carbs_g": 150,
                "fat_g": 50,
                "meals_logged": 3,
            },
            "latest_weight": {
                "weight_kg": 75.5,
            },
        }
        mock_get_client.return_value = mock_client
        
        await handle_report(mock_message, mock_state)
        
        # Verify both APIs were called
        mock_client.get_user_profile.assert_called_once()
        mock_client.get_dashboard.assert_called_once()
        
        # Verify report message
        mock_message.answer.assert_called()
        call_args = mock_message.answer.call_args
        assert "Report" in call_args[0][0]


@pytest.mark.asyncio
async def test_help_command(mock_message):
    """Test /help command."""
    from telegram_bot.handlers import handle_help
    
    mock_message.answer = AsyncMock()
    
    await handle_help(mock_message)
    
    mock_message.answer.assert_called()
    call_args = mock_message.answer.call_args
    assert "Help" in call_args[0][0]
    assert "/start" in call_args[0][0]


@pytest.mark.asyncio
async def test_settings_command(mock_message):
    """Test /settings command."""
    from telegram_bot.handlers import handle_settings
    
    mock_message.answer = AsyncMock()
    
    await handle_settings(mock_message)
    
    mock_message.answer.assert_called()
    call_args = mock_message.answer.call_args
    assert "Settings" in call_args[0][0]


@pytest.mark.asyncio
async def test_unknown_message_handler(mock_message):
    """Test handling of unknown messages."""
    from telegram_bot.handlers import handle_unknown_message
    
    mock_message.answer = AsyncMock()
    mock_message.text = "some random text"
    
    await handle_unknown_message(mock_message)
    
    mock_message.answer.assert_called()
    call_args = mock_message.answer.call_args
    assert "didn't understand" in call_args[0][0]


@pytest.mark.asyncio
async def test_meal_type_validation(mock_message, mock_state):
    """Test meal type validation."""
    from telegram_bot.handlers import process_meal_type, FoodEntryStates
    
    mock_message.answer = AsyncMock()
    
    # Test invalid meal type
    mock_message.text = "invalid_meal"
    await process_meal_type(mock_message, mock_state)
    
    # Should ask to select from menu
    call_args = mock_message.answer.call_args
    assert "Invalid" in call_args[0][0]
    
    # Test valid meal type
    mock_message.text = "breakfast"
    await process_meal_type(mock_message, mock_state)
    
    # Should update state
    mock_state.update_data.assert_called()
    mock_state.set_state.assert_called_with(FoodEntryStates.waiting_for_food_name)


@pytest.mark.asyncio
async def test_weight_validation(mock_message, mock_state):
    """Test weight validation."""
    from telegram_bot.handlers import process_weight, WeightEntryStates
    
    mock_message.answer = AsyncMock()
    mock_state.get_data.return_value = {"access_token": "valid-token"}
    
    # Test invalid weight
    mock_message.text = "invalid"
    await process_weight(mock_message, mock_state)
    
    call_args = mock_message.answer.call_args
    assert "Invalid" in call_args[0][0]
    
    # Test weight out of range
    mock_message.text = "600"
    await process_weight(mock_message, mock_state)
    
    call_args = mock_message.answer.call_args
    assert "Invalid" in call_args[0][0] or "between" in call_args[0][0]
    
    # Test valid weight
    mock_message.text = "75.5"
    await process_weight(mock_message, mock_state)
    
    mock_state.set_state.assert_called_with(WeightEntryStates.waiting_for_confirmation)


@pytest.mark.asyncio
async def test_idempotent_food_entry_creation(mock_message, mock_state):
    """Test idempotent food entry creation."""
    from telegram_bot.handlers import process_confirmation, FoodEntryStates
    
    mock_message.answer = AsyncMock()
    mock_message.from_user = TelegramUser(
        id=123456789,
        is_bot=False,
        first_name="Test",
    )
    
    mock_state.get_data.return_value = {
        "access_token": "valid-token",
        "meal_type": "lunch",
        "food_name": "pizza",
        "portion_value": 150,
        "portion_unit": "g",
    }
    
    # Confirm entry
    mock_message.text = "yes"
    
    with patch('telegram_bot.handlers.get_api_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_client.create_food_entry.return_value = {"id": "entry-123"}
        mock_get_client.return_value = mock_client
        
        await process_confirmation(mock_message, mock_state)
        
        # Verify create was called with idempotency key
        call_args = mock_client.create_food_entry.call_args
        assert "idempotency_key" in call_args[1]
        
        # Idempotency key should include user_id and timestamp
        idempotency_key = call_args[1]["idempotency_key"]
        assert "123456789" in idempotency_key


@pytest.mark.asyncio
async def test_cancel_flow(mock_message, mock_state):
    """Test cancelling multi-step flows."""
    from telegram_bot.handlers import process_meal_type, FoodEntryStates
    
    mock_message.answer = AsyncMock()
    mock_message.text = "cancel"
    
    await process_meal_type(mock_message, mock_state)
    
    # Should clear state
    mock_state.clear.assert_called()
    
    # Should show cancellation message
    call_args = mock_message.answer.call_args
    assert "Cancelled" in call_args[0][0]
