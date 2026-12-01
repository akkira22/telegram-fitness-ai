# ============================================================================
# backend/models.py — SQLAlchemy ORM Models
# ============================================================================
"""All database models derived from 001_initial_schema.py"""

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
# USERS & AUTH
# ========================================

class User(Base):
    """User identity and account."""
    __tablename__ = "users"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    telegram_id = Column(BigInteger, nullable=False, unique=True, index=True)
    username = Column(String(256), nullable=True)
    first_name = Column(String(256), nullable=True)
    status = Column(String(50), nullable=False, server_default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP", index=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)

    __table_args__ = (
        CheckConstraint("status IN ('active', 'suspended', 'deleted')", name="check_users_status"),
    )

    # Relationships
    profile = relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    goals = relationship("Goal", back_populates="user", cascade="all, delete-orphan")
    settings = relationship("UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan")
    consents = relationship("Consent", back_populates="user", cascade="all, delete-orphan")
    food_entries = relationship("FoodEntry", back_populates="user", cascade="all, delete-orphan")
    weight_entries = relationship("WeightEntry", back_populates="user", cascade="all, delete-orphan")
    recipes = relationship("Recipe", back_populates="user", cascade="all, delete-orphan")


class Profile(Base):
    """User profile and preferences."""
    __tablename__ = "profiles"

    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    height_cm = Column(Numeric(5, 2), nullable=True)
    date_of_birth = Column(Date(), nullable=True)
    activity_level = Column(String(50), nullable=True)
    weight_unit = Column(String(10), nullable=False, server_default="kg")
    volume_unit = Column(String(10), nullable=False, server_default="ml")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("activity_level IN ('sedentary', 'light', 'moderate', 'very_active', 'extra_active') OR activity_level IS NULL", name="check_profiles_activity"),
        CheckConstraint("weight_unit IN ('kg', 'lb')", name="check_profiles_weight_unit"),
        CheckConstraint("volume_unit IN ('ml', 'fl_oz')", name="check_profiles_volume_unit"),
    )

    user = relationship("User", back_populates="profile")


class Goal(Base):
    """User fitness goals."""
    __tablename__ = "goals"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    goal_type = Column(String(50), nullable=False)
    target_weight_kg = Column(Numeric(6, 2), nullable=True)
    target_date = Column(Date(), nullable=True)
    calorie_target = Column(Integer(), nullable=True)
    macro_targets = Column(JSONB, nullable=True)
    algorithm_version = Column(String(50), nullable=False, server_default="tdee_v1")
    is_active = Column(Boolean, nullable=False, server_default="true")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("goal_type IN ('weight_loss', 'muscle_gain', 'recomposition', 'maintain')", name="check_goals_type"),
        Index("ix_goals_user_active", "user_id", "is_active"),
    )

    user = relationship("User", back_populates="goals")


class UserSettings(Base):
    """User application settings."""
    __tablename__ = "user_settings"

    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    theme = Column(String(20), nullable=False, server_default="auto")
    locale = Column(String(10), nullable=False, server_default="en")
    timezone = Column(String(50), nullable=False, server_default="UTC")
    quiet_hours_start = Column(Time(), nullable=True)
    quiet_hours_end = Column(Time(), nullable=True)
    privacy_flags = Column(JSONB, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("theme IN ('light', 'dark', 'auto')", name="check_settings_theme"),
    )

    user = relationship("User", back_populates="settings")


class Consent(Base):
    """User consent tracking."""
    __tablename__ = "consents"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    consent_type = Column(String(50), nullable=False)
    version = Column(Integer(), nullable=False, server_default="1")
    granted_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    provider_disclosure = Column(Text(), nullable=True)
    metadata_json = Column(JSONB, nullable=True)

    __table_args__ = (
        CheckConstraint("consent_type IN ('terms', 'data_processing', 'external_ai_processing', 'marketing')", name="check_consents_type"),
        Index("ix_consents_user_type", "user_id", "consent_type"),
    )

    user = relationship("User", back_populates="consents")


# ========================================
# FOOD & NUTRITION
# ========================================

class Food(Base):
    """Food database entry."""
    __tablename__ = "foods"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    canonical_name = Column(String(512), nullable=False, index=True)
    brand = Column(String(256), nullable=True)
    barcode = Column(String(50), nullable=True, index=True)
    barcode_type = Column(String(20), nullable=True)
    source = Column(String(50), nullable=False, index=True)
    source_id = Column(String(256), nullable=True)
    source_country = Column(String(10), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_archived = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        CheckConstraint("source IN ('usda', 'crdb', 'label_ocr', 'user_custom', 'ai_estimate')", name="check_foods_source"),
        CheckConstraint("barcode_type IN ('ean13', 'upc', 'ean8') OR barcode_type IS NULL", name="check_foods_barcode_type"),
    )

    nutrients = relationship("FoodNutrient", back_populates="food", cascade="all, delete-orphan")
    entry_items = relationship("FoodEntryItem", back_populates="food")


class FoodNutrient(Base):
    """Nutrient values per food."""
    __tablename__ = "food_nutrients"

    food_id = Column(PostgresUUID(as_uuid=True), ForeignKey("foods.id", ondelete="CASCADE"), primary_key=True)
    nutrient_code = Column(String(20), primary_key=True)
    amount_per_100g = Column(Numeric(10, 2), nullable=False)
    unit = Column(String(50), nullable=False)
    data_quality = Column(String(50), nullable=False)
    source = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("data_quality IN ('verified_database', 'label_ocr_confirmed', 'label_ocr_unconfirmed', 'ai_estimate', 'missing')", name="check_nutrients_quality"),
        Index("ix_nutrients_code", "nutrient_code"),
    )

    food = relationship("Food", back_populates="nutrients")


class FoodEntry(Base):
    """User food log entry."""
    __tablename__ = "food_entries"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    eaten_at = Column(DateTime(timezone=True), nullable=False)
    meal_type = Column(String(50), nullable=False)
    source_type = Column(String(50), nullable=False, server_default="manual")
    notes = Column(Text(), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        CheckConstraint("meal_type IN ('breakfast', 'brunch', 'lunch', 'dinner', 'snack', 'other')", name="check_entries_meal_type"),
        CheckConstraint("source_type IN ('manual', 'food_vision', 'text_parser', 'voice_parser')", name="check_entries_source_type"),
        Index("ix_entries_user_date", "user_id", "eaten_at"),
        Index("ix_entries_deleted", "is_deleted", "deleted_at"),
    )

    user = relationship("User", back_populates="food_entries")
    items = relationship("FoodEntryItem", back_populates="entry", cascade="all, delete-orphan")


class FoodEntryItem(Base):
    """Food item in a food entry."""
    __tablename__ = "food_entry_items"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    food_entry_id = Column(PostgresUUID(as_uuid=True), ForeignKey("food_entries.id", ondelete="CASCADE"), nullable=False)
    food_id = Column(PostgresUUID(as_uuid=True), ForeignKey("foods.id"), nullable=False)
    portion_value = Column(Numeric(10, 2), nullable=False)
    portion_unit = Column(String(50), nullable=False)
    source_type = Column(String(50), nullable=False, server_default="manual")
    ai_confidence = Column(String(20), nullable=True)
    ai_assumptions = Column(Text(), nullable=True)
    calculated_nutrients = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("ai_confidence IN ('low', 'medium', 'high') OR ai_confidence IS NULL", name="check_items_confidence"),
        Index("ix_items_entry_food", "food_entry_id", "food_id"),
    )

    entry = relationship("FoodEntry", back_populates="items")
    food = relationship("Food", back_populates="entry_items")


class Recipe(Base):
    """User custom recipe."""
    __tablename__ = "recipes"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(256), nullable=False)
    serving_count = Column(Numeric(10, 2), nullable=False, server_default="1.0")
    instructions = Column(Text(), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        Index("ix_recipes_user", "user_id"),
    )

    user = relationship("User", back_populates="recipes")
    ingredients = relationship("RecipeIngredient", back_populates="recipe", cascade="all, delete-orphan")


class RecipeIngredient(Base):
    """Ingredient in a recipe."""
    __tablename__ = "recipe_ingredients"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    recipe_id = Column(PostgresUUID(as_uuid=True), ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False)
    food_id = Column(PostgresUUID(as_uuid=True), ForeignKey("foods.id"), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    unit = Column(String(50), nullable=False)
    ingredient_order = Column(Integer(), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        Index("ix_ingredients_recipe", "recipe_id"),
    )

    recipe = relationship("Recipe", back_populates="ingredients")


# ========================================
# PROGRESS & HEALTH TRACKING
# ========================================

class WeightEntry(Base):
    """User weight log entry."""
    __tablename__ = "weight_entries"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    measured_at = Column(DateTime(timezone=True), nullable=False)
    weight_kg = Column(Numeric(6, 2), nullable=False)
    source = Column(String(50), nullable=False, server_default="manual")
    notes = Column(Text(), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        CheckConstraint("source IN ('manual', 'apple_health', 'google_fit')", name="check_weight_source"),
        Index("ix_weight_user_date", "user_id", "measured_at"),
        Index("ix_weight_deleted", "is_deleted"),
    )

    user = relationship("User", back_populates="weight_entries")


class BodyMeasurement(Base):
    """User body measurement."""
    __tablename__ = "body_measurements"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    measured_at = Column(DateTime(timezone=True), nullable=False)
    waist_cm = Column(Numeric(5, 2), nullable=True)
    neck_cm = Column(Numeric(5, 2), nullable=True)
    hips_cm = Column(Numeric(5, 2), nullable=True)
    chest_cm = Column(Numeric(5, 2), nullable=True)
    thigh_cm = Column(Numeric(5, 2), nullable=True)
    arm_cm = Column(Numeric(5, 2), nullable=True)
    notes = Column(Text(), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        Index("ix_measurements_user_date", "user_id", "measured_at"),
    )


class WaterEntry(Base):
    """User water intake log."""
    __tablename__ = "water_entries"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    logged_at = Column(DateTime(timezone=True), nullable=False)
    volume_ml = Column(Integer(), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        Index("ix_water_user_date", "user_id", "logged_at"),
        Index("ix_water_deleted", "is_deleted"),
    )
