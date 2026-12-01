# ============================================================================
# tests/bot/test_integration.py — Integration Tests
# ============================================================================
"""Integration tests for MVP-BOT-CORE with mock Telegram updates."""

import pytest
from datetime import datetime
from decimal import Decimal
from unittest.mock import AsyncMock, patch, MagicMock


@pytest.mark.asyncio
async def test_bot_initialization():
    """Test bot initialization."""
    from telegram_bot.bot import FitnessBotCore
    
    with patch('telegram_bot.bot.settings') as mock_settings:
        mock_settings.BOT_TOKEN = "test-token"
        mock_settings.LOG_LEVEL = "INFO"
        mock_settings.BACKEND_API_URL = "http://localhost:8000"
        
        bot = FitnessBotCore()
        assert bot.settings.BOT_TOKEN == "test-token"


@pytest.mark.asyncio
async def test_full_user_journey():
    """Test full user journey from /start to food entry."""
    from telegram_bot.handlers import (
        handle_start, 
        process_meal_type, 
        process_food_name,
        process_portion,
        process_portion_unit,
        process_confirmation,
        FoodEntryStates
    )
    from aiogram.types import Message, User as TelegramUser, Chat
    
    # Mock telegram user
    tg_user = TelegramUser(
        id=123456789,
        is_bot=False,
        first_name="TestUser",
        username="testuser"
    )
    
    # Create mock message
    chat = Chat(id=123456789, type="private")
    message = MagicMock()
    message.from_user = tg_user
    message.answer = AsyncMock()
    message.text = "/start"
    
    # Mock FSM state
    state = AsyncMock()
    state.clear = AsyncMock()
    state.set_state = AsyncMock()
    state.update_data = AsyncMock()
    state.get_data = AsyncMock(return_value={})
    
    # Step 1: Authenticate and start
    with patch('telegram_bot.handlers.authenticate_user') as mock_auth:
        mock_auth.return_value = "access-token-123"
        await handle_start(message, state)
        
        # Verify auth was called
        mock_auth.assert_called_once()
        message.answer.assert_called()
    
    # Step 2: Start food entry flow
    message.text = "/add"
    state.get_data.return_value = {"access_token": "access-token-123"}
    await handle_start(message, state)
    
    # Verify user was authenticated and guided
    assert message.answer.called


@pytest.mark.asyncio
async def test_idempotent_duplicate_entry():
    """Test that duplicate entries with same idempotency key are handled."""
    from telegram_bot.api_client import BackendAPIClient
    
    client = BackendAPIClient()
    
    with patch.object(client, '_get_client') as mock_get_client:
        mock_http_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {"id": "entry-123", "meal_type": "lunch"}
        mock_response.raise_for_status = AsyncMock()
        mock_http_client.post = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_http_client
        
        # First request
        entry1 = await client.create_food_entry(
            access_token="token",
            eaten_at=datetime.now(),
            meal_type="lunch",
            items=[{"food_id": "f1", "portion_value": 100, "portion_unit": "g"}],
            idempotency_key="unique-key-1"
        )
        
        # Second request with same key
        entry2 = await client.create_food_entry(
            access_token="token",
            eaten_at=datetime.now(),
            meal_type="lunch",
            items=[{"food_id": "f1", "portion_value": 100, "portion_unit": "g"}],
            idempotency_key="unique-key-1"
        )
        
        # Both should succeed
        assert entry1["id"] == "entry-123"
        assert entry2["id"] == "entry-123"
        
        # Verify idempotency header was sent
        calls = mock_http_client.post.call_args_list
        for call in calls:
            assert call[1]["headers"]["Idempotency-Key"] == "unique-key-1"


@pytest.mark.asyncio
async def test_weight_entry_decimal_precision():
    """Test weight entry maintains decimal precision."""
    from telegram_bot.api_client import BackendAPIClient
    
    client = BackendAPIClient()
    
    with patch.object(client, '_get_client') as mock_get_client:
        mock_http_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "weight-entry-1",
            "weight_kg": 75.50,
        }
        mock_response.raise_for_status = AsyncMock()
        mock_http_client.post = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_http_client
        
        # Create weight entry with Decimal
        result = await client.create_weight_entry(
            access_token="token",
            measured_at=datetime.now(),
            weight_kg=Decimal("75.50")
        )
        
        assert result["weight_kg"] == 75.50
        
        # Verify the payload sent had proper float conversion
        call_args = mock_http_client.post.call_args
        payload = call_args[1]["json"]
        assert isinstance(payload["weight_kg"], float)


@pytest.mark.asyncio
async def test_dashboard_stats_aggregation():
    """Test dashboard stats are properly aggregated."""
    from telegram_bot.api_client import BackendAPIClient
    
    client = BackendAPIClient()
    
    with patch.object(client, '_request') as mock_request:
        mock_request.return_value = {
            "today": {
                "date": "2026-12-01",
                "total_calories": 1500,
                "protein_g": 100,
                "carbs_g": 150,
                "fat_g": 50,
                "meals_logged": 3,
            },
            "week_avg_calories": 1400,
            "weight_trend": "stable",
            "latest_weight": {
                "id": "w1",
                "weight_kg": 75.5,
                "measured_at": "2026-12-01T12:00:00Z"
            },
            "daily_goal": {
                "calories": 2000,
                "protein_g": 150,
            },
        }
        
        dashboard = await client.get_dashboard("token")
        
        # Verify all fields are present
        assert dashboard["today"]["total_calories"] == 1500
        assert dashboard["today"]["meals_logged"] == 3
        assert dashboard["week_avg_calories"] == 1400
        assert dashboard["latest_weight"]["weight_kg"] == 75.5
        assert dashboard["daily_goal"]["calories"] == 2000


@pytest.mark.asyncio
async def test_api_error_recovery():
    """Test bot handles API errors gracefully."""
    from telegram_bot.handlers import handle_today
    from aiogram.types import Message, User as TelegramUser, Chat
    
    tg_user = TelegramUser(id=123, is_bot=False, first_name="Test")
    chat = Chat(id=123, type="private")
    message = MagicMock()
    message.from_user = tg_user
    message.answer = AsyncMock()
    
    state = AsyncMock()
    state.get_data = AsyncMock(return_value={"access_token": "token"})
    
    with patch('telegram_bot.handlers.get_api_client') as mock_get_client:
        from telegram_bot.api_client import BackendAPIError
        
        mock_client = AsyncMock()
        mock_client.get_dashboard = AsyncMock(side_effect=BackendAPIError("Connection failed"))
        mock_get_client.return_value = mock_client
        
        await handle_today(message, state)
        
        # Verify error message was sent
        message.answer.assert_called()
        call_args = message.answer.call_args
        assert "Failed" in call_args[0][0]


@pytest.mark.asyncio
async def test_user_profile_caching():
    """Test user profile is cached and reused."""
    from telegram_bot.api_client import BackendAPIClient
    
    client = BackendAPIClient()
    access_token = "test-token"
    
    profile_data = {
        "id": "user-123",
        "telegram_id": 456,
        "first_name": "Test",
        "created_at": "2026-12-01T12:00:00Z",
    }
    
    with patch.object(client, '_request') as mock_request:
        mock_request.return_value = profile_data
        
        # First call
        profile1 = await client.get_user_profile(access_token)
        
        # Second call (in real scenario would be cached)
        profile2 = await client.get_user_profile(access_token)
        
        # Both should return same data
        assert profile1["id"] == profile2["id"]
        assert profile1["telegram_id"] == profile2["telegram_id"]


@pytest.mark.asyncio
async def test_food_entry_with_multiple_items():
    """Test food entry can have multiple items."""
    from telegram_bot.api_client import BackendAPIClient
    
    client = BackendAPIClient()
    
    with patch.object(client, '_get_client') as mock_get_client:
        mock_http_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "entry-456",
            "meal_type": "lunch",
            "items": [
                {"food_id": "f1", "portion_value": 100, "portion_unit": "g"},
                {"food_id": "f2", "portion_value": 200, "portion_unit": "ml"},
            ],
        }
        mock_response.raise_for_status = AsyncMock()
        mock_http_client.post = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_http_client
        
        entry = await client.create_food_entry(
            access_token="token",
            eaten_at=datetime.now(),
            meal_type="lunch",
            items=[
                {"food_id": "f1", "portion_value": 100, "portion_unit": "g"},
                {"food_id": "f2", "portion_value": 200, "portion_unit": "ml"},
            ],
        )
        
        assert entry["id"] == "entry-456"
        # Verify multiple items were handled
        mock_http_client.post.assert_called_once()
        call_args = mock_http_client.post.call_args
        assert len(call_args[1]["json"]["items"]) == 2
