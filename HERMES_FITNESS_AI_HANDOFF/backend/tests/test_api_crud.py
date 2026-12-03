# ============================================================================
# backend/tests/test_api_crud.py — Integration Tests for API CRUD Operations
# ============================================================================
"""Test all CRUD endpoints with ownership checks."""

import pytest
from datetime import datetime, date, timedelta
from decimal import Decimal
from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from main import app
from models import User, Food, FoodNutrient, Goal
from security import create_access_token


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Create test user."""
    user = User(
        telegram_id=123456789,
        username="testuser",
        first_name="Test",
        status="active",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def test_user2(db_session: AsyncSession):
    """Create second test user for ownership tests."""
    user = User(
        telegram_id=987654321,
        username="testuser2",
        first_name="Test2",
        status="active",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def test_food(db_session: AsyncSession):
    """Create test food with nutrients."""
    food = Food(
        canonical_name="Chicken Breast",
        brand="Generic",
        source="usda",
    )
    db_session.add(food)
    await db_session.flush()
    
    # Add nutrients
    nutrients = [
        FoodNutrient(
            food_id=food.id,
            nutrient_code="ENERC_KCAL",
            amount_per_100g=Decimal("165"),
            unit="kcal",
            data_quality="verified_database",
            source="usda",
        ),
        FoodNutrient(
            food_id=food.id,
            nutrient_code="PROCNT",
            amount_per_100g=Decimal("31"),
            unit="g",
            data_quality="verified_database",
            source="usda",
        ),
        FoodNutrient(
            food_id=food.id,
            nutrient_code="CHOCDF",
            amount_per_100g=Decimal("0"),
            unit="g",
            data_quality="verified_database",
            source="usda",
        ),
        FoodNutrient(
            food_id=food.id,
            nutrient_code="FAT",
            amount_per_100g=Decimal("3.6"),
            unit="g",
            data_quality="verified_database",
            source="usda",
        ),
    ]
    for nutrient in nutrients:
        db_session.add(nutrient)
    
    await db_session.commit()
    await db_session.refresh(food)
    return food


@pytest.fixture
def auth_headers(test_user):
    """Generate auth headers."""
    token = create_access_token(str(test_user.id), test_user.telegram_id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers2(test_user2):
    """Generate auth headers for second user."""
    token = create_access_token(str(test_user2.id), test_user2.telegram_id)
    return {"Authorization": f"Bearer {token}"}


# ========================================
# Food Entry CRUD Tests
# ========================================

@pytest.mark.asyncio
async def test_create_food_entry(test_user, test_food, auth_headers):
    """Test creating food entry."""
    async with AsyncClient(app=app, base_url="http://test", follow_redirects=True) as client:
        response = await client.post(
            "/api/v1/food/entries",
            json={
                "eaten_at": datetime.utcnow().isoformat(),
                "meal_type": "lunch",
                "items": [
                    {
                        "food_id": str(test_food.id),
                        "portion_value": 200,
                        "portion_unit": "g",
                    }
                ],
            },
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["meal_type"] == "lunch"
        assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_list_food_entries(test_user, test_food, auth_headers, db_session):
    """Test listing food entries."""
    # Create entry via service
    from services import FoodService
    from schemas import FoodEntryCreate, FoodEntryItemCreate
    
    entry_data = FoodEntryCreate(
        eaten_at=datetime.utcnow(),
        meal_type="breakfast",
        items=[
            FoodEntryItemCreate(
                food_id=test_food.id,
                portion_value=Decimal("150"),
                portion_unit="g",
            )
        ],
    )
    await FoodService.create_food_entry(db_session, test_user.id, entry_data)
    await db_session.commit()
    
    # List entries
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/food/entries",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
        assert data["total"] >= 1


@pytest.mark.asyncio
async def test_delete_food_entry_ownership(
    test_user, test_user2, test_food, auth_headers, auth_headers2, db_session
):
    """Test food entry deletion with ownership check."""
    # User 1 creates entry
    from services import FoodService
    from schemas import FoodEntryCreate, FoodEntryItemCreate
    
    entry_data = FoodEntryCreate(
        eaten_at=datetime.utcnow(),
        meal_type="dinner",
        items=[
            FoodEntryItemCreate(
                food_id=test_food.id,
                portion_value=Decimal("200"),
                portion_unit="g",
            )
        ],
    )
    entry = await FoodService.create_food_entry(db_session, test_user.id, entry_data)
    await db_session.commit()
    
    # User 2 tries to delete user 1's entry
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.delete(
            f"/api/v1/food/entries/{entry.id}",
            headers=auth_headers2,
        )
        
        assert response.status_code == 403  # Forbidden
    
    # User 1 deletes their own entry
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.delete(
            f"/api/v1/food/entries/{entry.id}",
            headers=auth_headers,
        )
        
        assert response.status_code == 200


# ========================================
# Weight Entry CRUD Tests
# ========================================

@pytest.mark.asyncio
async def test_create_weight_entry(test_user, auth_headers):
    """Test creating weight entry."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/weight",
            json={
                "measured_at": datetime.utcnow().isoformat(),
                "weight_kg": 75.5,
                "source": "manual",
            },
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert float(data["weight_kg"]) == 75.5


@pytest.mark.asyncio
async def test_list_weight_entries(test_user, auth_headers, db_session):
    """Test listing weight entries."""
    # Create entry via service
    from services import ProgressService
    from schemas import WeightEntryCreate
    
    entry_data = WeightEntryCreate(
        measured_at=datetime.utcnow(),
        weight_kg=Decimal("80.0"),
        source="manual",
    )
    await ProgressService.create_weight_entry(db_session, test_user.id, entry_data)
    await db_session.commit()
    
    # List entries
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/weight",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "entries" in data
        assert data["total"] >= 1


# ========================================
# Goal CRUD Tests
# ========================================

@pytest.mark.asyncio
async def test_create_goal(test_user, auth_headers):
    """Test creating fitness goal."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/goals",
            json={
                "goal_type": "weight_loss",
                "target_weight_kg": 70.0,
                "calorie_target": 2000,
            },
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["goal_type"] == "weight_loss"
        assert data["is_active"] is True


@pytest.mark.asyncio
async def test_get_active_goal(test_user, auth_headers, db_session):
    """Test getting active goal."""
    # Create goal
    goal = Goal(
        user_id=test_user.id,
        goal_type="muscle_gain",
        calorie_target=2500,
        is_active=True,
    )
    db_session.add(goal)
    await db_session.commit()
    
    # Get active goal
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/goals/active",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["goal_type"] == "muscle_gain"


@pytest.mark.asyncio
async def test_update_goal_ownership(
    test_user, test_user2, auth_headers, auth_headers2, db_session
):
    """Test goal update with ownership check."""
    # Create goal for user 1
    goal = Goal(
        user_id=test_user.id,
        goal_type="weight_loss",
        calorie_target=2000,
        is_active=True,
    )
    db_session.add(goal)
    await db_session.commit()
    
    # User 2 tries to update user 1's goal
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.patch(
            f"/api/v1/goals/{goal.id}",
            json={"calorie_target": 1500},
            headers=auth_headers2,
        )
        
        assert response.status_code == 403  # Forbidden


# ========================================
# Water Tracking Tests
# ========================================

@pytest.mark.asyncio
async def test_log_water(test_user, auth_headers):
    """Test logging water intake."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/water",
            json={
                "volume_ml": 250,
            },
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["volume_ml"] == 250


@pytest.mark.asyncio
async def test_get_daily_water(test_user, auth_headers, db_session):
    """Test getting daily water stats."""
    # Log water
    from services import WaterService
    
    await WaterService.log_water(db_session, test_user.id, 500)
    await WaterService.log_water(db_session, test_user.id, 300)
    await db_session.commit()
    
    # Get stats
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/water/daily",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_ml"] == 800
        assert data["goal_ml"] == 2000


# ========================================
# Dashboard Tests
# ========================================

@pytest.mark.asyncio
async def test_dashboard_stats(test_user, test_food, auth_headers, db_session):
    """Test dashboard stats calculation."""
    # Create food entry
    from services import FoodService
    from schemas import FoodEntryCreate, FoodEntryItemCreate
    
    entry_data = FoodEntryCreate(
        eaten_at=datetime.utcnow(),
        meal_type="lunch",
        items=[
            FoodEntryItemCreate(
                food_id=test_food.id,
                portion_value=Decimal("200"),  # 200g chicken = 330 kcal
                portion_unit="g",
            )
        ],
    )
    await FoodService.create_food_entry(db_session, test_user.id, entry_data)
    await db_session.commit()
    
    # Get dashboard
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/dashboard",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Check KBJU calculations
        assert float(data["today"]["total_calories"]) == 330.0
        assert float(data["today"]["protein_g"]) == 62.0
        assert float(data["today"]["fat_g"]) == 7.2
        assert data["today"]["meals_logged"] == 1
