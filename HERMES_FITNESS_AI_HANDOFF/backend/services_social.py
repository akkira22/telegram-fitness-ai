# ============================================================================
# backend/services_social.py — Social Features Business Logic (Phase 4)
# ============================================================================
"""Service layer for social features: friends, groups, leaderboards, achievements."""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc

from backend.models_social import (
    FriendConnection, ChallengeGroup, GroupMember, GroupMessage,
    Leaderboard, Achievement, UserAchievement
)
from backend.models import User
from backend.schemas_social import (
    FriendConnectionResponse, ChallengeGroupResponse, GroupMessageResponse,
    LeaderboardEntryResponse, UserAchievementResponse, AchievementResponse
)


class FriendsService:
    """Friend management."""

    @staticmethod
    async def send_friend_request(
        session: AsyncSession,
        user_id: UUID,
        friend_id: UUID,
    ) -> FriendConnectionResponse:
        """Send friend request."""
        connection = FriendConnection(
            user_id=user_id,
            friend_id=friend_id,
            status="pending"
        )
        session.add(connection)
        await session.flush()
        return FriendConnectionResponse.from_orm(connection)

    @staticmethod
    async def accept_friend_request(
        session: AsyncSession,
        connection_id: UUID,
    ) -> FriendConnectionResponse:
        """Accept friend request."""
        result = await session.execute(
            select(FriendConnection).where(FriendConnection.id == connection_id)
        )
        connection = result.scalars().first()
        if connection:
            connection.status = "accepted"
            connection.accepted_at = datetime.utcnow()
            await session.flush()
        return FriendConnectionResponse.from_orm(connection)

    @staticmethod
    async def list_friends(
        session: AsyncSession,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        """List user's friends."""
        result = await session.execute(
            select(FriendConnection)
            .where(
                and_(
                    FriendConnection.user_id == user_id,
                    FriendConnection.status == "accepted"
                )
            )
            .limit(limit)
            .offset(offset)
        )
        connections = result.scalars().all()
        return {
            "friends": [FriendConnectionResponse.from_orm(c) for c in connections],
            "total": len(connections),
        }


class GroupsService:
    """Challenge group management."""

    @staticmethod
    async def create_group(
        session: AsyncSession,
        creator_id: UUID,
        name: str,
        challenge_type: str,
        start_date: datetime,
        end_date: datetime,
        description: Optional[str] = None,
        goal_value: Optional[int] = None,
        max_members: Optional[int] = None,
        is_public: bool = True,
    ) -> ChallengeGroupResponse:
        """Create new challenge group."""
        group = ChallengeGroup(
            creator_id=creator_id,
            name=name,
            description=description,
            challenge_type=challenge_type,
            goal_value=goal_value,
            start_date=start_date,
            end_date=end_date,
            max_members=max_members,
            is_public=is_public,
            status="active"
        )
        session.add(group)
        await session.flush()

        # Add creator as admin
        member = GroupMember(
            group_id=group.id,
            user_id=creator_id,
            role="admin"
        )
        session.add(member)
        await session.flush()

        return ChallengeGroupResponse.from_orm(group)

    @staticmethod
    async def join_group(
        session: AsyncSession,
        group_id: UUID,
        user_id: UUID,
    ) -> GroupMember:
        """Join group."""
        member = GroupMember(
            group_id=group_id,
            user_id=user_id,
            role="member"
        )
        session.add(member)
        await session.flush()
        return member

    @staticmethod
    async def list_groups(
        session: AsyncSession,
        limit: int = 50,
        offset: int = 0,
        is_public: bool = True,
    ) -> dict:
        """List challenge groups."""
        query = select(ChallengeGroup)
        if is_public:
            query = query.where(ChallengeGroup.is_public == True)
        query = query.limit(limit).offset(offset)

        result = await session.execute(query)
        groups = result.scalars().all()

        total_query = select(ChallengeGroup)
        if is_public:
            total_query = total_query.where(ChallengeGroup.is_public == True)
        total_result = await session.execute(total_query)
        total = len(total_result.scalars().all())

        return {
            "groups": [ChallengeGroupResponse.from_orm(g) for g in groups],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    @staticmethod
    async def get_group_members(
        session: AsyncSession,
        group_id: UUID,
    ) -> list:
        """Get group members."""
        result = await session.execute(
            select(GroupMember)
            .where(
                and_(
                    GroupMember.group_id == group_id,
                    GroupMember.is_active == True
                )
            )
        )
        return result.scalars().all()

    @staticmethod
    async def post_message(
        session: AsyncSession,
        group_id: UUID,
        user_id: UUID,
        content: str,
    ) -> GroupMessageResponse:
        """Post message to group."""
        message = GroupMessage(
            group_id=group_id,
            user_id=user_id,
            content=content
        )
        session.add(message)
        await session.flush()
        return GroupMessageResponse.from_orm(message)

    @staticmethod
    async def list_messages(
        session: AsyncSession,
        group_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        """List group messages."""
        result = await session.execute(
            select(GroupMessage)
            .where(
                and_(
                    GroupMessage.group_id == group_id,
                    GroupMessage.is_deleted == False
                )
            )
            .order_by(desc(GroupMessage.created_at))
            .limit(limit)
            .offset(offset)
        )
        messages = result.scalars().all()

        total_result = await session.execute(
            select(GroupMessage)
            .where(
                and_(
                    GroupMessage.group_id == group_id,
                    GroupMessage.is_deleted == False
                )
            )
        )
        total = len(total_result.scalars().all())

        return {
            "messages": [GroupMessageResponse.from_orm(m) for m in messages],
            "total": total,
            "limit": limit,
            "offset": offset,
        }


class LeaderboardService:
    """Leaderboard and ranking."""

    @staticmethod
    async def update_leaderboard(
        session: AsyncSession,
        group_id: UUID,
        user_id: UUID,
        score: int,
        progress_pct: int,
        period: str = "daily",
    ) -> LeaderboardEntryResponse:
        """Update leaderboard entry."""
        result = await session.execute(
            select(Leaderboard)
            .where(
                and_(
                    Leaderboard.group_id == group_id,
                    Leaderboard.user_id == user_id,
                    Leaderboard.period == period
                )
            )
        )
        entry = result.scalars().first()

        if entry:
            entry.score = score
            entry.progress_pct = progress_pct
            entry.updated_at = datetime.utcnow()
        else:
            entry = Leaderboard(
                group_id=group_id,
                user_id=user_id,
                period=period,
                rank=1,
                score=score,
                progress_pct=progress_pct
            )
            session.add(entry)

        await session.flush()
        return LeaderboardEntryResponse.from_orm(entry)

    @staticmethod
    async def get_leaderboard(
        session: AsyncSession,
        group_id: UUID,
        period: str = "daily",
        limit: int = 100,
    ) -> dict:
        """Get leaderboard for group."""
        result = await session.execute(
            select(Leaderboard)
            .where(
                and_(
                    Leaderboard.group_id == group_id,
                    Leaderboard.period == period
                )
            )
            .order_by(desc(Leaderboard.score))
            .limit(limit)
        )
        entries = result.scalars().all()

        # Update ranks
        for idx, entry in enumerate(entries, 1):
            entry.rank = idx

        return {
            "group_id": group_id,
            "period": period,
            "entries": [LeaderboardEntryResponse.from_orm(e) for e in entries],
            "total": len(entries),
        }

    @staticmethod
    async def get_user_rank(
        session: AsyncSession,
        group_id: UUID,
        user_id: UUID,
        period: str = "daily",
    ) -> Optional[int]:
        """Get user's rank in group leaderboard."""
        result = await session.execute(
            select(Leaderboard)
            .where(
                and_(
                    Leaderboard.group_id == group_id,
                    Leaderboard.period == period
                )
            )
            .order_by(desc(Leaderboard.score))
        )
        entries = result.scalars().all()

        for idx, entry in enumerate(entries, 1):
            if entry.user_id == user_id:
                return idx

        return None


class AchievementsService:
    """Achievement and badge system."""

    @staticmethod
    async def get_or_create_achievement(
        session: AsyncSession,
        code: str,
        name: str,
        category: str,
        rarity: str = "common",
        description: Optional[str] = None,
        icon_url: Optional[str] = None,
        criteria: Optional[dict] = None,
    ) -> Achievement:
        """Get or create achievement."""
        result = await session.execute(
            select(Achievement).where(Achievement.code == code)
        )
        achievement = result.scalars().first()

        if not achievement:
            achievement = Achievement(
                code=code,
                name=name,
                description=description,
                icon_url=icon_url,
                category=category,
                rarity=rarity,
                criteria=criteria
            )
            session.add(achievement)
            await session.flush()

        return achievement

    @staticmethod
    async def unlock_achievement(
        session: AsyncSession,
        user_id: UUID,
        achievement_id: UUID,
    ) -> Optional[UserAchievementResponse]:
        """Unlock achievement for user."""
        # Check if already unlocked
        result = await session.execute(
            select(UserAchievement)
            .where(
                and_(
                    UserAchievement.user_id == user_id,
                    UserAchievement.achievement_id == achievement_id
                )
            )
        )
        existing = result.scalars().first()

        if existing:
            return None  # Already unlocked

        user_achievement = UserAchievement(
            user_id=user_id,
            achievement_id=achievement_id,
            earned_at=datetime.utcnow()
        )
        session.add(user_achievement)
        await session.flush()

        return UserAchievementResponse.from_orm(user_achievement)

    @staticmethod
    async def get_user_achievements(
        session: AsyncSession,
        user_id: UUID,
    ) -> dict:
        """Get user's achievements."""
        result = await session.execute(
            select(UserAchievement)
            .where(UserAchievement.user_id == user_id)
            .order_by(desc(UserAchievement.earned_at))
        )
        achievements = result.scalars().all()

        return {
            "total_achievements": len(achievements),
            "earned_achievements": len(achievements),
            "achievements": [UserAchievementResponse.from_orm(a) for a in achievements],
        }
