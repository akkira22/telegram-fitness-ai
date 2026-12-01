# ============================================================================
# backend/models_training.py — Training & Recovery Models (Phase 3)
# ============================================================================
"""SQLAlchemy ORM models for workout tracking, recovery, and training plans."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    BigInteger, Boolean, Column, Date, DateTime, ForeignKey, 
    Integer, Numeric, String, Text, Time, UniqueConstraint, 
    CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID, JSONB
from sqlalchemy.orm import relationship

from backend.database import Base


# ========================================
# EXERCISES & WORKOUTS
# ========================================

class Exercise(Base):
    """Exercise definition."""
    __tablename__ = "exercises"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    name = Column(String(256), nullable=False, index=True)
    category = Column(String(100), nullable=False)  # strength, cardio, flexibility, sports, recovery
    description = Column(Text(), nullable=True)
    target_muscles = Column(JSONB, nullable=True)  # ['chest', 'triceps', ...]
    difficulty = Column(String(50), nullable=False, server_default="intermediate")
    equipment = Column(JSONB, nullable=True)  # ['dumbbell', 'barbell', ...]
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("category IN ('strength', 'cardio', 'flexibility', 'sports', 'recovery')", name="check_exercises_category"),
        CheckConstraint("difficulty IN ('beginner', 'intermediate', 'advanced')", name="check_exercises_difficulty"),
    )

    workout_items = relationship("WorkoutExercise", back_populates="exercise", cascade="all, delete-orphan")


class Workout(Base):
    """User workout session."""
    __tablename__ = "workouts"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(PostgresUUID(as_uuid=True), ForeignKey("training_plans.id"), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_minutes = Column(Integer(), nullable=True)
    intensity = Column(String(50), nullable=False, server_default="moderate")  # low, moderate, high, very_high
    notes = Column(Text(), nullable=True)
    calories_burned = Column(Integer(), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        CheckConstraint("intensity IN ('low', 'moderate', 'high', 'very_high')", name="check_workouts_intensity"),
        Index("ix_workouts_user_date", "user_id", "started_at"),
    )

    user = relationship("User", backref="workouts")
    plan = relationship("TrainingPlan", backref="instances")
    exercises = relationship("WorkoutExercise", back_populates="workout", cascade="all, delete-orphan")


class WorkoutExercise(Base):
    """Exercise in a workout."""
    __tablename__ = "workout_exercises"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    workout_id = Column(PostgresUUID(as_uuid=True), ForeignKey("workouts.id", ondelete="CASCADE"), nullable=False)
    exercise_id = Column(PostgresUUID(as_uuid=True), ForeignKey("exercises.id"), nullable=False)
    sets = Column(Integer(), nullable=False, server_default="3")
    reps = Column(Integer(), nullable=True)
    weight_kg = Column(Numeric(6, 2), nullable=True)
    duration_seconds = Column(Integer(), nullable=True)
    distance_km = Column(Numeric(8, 2), nullable=True)
    rest_seconds = Column(Integer(), nullable=False, server_default="60")
    notes = Column(Text(), nullable=True)
    order = Column(Integer(), nullable=False, server_default="1")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        Index("ix_workout_exercises_workout", "workout_id"),
    )

    workout = relationship("Workout", back_populates="exercises")
    exercise = relationship("Exercise", back_populates="workout_items")


# ========================================
# RECOVERY & HEALTH
# ========================================

class RecoveryLog(Base):
    """Recovery metrics entry."""
    __tablename__ = "recovery_logs"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    logged_at = Column(DateTime(timezone=True), nullable=False)
    sleep_hours = Column(Numeric(4, 2), nullable=True)
    sleep_quality = Column(Integer(), nullable=True)  # 1-10
    stress_level = Column(Integer(), nullable=True)  # 1-10
    mood = Column(String(50), nullable=True)  # excellent, good, neutral, poor
    hydration_ml = Column(Integer(), nullable=True)
    soreness_level = Column(Integer(), nullable=True)  # 1-10
    notes = Column(Text(), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        CheckConstraint("mood IN ('excellent', 'good', 'neutral', 'poor') OR mood IS NULL", name="check_recovery_mood"),
        CheckConstraint("sleep_quality >= 1 AND sleep_quality <= 10 OR sleep_quality IS NULL", name="check_recovery_sleep_quality"),
        Index("ix_recovery_user_date", "user_id", "logged_at"),
    )

    user = relationship("User", backref="recovery_logs")


# ========================================
# TRAINING PLANS
# ========================================

class TrainingPlan(Base):
    """Pre-built or custom training plan."""
    __tablename__ = "training_plans"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)  # NULL = pre-built
    name = Column(String(256), nullable=False, index=True)
    description = Column(Text(), nullable=True)
    plan_type = Column(String(50), nullable=False)  # strength, cardio, hypertrophy, endurance, custom
    duration_days = Column(Integer(), nullable=False, server_default="28")
    difficulty = Column(String(50), nullable=False, server_default="intermediate")
    target_goal = Column(String(100), nullable=True)
    is_active = Column(Boolean, nullable=False, server_default="false")
    is_prebuilt = Column(Boolean, nullable=False, server_default="false")
    plan_metadata = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("plan_type IN ('strength', 'cardio', 'hypertrophy', 'endurance', 'custom')", name="check_plans_type"),
        Index("ix_plans_user_active", "user_id", "is_active"),
    )

    user = relationship("User", backref="training_plans")
    days = relationship("PlanDay", back_populates="plan", cascade="all, delete-orphan")


class PlanDay(Base):
    """Day in a training plan."""
    __tablename__ = "plan_days"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    plan_id = Column(PostgresUUID(as_uuid=True), ForeignKey("training_plans.id", ondelete="CASCADE"), nullable=False)
    day_number = Column(Integer(), nullable=False)
    name = Column(String(100), nullable=True)
    focus = Column(String(100), nullable=True)  # 'chest', 'back', 'cardio', 'rest', etc
    is_rest_day = Column(Boolean, nullable=False, server_default="false")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        Index("ix_plan_days_plan", "plan_id"),
    )

    plan = relationship("TrainingPlan", back_populates="days")
    exercises = relationship("PlanExercise", back_populates="day", cascade="all, delete-orphan")


class PlanExercise(Base):
    """Exercise in a plan day."""
    __tablename__ = "plan_exercises"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    plan_day_id = Column(PostgresUUID(as_uuid=True), ForeignKey("plan_days.id", ondelete="CASCADE"), nullable=False)
    exercise_id = Column(PostgresUUID(as_uuid=True), ForeignKey("exercises.id"), nullable=False)
    sets = Column(Integer(), nullable=False, server_default="3")
    reps = Column(Integer(), nullable=True)
    weight_kg = Column(Numeric(6, 2), nullable=True)
    duration_seconds = Column(Integer(), nullable=True)
    rest_seconds = Column(Integer(), nullable=False, server_default="60")
    order = Column(Integer(), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        Index("ix_plan_exercises_day", "plan_day_id"),
    )

    day = relationship("PlanDay", back_populates="exercises")
    exercise = relationship("Exercise")
