# ============================================================================
# backend/schemas.py — Pydantic Request/Response Models
# ============================================================================
"""Data validation and serialization schemas."""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ========================================
# Auth Schemas
# ========================================

class AuthInitData(BaseModel):
    """Telegram initData for authentication."""
    init_data: str = Field(..., description="Telegram WebApp initData")


class AuthTokenResponse(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ========================================
# User Schemas
# ========================================

class UserCreate(BaseModel):
    """Create user from Telegram data."""
    telegram_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None


class ProfileUpdate(BaseModel):
    """Update user profile."""
    height_cm: Optional[Decimal] = None
    date_of_birth: Optional[date] = None
    activity_level: Optional[str] = None
    weight_unit: Optional[str] = None
    volume_unit: Optional[str] = None


class UserProfileResponse(BaseModel):
    """Full user profile response."""
    id: UUID
    telegram_id: int
    username: Optional[str]
    first_name: Optional[str]
    status: str
    created_at: datetime
    
    profile: Optional[dict] = None
    active_goal: Optional[dict] = None
    settings: Optional[dict] = None

    class Config:
        from_attributes = True


# ========================================
# Food Schemas
# ========================================

class FoodNutrientResponse(BaseModel):
    """Nutrient data."""
    nutrient_code: str
    amount_per_100g: Decimal
    unit: str
    data_quality: str
    source: str


class FoodResponse(BaseModel):
    """Food database entry."""
    id: UUID
    canonical_name: str
    brand: Optional[str]
    barcode: Optional[str]
    source: str
    created_at: datetime
    
    nutrients: list[FoodNutrientResponse] = []

    class Config:
        from_attributes = True


class FoodEntryItemCreate(BaseModel):
    """Create food entry item."""
    food_id: UUID
    portion_value: Decimal
    portion_unit: str
    ai_confidence: Optional[str] = None


class FoodEntryCreate(BaseModel):
    """Create food entry."""
    eaten_at: datetime
    meal_type: str
    items: list[FoodEntryItemCreate]
    notes: Optional[str] = None


class FoodEntryItemResponse(BaseModel):
    """Food entry item response."""
    id: UUID
    food_id: UUID
    portion_value: Decimal
    portion_unit: str
    created_at: datetime
    
    food: Optional[FoodResponse] = None

    class Config:
        from_attributes = True


class FoodEntryResponse(BaseModel):
    """Food entry response."""
    id: UUID
    user_id: UUID
    eaten_at: datetime
    meal_type: str
    notes: Optional[str]
    created_at: datetime
    
    items: list[FoodEntryItemResponse] = []

    class Config:
        from_attributes = True


class FoodEntryListResponse(BaseModel):
    """Paginated food entries."""
    entries: list[FoodEntryResponse]
    total: int
    limit: int
    offset: int


# ========================================
# Weight Schemas
# ========================================

class WeightEntryCreate(BaseModel):
    """Create weight entry."""
    measured_at: datetime
    weight_kg: Decimal
    source: str = "manual"
    notes: Optional[str] = None


class WeightEntryResponse(BaseModel):
    """Weight entry response."""
    id: UUID
    user_id: UUID
    measured_at: datetime
    weight_kg: Decimal
    source: str
    created_at: datetime

    class Config:
        from_attributes = True


class WeightEntryListResponse(BaseModel):
    """Paginated weight entries."""
    entries: list[WeightEntryResponse]
    total: int
    limit: int
    offset: int


# ========================================
# Dashboard Schemas
# ========================================

class DashboardStats(BaseModel):
    """Daily nutrition and progress stats."""
    date: date
    total_calories: Decimal = Decimal("0")
    protein_g: Decimal = Decimal("0")
    carbs_g: Decimal = Decimal("0")
    fat_g: Decimal = Decimal("0")
    weight_kg: Optional[Decimal] = None
    meals_logged: int = 0


class DashboardResponse(BaseModel):
    """Dashboard summary."""
    today: DashboardStats
    week_avg_calories: Decimal = Decimal("0")
    weight_trend: Optional[str] = None  # "up", "down", "stable"
    latest_weight: Optional[WeightEntryResponse] = None
    daily_goal: Optional[dict] = None


# ========================================
# Goal Schemas
# ========================================

class GoalCreate(BaseModel):
    """Create fitness goal."""
    goal_type: str = Field(..., pattern="^(weight_loss|muscle_gain|recomposition|maintain)$")
    target_weight_kg: Optional[Decimal] = None
    target_date: Optional[date] = None
    calorie_target: Optional[int] = None
    macro_targets: Optional[dict] = None


class GoalUpdate(BaseModel):
    """Update fitness goal."""
    goal_type: Optional[str] = Field(None, pattern="^(weight_loss|muscle_gain|recomposition|maintain)$")
    target_weight_kg: Optional[Decimal] = None
    target_date: Optional[date] = None
    calorie_target: Optional[int] = None
    macro_targets: Optional[dict] = None
    is_active: Optional[bool] = None


class GoalResponse(BaseModel):
    """Goal response."""
    id: UUID
    user_id: UUID
    goal_type: str
    target_weight_kg: Optional[Decimal]
    target_date: Optional[date]
    calorie_target: Optional[int]
    macro_targets: Optional[dict]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ========================================
# Water Schemas
# ========================================

class WaterLogCreate(BaseModel):
    """Log water intake."""
    volume_ml: int = Field(..., gt=0, le=5000)
    logged_at: Optional[datetime] = None


class WaterLogResponse(BaseModel):
    """Water log response."""
    id: UUID
    user_id: UUID
    volume_ml: int
    logged_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class WaterDailyStats(BaseModel):
    """Daily water stats."""
    date: date
    total_ml: int
    goal_ml: int = 2000  # Default daily goal
    percentage: float
