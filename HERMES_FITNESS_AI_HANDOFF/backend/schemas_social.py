# ============================================================================
# backend/schemas_social.py — Pydantic Schemas for Social Features (Phase 4)
# ============================================================================
"""Request/response models for friends, groups, leaderboards, achievements."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ========================================
# Friend Schemas
# ========================================

class FriendConnectionResponse(BaseModel):
    """Friend connection."""
    id: UUID
    user_id: UUID
    friend_id: UUID
    status: str
    requested_at: datetime
    accepted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FriendListResponse(BaseModel):
    """Friends list."""
    friends: list[FriendConnectionResponse]
    total: int


# ========================================
# Group Schemas
# ========================================

class ChallengeGroupCreate(BaseModel):
    """Create challenge group."""
    name: str = Field(..., max_length=256)
    description: Optional[str] = None
    challenge_type: str  # steps, calories, weight_loss, workout_days, nutrition
    goal_value: Optional[int] = None
    start_date: datetime
    end_date: datetime
    max_members: Optional[int] = None
    is_public: bool = True


class ChallengeGroupUpdate(BaseModel):
    """Update challenge group."""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class GroupMemberResponse(BaseModel):
    """Group member info."""
    id: UUID
    user_id: UUID
    role: str
    joined_at: datetime
    is_active: bool


class ChallengeGroupResponse(BaseModel):
    """Challenge group response."""
    id: UUID
    creator_id: UUID
    name: str
    description: Optional[str]
    challenge_type: str
    goal_value: Optional[int]
    start_date: datetime
    end_date: datetime
    max_members: Optional[int]
    is_public: bool
    status: str
    created_at: datetime
    members: list[GroupMemberResponse] = []

    class Config:
        from_attributes = True


class ChallengeGroupListResponse(BaseModel):
    """Paginated groups."""
    groups: list[ChallengeGroupResponse]
    total: int
    limit: int
    offset: int


class GroupMessageCreate(BaseModel):
    """Create group message."""
    content: str = Field(..., max_length=2000)


class GroupMessageResponse(BaseModel):
    """Group message response."""
    id: UUID
    group_id: UUID
    user_id: UUID
    content: str
    created_at: datetime
    is_deleted: bool

    class Config:
        from_attributes = True


class GroupMessageListResponse(BaseModel):
    """Paginated group messages."""
    messages: list[GroupMessageResponse]
    total: int
    limit: int
    offset: int


# ========================================
# Leaderboard Schemas
# ========================================

class LeaderboardEntryResponse(BaseModel):
    """Leaderboard entry."""
    id: UUID
    group_id: UUID
    user_id: UUID
    period: str  # daily, weekly, monthly, all_time
    rank: int
    score: int
    progress_pct: int
    updated_at: datetime

    class Config:
        from_attributes = True


class LeaderboardResponse(BaseModel):
    """Full leaderboard for a group."""
    group_id: UUID
    period: str
    entries: list[LeaderboardEntryResponse]
    total: int
    user_rank: Optional[int] = None


# ========================================
# Achievement Schemas
# ========================================

class AchievementResponse(BaseModel):
    """Achievement/badge definition."""
    id: UUID
    code: str
    name: str
    description: Optional[str]
    icon_url: Optional[str]
    category: str  # progress, social, challenge, streak
    rarity: str  # common, rare, epic, legendary
    criteria: Optional[dict] = None

    class Config:
        from_attributes = True


class UserAchievementResponse(BaseModel):
    """User's earned achievement."""
    id: UUID
    user_id: UUID
    achievement_id: UUID
    earned_at: datetime
    progress: int
    achievement: Optional[AchievementResponse] = None

    class Config:
        from_attributes = True


class AchievementProgressResponse(BaseModel):
    """Achievement progress for user."""
    total_achievements: int
    earned_achievements: int
    next_achievement: Optional[AchievementResponse] = None
    recent_achievements: list[UserAchievementResponse] = []


# ========================================
# Social Dashboard Schemas
# ========================================

class SocialDashboardResponse(BaseModel):
    """User's social dashboard."""
    friends_count: int
    groups_joined: int
    group_rank: Optional[dict] = None
    achievements_earned: int
    next_achievement: Optional[AchievementResponse] = None
    recent_friends: list[FriendConnectionResponse] = []
    recent_groups: list[ChallengeGroupResponse] = []
