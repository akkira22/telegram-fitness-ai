# ============================================================================
# tests/bot/test_api_client.py — API Client Tests
# ============================================================================
"""Tests for backend API client with mock HTTP responses."""

import pytest
from decimal import Decimal
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from telegram_bot.api_client import (
    BackendAPIClient, BackendAPIError, get_api_client, close_api_client
)


@pytest.fixture
def api_client():
    """Create API client for testing."""
    return BackendAPIClient(base_url="http://localhost:8000", timeout=5)


@pytest.mark.asyncio
async def test_api_client_initialization():
    """Test API client initialization."""
    client = BackendAPIClient(base_url="http://localhost:8000", timeout=5)
    assert client.base_url == "http://localhost:8000"
    assert client.timeout == 5


@pytest.mark.asyncio
async def test_api_client_context_manager():
    """Test API client as context manager."""
    async with BackendAPIClient() as client:
        assert client is not None
        assert hasattr(client, '_client')


@pytest.mark.asyncio
async def test_build_headers(api_client):
    """Test JWT header building."""
    token = "test-access-token-123"
    headers = api_client._build_headers(token)
    
    assert headers["Authorization"] == f"Bearer {token}"
    assert headers["Content-Type"] == "application/json"


@pytest.mark.asyncio
async def test_authenticate_telegram_success(api_client):
    """Test successful Telegram authentication."""
    # Mock the _request method directly
    with patch.object(api_client, '_request') as mock_request:
        mock_request.return_value = {
            "access_token": "jwt-token-xyz",
            "token_type": "bearer",
            "expires_in": 86400,
            "user_id": "550e8400-e29b-41d4-a716-446655440000",
        }

        result = await api_client.authenticate_telegram(
            telegram_id=123456789,
            username="testuser",
            first_name="Test"
        )

        assert result["access_token"] == "jwt-token-xyz"
        assert result["token_type"] == "bearer"
        mock_request.assert_called_once()


@pytest.mark.asyncio
async def test_get_user_profile_success(api_client):
    """Test successful user profile fetch."""
    access_token = "test-token"
    
    with patch.object(api_client, '_request') as mock_request:
        mock_request.return_value = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "telegram_id": 123456789,
            "username": "testuser",
            "first_name": "Test",
            "status": "active",
            "created_at": "2026-12-01T12:00:00Z",
            "profile": {"height_cm": 180},
            "active_goal": None,
            "settings": {},
        }

        result = await api_client.get_user_profile(access_token)

        assert result["telegram_id"] == 123456789
        assert result["username"] == "testuser"
        mock_request.assert_called_once()


@pytest.mark.asyncio
async def test_create_food_entry_success(api_client):
    """Test successful food entry creation."""
    access_token = "test-token"
    eaten_at = datetime(2026, 12, 1, 12, 0, 0)
    
    with patch.object(api_client, '_get_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "food-entry-id",
            "user_id": "user-id",
            "eaten_at": eaten_at.isoformat(),
            "meal_type": "lunch",
            "notes": "Test food",
            "created_at": "2026-12-01T12:00:00Z",
            "items": [],
        }
        mock_response.raise_for_status.return_value = None
        mock_client.post.return_value = mock_response
        mock_get_client.return_value = mock_client

        result = await api_client.create_food_entry(
            access_token=access_token,
            eaten_at=eaten_at,
            meal_type="lunch",
            items=[
                {
                    "food_id": "food-123",
                    "portion_value": 150,
                    "portion_unit": "g",
                }
            ],
            notes="Test food",
            idempotency_key="idempotent-key-123"
        )

        assert result["meal_type"] == "lunch"
        assert result["id"] == "food-entry-id"


@pytest.mark.asyncio
async def test_create_food_entry_idempotency(api_client):
    """Test idempotent processing for food entries."""
    access_token = "test-token"
    idempotency_key = "unique-key-123"
    
    with patch.object(api_client, '_get_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {"id": "entry-123"}
        mock_response.raise_for_status.return_value = None
        mock_client.post.return_value = mock_response
        mock_get_client.return_value = mock_client

        # First call
        result1 = await api_client.create_food_entry(
            access_token=access_token,
            eaten_at=datetime.utcnow(),
            meal_type="lunch",
            items=[],
            idempotency_key=idempotency_key
        )

        # Second call with same key should use same logic
        result2 = await api_client.create_food_entry(
            access_token=access_token,
            eaten_at=datetime.utcnow(),
            meal_type="lunch",
            items=[],
            idempotency_key=idempotency_key
        )

        # Both should return successfully
        assert result1["id"] == "entry-123"
        assert result2["id"] == "entry-123"
        
        # Verify idempotency key was passed
        calls = mock_client.post.call_args_list
        for call in calls:
            headers = call[1]["headers"]
            assert headers.get("Idempotency-Key") == idempotency_key


@pytest.mark.asyncio
async def test_create_weight_entry_success(api_client):
    """Test successful weight entry creation."""
    access_token = "test-token"
    measured_at = datetime(2026, 12, 1, 12, 0, 0)
    weight = Decimal("75.5")
    
    with patch.object(api_client, '_get_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "weight-entry-id",
            "user_id": "user-id",
            "measured_at": measured_at.isoformat(),
            "weight_kg": 75.5,
            "source": "manual",
            "created_at": "2026-12-01T12:00:00Z",
        }
        mock_response.raise_for_status.return_value = None
        mock_client.post.return_value = mock_response
        mock_get_client.return_value = mock_client

        result = await api_client.create_weight_entry(
            access_token=access_token,
            measured_at=measured_at,
            weight_kg=weight,
            source="telegram_bot",
            notes="Logged via bot"
        )

        assert result["weight_kg"] == 75.5
        assert result["source"] == "manual"


@pytest.mark.asyncio
async def test_get_dashboard_success(api_client):
    """Test successful dashboard fetch."""
    access_token = "test-token"
    
    with patch.object(api_client, '_request') as mock_request:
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
                "id": "weight-id",
                "weight_kg": 75.5,
                "measured_at": "2026-12-01T12:00:00Z",
            },
            "daily_goal": {
                "calories": 2000,
                "protein_g": 150,
            },
        }

        result = await api_client.get_dashboard(access_token)

        assert result["today"]["total_calories"] == 1500
        assert result["today"]["meals_logged"] == 3
        assert result["latest_weight"]["weight_kg"] == 75.5


@pytest.mark.asyncio
async def test_api_client_error_handling(api_client):
    """Test API error handling."""
    with patch.object(api_client, '_get_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "401", request=MagicMock(), response=mock_response
        )
        mock_client.request.return_value = mock_response
        mock_get_client.return_value = mock_client

        with pytest.raises(BackendAPIError):
            await api_client._request("GET", "/test")


@pytest.mark.asyncio
async def test_list_food_entries_with_date_filter(api_client):
    """Test listing food entries with date filter."""
    access_token = "test-token"
    date_from = datetime(2026, 12, 1, 0, 0, 0)
    date_to = datetime(2026, 12, 1, 23, 59, 59)
    
    with patch.object(api_client, '_request') as mock_request:
        mock_request.return_value = {
            "entries": [
                {
                    "id": "entry-1",
                    "meal_type": "breakfast",
                    "items": [],
                },
                {
                    "id": "entry-2",
                    "meal_type": "lunch",
                    "items": [],
                },
            ],
            "total": 2,
            "limit": 50,
            "offset": 0,
        }

        result = await api_client.list_food_entries(
            access_token=access_token,
            date_from=date_from,
            date_to=date_to,
            limit=50,
            offset=0
        )

        assert result["total"] == 2
        assert len(result["entries"]) == 2
        mock_request.assert_called_once()


@pytest.mark.asyncio
async def test_global_api_client_singleton():
    """Test global API client singleton pattern."""
    # Clear previous instance
    await close_api_client()
    
    # Get first instance
    client1 = get_api_client()
    assert client1 is not None
    
    # Get second instance - should be same
    client2 = get_api_client()
    assert client1 is client2
    
    # Cleanup
    await close_api_client()


@pytest.mark.asyncio
async def test_weight_entry_decimal_handling(api_client):
    """Test weight entry with Decimal type."""
    access_token = "test-token"
    weight = Decimal("75.50")
    
    with patch.object(api_client, '_get_client') as mock_get_client:
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "weight-id",
            "weight_kg": 75.50,
        }
        mock_response.raise_for_status.return_value = None
        mock_client.post.return_value = mock_response
        mock_get_client.return_value = mock_client

        result = await api_client.create_weight_entry(
            access_token=access_token,
            measured_at=datetime.utcnow(),
            weight_kg=weight
        )

        # Check that Decimal was converted to float
        call_args = mock_client.post.call_args
        json_payload = call_args[1]["json"]
        assert isinstance(json_payload["weight_kg"], float)
        assert json_payload["weight_kg"] == 75.50
