# ============================================================================
# backend/models_social.py — Social Features Models (Phase 4)
# ============================================================================
"""Social features: groups, leaderboards, achievements, messaging, friends."""

from datetime import datetime
from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, ForeignKey, 
    Integer, String, Text, UniqueConstraint, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID, JSONB
from sqlalchemy.orm import relationship

from backend.database import Base


# ========================================
# SOCIAL: FRIENDS & CONNECTIONS
# ========================================

class FriendConnection(Base):
    """Friend relationship between users."""
    __tablename__ = "friend_connections"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    friend_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(20), nullable=False, server_default="pending")  # pending, accepted, blocked
    requested_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    accepted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'blocked')", name="check_friend_status"),
        UniqueConstraint("user_id", "friend_id", name="uq_friend_pair"),
        Index("ix_friends_user", "user_id"),
        Index("ix_friends_status", "status"),
    )

    user = relationship("User", foreign_keys=[user_id], backref="friend_requests_sent")
    friend = relationship("User", foreign_keys=[friend_id], backref="friend_requests_received")


# ========================================
# SOCIAL: GROUPS & CHALLENGES
# ========================================

class ChallengeGroup(Base):
    """Group for fitness challenges."""
    __tablename__ = "challenge_groups"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    creator_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(256), nullable=False)
    description = Column(Text(), nullable=True)
    challenge_type = Column(String(50), nullable=False)  # steps, calories, weight_loss, workout_days
    goal_value = Column(Integer(), nullable=True)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    max_members = Column(Integer(), nullable=True)
    is_public = Column(Boolean, nullable=False, server_default="true")
    status = Column(String(20), nullable=False, server_default="active")  # active, completed, cancelled
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("challenge_type IN ('steps', 'calories', 'weight_loss', 'workout_days', 'nutrition')", 
                       name="check_challenge_type"),
        CheckConstraint("status IN ('active', 'completed', 'cancelled')", name="check_group_status"),
        Index("ix_groups_creator", "creator_id"),
        Index("ix_groups_status", "status"),
    )

    creator = relationship("User", foreign_keys=[creator_id], backref="created_groups")
    members = relationship("GroupMember", back_populates="group", cascade="all, delete-orphan")
    messages = relationship("GroupMessage", back_populates="group", cascade="all, delete-orphan")


class GroupMember(Base):
    """Membership in a challenge group."""
    __tablename__ = "group_members"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    group_id = Column(PostgresUUID(as_uuid=True), ForeignKey("challenge_groups.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False, server_default="member")  # member, admin
    joined_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    left_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, nullable=False, server_default="true")

    __table_args__ = (
        CheckConstraint("role IN ('member', 'admin')", name="check_member_role"),
        UniqueConstraint("group_id", "user_id", name="uq_group_member"),
        Index("ix_members_group", "group_id"),
        Index("ix_members_user", "user_id"),
    )

    group = relationship("ChallengeGroup", back_populates="members")
    user = relationship("User", backref="group_memberships")


class GroupMessage(Base):
    """Messages in a group."""
    __tablename__ = "group_messages"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    group_id = Column(PostgresUUID(as_uuid=True), ForeignKey("challenge_groups.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text(), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        Index("ix_messages_group_date", "group_id", "created_at"),
        Index("ix_messages_user", "user_id"),
    )

    group = relationship("ChallengeGroup", back_populates="messages")
    user = relationship("User", backref="group_messages")


# ========================================
# SOCIAL: LEADERBOARDS
# ========================================

class Leaderboard(Base):
    """Leaderboard entries for challenges."""
    __tablename__ = "leaderboards"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    group_id = Column(PostgresUUID(as_uuid=True), ForeignKey("challenge_groups.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    period = Column(String(20), nullable=False)  # daily, weekly, monthly, all_time
    rank = Column(Integer(), nullable=False)
    score = Column(Integer(), nullable=False, server_default="0")
    progress_pct = Column(Integer(), nullable=False, server_default="0")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("period IN ('daily', 'weekly', 'monthly', 'all_time')", name="check_period"),
        UniqueConstraint("group_id", "user_id", "period", name="uq_leaderboard_entry"),
        Index("ix_leaderboard_group_period", "group_id", "period"),
        Index("ix_leaderboard_rank", "rank"),
    )

    group = relationship("ChallengeGroup")
    user = relationship("User", backref="leaderboard_entries")


# ========================================
# SOCIAL: ACHIEVEMENTS & BADGES
# ========================================

class Achievement(Base):
    """Achievement/badge definition."""
    __tablename__ = "achievements"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(256), nullable=False)
    description = Column(Text(), nullable=True)
    icon_url = Column(String(512), nullable=True)
    category = Column(String(50), nullable=False)  # progress, social, challenge, streak
    rarity = Column(String(20), nullable=False, server_default="common")  # common, rare, epic, legendary
    criteria = Column(JSONB, nullable=True)  # JSON with achievement criteria
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("category IN ('progress', 'social', 'challenge', 'streak')", name="check_achievement_category"),
        CheckConstraint("rarity IN ('common', 'rare', 'epic', 'legendary')", name="check_rarity"),
        Index("ix_achievements_code", "code"),
    )


class UserAchievement(Base):
    """User's earned achievement."""
    __tablename__ = "user_achievements"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    achievement_id = Column(PostgresUUID(as_uuid=True), ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False)
    earned_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    progress = Column(Integer(), nullable=False, server_default="100")  # 0-100%

    __table_args__ = (
        UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),
        Index("ix_user_achievements_user", "user_id"),
        Index("ix_user_achievements_earned", "earned_at"),
    )

    user = relationship("User", backref="achievements")
    achievement = relationship("Achievement", backref="user_achievements")
