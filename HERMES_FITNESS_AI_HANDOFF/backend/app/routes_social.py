# ============================================================================
# backend/app/routes_social.py — Social Features API Endpoints (Phase 4)
# ============================================================================
"""API endpoints for friends, groups, leaderboards, achievements."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.schemas_social import (
    FriendConnectionResponse, FriendListResponse,
    ChallengeGroupCreate, ChallengeGroupResponse, ChallengeGroupListResponse,
    GroupMessageCreate, GroupMessageResponse, GroupMessageListResponse,
    LeaderboardResponse, LeaderboardEntryResponse,
    UserAchievementResponse, AchievementProgressResponse, SocialDashboardResponse
)
from backend.services_social import (
    FriendsService, GroupsService, LeaderboardService, AchievementsService
)

router = APIRouter(prefix="/api/v1/social", tags=["social"])


def get_current_user_id(request: Request) -> UUID:
    """Extract user_id from request state."""
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    return UUID(user_id) if isinstance(user_id, str) else user_id


# ========================================
# Friends Endpoints
# ========================================

@router.post("/friends/request/{friend_id}", response_model=FriendConnectionResponse)
async def send_friend_request(
    friend_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Send friend request."""
    user_id = get_current_user_id(request)

    if user_id == friend_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot add yourself as friend"
        )

    return await FriendsService.send_friend_request(session, user_id, friend_id)


@router.post("/friends/accept/{connection_id}", response_model=FriendConnectionResponse)
async def accept_friend_request(
    connection_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Accept friend request."""
    user_id = get_current_user_id(request)
    return await FriendsService.accept_friend_request(session, connection_id)


@router.get("/friends", response_model=FriendListResponse)
async def list_friends(
    request: Request,
    session: AsyncSession = Depends(get_db),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
):
    """List user's friends."""
    user_id = get_current_user_id(request)
    result = await FriendsService.list_friends(session, user_id, limit, offset)
    return FriendListResponse(
        friends=result["friends"],
        total=result["total"]
    )


# ========================================
# Groups Endpoints
# ========================================

@router.post("/groups", response_model=ChallengeGroupResponse)
async def create_group(
    group_data: ChallengeGroupCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Create new challenge group."""
    user_id = get_current_user_id(request)

    return await GroupsService.create_group(
        session=session,
        creator_id=user_id,
        name=group_data.name,
        challenge_type=group_data.challenge_type,
        start_date=group_data.start_date,
        end_date=group_data.end_date,
        description=group_data.description,
        goal_value=group_data.goal_value,
        max_members=group_data.max_members,
        is_public=group_data.is_public,
    )


@router.get("/groups", response_model=ChallengeGroupListResponse)
async def list_groups(
    request: Request,
    session: AsyncSession = Depends(get_db),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    is_public: bool = Query(True),
):
    """List challenge groups."""
    user_id = get_current_user_id(request)
    result = await GroupsService.list_groups(session, limit, offset, is_public)
    return ChallengeGroupListResponse(
        groups=result["groups"],
        total=result["total"],
        limit=limit,
        offset=offset,
    )


@router.get("/groups/{group_id}", response_model=ChallengeGroupResponse)
async def get_group(
    group_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get group details."""
    user_id = get_current_user_id(request)
    # TODO: Implement get_group in GroupsService
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented"
    )


@router.post("/groups/{group_id}/join", response_model=dict)
async def join_group(
    group_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Join group."""
    user_id = get_current_user_id(request)

    member = await GroupsService.join_group(session, group_id, user_id)
    await session.commit()

    return {"status": "joined", "group_id": group_id}


@router.get("/groups/{group_id}/messages", response_model=GroupMessageListResponse)
async def get_group_messages(
    group_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
):
    """Get group messages."""
    user_id = get_current_user_id(request)
    result = await GroupsService.list_messages(session, group_id, limit, offset)
    return GroupMessageListResponse(
        messages=result["messages"],
        total=result["total"],
        limit=limit,
        offset=offset,
    )


@router.post("/groups/{group_id}/messages", response_model=GroupMessageResponse)
async def post_group_message(
    group_id: UUID,
    message_data: GroupMessageCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Post message to group."""
    user_id = get_current_user_id(request)

    message = await GroupsService.post_message(
        session, group_id, user_id, message_data.content
    )
    await session.commit()

    return message


# ========================================
# Leaderboard Endpoints
# ========================================

@router.get("/groups/{group_id}/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(
    group_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
    period: str = Query("daily"),
    limit: int = Query(100, le=500),
):
    """Get group leaderboard."""
    user_id = get_current_user_id(request)

    result = await LeaderboardService.get_leaderboard(
        session, group_id, period, limit
    )

    user_rank = await LeaderboardService.get_user_rank(
        session, group_id, user_id, period
    )

    return LeaderboardResponse(
        group_id=group_id,
        period=period,
        entries=result["entries"],
        total=result["total"],
        user_rank=user_rank,
    )


@router.post("/groups/{group_id}/leaderboard/update", response_model=LeaderboardEntryResponse)
async def update_leaderboard(
    group_id: UUID,
    score: int = Query(...),
    progress_pct: int = Query(...),
    period: str = Query("daily"),
    request: Request = None,
    session: AsyncSession = Depends(get_db),
):
    """Update user's leaderboard score."""
    user_id = get_current_user_id(request)

    entry = await LeaderboardService.update_leaderboard(
        session, group_id, user_id, score, progress_pct, period
    )
    await session.commit()

    return entry


# ========================================
# Achievements Endpoints
# ========================================

@router.get("/achievements", response_model=AchievementProgressResponse)
async def get_achievements(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get user's achievements."""
    user_id = get_current_user_id(request)

    result = await AchievementsService.get_user_achievements(session, user_id)

    return AchievementProgressResponse(
        total_achievements=result["total_achievements"],
        earned_achievements=result["earned_achievements"],
        recent_achievements=result["achievements"][:5],
    )


@router.post("/achievements/{achievement_id}/unlock", response_model=dict)
async def unlock_achievement(
    achievement_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Unlock achievement."""
    user_id = get_current_user_id(request)

    result = await AchievementsService.unlock_achievement(
        session, user_id, achievement_id
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Achievement already unlocked"
        )

    await session.commit()

    return {"status": "unlocked", "achievement_id": achievement_id}


# ========================================
# Social Dashboard Endpoints
# ========================================

@router.get("/dashboard", response_model=SocialDashboardResponse)
async def get_social_dashboard(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get user's social dashboard."""
    user_id = get_current_user_id(request)

    # Get friends count
    friends_result = await FriendsService.list_friends(session, user_id, 1000, 0)
    friends_count = friends_result["total"]

    # Get achievements
    achievements = await AchievementsService.get_user_achievements(session, user_id)

    return SocialDashboardResponse(
        friends_count=friends_count,
        groups_joined=0,  # TODO: Implement
        achievements_earned=achievements["earned_achievements"],
        recent_friends=friends_result["friends"][:3],
    )
