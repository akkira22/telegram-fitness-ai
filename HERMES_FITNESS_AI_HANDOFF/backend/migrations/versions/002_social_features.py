# ============================================================================
# backend/migrations/versions/002_social_features.py — Phase 4 Migration
# ============================================================================
"""Add social features tables: friends, groups, leaderboards, achievements."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def upgrade():
    """Create social features tables."""
    
    # Friend connections
    op.create_table(
        'friend_connections',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('friend_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('requested_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.CheckConstraint("status IN ('pending', 'accepted', 'blocked')", name='check_friend_status'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['friend_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'friend_id', name='uq_friend_pair'),
    )
    op.create_index('ix_friends_user', 'friend_connections', ['user_id'])
    op.create_index('ix_friends_status', 'friend_connections', ['status'])

    # Challenge groups
    op.create_table(
        'challenge_groups',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('creator_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('challenge_type', sa.String(50), nullable=False),
        sa.Column('goal_value', sa.Integer(), nullable=True),
        sa.Column('start_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('max_members', sa.Integer(), nullable=True),
        sa.Column('is_public', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.CheckConstraint("challenge_type IN ('steps', 'calories', 'weight_loss', 'workout_days', 'nutrition')", name='check_challenge_type'),
        sa.CheckConstraint("status IN ('active', 'completed', 'cancelled')", name='check_group_status'),
        sa.ForeignKeyConstraint(['creator_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_groups_creator', 'challenge_groups', ['creator_id'])
    op.create_index('ix_groups_status', 'challenge_groups', ['status'])

    # Group members
    op.create_table(
        'group_members',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('group_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(20), nullable=False, server_default='member'),
        sa.Column('joined_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('left_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.CheckConstraint("role IN ('member', 'admin')", name='check_member_role'),
        sa.ForeignKeyConstraint(['group_id'], ['challenge_groups.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('group_id', 'user_id', name='uq_group_member'),
    )
    op.create_index('ix_members_group', 'group_members', ['group_id'])
    op.create_index('ix_members_user', 'group_members', ['user_id'])

    # Group messages
    op.create_table(
        'group_messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('group_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        sa.ForeignKeyConstraint(['group_id'], ['challenge_groups.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_messages_group_date', 'group_messages', ['group_id', 'created_at'])
    op.create_index('ix_messages_user', 'group_messages', ['user_id'])

    # Leaderboards
    op.create_table(
        'leaderboards',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('group_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period', sa.String(20), nullable=False),
        sa.Column('rank', sa.Integer(), nullable=False),
        sa.Column('score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('progress_pct', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.CheckConstraint("period IN ('daily', 'weekly', 'monthly', 'all_time')", name='check_period'),
        sa.ForeignKeyConstraint(['group_id'], ['challenge_groups.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('group_id', 'user_id', 'period', name='uq_leaderboard_entry'),
    )
    op.create_index('ix_leaderboard_group_period', 'leaderboards', ['group_id', 'period'])
    op.create_index('ix_leaderboard_rank', 'leaderboards', ['rank'])

    # Achievements
    op.create_table(
        'achievements',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('code', sa.String(50), nullable=False, unique=True),
        sa.Column('name', sa.String(256), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('icon_url', sa.String(512), nullable=True),
        sa.Column('category', sa.String(50), nullable=False),
        sa.Column('rarity', sa.String(20), nullable=False, server_default='common'),
        sa.Column('criteria', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.CheckConstraint("category IN ('progress', 'social', 'challenge', 'streak')", name='check_achievement_category'),
        sa.CheckConstraint("rarity IN ('common', 'rare', 'epic', 'legendary')", name='check_rarity'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_achievements_code', 'achievements', ['code'])

    # User achievements
    op.create_table(
        'user_achievements',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('achievement_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('earned_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('progress', sa.Integer(), nullable=False, server_default='100'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['achievement_id'], ['achievements.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'achievement_id', name='uq_user_achievement'),
    )
    op.create_index('ix_user_achievements_user', 'user_achievements', ['user_id'])
    op.create_index('ix_user_achievements_earned', 'user_achievements', ['earned_at'])


def downgrade():
    """Drop social features tables."""
    op.drop_index('ix_user_achievements_earned', table_name='user_achievements')
    op.drop_index('ix_user_achievements_user', table_name='user_achievements')
    op.drop_table('user_achievements')
    
    op.drop_index('ix_achievements_code', table_name='achievements')
    op.drop_table('achievements')
    
    op.drop_index('ix_leaderboard_rank', table_name='leaderboards')
    op.drop_index('ix_leaderboard_group_period', table_name='leaderboards')
    op.drop_table('leaderboards')
    
    op.drop_index('ix_messages_user', table_name='group_messages')
    op.drop_index('ix_messages_group_date', table_name='group_messages')
    op.drop_table('group_messages')
    
    op.drop_index('ix_members_user', table_name='group_members')
    op.drop_index('ix_members_group', table_name='group_members')
    op.drop_table('group_members')
    
    op.drop_index('ix_groups_status', table_name='challenge_groups')
    op.drop_index('ix_groups_creator', table_name='challenge_groups')
    op.drop_table('challenge_groups')
    
    op.drop_index('ix_friends_status', table_name='friend_connections')
    op.drop_index('ix_friends_user', table_name='friend_connections')
    op.drop_table('friend_connections')
