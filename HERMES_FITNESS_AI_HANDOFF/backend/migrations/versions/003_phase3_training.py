"""
Phase 3 Training & Recovery Module - Add workout, recovery, and training plan tables.

This migration creates tables for:
- Exercises: Exercise definitions with categories and difficulty
- Workouts: User workout sessions with exercises and intensity
- WorkoutExercise: Exercise instances in workouts (sets, reps, weight)
- RecoveryLogs: Recovery metrics (sleep, stress, mood, hydration, soreness)
- TrainingPlans: Pre-built and custom training plans with structure
- PlanDays: Days within a training plan
- PlanExercises: Exercises assigned to plan days

Revision ID: 002
Revises: 001
Create Date: 2026-12-01T13:30:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '003_phase3_training'
down_revision = '001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create Phase 3 training and recovery tables."""

    # ========================================
    # EXERCISES
    # ========================================
    op.create_table(
        'exercises',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('category', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('target_muscles', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('difficulty', sa.String(50), nullable=False, server_default='intermediate'),
        sa.Column('equipment', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("category IN ('strength', 'cardio', 'flexibility', 'sports', 'recovery')", name='check_exercises_category'),
        sa.CheckConstraint("difficulty IN ('beginner', 'intermediate', 'advanced')", name='check_exercises_difficulty'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_exercises_name', 'exercises', ['name'])

    # ========================================
    # TRAINING PLANS (must be before workouts - FK dependency)
    # ========================================
    op.create_table(
        'training_plans',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('plan_type', sa.String(50), nullable=False),
        sa.Column('duration_days', sa.Integer(), nullable=False, server_default='28'),
        sa.Column('difficulty', sa.String(50), nullable=False, server_default='intermediate'),
        sa.Column('target_goal', sa.String(100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_prebuilt', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.CheckConstraint("plan_type IN ('strength', 'cardio', 'hypertrophy', 'endurance', 'custom')", name='check_plans_type'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_plans_user_active', 'training_plans', ['user_id', 'is_active'])

    # ========================================
    # WORKOUTS
    # ========================================
    op.create_table(
        'workouts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('plan_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_minutes', sa.Integer(), nullable=True),
        sa.Column('intensity', sa.String(50), nullable=False, server_default='moderate'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('calories_burned', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.CheckConstraint("intensity IN ('low', 'moderate', 'high', 'very_high')", name='check_workouts_intensity'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['plan_id'], ['training_plans.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_workouts_user_date', 'workouts', ['user_id', 'started_at'])

    # ========================================
    # WORKOUT EXERCISES
    # ========================================
    op.create_table(
        'workout_exercises',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('workout_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('exercise_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sets', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('reps', sa.Integer(), nullable=True),
        sa.Column('weight_kg', sa.Numeric(6, 2), nullable=True),
        sa.Column('duration_seconds', sa.Integer(), nullable=True),
        sa.Column('distance_km', sa.Numeric(8, 2), nullable=True),
        sa.Column('rest_seconds', sa.Integer(), nullable=False, server_default='60'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('order', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['workout_id'], ['workouts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['exercise_id'], ['exercises.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_workout_exercises_workout', 'workout_exercises', ['workout_id'])

    # ========================================
    # RECOVERY LOGS
    # ========================================
    op.create_table(
        'recovery_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('logged_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('sleep_hours', sa.Numeric(4, 2), nullable=True),
        sa.Column('sleep_quality', sa.Integer(), nullable=True),
        sa.Column('stress_level', sa.Integer(), nullable=True),
        sa.Column('mood', sa.String(50), nullable=True),
        sa.Column('hydration_ml', sa.Integer(), nullable=True),
        sa.Column('soreness_level', sa.Integer(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.CheckConstraint("mood IN ('excellent', 'good', 'neutral', 'poor') OR mood IS NULL", name='check_recovery_mood'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_recovery_user_date', 'recovery_logs', ['user_id', 'logged_at'])

    # ========================================
    # PLAN DAYS
    # ========================================
    op.create_table(
        'plan_days',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('plan_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('day_number', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=True),
        sa.Column('focus', sa.String(100), nullable=True),
        sa.Column('is_rest_day', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['plan_id'], ['training_plans.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_plan_days_plan', 'plan_days', ['plan_id'])

    # ========================================
    # PLAN EXERCISES
    # ========================================
    op.create_table(
        'plan_exercises',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text('gen_random_uuid()')),
        sa.Column('plan_day_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('exercise_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('sets', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('reps', sa.Integer(), nullable=True),
        sa.Column('weight_kg', sa.Numeric(6, 2), nullable=True),
        sa.Column('duration_seconds', sa.Integer(), nullable=True),
        sa.Column('rest_seconds', sa.Integer(), nullable=False, server_default='60'),
        sa.Column('order', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['plan_day_id'], ['plan_days.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['exercise_id'], ['exercises.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_plan_exercises_day', 'plan_exercises', ['plan_day_id'])


def downgrade() -> None:
    """Drop Phase 3 tables."""
    op.drop_index('ix_plan_exercises_day', 'plan_exercises')
    op.drop_table('plan_exercises')
    op.drop_index('ix_plan_days_plan', 'plan_days')
    op.drop_table('plan_days')
    op.drop_index('ix_plans_user_active', 'training_plans')
    op.drop_table('training_plans')
    op.drop_index('ix_recovery_user_date', 'recovery_logs')
    op.drop_table('recovery_logs')
    op.drop_index('ix_workout_exercises_workout', 'workout_exercises')
    op.drop_table('workout_exercises')
    op.drop_index('ix_workouts_user_date', 'workouts')
    op.drop_table('workouts')
    op.drop_index('ix_exercises_name', 'exercises')
    op.drop_table('exercises')
