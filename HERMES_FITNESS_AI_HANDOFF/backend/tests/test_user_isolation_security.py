"""
Test user isolation security - ensures users cannot access or modify other users' data.
"""
import pytest
from uuid import uuid4
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from models import User, WeightEntry, FoodEntry, FoodEntryItem
from repositories import WeightEntryRepository, FoodEntryRepository
from services import ProgressService, FoodService


@pytest.mark.asyncio
async def test_weight_delete_requires_ownership(async_session: AsyncSession):
    """Test that users cannot delete other users' weight entries."""
    # Create two users
    user_a_id = uuid4()
    user_b_id = uuid4()
    
    user_a = User(id=user_a_id, telegram_id=100001, username="user_a", status="active")
    user_b = User(id=user_b_id, telegram_id=100002, username="user_b", status="active")
    
    async_session.add(user_a)
    async_session.add(user_b)
    await async_session.flush()
    
    # User A creates a weight entry
    weight_a = WeightEntry(
        id=uuid4(),
        user_id=user_a_id,
        measured_at=datetime.utcnow(),
        weight_kg=70.0,
        source="manual"
    )
    async_session.add(weight_a)
    await async_session.flush()
    
    # Attempt to delete User A's weight entry as User B
    with pytest.raises(PermissionError) as exc_info:
        await WeightEntryRepository.delete_soft(async_session, weight_a.id, user_b_id)
    
    assert "cannot delete entry" in str(exc_info.value)
    assert str(user_a_id) in str(exc_info.value)
    
    # Verify the entry is NOT deleted
    await async_session.rollback()
    entry = await async_session.get(WeightEntry, weight_a.id)
    assert entry is not None
    assert entry.is_deleted is False


@pytest.mark.asyncio
async def test_weight_delete_allows_owner(async_session: AsyncSession):
    """Test that users CAN delete their own weight entries."""
    # Create user
    user_id = uuid4()
    user = User(id=user_id, telegram_id=100003, username="user_owner", status="active")
    async_session.add(user)
    await async_session.flush()
    
    # Create weight entry
    weight = WeightEntry(
        id=uuid4(),
        user_id=user_id,
        measured_at=datetime.utcnow(),
        weight_kg=75.0,
        source="manual"
    )
    async_session.add(weight)
    await async_session.flush()
    weight_id = weight.id
    
    # Delete own entry - should succeed
    await WeightEntryRepository.delete_soft(async_session, weight_id, user_id)
    await async_session.flush()
    
    # Verify soft deletion
    entry = await async_session.get(WeightEntry, weight_id)
    assert entry is not None
    assert entry.is_deleted is True


@pytest.mark.asyncio
async def test_food_delete_requires_ownership(async_session: AsyncSession):
    """Test that users cannot delete other users' food entries."""
    # Create two users
    user_a_id = uuid4()
    user_b_id = uuid4()
    
    user_a = User(id=user_a_id, telegram_id=100004, username="user_c", status="active")
    user_b = User(id=user_b_id, telegram_id=100005, username="user_d", status="active")
    
    async_session.add(user_a)
    async_session.add(user_b)
    await async_session.flush()
    
    # User A creates a food entry
    food_entry = FoodEntry(
        id=uuid4(),
        user_id=user_a_id,
        eaten_at=datetime.utcnow(),
        meal_type="lunch",
        source_type="manual"
    )
    async_session.add(food_entry)
    await async_session.flush()
    
    # Attempt to delete User A's food entry as User B
    with pytest.raises(PermissionError) as exc_info:
        await FoodEntryRepository.delete_soft(async_session, food_entry.id, user_b_id)
    
    assert "cannot delete entry" in str(exc_info.value)
    assert str(user_a_id) in str(exc_info.value)
    
    # Verify the entry is NOT deleted
    await async_session.rollback()
    entry = await async_session.get(FoodEntry, food_entry.id)
    assert entry is not None
    assert entry.is_deleted is False


@pytest.mark.asyncio
async def test_food_delete_allows_owner(async_session: AsyncSession):
    """Test that users CAN delete their own food entries."""
    # Create user
    user_id = uuid4()
    user = User(id=user_id, telegram_id=100006, username="user_food_owner", status="active")
    async_session.add(user)
    await async_session.flush()
    
    # Create food entry
    food_entry = FoodEntry(
        id=uuid4(),
        user_id=user_id,
        eaten_at=datetime.utcnow(),
        meal_type="dinner",
        source_type="manual"
    )
    async_session.add(food_entry)
    await async_session.flush()
    food_id = food_entry.id
    
    # Delete own entry - should succeed
    await FoodEntryRepository.delete_soft(async_session, food_id, user_id)
    await async_session.flush()
    
    # Verify soft deletion
    entry = await async_session.get(FoodEntry, food_id)
    assert entry is not None
    assert entry.is_deleted is True


@pytest.mark.asyncio
async def test_weight_list_isolation(async_session: AsyncSession):
    """Test that users only see their own weight entries."""
    # Create two users
    user_a_id = uuid4()
    user_b_id = uuid4()
    
    user_a = User(id=user_a_id, telegram_id=100007, username="user_e", status="active")
    user_b = User(id=user_b_id, telegram_id=100008, username="user_f", status="active")
    
    async_session.add(user_a)
    async_session.add(user_b)
    await async_session.flush()
    
    # User A creates weight entries
    weight_a1 = WeightEntry(user_id=user_a_id, measured_at=datetime.utcnow(), weight_kg=70.0, source="manual")
    weight_a2 = WeightEntry(user_id=user_a_id, measured_at=datetime.utcnow(), weight_kg=71.0, source="manual")
    
    # User B creates weight entries
    weight_b1 = WeightEntry(user_id=user_b_id, measured_at=datetime.utcnow(), weight_kg=80.0, source="manual")
    weight_b2 = WeightEntry(user_id=user_b_id, measured_at=datetime.utcnow(), weight_kg=81.0, source="manual")
    
    async_session.add_all([weight_a1, weight_a2, weight_b1, weight_b2])
    await async_session.flush()
    
    # List User A's weights
    entries_a, total_a = await WeightEntryRepository.list_by_user_date(
        async_session, user_a_id,
        datetime(2020, 1, 1), datetime(2030, 12, 31)
    )
    
    # List User B's weights
    entries_b, total_b = await WeightEntryRepository.list_by_user_date(
        async_session, user_b_id,
        datetime(2020, 1, 1), datetime(2030, 12, 31)
    )
    
    # Verify isolation
    assert total_a == 2
    assert all(e.user_id == user_a_id for e in entries_a)
    assert all(e.weight_kg in [70.0, 71.0] for e in entries_a)
    
    assert total_b == 2
    assert all(e.user_id == user_b_id for e in entries_b)
    assert all(e.weight_kg in [80.0, 81.0] for e in entries_b)


@pytest.mark.asyncio
async def test_food_list_isolation(async_session: AsyncSession):
    """Test that users only see their own food entries."""
    # Create two users
    user_a_id = uuid4()
    user_b_id = uuid4()
    
    user_a = User(id=user_a_id, telegram_id=100009, username="user_g", status="active")
    user_b = User(id=user_b_id, telegram_id=100010, username="user_h", status="active")
    
    async_session.add(user_a)
    async_session.add(user_b)
    await async_session.flush()
    
    # User A creates food entries
    food_a1 = FoodEntry(user_id=user_a_id, eaten_at=datetime.utcnow(), meal_type="breakfast", source_type="manual")
    food_a2 = FoodEntry(user_id=user_a_id, eaten_at=datetime.utcnow(), meal_type="lunch", source_type="manual")
    
    # User B creates food entries
    food_b1 = FoodEntry(user_id=user_b_id, eaten_at=datetime.utcnow(), meal_type="breakfast", source_type="manual")
    food_b2 = FoodEntry(user_id=user_b_id, eaten_at=datetime.utcnow(), meal_type="lunch", source_type="manual")
    
    async_session.add_all([food_a1, food_a2, food_b1, food_b2])
    await async_session.flush()
    
    # List User A's food entries
    entries_a, total_a = await FoodEntryRepository.list_by_user_date(
        async_session, user_a_id,
        datetime(2020, 1, 1), datetime(2030, 12, 31)
    )
    
    # List User B's food entries
    entries_b, total_b = await FoodEntryRepository.list_by_user_date(
        async_session, user_b_id,
        datetime(2020, 1, 1), datetime(2030, 12, 31)
    )
    
    # Verify isolation
    assert total_a == 2
    assert all(e.user_id == user_a_id for e in entries_a)
    
    assert total_b == 2
    assert all(e.user_id == user_b_id for e in entries_b)
