# ============================================================================
# backend/tests/test_food_recognition.py — Food Recognition Tests
# ============================================================================
"""Test suite for barcode, OCR, voice, and restaurant features."""

import pytest
from decimal import Decimal
from uuid import uuid4
from datetime import datetime

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from models import Base, User, Food, FoodNutrient, FoodEntry, FoodEntryItem
from external.barcode_client import BarcodeAPIClient
from external.omniroute_client import OmniRouteVisionClient
from external.voice_parser import VoiceRecipeParser
from services_extended import FoodServiceExtended


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
async def test_session():
    """Create in-memory test database session."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()


@pytest.fixture
async def test_user(test_session: AsyncSession):
    """Create test user."""
    user = User(
        telegram_id=12345,
        username="testuser",
        first_name="Test",
        status="active"
    )
    test_session.add(user)
    await test_session.commit()
    return user


# ============================================================================
# Barcode Tests
# ============================================================================

@pytest.mark.asyncio
async def test_barcode_lookup_found():
    """Test barcode lookup with found item."""
    client = BarcodeAPIClient()
    result = await client.lookup(barcode="5901234123457", barcode_type="ean13")
    
    assert result["found"] is True
    assert result["name"] == "Chicken Breast"
    assert result["brand"] == "Fresh Choice"
    assert result["confidence"] == 0.95
    assert len(result["nutrients"]) > 0


@pytest.mark.asyncio
async def test_barcode_lookup_not_found():
    """Test barcode lookup with unknown barcode."""
    client = BarcodeAPIClient()
    result = await client.lookup(barcode="9999999999999", barcode_type="ean13")
    
    assert result["found"] is False


@pytest.mark.asyncio
async def test_barcode_nutrients_parsing():
    """Test barcode nutrient parsing."""
    client = BarcodeAPIClient()
    result = await client.lookup(barcode="5901234123457")
    
    assert "nutrients" in result
    nutrients = result["nutrients"]
    
    # Check expected nutrients
    nutrient_codes = [n["code"] for n in nutrients]
    assert "ENERC_KCAL" in nutrient_codes
    assert "PROCNT" in nutrient_codes
    assert "FAT" in nutrient_codes


# ============================================================================
# OCR Tests (Updated for new OmniRoute client)
# ============================================================================

@pytest.mark.asyncio
async def test_ocr_food_recognition():
    """Test OCR food recognition with new API (blocked without key)."""
    from unittest.mock import patch, Mock
    
    # Mock settings without API key (BLOCKED state)
    with patch("external.omniroute_client.get_settings") as mock_settings:
        settings = Mock()
        settings.OMNIROUTE_BASE_URL = "http://test.omniroute.local/v1"
        settings.OMNIROUTE_API_KEY = ""  # No key = BLOCKED
        settings.OMNIROUTE_TIMEOUT_SECONDS = 30
        settings.OMNIROUTE_MAX_RETRIES = 2
        settings.OMNIROUTE_MODEL_VISION = "auto/best-vision"
        mock_settings.return_value = settings
        
        client = OmniRouteVisionClient()
        image_data = b"mock_image_data"
        
        result = await client.analyze_food_image(image_data)
        
        # Should return BLOCKED status when no API key
        assert result["status"] == "blocked"
        assert "OMNIROUTE_API_KEY" in result["error"]
        
        await client.close()


@pytest.mark.asyncio
async def test_ocr_food_recognition_with_mock_success():
    """Test OCR food recognition with mocked successful response."""
    from unittest.mock import patch, Mock, AsyncMock
    
    with patch("external.omniroute_client.get_settings") as mock_settings:
        settings = Mock()
        settings.OMNIROUTE_BASE_URL = "http://test.omniroute.local/v1"
        settings.OMNIROUTE_API_KEY = "test-key"
        settings.OMNIROUTE_TIMEOUT_SECONDS = 30
        settings.OMNIROUTE_MAX_RETRIES = 2
        settings.OMNIROUTE_MODEL_VISION = "auto/best-vision"
        mock_settings.return_value = settings
        
        client = OmniRouteVisionClient()
        
        # Mock HTTP response
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [{
                "message": {
                    "content": """```json
{
  "detected_items": [
    {
      "name": "Pasta with Sauce",
      "calories": 350,
      "protein": 12,
      "carbs": 60,
      "fats": 5,
      "confidence": 0.85
    }
  ],
  "warnings": ["Portion estimated"]
}
```"""
                }
            }]
        }
        client.client.post = AsyncMock(return_value=mock_resp)
        
        result = await client.analyze_food_image(b"mock_image_data")
        
        assert result["status"] == "success"
        assert len(result["detected_items"]) == 1
        assert result["total_calories"] == 350
        assert result["confidence_level"] == "high"
        
        await client.close()


# ============================================================================
# Voice Parser Tests
# ============================================================================

@pytest.mark.asyncio
async def test_voice_recipe_parsing_simple():
    """Test simple recipe parsing."""
    parser = VoiceRecipeParser()
    text = "2 cups of pasta"
    
    result = await parser.parse(text)
    
    assert result["success"] is True
    assert len(result["items"]) > 0
    
    item = result["items"][0]
    assert "pasta" in item["name"].lower()
    assert float(item["portion_value"]) == 2.0
    assert item["portion_unit"] == "cup"


@pytest.mark.asyncio
async def test_voice_recipe_parsing_complex():
    """Test complex recipe parsing."""
    parser = VoiceRecipeParser()
    text = "grilled chicken breast with 1 cup rice and 2 tbsp olive oil"
    
    result = await parser.parse(text)
    
    assert result["success"] is True
    assert len(result["items"]) >= 2
    
    # Check item extraction
    names = [item["name"] for item in result["items"]]
    assert any("chicken" in name.lower() for name in names)
    assert any("rice" in name.lower() for name in names)


@pytest.mark.asyncio
async def test_voice_recipe_parsing_no_portion():
    """Test recipe parsing without explicit portion."""
    parser = VoiceRecipeParser()
    text = "apple and banana"
    
    result = await parser.parse(text)
    
    assert result["success"] is True
    assert len(result["items"]) == 2
    
    # Check default portions
    for item in result["items"]:
        assert item["portion_value"] == Decimal("1.0")
        assert item["portion_unit"] == "portion"


@pytest.mark.asyncio
async def test_voice_recipe_parsing_empty():
    """Test recipe parsing with empty input."""
    parser = VoiceRecipeParser()
    result = await parser.parse("")
    
    assert result["success"] is False
    assert len(result["items"]) == 0


# ============================================================================
# Food Service Tests
# ============================================================================

@pytest.mark.asyncio
async def test_get_food_nutrients(test_session: AsyncSession):
    """Test retrieving food nutrients."""
    # Create test food
    food = Food(
        canonical_name="Test Food",
        source="test",
    )
    test_session.add(food)
    await test_session.flush()
    
    # Add nutrients
    nutrient = FoodNutrient(
        food_id=food.id,
        nutrient_code="ENERC_KCAL",
        amount_per_100g=Decimal("100"),
        unit="kcal",
        data_quality="verified_database",
        source="usda",
    )
    test_session.add(nutrient)
    await test_session.commit()
    
    # Retrieve
    result = await FoodServiceExtended.get_food_nutrients(test_session, food.id)
    
    assert len(result) == 1
    assert result[0]["nutrient_code"] == "ENERC_KCAL"
    assert float(result[0]["amount_per_100g"]) == 100.0


@pytest.mark.asyncio
async def test_search_restaurants():
    """Test restaurant search."""
    result = await FoodServiceExtended.search_restaurants("pizza")
    
    assert len(result) > 0
    assert result[0]["name"] is not None
    assert result[0]["cuisine"] is not None


@pytest.mark.asyncio
async def test_search_restaurants_no_results():
    """Test restaurant search with no results."""
    result = await FoodServiceExtended.search_restaurants("xyz_nonexistent")
    
    assert len(result) == 0


# ============================================================================
# Food Entry Integration Tests
# ============================================================================

@pytest.mark.asyncio
async def test_create_food_entry_from_barcode(test_session: AsyncSession, test_user: User):
    """Test creating food entry from barcode recognition."""
    # Create food
    food = Food(
        canonical_name="Chicken Breast",
        barcode="5901234123457",
        barcode_type="ean13",
        source="barcode_api",
    )
    test_session.add(food)
    await test_session.flush()
    
    # Create entry
    entry = FoodEntry(
        user_id=test_user.id,
        eaten_at=datetime.utcnow(),
        meal_type="lunch",
        source_type="food_vision",
    )
    test_session.add(entry)
    await test_session.flush()
    
    # Add item
    item = FoodEntryItem(
        food_entry_id=entry.id,
        food_id=food.id,
        portion_value=Decimal("150"),
        portion_unit="g",
        source_type="food_vision",
        ai_confidence="high",
    )
    test_session.add(item)
    await test_session.commit()
    
    # Verify
    assert entry.id is not None
    assert len(entry.items) == 1
    assert entry.items[0].food.canonical_name == "Chicken Breast"


@pytest.mark.asyncio
async def test_create_food_entry_from_voice(test_session: AsyncSession, test_user: User):
    """Test creating food entry from voice parsing."""
    # Create foods
    foods = []
    for name in ["Pasta", "Tomato Sauce", "Olive Oil"]:
        food = Food(canonical_name=name, source="user_custom")
        test_session.add(food)
        foods.append(food)
    
    await test_session.flush()
    
    # Create entry
    entry = FoodEntry(
        user_id=test_user.id,
        eaten_at=datetime.utcnow(),
        meal_type="dinner",
        source_type="text_parser",
    )
    test_session.add(entry)
    await test_session.flush()
    
    # Add items from parsing result
    for food in foods:
        item = FoodEntryItem(
            food_entry_id=entry.id,
            food_id=food.id,
            portion_value=Decimal("1"),
            portion_unit="serving",
            source_type="text_parser",
            ai_confidence="medium",
            ai_assumptions="Portion estimated from recipe description",
        )
        test_session.add(item)
    
    await test_session.commit()
    
    assert len(entry.items) == 3


# ============================================================================
# Error Handling Tests
# ============================================================================

@pytest.mark.asyncio
async def test_barcode_invalid_format():
    """Test barcode with invalid format."""
    client = BarcodeAPIClient()
    
    # Too short
    result = await client.lookup(barcode="123")
    assert result["found"] is False


@pytest.mark.asyncio
async def test_voice_parsing_malformed_input():
    """Test voice parsing with malformed input."""
    parser = VoiceRecipeParser()
    text = "!@#$%^&*()"
    
    result = await parser.parse(text)
    # Should handle gracefully
    assert "success" in result
    assert isinstance(result.get("items"), list)


# ============================================================================
# Performance Tests
# ============================================================================

@pytest.mark.asyncio
async def test_barcode_lookup_speed():
    """Test barcode lookup performance."""
    client = BarcodeAPIClient()
    
    import time
    start = time.time()
    
    for _ in range(10):
        await client.lookup(barcode="5901234123457")
    
    elapsed = time.time() - start
    
    # Should be fast (mock)
    assert elapsed < 1.0


@pytest.mark.asyncio
async def test_voice_parsing_speed():
    """Test voice parsing performance."""
    parser = VoiceRecipeParser()
    
    import time
    start = time.time()
    
    for _ in range(10):
        await parser.parse("2 cups pasta with tomato sauce")
    
    elapsed = time.time() - start
    
    # Should be fast (regex-based)
    assert elapsed < 1.0


# ============================================================================
# Concurrency Tests
# ============================================================================

@pytest.mark.asyncio
async def test_concurrent_barcode_lookups():
    """Test concurrent barcode lookups."""
    import asyncio
    
    client = BarcodeAPIClient()
    
    async def lookup(barcode):
        return await client.lookup(barcode)
    
    # Run 5 concurrent lookups
    results = await asyncio.gather(
        lookup("5901234123457"),
        lookup("4006381333931"),
        lookup("5411188004761"),
        lookup("9999999999999"),
        lookup("5901234123457"),
    )
    
    assert len(results) == 5
    assert all("found" in r for r in results)
    assert results[0]["found"] is True
    assert results[3]["found"] is False
