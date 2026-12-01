# ============================================================================
# backend/services.py — Business Logic Layer
# ============================================================================
"""Service layer for core business operations."""

from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import (
    User, Profile, Goal, UserSettings, Food, FoodEntry, FoodEntryItem,
    WeightEntry, Recipe
)
from backend.repositories import (
    UserRepository, ProfileRepository, GoalRepository,
    FoodRepository, FoodEntryRepository, WeightEntryRepository
)
from backend.schemas import (
    UserCreate, UserProfileResponse, FoodEntryCreate, WeightEntryCreate,
    FoodEntryResponse, WeightEntryResponse, DashboardStats, DashboardResponse
)


class UserService:
    """User management."""

    @staticmethod
    async def get_or_create_user(
        session: AsyncSession,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
    ) -> User:
        """Get existing user or create new one."""
        user = await UserRepository.get_by_telegram_id(session, telegram_id)

        if not user:
            user = User(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                status="active"
            )
            user = await UserRepository.create(session, user)

            # Create default profile
            profile = Profile(user_id=user.id)
            session.add(profile)

            # Create default settings
            settings = UserSettings(user_id=user.id)
            session.add(settings)

            await session.flush()

        return user

    @staticmethod
    async def get_user_profile(session: AsyncSession, user_id: UUID) -> Optional[UserProfileResponse]:
        """Get user profile with related data."""
        user = await UserRepository.get_by_id(session, user_id)
        if not user:
            return None

        # Get active goal
        active_goal = await GoalRepository.get_active_goal(session, user_id)

        return UserProfileResponse(
            id=user.id,
            telegram_id=user.telegram_id,
            username=user.username,
            first_name=user.first_name,
            status=user.status,
            created_at=user.created_at,
            profile=user.profile.__dict__ if user.profile else None,
            active_goal=active_goal.__dict__ if active_goal else None,
            settings=user.settings.__dict__ if user.settings else None,
        )


class FoodService:
    """Food and nutrition management."""

    @staticmethod
    async def search_foods(session: AsyncSession, query: str) -> list:
        """Search for foods."""
        foods = await FoodRepository.get_by_name(session, query)
        return [
            {
                "id": str(f.id),
                "name": f.canonical_name,
                "brand": f.brand,
                "source": f.source,
            }
            for f in foods
        ]

    @staticmethod
    async def create_food_entry(
        session: AsyncSession,
        user_id: UUID,
        entry_data: FoodEntryCreate,
    ) -> FoodEntryResponse:
        """Create food entry with items."""
        # Create entry
        entry = FoodEntry(
            user_id=user_id,
            eaten_at=entry_data.eaten_at,
            meal_type=entry_data.meal_type,
            notes=entry_data.notes,
            source_type="manual",
        )
        session.add(entry)
        await session.flush()

        # Create items
        for item_data in entry_data.items:
            item = FoodEntryItem(
                food_entry_id=entry.id,
                food_id=item_data.food_id,
                portion_value=item_data.portion_value,
                portion_unit=item_data.portion_unit,
                ai_confidence=item_data.ai_confidence,
            )
            session.add(item)

        await session.flush()

        # Reload with relationships
        entry = await FoodEntryRepository.get_by_id(session, entry.id)
        return FoodEntryResponse.from_orm(entry)

    @staticmethod
    async def list_food_entries(
        session: AsyncSession,
        user_id: UUID,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        """List food entries for user."""
        if not date_from:
            date_from = datetime.combine(date.today(), datetime.min.time())
        if not date_to:
            date_to = datetime.combine(date.today(), datetime.max.time())

        entries, total = await FoodEntryRepository.list_by_user_date(
            session, user_id, date_from, date_to, limit, offset
        )

        return {
            "entries": [FoodEntryResponse.from_orm(e) for e in entries],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    @staticmethod
    async def delete_food_entry(session: AsyncSession, entry_id: UUID) -> None:
        """Delete food entry."""
        await FoodEntryRepository.delete_soft(session, entry_id)


class ProgressService:
    """Weight and progress tracking."""

    @staticmethod
    async def create_weight_entry(
        session: AsyncSession,
        user_id: UUID,
        entry_data: WeightEntryCreate,
    ) -> WeightEntryResponse:
        """Create weight entry."""
        entry = WeightEntry(
            user_id=user_id,
            measured_at=entry_data.measured_at,
            weight_kg=entry_data.weight_kg,
            source=entry_data.source,
            notes=entry_data.notes,
        )
        entry = await WeightEntryRepository.create(session, entry)
        return WeightEntryResponse.from_orm(entry)

    @staticmethod
    async def list_weight_entries(
        session: AsyncSession,
        user_id: UUID,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        """List weight entries for user."""
        if not date_from:
            date_from = datetime.combine(date.today() - timedelta(days=30), datetime.min.time())
        if not date_to:
            date_to = datetime.combine(date.today(), datetime.max.time())

        entries, total = await WeightEntryRepository.list_by_user_date(
            session, user_id, date_from, date_to, limit, offset
        )

        return {
            "entries": [WeightEntryResponse.from_orm(e) for e in entries],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    @staticmethod
    async def get_latest_weight(
        session: AsyncSession,
        user_id: UUID,
    ) -> Optional[WeightEntryResponse]:
        """Get latest weight entry."""
        entry = await WeightEntryRepository.get_latest(session, user_id)
        return WeightEntryResponse.from_orm(entry) if entry else None

    @staticmethod
    async def delete_weight_entry(session: AsyncSession, entry_id: UUID) -> None:
        """Delete weight entry."""
        await WeightEntryRepository.delete_soft(session, entry_id)


class DashboardService:
    """Dashboard and analytics."""

    @staticmethod
    async def get_dashboard_stats(
        session: AsyncSession,
        user_id: UUID,
        target_date: Optional[date] = None,
    ) -> DashboardResponse:
        """Get dashboard stats for user."""
        if not target_date:
            target_date = date.today()

        # Date range for today
        date_start = datetime.combine(target_date, datetime.min.time())
        date_end = datetime.combine(target_date, datetime.max.time())

        # Get today's food entries
        entries, _ = await FoodEntryRepository.list_by_user_date(
            session, user_id, date_start, date_end, limit=1000
        )

        # Calculate totals
        total_calories = Decimal("0")
        protein_g = Decimal("0")
        carbs_g = Decimal("0")
        fat_g = Decimal("0")
        meals_logged = len(entries)

        for entry in entries:
            # For now, estimate based on simple nutritional values
            # In production, calculate from food nutrients
            pass

        today_stats = DashboardStats(
            date=target_date,
            total_calories=total_calories,
            protein_g=protein_g,
            carbs_g=carbs_g,
            fat_g=fat_g,
            meals_logged=meals_logged,
        )

        # Get week average
        week_start = date_start - timedelta(days=7)
        week_entries, _ = await FoodEntryRepository.list_by_user_date(
            session, user_id, week_start, date_end, limit=10000
        )
        week_avg_calories = Decimal("0")
        if week_entries:
            week_avg_calories = Decimal("1500")  # Placeholder

        # Get latest weight
        latest_weight = await ProgressService.get_latest_weight(session, user_id)

        # Get active goal
        active_goal = await GoalRepository.get_active_goal(session, user_id)

        return DashboardResponse(
            today=today_stats,
            week_avg_calories=week_avg_calories,
            weight_trend=None,  # Placeholder
            latest_weight=latest_weight,
            daily_goal=active_goal.__dict__ if active_goal else None,
        )
