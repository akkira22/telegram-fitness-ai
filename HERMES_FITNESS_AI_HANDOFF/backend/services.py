# ============================================================================
# backend/services.py — Business Logic Layer
# ============================================================================
"""Service layer for core business operations."""

from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models import (
    User, Profile, Goal, UserSettings, Food, FoodEntry, FoodEntryItem,
    WeightEntry, Recipe
)
from repositories import (
    UserRepository, ProfileRepository, GoalRepository,
    FoodRepository, FoodEntryRepository, WeightEntryRepository
)
from schemas import (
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

        # Serialize profile, goal, and settings properly
        profile_dict = None
        if user.profile:
            profile_dict = {
                'user_id': str(user.profile.user_id),
                'height_cm': user.profile.height_cm,
                'date_of_birth': user.profile.date_of_birth.isoformat() if user.profile.date_of_birth else None,
                'activity_level': user.profile.activity_level,
                'weight_unit': user.profile.weight_unit,
                'volume_unit': user.profile.volume_unit,
            }

        goal_dict = None
        if active_goal:
            goal_dict = {
                'user_id': str(active_goal.user_id),
                'goal_type': active_goal.goal_type,
                'target_weight': float(active_goal.target_weight) if active_goal.target_weight else None,
                'calorie_target': active_goal.calorie_target,
                'macro_targets': active_goal.macro_targets,
            }

        settings_dict = None
        if user.settings:
            settings_dict = {
                'user_id': str(user.settings.user_id),
                'notifications_enabled': user.settings.notifications_enabled,
                'timezone': user.settings.timezone,
                'language': user.settings.language,
            }

        return UserProfileResponse(
            id=user.id,
            telegram_id=user.telegram_id,
            username=user.username,
            first_name=user.first_name,
            status=user.status,
            created_at=user.created_at,
            profile=profile_dict,
            active_goal=goal_dict,
            settings=settings_dict,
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
    async def get_food_nutrients(session: AsyncSession, food_id: UUID) -> dict:
        """Get nutrients for a food item."""
        from repositories import FoodRepository
        food = await FoodRepository.get_by_id(session, food_id)
        if not food:
            return {}
        
        nutrients = {}
        for nutrient in food.nutrients:
            nutrients[nutrient.nutrient_code] = {
                "amount_per_100g": float(nutrient.amount_per_100g),
                "unit": nutrient.unit,
                "data_quality": nutrient.data_quality,
            }
        return nutrients

    @staticmethod
    async def search_restaurants(
        session: AsyncSession,
        query: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        radius_km: float = 5.0,
    ) -> list:
        """Search restaurants (placeholder - integrate with external API)."""
        # TODO: Integrate with restaurant API (Yelp, Google Places, etc.)
        return []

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
    async def delete_food_entry(session: AsyncSession, entry_id: UUID, user_id: UUID) -> None:
        """Delete food entry with ownership verification."""
        await FoodEntryRepository.delete_soft(session, entry_id, user_id)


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
    async def delete_weight_entry(session: AsyncSession, entry_id: UUID, user_id: UUID) -> None:
        """Delete weight entry with ownership verification."""
        await WeightEntryRepository.delete_soft(session, entry_id, user_id)


class GoalService:
    """Goal management."""

    @staticmethod
    async def create_goal(
        session: AsyncSession,
        user_id: UUID,
        goal_type: str,
        target_weight_kg: Optional[Decimal] = None,
        target_date: Optional[date] = None,
        calorie_target: Optional[int] = None,
        macro_targets: Optional[dict] = None,
    ):
        """Create new goal."""
        from models import Goal
        
        # Deactivate existing goals
        active_goal = await GoalRepository.get_active_goal(session, user_id)
        if active_goal:
            active_goal.is_active = False
        
        goal = Goal(
            user_id=user_id,
            goal_type=goal_type,
            target_weight_kg=target_weight_kg,
            target_date=target_date,
            calorie_target=calorie_target,
            macro_targets=macro_targets,
            is_active=True,
        )
        goal = await GoalRepository.create(session, goal)
        return goal

    @staticmethod
    async def get_active_goal(session: AsyncSession, user_id: UUID):
        """Get active goal."""
        return await GoalRepository.get_active_goal(session, user_id)

    @staticmethod
    async def update_goal(
        session: AsyncSession,
        goal_id: UUID,
        user_id: UUID,
        goal_data: dict,
    ):
        """Update goal with ownership check."""
        return await GoalRepository.update(session, goal_id, user_id, goal_data)


class WaterService:
    """Water intake tracking."""

    @staticmethod
    async def log_water(
        session: AsyncSession,
        user_id: UUID,
        volume_ml: int,
        logged_at: Optional[datetime] = None,
    ):
        """Log water intake."""
        from models import WaterEntry
        
        entry = WaterEntry(
            user_id=user_id,
            logged_at=logged_at or datetime.utcnow(),
            volume_ml=volume_ml,
        )
        session.add(entry)
        await session.flush()
        return entry

    @staticmethod
    async def get_daily_water(
        session: AsyncSession,
        user_id: UUID,
        target_date: Optional[datetime] = None,
    ) -> int:
        """Get total water intake for a date."""
        from sqlalchemy import and_, func, select
        from models import WaterEntry
        from datetime import date as date_type
        
        if not target_date:
            target_date = datetime.combine(date_type.today(), datetime.min.time())
        
        date_start = datetime.combine(target_date.date(), datetime.min.time())
        date_end = datetime.combine(target_date.date(), datetime.max.time())
        
        result = await session.execute(
            select(func.sum(WaterEntry.volume_ml))
            .where(and_(
                WaterEntry.user_id == user_id,
                WaterEntry.is_deleted == False,
                WaterEntry.logged_at >= date_start,
                WaterEntry.logged_at <= date_end,
            ))
        )
        total = result.scalar() or 0
        return int(total)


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
            for item in entry.items:
                # Calculate nutrients based on portion
                if item.food and item.food.nutrients:
                    portion_multiplier = item.portion_value / Decimal("100")
                    
                    for nutrient in item.food.nutrients:
                        amount = nutrient.amount_per_100g * portion_multiplier
                        
                        if nutrient.nutrient_code == "ENERC_KCAL":
                            total_calories += amount
                        elif nutrient.nutrient_code == "PROCNT":
                            protein_g += amount
                        elif nutrient.nutrient_code == "CHOCDF":
                            carbs_g += amount
                        elif nutrient.nutrient_code == "FAT":
                            fat_g += amount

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
        
        # Calculate real week average
        week_total_calories = Decimal("0")
        week_days = set()
        for entry in week_entries:
            week_days.add(entry.eaten_at.date())
            for item in entry.items:
                if item.food and item.food.nutrients:
                    portion_multiplier = item.portion_value / Decimal("100")
                    for nutrient in item.food.nutrients:
                        if nutrient.nutrient_code == "ENERC_KCAL":
                            week_total_calories += nutrient.amount_per_100g * portion_multiplier
        
        week_avg_calories = week_total_calories / Decimal(len(week_days)) if week_days else Decimal("0")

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
