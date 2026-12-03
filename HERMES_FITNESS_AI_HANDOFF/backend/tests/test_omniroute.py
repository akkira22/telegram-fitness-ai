# ============================================================================
# backend/tests/test_omniroute.py — OmniRoute Integration Tests
# ============================================================================
"""Test OmniRoute client integration with real API calls and error handling."""

import pytest
import os
from unittest.mock import patch, Mock, AsyncMock
import httpx

from external.omniroute_client import (
    OmniRouteClient,
    OmniRouteVisionClient,
    OmniRouteTextClient,
    OmniRouteStatus,
)


# ============================================================================
# Test Configuration
# ============================================================================

@pytest.fixture
def mock_settings():
    """Mock settings for tests."""
    with patch("external.omniroute_client.get_settings") as mock:
        settings = Mock()
        settings.OMNIROUTE_BASE_URL = "http://test.omniroute.local/v1"
        settings.OMNIROUTE_API_KEY = "test-key-123"
        settings.OMNIROUTE_TIMEOUT_SECONDS = 30
        settings.OMNIROUTE_MAX_RETRIES = 2
        settings.OMNIROUTE_MODEL_TEXT = "auto/best-fast"
        settings.OMNIROUTE_MODEL_VISION = "auto/best-vision"
        mock.return_value = settings
        yield settings


@pytest.fixture
def mock_settings_no_key():
    """Mock settings without API key (BLOCKED state)."""
    with patch("external.omniroute_client.get_settings") as mock:
        settings = Mock()
        settings.OMNIROUTE_BASE_URL = "http://test.omniroute.local/v1"
        settings.OMNIROUTE_API_KEY = ""
        settings.OMNIROUTE_TIMEOUT_SECONDS = 30
        settings.OMNIROUTE_MAX_RETRIES = 2
        settings.OMNIROUTE_MODEL_TEXT = "auto/best-fast"
        settings.OMNIROUTE_MODEL_VISION = "auto/best-vision"
        mock.return_value = settings
        yield settings


# ============================================================================
# Test BLOCKED Status (No API Key)
# ============================================================================

@pytest.mark.asyncio
async def test_vision_blocked_no_api_key(mock_settings_no_key):
    """Test that vision client returns BLOCKED when API key missing."""
    client = OmniRouteVisionClient()
    
    result = await client.analyze_food_image(b"fake-image-data")
    
    assert result["status"] == OmniRouteStatus.BLOCKED
    assert "OMNIROUTE_API_KEY not configured" in result["error"]
    
    await client.close()


@pytest.mark.asyncio
async def test_text_blocked_no_api_key(mock_settings_no_key):
    """Test that text client returns BLOCKED when API key missing."""
    client = OmniRouteTextClient()
    
    result = await client.chat(
        messages=[{"role": "user", "content": "Hello"}]
    )
    
    assert result["status"] == OmniRouteStatus.BLOCKED
    assert "OMNIROUTE_API_KEY not configured" in result["error"]
    
    await client.close()


# ============================================================================
# Test Error Handling
# ============================================================================

@pytest.mark.asyncio
async def test_timeout_error(mock_settings):
    """Test timeout handling with retry."""
    client = OmniRouteVisionClient()
    
    # Mock httpx client to raise timeout
    mock_response = AsyncMock(side_effect=httpx.TimeoutException("Request timeout"))
    client.client.post = mock_response
    
    result = await client.analyze_food_image(b"fake-image-data")
    
    assert result["status"] == OmniRouteStatus.TIMEOUT
    assert "timeout" in result["error"].lower()
    # Should have retried max_retries + 1 times
    assert mock_response.call_count == 3  # initial + 2 retries
    
    await client.close()


@pytest.mark.asyncio
async def test_service_unavailable(mock_settings):
    """Test service unavailable (500) with retry."""
    client = OmniRouteVisionClient()
    
    # Mock 500 error
    mock_resp = Mock()
    mock_resp.status_code = 500
    mock_resp.text = "Internal Server Error"
    mock_response = AsyncMock(return_value=mock_resp)
    client.client.post = mock_response
    
    result = await client.analyze_food_image(b"fake-image-data")
    
    assert result["status"] == OmniRouteStatus.SERVICE_UNAVAILABLE
    assert "server error" in result["error"].lower()
    assert mock_response.call_count == 3  # initial + 2 retries
    
    await client.close()


@pytest.mark.asyncio
async def test_rate_limit_error(mock_settings):
    """Test rate limit (429) handling."""
    client = OmniRouteVisionClient()
    
    # Mock 429 error
    mock_resp = Mock()
    mock_resp.status_code = 429
    mock_resp.text = "Rate limit exceeded"
    mock_response = AsyncMock(return_value=mock_resp)
    client.client.post = mock_response
    
    result = await client.analyze_food_image(b"fake-image-data")
    
    assert result["status"] == OmniRouteStatus.RATE_LIMIT
    assert "rate limit" in result["error"].lower()
    
    await client.close()


@pytest.mark.asyncio
async def test_invalid_api_key(mock_settings):
    """Test invalid API key (401) handling."""
    client = OmniRouteVisionClient()
    
    # Mock 401 error
    mock_resp = Mock()
    mock_resp.status_code = 401
    mock_resp.text = "Unauthorized"
    mock_response = AsyncMock(return_value=mock_resp)
    client.client.post = mock_response
    
    result = await client.analyze_food_image(b"fake-image-data")
    
    assert result["status"] == OmniRouteStatus.BLOCKED
    assert "Invalid OMNIROUTE_API_KEY" in result["error"]
    
    await client.close()


# ============================================================================
# Test Successful Response Parsing
# ============================================================================

@pytest.mark.asyncio
async def test_vision_success_response(mock_settings):
    """Test successful vision API response parsing."""
    client = OmniRouteVisionClient()
    
    # Mock successful response
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": """```json
{
  "detected_items": [
    {
      "name": "Pasta with Tomato Sauce",
      "calories": 350,
      "protein": 12,
      "carbs": 60,
      "fats": 5,
      "confidence": 0.85
    }
  ],
  "warnings": ["Portion size estimated from image"]
}
```"""
                }
            }
        ]
    }
    mock_response = AsyncMock(return_value=mock_resp)
    client.client.post = mock_response
    
    result = await client.analyze_food_image(b"fake-image-data")
    
    assert result["status"] == OmniRouteStatus.SUCCESS
    assert len(result["detected_items"]) == 1
    assert result["detected_items"][0]["name"] == "Pasta with Tomato Sauce"
    assert result["total_calories"] == 350
    assert result["total_protein"] == 12
    assert result["total_carbs"] == 60
    assert result["total_fats"] == 5
    assert result["confidence_level"] == "high"  # 0.85 >= 0.8
    assert len(result["warnings"]) == 1
    
    await client.close()


@pytest.mark.asyncio
async def test_text_success_response(mock_settings):
    """Test successful text API response parsing."""
    client = OmniRouteTextClient()
    
    # Mock successful response
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": "Here is some nutrition advice..."
                }
            }
        ]
    }
    mock_response = AsyncMock(return_value=mock_resp)
    client.client.post = mock_response
    
    result = await client.chat(
        messages=[{"role": "user", "content": "Give me nutrition advice"}]
    )
    
    assert result["status"] == OmniRouteStatus.SUCCESS
    assert result["response"] == "Here is some nutrition advice..."
    
    await client.close()


@pytest.mark.asyncio
async def test_workout_generation_success(mock_settings):
    """Test successful workout generation."""
    client = OmniRouteTextClient()
    
    # Mock successful response
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": """```json
{
  "name": "Upper Body Strength",
  "duration_minutes": 45,
  "exercises": [
    {
      "name": "Bench Press",
      "sets": 4,
      "reps": 8,
      "rest_seconds": 90,
      "notes": "Focus on form"
    }
  ],
  "warm_up": "5 min cardio",
  "cool_down": "Stretch"
}
```"""
                }
            }
        ]
    }
    mock_response = AsyncMock(return_value=mock_resp)
    client.client.post = mock_response
    
    user_profile = {
        "weight_kg": 70,
        "height_cm": 175,
        "age": 25,
        "gender": "male",
        "fitness_goal": "muscle_gain",
        "fitness_level": "intermediate",
    }
    
    result = await client.generate_workout(user_profile)
    
    assert result["status"] == OmniRouteStatus.SUCCESS
    assert result["workout_plan"]["name"] == "Upper Body Strength"
    assert result["workout_plan"]["duration_minutes"] == 45
    assert len(result["workout_plan"]["exercises"]) == 1
    
    await client.close()


# ============================================================================
# Test Retry Logic
# ============================================================================

@pytest.mark.asyncio
async def test_retry_exponential_backoff(mock_settings):
    """Test that retry uses exponential backoff."""
    client = OmniRouteVisionClient()
    
    # Mock to fail twice then succeed
    mock_resp_fail = Mock()
    mock_resp_fail.status_code = 500
    
    mock_resp_success = Mock()
    mock_resp_success.status_code = 200
    mock_resp_success.json.return_value = {
        "choices": [{"message": {"content": '{"detected_items": []}'}}]
    }
    
    call_count = 0
    async def mock_post(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count <= 2:
            return mock_resp_fail
        return mock_resp_success
    
    client.client.post = mock_post
    
    # Mock sleep to track calls
    sleep_calls = []
    async def mock_sleep(seconds):
        sleep_calls.append(seconds)
    
    client._async_sleep = mock_sleep
    
    result = await client.analyze_food_image(b"fake-image-data")
    
    assert call_count == 3  # 2 failures + 1 success
    assert len(sleep_calls) == 2  # 2 retries
    assert sleep_calls[0] == 1  # 2^0
    assert sleep_calls[1] == 2  # 2^1
    
    await client.close()


# ============================================================================
# Integration Test (requires real OmniRoute)
# ============================================================================

@pytest.mark.skipif(
    not os.getenv("OMNIROUTE_API_KEY"),
    reason="OMNIROUTE_API_KEY not configured"
)
@pytest.mark.integration
@pytest.mark.asyncio
async def test_real_vision_api_call():
    """Integration test with real OmniRoute API (skipped if no key)."""
    # This test only runs if OMNIROUTE_API_KEY is set in environment
    client = OmniRouteVisionClient()
    
    # Create a simple test image (1x1 red pixel JPEG)
    test_image = bytes([
        0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46,
        0x49, 0x46, 0x00, 0x01, 0x01, 0x00, 0x00, 0x01,
    ])
    
    result = await client.analyze_food_image(test_image)
    
    # Should get a response (even if low confidence)
    assert result["status"] in [
        OmniRouteStatus.SUCCESS,
        OmniRouteStatus.INVALID_INPUT,  # Might reject tiny image
    ]
    
    await client.close()
