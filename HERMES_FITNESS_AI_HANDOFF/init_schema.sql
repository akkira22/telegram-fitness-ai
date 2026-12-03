-- Initial schema for Telegram Fitness AI
-- Extracted from 001_initial_schema.py migration

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    telegram_id BIGINT NOT NULL UNIQUE,
    username VARCHAR(256),
    first_name VARCHAR(256),
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT check_users_status CHECK (status IN ('active', 'suspended', 'deleted'))
);

CREATE INDEX ix_users_telegram_id ON users(telegram_id);
CREATE INDEX ix_users_created_at ON users(created_at);
CREATE INDEX ix_users_deleted_at ON users(deleted_at);

-- Profiles table
CREATE TABLE profiles (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    height_cm NUMERIC(5, 2),
    date_of_birth DATE,
    activity_level VARCHAR(50),
    weight_unit VARCHAR(10) NOT NULL DEFAULT 'kg',
    volume_unit VARCHAR(10) NOT NULL DEFAULT 'ml',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_profiles_activity CHECK (activity_level IN ('sedentary', 'light', 'moderate', 'very_active', 'extra_active') OR activity_level IS NULL),
    CONSTRAINT check_profiles_weight_unit CHECK (weight_unit IN ('kg', 'lb')),
    CONSTRAINT check_profiles_volume_unit CHECK (volume_unit IN ('ml', 'fl_oz'))
);

-- User Settings table
CREATE TABLE user_settings (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    language VARCHAR(10) NOT NULL DEFAULT 'en',
    timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',
    notification_enabled BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Goals table
CREATE TABLE goals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    goal_type VARCHAR(50) NOT NULL,
    target_weight_kg NUMERIC(6, 2),
    target_date DATE,
    calorie_target INTEGER,
    macro_targets JSONB,
    algorithm_version VARCHAR(50) NOT NULL DEFAULT 'tdee_v1',
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_goals_type CHECK (goal_type IN ('lose_weight', 'maintain', 'gain_weight', 'build_muscle', 'custom'))
);

CREATE INDEX ix_goals_user_id ON goals(user_id);
CREATE INDEX ix_goals_is_active ON goals(is_active);

-- Food Entries table
CREATE TABLE food_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    meal_type VARCHAR(50),
    eaten_at TIMESTAMP WITH TIME ZONE NOT NULL,
    total_calories INTEGER NOT NULL DEFAULT 0,
    total_protein NUMERIC(8, 2) NOT NULL DEFAULT 0,
    total_carbs NUMERIC(8, 2) NOT NULL DEFAULT 0,
    total_fats NUMERIC(8, 2) NOT NULL DEFAULT 0,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_food_entries_meal_type CHECK (meal_type IN ('breakfast', 'lunch', 'dinner', 'snack', 'other') OR meal_type IS NULL)
);

CREATE INDEX ix_food_entries_user_id ON food_entries(user_id);
CREATE INDEX ix_food_entries_eaten_at ON food_entries(eaten_at);

-- Food Entry Items table
CREATE TABLE food_entry_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    food_entry_id UUID NOT NULL REFERENCES food_entries(id) ON DELETE CASCADE,
    food_name VARCHAR(512) NOT NULL,
    quantity NUMERIC(10, 2) NOT NULL,
    unit VARCHAR(50) NOT NULL,
    calories INTEGER NOT NULL,
    protein NUMERIC(8, 2) NOT NULL DEFAULT 0,
    carbs NUMERIC(8, 2) NOT NULL DEFAULT 0,
    fats NUMERIC(8, 2) NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_food_entry_items_food_entry_id ON food_entry_items(food_entry_id);

-- Weight Entries table
CREATE TABLE weight_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    weight_kg NUMERIC(6, 2) NOT NULL,
    measured_at TIMESTAMP WITH TIME ZONE NOT NULL,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_weight_entries_weight CHECK (weight_kg > 0 AND weight_kg < 1000)
);

CREATE INDEX ix_weight_entries_user_id ON weight_entries(user_id);
CREATE INDEX ix_weight_entries_measured_at ON weight_entries(measured_at);

-- Water Entries table
CREATE TABLE water_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount_ml INTEGER NOT NULL,
    logged_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_water_entries_amount CHECK (amount_ml > 0 AND amount_ml < 10000)
);

CREATE INDEX ix_water_entries_user_id ON water_entries(user_id);
CREATE INDEX ix_water_entries_logged_at ON water_entries(logged_at);
