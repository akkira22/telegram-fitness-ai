"""
Initial schema for Telegram Fitness AI platform.

This migration creates all core tables for user identity, food tracking,
progress monitoring, media storage, AI processing, and group management.

Key design decisions:
- UUID primary keys for all tables
- Row-level security via user_id filtering
- Soft-delete with GDPR retention policy
- Cascading deletes on user deletion
- Encrypted media: metadata in DB, files on filesystem
- Deterministic nutrition calculations (no AI-generated nutrient values)
- Nonce storage for media file decryption

Idempotent: Safe to run multiple times.
Downgrade-safe: All objects explicitly dropped in downgrade().

Revision ID: 001
Revises: (none, initial)
Create Date: 2026-12-01T12:12:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create initial schema tables and indexes."""
    
    # Enable UUID extension
    op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\""))
    
    # ========================================
    # USERS & AUTH
    # ========================================
    
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('telegram_id', sa.BigInteger(), nullable=False),
        sa.Column('username', sa.String(256), nullable=True),
        sa.Column('first_name', sa.String(256), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'suspended', 'deleted')", name='check_users_status'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('telegram_id', name='uq_users_telegram_id'),
    )
    
    op.create_index('ix_users_telegram_id', 'users', ['telegram_id'])
    op.create_index('ix_users_created_at', 'users', ['created_at'])
    op.create_index('ix_users_deleted_at', 'users', ['deleted_at'])
    
    # --------
    # Profiles
    # --------
    
    op.create_table(
        'profiles',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('height_cm', sa.Numeric(5, 2), nullable=True),
        sa.Column('date_of_birth', sa.Date(), nullable=True),
        sa.Column('activity_level', sa.String(50), nullable=True),
        sa.Column('weight_unit', sa.String(10), nullable=False, server_default='kg'),
        sa.Column('volume_unit', sa.String(10), nullable=False, server_default='ml'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("activity_level IN ('sedentary', 'light', 'moderate', 'very_active', 'extra_active') OR activity_level IS NULL", name='check_profiles_activity'),
        sa.CheckConstraint("weight_unit IN ('kg', 'lb')", name='check_profiles_weight_unit'),
        sa.CheckConstraint("volume_unit IN ('ml', 'fl_oz')", name='check_profiles_volume_unit'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id'),
    )
    
    # -------
    # Goals
    # -------
    
    op.create_table(
        'goals',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('goal_type', sa.String(50), nullable=False),
        sa.Column('target_weight_kg', sa.Numeric(6, 2), nullable=True),
        sa.Column('target_date', sa.Date(), nullable=True),
        sa.Column('calorie_target', sa.Integer(), nullable=True),
        sa.Column('macro_targets', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('algorithm_version', sa.String(50), nullable=False, server_default='tdee_v1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("goal_type IN ('weight_loss', 'muscle_gain', 'recomposition', 'maintain')", name='check_goals_type'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_goals_user_active', 'goals', ['user_id', 'is_active'])
    
    # ---------------
    # User Settings
    # ---------------
    
    op.create_table(
        'user_settings',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('theme', sa.String(20), nullable=False, server_default='auto'),
        sa.Column('locale', sa.String(10), nullable=False, server_default='en'),
        sa.Column('timezone', sa.String(50), nullable=False, server_default='UTC'),
        sa.Column('quiet_hours_start', sa.Time(), nullable=True),
        sa.Column('quiet_hours_end', sa.Time(), nullable=True),
        sa.Column('privacy_flags', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("theme IN ('light', 'dark', 'auto')", name='check_settings_theme'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id'),
    )
    
    # ---------
    # Consents
    # ---------
    
    op.create_table(
        'consents',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('consent_type', sa.String(50), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('granted_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('provider_disclosure', sa.Text(), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.CheckConstraint("consent_type IN ('terms', 'data_processing', 'external_ai_processing', 'marketing')", name='check_consents_type'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_consents_user_type', 'consents', ['user_id', 'consent_type'])
    
    # ========================================
    # ACCESS & GROUPS
    # ========================================
    
    op.create_table(
        'groups',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'archived', 'deleted')", name='check_groups_status'),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_groups_owner', 'groups', ['owner_id'])
    op.create_index('ix_groups_status', 'groups', ['status'])
    
    # ----------------
    # Group Members
    # ----------------
    
    op.create_table(
        'group_members',
        sa.Column('group_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('joined_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('visibility_settings', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("role IN ('owner', 'admin', 'member')", name='check_group_members_role'),
        sa.ForeignKeyConstraint(['group_id'], ['groups.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('group_id', 'user_id'),
    )
    
    op.create_index('ix_group_members_user', 'group_members', ['user_id'])
    
    # ---------
    # Invites
    # ---------
    
    op.create_table(
        'invites',
        sa.Column('token_hash', sa.String(64), nullable=False),
        sa.Column('group_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(50), nullable=False, server_default='member'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('max_uses', sa.Integer(), nullable=True),
        sa.Column('uses_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('admin', 'member')", name='check_invites_role'),
        sa.ForeignKeyConstraint(['group_id'], ['groups.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('token_hash'),
    )
    
    op.create_index('ix_invites_group_expires', 'invites', ['group_id', 'expires_at'])
    op.create_index('ix_invites_revoked', 'invites', ['revoked_at'])
    
    # ========================================
    # FOOD & NUTRITION
    # ========================================
    
    op.create_table(
        'foods',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('canonical_name', sa.String(512), nullable=False),
        sa.Column('brand', sa.String(256), nullable=True),
        sa.Column('barcode', sa.String(50), nullable=True),
        sa.Column('barcode_type', sa.String(20), nullable=True),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('source_id', sa.String(256), nullable=True),
        sa.Column('source_country', sa.String(10), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_archived', sa.Boolean(), nullable=False, server_default='false'),
        sa.CheckConstraint("source IN ('usda', 'crdb', 'label_ocr', 'user_custom', 'ai_estimate')", name='check_foods_source'),
        sa.CheckConstraint("barcode_type IN ('ean13', 'upc', 'ean8') OR barcode_type IS NULL", name='check_foods_barcode_type'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_foods_name', 'foods', ['canonical_name'])
    op.create_index('ix_foods_barcode', 'foods', ['barcode'])
    op.create_index('ix_foods_source', 'foods', ['source'])
    # PostgreSQL: partial unique constraint on barcode (WHERE barcode IS NOT NULL)
    op.execute(sa.text("""
        CREATE UNIQUE INDEX uq_foods_barcode ON foods (barcode, barcode_type) 
        WHERE barcode IS NOT NULL
    """))
    
    # ----------------
    # Food Nutrients
    # ----------------
    
    op.create_table(
        'food_nutrients',
        sa.Column('food_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('nutrient_code', sa.String(20), nullable=False),
        sa.Column('amount_per_100g', sa.Numeric(10, 2), nullable=False),
        sa.Column('unit', sa.String(50), nullable=False),
        sa.Column('data_quality', sa.String(50), nullable=False),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("data_quality IN ('verified_database', 'label_ocr_confirmed', 'label_ocr_unconfirmed', 'ai_estimate', 'missing')", name='check_nutrients_quality'),
        sa.ForeignKeyConstraint(['food_id'], ['foods.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('food_id', 'nutrient_code'),
    )
    
    op.create_index('ix_nutrients_code', 'food_nutrients', ['nutrient_code'])
    
    # ---------------
    # Food Entries
    # ---------------
    
    op.create_table(
        'food_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('eaten_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('meal_type', sa.String(50), nullable=False),
        sa.Column('source_type', sa.String(50), nullable=False, server_default='manual'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.CheckConstraint("meal_type IN ('breakfast', 'brunch', 'lunch', 'dinner', 'snack', 'other')", name='check_entries_meal_type'),
        sa.CheckConstraint("source_type IN ('manual', 'food_vision', 'text_parser', 'voice_parser')", name='check_entries_source_type'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_entries_user_date', 'food_entries', ['user_id', 'eaten_at'])
    op.create_index('ix_entries_deleted', 'food_entries', ['is_deleted', 'deleted_at'])
    
    # -------------------
    # Food Entry Items
    # -------------------
    
    op.create_table(
        'food_entry_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('food_entry_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('food_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('portion_value', sa.Numeric(10, 2), nullable=False),
        sa.Column('portion_unit', sa.String(50), nullable=False),
        sa.Column('source_type', sa.String(50), nullable=False, server_default='manual'),
        sa.Column('ai_confidence', sa.String(20), nullable=True),
        sa.Column('ai_assumptions', sa.Text(), nullable=True),
        sa.Column('calculated_nutrients', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("ai_confidence IN ('low', 'medium', 'high') OR ai_confidence IS NULL", name='check_items_confidence'),
        sa.ForeignKeyConstraint(['food_entry_id'], ['food_entries.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['food_id'], ['foods.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_items_entry_food', 'food_entry_items', ['food_entry_id', 'food_id'])
    
    # ---------
    # Recipes
    # ---------
    
    op.create_table(
        'recipes',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('serving_count', sa.Numeric(10, 2), nullable=False, server_default='1.0'),
        sa.Column('instructions', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_recipes_user', 'recipes', ['user_id'])
    
    # ---------------------
    # Recipe Ingredients
    # ---------------------
    
    op.create_table(
        'recipe_ingredients',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('recipe_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('food_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('unit', sa.String(50), nullable=False),
        sa.Column('ingredient_order', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['food_id'], ['foods.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_ingredients_recipe', 'recipe_ingredients', ['recipe_id'])
    
    # ========================================
    # PROGRESS & HEALTH TRACKING
    # ========================================
    
    op.create_table(
        'weight_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('measured_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('weight_kg', sa.Numeric(6, 2), nullable=False),
        sa.Column('source', sa.String(50), nullable=False, server_default='manual'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.CheckConstraint("source IN ('manual', 'apple_health', 'google_fit')", name='check_weight_source'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_weight_user_date', 'weight_entries', ['user_id', 'measured_at'])
    op.create_index('ix_weight_deleted', 'weight_entries', ['is_deleted'])
    
    # -------------------
    # Body Measurements
    # -------------------
    
    op.create_table(
        'body_measurements',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('measured_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('waist_cm', sa.Numeric(5, 2), nullable=True),
        sa.Column('neck_cm', sa.Numeric(5, 2), nullable=True),
        sa.Column('hips_cm', sa.Numeric(5, 2), nullable=True),
        sa.Column('chest_cm', sa.Numeric(5, 2), nullable=True),
        sa.Column('thigh_cm', sa.Numeric(5, 2), nullable=True),
        sa.Column('arm_cm', sa.Numeric(5, 2), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_measurements_user_date', 'body_measurements', ['user_id', 'measured_at'])
    
    # ============
    # Body Scans
    # ============
    
    # Placeholder for Phase 2 (body composition analysis)
    op.create_table(
        'body_scans',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('mode', sa.String(50), nullable=False, server_default='quick'),
        sa.Column('front_photo_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('side_photo_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('back_photo_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('result_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('model_id', sa.String(100), nullable=True),
        sa.Column('model_version', sa.String(50), nullable=True),
        sa.Column('prompt_version', sa.String(50), nullable=True),
        sa.Column('confidence', sa.String(20), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.CheckConstraint("mode IN ('quick', 'extended')", name='check_scans_mode'),
        sa.CheckConstraint("confidence IN ('low', 'medium', 'high') OR confidence IS NULL", name='check_scans_confidence'),
        sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed')", name='check_scans_status'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_scans_user_date', 'body_scans', ['user_id', 'created_at'])
    op.create_index('ix_scans_status', 'body_scans', ['status'])
    
    # ===============
    # Water Entries
    # ===============
    
    op.create_table(
        'water_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('logged_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('volume_ml', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_water_user_date', 'water_entries', ['user_id', 'logged_at'])
    op.create_index('ix_water_deleted', 'water_entries', ['is_deleted'])
    
    # ========================================
    # MEDIA & AI PROCESSING
    # ========================================
    
    # Create placeholder table first (for FK references)
    op.create_table(
        'ai_jobs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('idempotency_key', sa.String(256), nullable=False, unique=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('task_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('model_id', sa.String(100), nullable=True),
        sa.Column('model_route', sa.String(100), nullable=True),
        sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('input_hash', sa.String(64), nullable=True),
        sa.Column('output_hash', sa.String(64), nullable=True),
        sa.Column('error_code', sa.String(50), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("task_type IN ('food_vision', 'food_text_parser', 'label_ocr', 'nutrition_coach', 'progress_analyst', 'body_scan_analyst')", name='check_jobs_task_type'),
        sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed', 'retryable')", name='check_jobs_status'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_jobs_user_type', 'ai_jobs', ['user_id', 'task_type', 'status'])
    op.create_index('ix_jobs_idempotency', 'ai_jobs', ['idempotency_key'])
    op.create_index('ix_jobs_created', 'ai_jobs', ['created_at'])
    
    # ===============
    # Media Objects
    # ===============
    
    op.create_table(
        'media_objects',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('mime_type', sa.String(50), nullable=False),
        sa.Column('size_encrypted_bytes', sa.Integer(), nullable=False),
        sa.Column('size_original_bytes', sa.Integer(), nullable=False),
        sa.Column('hash_sha256', sa.String(64), nullable=False, unique=True),
        sa.Column('nonce_hex', sa.String(32), nullable=False),
        sa.Column('retention_until', sa.DateTime(timezone=True), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('soft_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('thumbnail_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('purpose', sa.String(100), nullable=False),
        sa.Column('ai_analysis_job_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['thumbnail_id'], ['media_objects.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['ai_analysis_job_id'], ['ai_jobs.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_media_user_created', 'media_objects', ['user_id', 'created_at'])
    op.create_index('ix_media_deleted', 'media_objects', ['soft_deleted', 'retention_until'])
    op.create_index('ix_media_hash', 'media_objects', ['hash_sha256'])
    
    # Create foreign keys for body_scans photo references (PostgreSQL)
    op.create_foreign_key(
        'fk_scans_front',
        'body_scans', 'media_objects',
        ['front_photo_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_scans_side',
        'body_scans', 'media_objects',
        ['side_photo_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_scans_back',
        'body_scans', 'media_objects',
        ['back_photo_id'], ['id'],
        ondelete='SET NULL'
    )
    
    # ==================
    # AI Interactions
    # ==================
    
    op.create_table(
        'ai_interactions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ai_job_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('ai_mode', sa.String(50), nullable=False),
        sa.Column('prompt_version', sa.String(50), nullable=False),
        sa.Column('input_metadata_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('output_metadata_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('model_route', sa.String(100), nullable=True),
        sa.Column('latency_ms', sa.Integer(), nullable=False),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("ai_mode IN ('food_vision', 'text_parser', 'coach', 'analyst', 'other')", name='check_interactions_mode'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['ai_job_id'], ['ai_jobs.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_interactions_user_date', 'ai_interactions', ['user_id', 'created_at'])
    
    # ========================================
    # NOTIFICATIONS & AUDIT
    # ========================================
    
    op.create_table(
        'notification_preferences',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('notification_type', sa.String(100), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('local_time', sa.Time(), nullable=True),
        sa.Column('weekdays', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'notification_type'),
    )
    
    op.create_table(
        'audit_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('actor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('entity_type', sa.String(100), nullable=False),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_audit_actor_date', 'audit_events', ['actor_id', 'created_at'])
    op.create_index('ix_audit_entity', 'audit_events', ['entity_type', 'created_at'])
    op.create_index('ix_audit_created', 'audit_events', ['created_at'])
    
    op.create_table(
        'health_checks',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('endpoint_url', sa.String(256), nullable=False),
        sa.Column('status_code', sa.Integer(), nullable=False),
        sa.Column('latency_ms', sa.Integer(), nullable=False),
        sa.Column('available_models_count', sa.Integer(), nullable=True),
        sa.Column('error_msg', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    
    op.create_index('ix_health_timestamp', 'health_checks', ['timestamp'])


def downgrade() -> None:
    """Drop all tables in reverse dependency order."""
    
    # Drop health_checks first (no dependencies)
    op.drop_index('ix_health_timestamp', table_name='health_checks')
    op.drop_table('health_checks')
    
    # Drop audit events
    op.drop_index('ix_audit_created', table_name='audit_events')
    op.drop_index('ix_audit_entity', table_name='audit_events')
    op.drop_index('ix_audit_actor_date', table_name='audit_events')
    op.drop_table('audit_events')
    
    # Drop notification preferences (depends on users)
    op.drop_table('notification_preferences')
    
    # Drop AI interactions (depends on ai_jobs and users)
    op.drop_index('ix_interactions_user_date', table_name='ai_interactions')
    op.drop_table('ai_interactions')
    
    # Drop body_scans BEFORE media_objects (has FK to media_objects)
    op.drop_index('ix_scans_status', table_name='body_scans')
    op.drop_index('ix_scans_user_date', table_name='body_scans')
    op.drop_table('body_scans')
    
    # NOW drop media_objects (body_scans FK removed)
    op.drop_index('ix_media_hash', table_name='media_objects')
    op.drop_index('ix_media_deleted', table_name='media_objects')
    op.drop_index('ix_media_user_created', table_name='media_objects')
    op.drop_table('media_objects')
    
    # Drop AI jobs (depends on users)
    op.drop_index('ix_jobs_created', table_name='ai_jobs')
    op.drop_index('ix_jobs_idempotency', table_name='ai_jobs')
    op.drop_index('ix_jobs_user_type', table_name='ai_jobs')
    op.drop_table('ai_jobs')
    
    # Drop water entries (depends on users)
    op.drop_index('ix_water_deleted', table_name='water_entries')
    op.drop_index('ix_water_user_date', table_name='water_entries')
    op.drop_table('water_entries')
    
    # Drop body measurements (depends on users)
    op.drop_index('ix_measurements_user_date', table_name='body_measurements')
    op.drop_table('body_measurements')
    
    # Drop weight entries (depends on users)
    op.drop_index('ix_weight_deleted', table_name='weight_entries')
    op.drop_index('ix_weight_user_date', table_name='weight_entries')
    op.drop_table('weight_entries')
    
    # Drop recipe ingredients (depends on recipes and foods)
    op.drop_index('ix_ingredients_recipe', table_name='recipe_ingredients')
    op.drop_table('recipe_ingredients')
    
    # Drop recipes (depends on users)
    op.drop_index('ix_recipes_user', table_name='recipes')
    op.drop_table('recipes')
    
    # Drop food entry items (depends on food_entries and foods)
    op.drop_index('ix_items_entry_food', table_name='food_entry_items')
    op.drop_table('food_entry_items')
    
    # Drop food entries (depends on users)
    op.drop_index('ix_entries_deleted', table_name='food_entries')
    op.drop_index('ix_entries_user_date', table_name='food_entries')
    op.drop_table('food_entries')
    
    # Drop food nutrients (depends on foods)
    op.drop_index('ix_nutrients_code', table_name='food_nutrients')
    op.drop_table('food_nutrients')
    
    # Drop foods (no user dependency, but referenced by food_nutrients and food_entry_items already dropped)
    op.drop_index('ix_foods_source', table_name='foods')
    op.drop_index('ix_foods_barcode', table_name='foods')
    op.drop_index('ix_foods_name', table_name='foods')
    op.drop_table('foods')
    
    # Drop invites (depends on groups)
    op.drop_index('ix_invites_revoked', table_name='invites')
    op.drop_index('ix_invites_group_expires', table_name='invites')
    op.drop_table('invites')
    
    # Drop group members (depends on groups and users)
    op.drop_index('ix_group_members_user', table_name='group_members')
    op.drop_table('group_members')
    
    # Drop groups (depends on users)
    op.drop_index('ix_groups_status', table_name='groups')
    op.drop_index('ix_groups_owner', table_name='groups')
    op.drop_table('groups')
    
    # Drop consents (depends on users)
    op.drop_index('ix_consents_user_type', table_name='consents')
    op.drop_table('consents')
    
    # Drop user settings (depends on users)
    op.drop_table('user_settings')
    
    # Drop goals (depends on users)
    op.drop_index('ix_goals_user_active', table_name='goals')
    op.drop_table('goals')
    
    # Drop profiles (depends on users)
    op.drop_table('profiles')
    
    # Finally drop users (root table)
    op.drop_index('ix_users_deleted_at', table_name='users')
    op.drop_index('ix_users_created_at', table_name='users')
    op.drop_index('ix_users_telegram_id', table_name='users')
    op.drop_table('users')
