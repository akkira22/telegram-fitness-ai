# ============================================================================
# backend/migrations/versions/002_body_scan_tables.py — Alembic Migration
# ============================================================================
"""Add body_scans, body_metrics, body_goals tables."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '002_body_scan_tables'
down_revision = '001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create body scan related tables."""
    
    # body_scans table
    op.create_table(
        'body_scans',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('scan_type', sa.String(50), nullable=False),
        sa.Column('photo_url', sa.String(1024), nullable=False),
        sa.Column('photo_storage_key', sa.String(512), nullable=True),
        sa.Column('body_composition', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('body_type_estimate', sa.String(50), nullable=True),
        sa.Column('posture_analysis', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('ai_model', sa.String(100), server_default='omniglot_v2', nullable=False),
        sa.Column('confidence_score', sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column('processing_time_ms', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(50), server_default='pending', nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("scan_type IN ('front', 'side', 'back', 'full')", name='check_body_scans_type'),
        sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'error')", name='check_body_scans_status'),
    )
    op.create_index('ix_body_scans_user_date', 'body_scans', ['user_id', 'created_at'])
    
    # body_metrics table
    op.create_table(
        'body_metrics',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('body_fat_pct', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('muscle_mass_kg', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('water_pct', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('bone_mass_kg', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('shoulders_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('chest_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('waist_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('hips_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('thigh_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('calf_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('arm_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('neck_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('body_type', sa.String(50), nullable=True),
        sa.Column('fitness_category', sa.String(50), nullable=True),
        sa.Column('source', sa.String(50), server_default='manual', nullable=False),
        sa.Column('scan_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['scan_id'], ['body_scans.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("source IN ('manual', 'ai_scan', 'smart_scale', 'derived')", name='check_metrics_source'),
    )
    op.create_index('ix_body_metrics_user_date', 'body_metrics', ['user_id', 'recorded_at'])
    
    # body_goals table
    op.create_table(
        'body_goals',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('target_body_fat_pct', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('target_muscle_mass_kg', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('target_weight_kg', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('target_waist_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('target_hips_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('target_thigh_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('target_arm_cm', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('target_date', sa.Date(), nullable=True),
        sa.Column('priority', sa.String(50), server_default='balance', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("priority IN ('fat_loss', 'muscle_gain', 'balance')", name='check_goals_priority'),
    )
    op.create_index('ix_body_goals_user_active', 'body_goals', ['user_id', 'is_active'])


def downgrade() -> None:
    """Drop body scan related tables."""
    op.drop_index('ix_body_goals_user_active', table_name='body_goals')
    op.drop_table('body_goals')
    
    op.drop_index('ix_body_metrics_user_date', table_name='body_metrics')
    op.drop_table('body_metrics')
    
    op.drop_index('ix_body_scans_user_date', table_name='body_scans')
    op.drop_table('body_scans')
