# ============================================================================
# backend/tests/test_social.py — Tests for Social Features (Phase 4)
# ============================================================================
"""Unit and integration tests for social features."""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from backend.models import User
from backend.models_social import (
    FriendConnection, ChallengeGroup, GroupMember, GroupMessage,
    Leaderboard, Achievement, UserAchievement
)
from backend.services_social import (
    FriendsService, GroupsService, LeaderboardService, AchievementsService
)


@pytest.fixture
async def test_db():
    """Create test database."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    
    async with engine.begin() as conn:
        await conn.run_sync(lambda: None)
    
    AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with AsyncSessionLocal() as session:
        yield session


class TestFriendsService:
    """Test friend management."""

    @pytest.mark.asyncio
    async def test_send_friend_request(self, test_db):
        """Test sending friend request."""
        user_id = uuid4()
        friend_id = uuid4()
        
        result = await FriendsService.send_friend_request(
            test_db, user_id, friend_id
        )
        
        assert result is not None
        assert result.status == "pending"

    @pytest.mark.asyncio
    async def test_list_friends(self, test_db):
        """Test listing friends."""
        user_id = uuid4()
        
        result = await FriendsService.list_friends(test_db, user_id)
        
        assert "friends" in result
        assert isinstance(result["friends"], list)


class TestGroupsService:
    """Test group management."""

    @pytest.mark.asyncio
    async def test_create_group(self, test_db):
        """Test creating challenge group."""
        creator_id = uuid4()
        
        result = await GroupsService.create_group(
            session=test_db,
            creator_id=creator_id,
            name="Test Group",
            challenge_type="steps",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=7),
            description="Test challenge",
        )
        
        assert result is not None
        assert result.name == "Test Group"
        assert result.challenge_type == "steps"

    @pytest.mark.asyncio
    async def test_list_groups(self, test_db):
        """Test listing groups."""
        result = await GroupsService.list_groups(test_db)
        
        assert "groups" in result
        assert "total" in result
        assert isinstance(result["groups"], list)

    @pytest.mark.asyncio
    async def test_post_message(self, test_db):
        """Test posting group message."""
        group_id = uuid4()
        user_id = uuid4()
        
        result = await GroupsService.post_message(
            test_db, group_id, user_id, "Test message"
        )
        
        assert result is not None
        assert result.content == "Test message"


class TestLeaderboardService:
    """Test leaderboard functionality."""

    @pytest.mark.asyncio
    async def test_update_leaderboard(self, test_db):
        """Test updating leaderboard score."""
        group_id = uuid4()
        user_id = uuid4()
        
        result = await LeaderboardService.update_leaderboard(
            test_db, group_id, user_id, 100, 50
        )
        
        assert result is not None
        assert result.score == 100
        assert result.progress_pct == 50

    @pytest.mark.asyncio
    async def test_get_leaderboard(self, test_db):
        """Test getting leaderboard."""
        group_id = uuid4()
        
        result = await LeaderboardService.get_leaderboard(test_db, group_id)
        
        assert "entries" in result
        assert "total" in result


class TestAchievementsService:
    """Test achievement system."""

    @pytest.mark.asyncio
    async def test_get_or_create_achievement(self, test_db):
        """Test getting or creating achievement."""
        result = await AchievementsService.get_or_create_achievement(
            test_db,
            code="first_step",
            name="First Steps",
            category="progress",
            description="Take your first steps in fitness",
        )
        
        assert result is not None
        assert result.code == "first_step"

    @pytest.mark.asyncio
    async def test_unlock_achievement(self, test_db):
        """Test unlocking achievement."""
        user_id = uuid4()
        achievement_id = uuid4()
        
        # Create achievement first
        achievement = await AchievementsService.get_or_create_achievement(
            test_db,
            code="test_achievement",
            name="Test Achievement",
            category="progress",
        )
        
        # Unlock it
        result = await AchievementsService.unlock_achievement(
            test_db, user_id, achievement.id
        )
        
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_user_achievements(self, test_db):
        """Test getting user achievements."""
        user_id = uuid4()
        
        result = await AchievementsService.get_user_achievements(test_db, user_id)
        
        assert "total_achievements" in result
        assert "earned_achievements" in result
        assert "achievements" in result
