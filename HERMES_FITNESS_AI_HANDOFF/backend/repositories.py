# ============================================================================
# backend/repositories.py — Data Access Layer
# ============================================================================
"""Repository pattern for database operations."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import and_, desc, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models import (
    User, Profile, Goal, UserSettings,
    Food, FoodNutrient, FoodEntry, FoodEntryItem,
    WeightEntry, Recipe, RecipeIngredient
)


class UserRepository:
    """User data access."""

    @staticmethod
    async def get_by_id(session: AsyncSession, user_id: UUID) -> Optional[User]:
        """Get user by ID."""
        result = await session.execute(
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.profile), selectinload(User.settings))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_telegram_id(session: AsyncSession, telegram_id: int) -> Optional[User]:
        """Get user by Telegram ID."""
        result = await session.execute(
            select(User)
            .where(User.telegram_id == telegram_id)
            .options(selectinload(User.profile), selectinload(User.settings))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def create(session: AsyncSession, user: User) -> User:
        """Create new user."""
        session.add(user)
        await session.flush()
        return user

    @staticmethod
    async def update(session: AsyncSession, user: User) -> User:
        """Update user."""
        await session.merge(user)
        return user


class ProfileRepository:
    """Profile data access."""

    @staticmethod
    async def get_by_user_id(session: AsyncSession, user_id: UUID) -> Optional[Profile]:
        """Get profile by user ID."""
        result = await session.execute(
            select(Profile).where(Profile.user_id == user_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def upsert(session: AsyncSession, user_id: UUID, profile_data: dict) -> Profile:
        """Create or update profile."""
        result = await session.execute(
            select(Profile).where(Profile.user_id == user_id)
        )
        profile = result.scalar_one_or_none()

        if profile:
            for key, value in profile_data.items():
                if hasattr(profile, key):
                    setattr(profile, key, value)
            profile.updated_at = datetime.utcnow()
        else:
            profile = Profile(user_id=user_id, **profile_data)
            session.add(profile)

        await session.flush()
        return profile


class GoalRepository:
    """Goal data access."""

    @staticmethod
    async def get_active_goal(session: AsyncSession, user_id: UUID) -> Optional[Goal]:
        """Get active goal for user."""
        result = await session.execute(
            select(Goal)
            .where(and_(Goal.user_id == user_id, Goal.is_active == True))
            .order_by(desc(Goal.created_at))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def create(session: AsyncSession, goal: Goal) -> Goal:
        """Create goal."""
        session.add(goal)
        await session.flush()
        return goal

    @staticmethod
    async def update(session: AsyncSession, goal_id: UUID, user_id: UUID, goal_data: dict) -> Goal:
        """Update goal with ownership verification."""
        result = await session.execute(
            select(Goal).where(Goal.id == goal_id)
        )
        goal = result.scalar_one_or_none()
        
        if not goal:
            raise ValueError(f"Goal {goal_id} not found")
        
        # SECURITY: Verify ownership before update
        if goal.user_id != user_id:
            raise PermissionError(f"User {user_id} cannot update goal {goal_id} owned by {goal.user_id}")
        
        for key, value in goal_data.items():
            if hasattr(goal, key):
                setattr(goal, key, value)
        
        await session.flush()
        return goal

    @staticmethod
    async def delete_soft(session: AsyncSession, goal_id: UUID, user_id: UUID) -> None:
        """Soft delete goal with ownership verification."""
        result = await session.execute(
            select(Goal).where(Goal.id == goal_id)
        )
        goal = result.scalar_one_or_none()
        
        if goal:
            # SECURITY: Verify ownership before deletion
            if goal.user_id != user_id:
                raise PermissionError(f"User {user_id} cannot delete goal {goal_id} owned by {goal.user_id}")
            goal.is_deleted = True
            await session.flush()


class FoodRepository:
    """Food data access."""

    @staticmethod
    async def get_by_id(session: AsyncSession, food_id: UUID) -> Optional[Food]:
        """Get food by ID."""
        result = await session.execute(
            select(Food)
            .where(Food.id == food_id)
            .options(selectinload(Food.nutrients))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_name(session: AsyncSession, name: str) -> list[Food]:
        """Search foods by name."""
        result = await session.execute(
            select(Food)
            .where(Food.canonical_name.ilike(f"%{name}%"))
            .options(selectinload(Food.nutrients))
            .limit(20)
        )
        return result.scalars().all()


class FoodEntryRepository:
    """Food entry data access."""

    @staticmethod
    async def get_by_id(session: AsyncSession, entry_id: UUID) -> Optional[FoodEntry]:
        """Get food entry by ID."""
        result = await session.execute(
            select(FoodEntry)
            .where(FoodEntry.id == entry_id)
            .options(selectinload(FoodEntry.items).selectinload(FoodEntryItem.food))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_by_user_date(
        session: AsyncSession,
        user_id: UUID,
        date_from: datetime,
        date_to: datetime,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[FoodEntry], int]:
        """List food entries for user between dates."""
        # Count
        count_result = await session.execute(
            select(func.count(FoodEntry.id))
            .where(and_(
                FoodEntry.user_id == user_id,
                FoodEntry.is_deleted == False,
                FoodEntry.eaten_at >= date_from,
                FoodEntry.eaten_at <= date_to,
            ))
        )
        total = count_result.scalar() or 0

        # Fetch
        result = await session.execute(
            select(FoodEntry)
            .where(and_(
                FoodEntry.user_id == user_id,
                FoodEntry.is_deleted == False,
                FoodEntry.eaten_at >= date_from,
                FoodEntry.eaten_at <= date_to,
            ))
            .options(selectinload(FoodEntry.items).selectinload(FoodEntryItem.food))
            .order_by(desc(FoodEntry.eaten_at))
            .limit(limit)
            .offset(offset)
        )
        entries = result.scalars().all()

        return entries, total

    @staticmethod
    async def create(session: AsyncSession, entry: FoodEntry) -> FoodEntry:
        """Create food entry."""
        session.add(entry)
        await session.flush()
        return entry

    @staticmethod
    async def delete_soft(session: AsyncSession, entry_id: UUID, user_id: UUID) -> None:
        """Soft delete food entry with ownership verification."""
        entry = await session.get(FoodEntry, entry_id)
        if entry:
            # SECURITY: Verify ownership before deletion
            if entry.user_id != user_id:
                raise PermissionError(f"User {user_id} cannot delete entry {entry_id} owned by {entry.user_id}")
            entry.is_deleted = True
            entry.deleted_at = datetime.utcnow()
            await session.flush()


class WeightEntryRepository:
    """Weight entry data access."""

    @staticmethod
    async def get_by_id(session: AsyncSession, entry_id: UUID) -> Optional[WeightEntry]:
        """Get weight entry by ID."""
        return await session.get(WeightEntry, entry_id)

    @staticmethod
    async def list_by_user_date(
        session: AsyncSession,
        user_id: UUID,
        date_from: datetime,
        date_to: datetime,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[WeightEntry], int]:
        """List weight entries for user between dates."""
        # Count
        count_result = await session.execute(
            select(func.count(WeightEntry.id))
            .where(and_(
                WeightEntry.user_id == user_id,
                WeightEntry.is_deleted == False,
                WeightEntry.measured_at >= date_from,
                WeightEntry.measured_at <= date_to,
            ))
        )
        total = count_result.scalar() or 0

        # Fetch
        result = await session.execute(
            select(WeightEntry)
            .where(and_(
                WeightEntry.user_id == user_id,
                WeightEntry.is_deleted == False,
                WeightEntry.measured_at >= date_from,
                WeightEntry.measured_at <= date_to,
            ))
            .order_by(desc(WeightEntry.measured_at))
            .limit(limit)
            .offset(offset)
        )
        entries = result.scalars().all()

        return entries, total

    @staticmethod
    async def get_latest(session: AsyncSession, user_id: UUID) -> Optional[WeightEntry]:
        """Get most recent weight entry."""
        result = await session.execute(
            select(WeightEntry)
            .where(and_(WeightEntry.user_id == user_id, WeightEntry.is_deleted == False))
            .order_by(desc(WeightEntry.measured_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def create(session: AsyncSession, entry: WeightEntry) -> WeightEntry:
        """Create weight entry."""
        session.add(entry)
        await session.flush()
        return entry

    @staticmethod
    async def delete_soft(session: AsyncSession, entry_id: UUID, user_id: UUID) -> None:
        """Soft delete weight entry with ownership verification."""
        entry = await session.get(WeightEntry, entry_id)
        if entry:
            # SECURITY: Verify ownership before deletion
            if entry.user_id != user_id:
                raise PermissionError(f"User {user_id} cannot delete entry {entry_id} owned by {entry.user_id}")
            entry.is_deleted = True
            await session.flush()
