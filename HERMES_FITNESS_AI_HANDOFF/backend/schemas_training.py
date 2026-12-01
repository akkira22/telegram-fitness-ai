# ============================================================================
# backend/schemas_training.py — Training & Recovery Pydantic Schemas
# ============================================================================
"""Request/response models for workout tracking, recovery, and training plans."""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ========================================
# Exercise Schemas
# ========================================

class ExerciseResponse(BaseModel):
    """Exercise definition response."""
    id: UUID
    name: str
    category: str
    description: Optional[str]
    target_muscles: Optional[list] = None
    difficulty: str
    equipment: Optional[list] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ========================================
# Workout Schemas
# ========================================

class WorkoutExerciseCreate(BaseModel):
    """Create exercise in workout."""
    exercise_id: UUID
    sets: int = 3
    reps: Optional[int] = None
    weight_kg: Optional[Decimal] = None
    duration_seconds: Optional[int] = None
    distance_km: Optional[Decimal] = None
    rest_seconds: int = 60
    notes: Optional[str] = None


class WorkoutExerciseResponse(BaseModel):
    """Workout exercise response."""
    id: UUID
    exercise_id: UUID
    sets: int
    reps: Optional[int]
    weight_kg: Optional[Decimal]
    duration_seconds: Optional[int]
    distance_km: Optional[Decimal]
    rest_seconds: int
    notes: Optional[str]
    order: int
    created_at: datetime
    
    exercise: Optional[ExerciseResponse] = None

    class Config:
        from_attributes = True


class WorkoutCreate(BaseModel):
    """Create workout entry."""
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    intensity: str = "moderate"
    plan_id: Optional[UUID] = None
    notes: Optional[str] = None
    exercises: list[WorkoutExerciseCreate] = []


class WorkoutResponse(BaseModel):
    """Workout response."""
    id: UUID
    user_id: UUID
    plan_id: Optional[UUID]
    started_at: datetime
    completed_at: Optional[datetime]
    duration_minutes: Optional[int]
    intensity: str
    notes: Optional[str]
    calories_burned: Optional[int]
    created_at: datetime
    
    exercises: list[WorkoutExerciseResponse] = []

    class Config:
        from_attributes = True


class WorkoutListResponse(BaseModel):
    """Paginated workouts."""
    workouts: list[WorkoutResponse]
    total: int
    limit: int
    offset: int


# ========================================
# Recovery Schemas
# ========================================

class RecoveryLogCreate(BaseModel):
    """Create recovery log entry."""
    logged_at: datetime
    sleep_hours: Optional[Decimal] = None
    sleep_quality: Optional[int] = None  # 1-10
    stress_level: Optional[int] = None  # 1-10
    mood: Optional[str] = None
    hydration_ml: Optional[int] = None
    soreness_level: Optional[int] = None  # 1-10
    notes: Optional[str] = None


class RecoveryLogResponse(BaseModel):
    """Recovery log response."""
    id: UUID
    user_id: UUID
    logged_at: datetime
    sleep_hours: Optional[Decimal]
    sleep_quality: Optional[int]
    stress_level: Optional[int]
    mood: Optional[str]
    hydration_ml: Optional[int]
    soreness_level: Optional[int]
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class RecoveryListResponse(BaseModel):
    """Paginated recovery logs."""
    logs: list[RecoveryLogResponse]
    total: int
    limit: int
    offset: int


# ========================================
# Training Plan Schemas
# ========================================

class PlanExerciseCreate(BaseModel):
    """Create exercise in plan day."""
    exercise_id: UUID
    sets: int = 3
    reps: Optional[int] = None
    weight_kg: Optional[Decimal] = None
    duration_seconds: Optional[int] = None
    rest_seconds: int = 60
    order: int


class PlanExerciseResponse(BaseModel):
    """Plan exercise response."""
    id: UUID
    exercise_id: UUID
    sets: int
    reps: Optional[int]
    weight_kg: Optional[Decimal]
    duration_seconds: Optional[int]
    rest_seconds: int
    order: int
    
    exercise: Optional[ExerciseResponse] = None

    class Config:
        from_attributes = True


class PlanDayCreate(BaseModel):
    """Create day in plan."""
    day_number: int
    name: Optional[str] = None
    focus: Optional[str] = None
    is_rest_day: bool = False
    exercises: list[PlanExerciseCreate] = []


class PlanDayResponse(BaseModel):
    """Plan day response."""
    id: UUID
    plan_id: UUID
    day_number: int
    name: Optional[str]
    focus: Optional[str]
    is_rest_day: bool
    
    exercises: list[PlanExerciseResponse] = []

    class Config:
        from_attributes = True


class TrainingPlanCreate(BaseModel):
    """Create training plan."""
    name: str
    description: Optional[str] = None
    plan_type: str
    duration_days: int = 28
    difficulty: str = "intermediate"
    target_goal: Optional[str] = None
    is_active: bool = False
    days: list[PlanDayCreate] = []


class TrainingPlanResponse(BaseModel):
    """Training plan response."""
    id: UUID
    user_id: Optional[UUID]
    name: str
    description: Optional[str]
    plan_type: str
    duration_days: int
    difficulty: str
    target_goal: Optional[str]
    is_active: bool
    is_prebuilt: bool
    created_at: datetime
    
    days: list[PlanDayResponse] = []

    class Config:
        from_attributes = True


class TrainingPlanListResponse(BaseModel):
    """Paginated training plans."""
    plans: list[TrainingPlanResponse]
    total: int
    limit: int
    offset: int


# ========================================
# AI Recommendation Schemas
# ========================================

class RecommendationRequest(BaseModel):
    """Request for AI recommendations."""
    type: str  # workout, recovery, plan
    user_fitness_level: Optional[str] = None
    recent_workouts_count: Optional[int] = None
    recovery_score: Optional[float] = None


class WorkoutRecommendation(BaseModel):
    """AI-generated workout recommendation."""
    recommendation: str
    exercises: list[str]
    intensity: str
    duration_minutes: int
    rationale: str
    confidence: float


class RecoveryRecommendation(BaseModel):
    """AI-generated recovery recommendation."""
    recommendation: str
    focus_areas: list[str]
    priority: str
    actions: list[str]
    rationale: str


class PlanRecommendation(BaseModel):
    """AI-generated training plan recommendation."""
    plan_type: str
    name: str
    description: str
    duration_days: int
    difficulty: str
    rationale: str
    expected_results: str
