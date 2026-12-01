# ============================================================================
# backend/app/routes.py — Authenticated API Endpoints
# ============================================================================
"""All API endpoints with proper authentication."""

from datetime import datetime, date, timedelta
from typing import Optional
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import User, FoodEntry, FoodEntryItem, WeightEntry
from security import validate_telegram_init_data, create_access_token
from schemas import (
    AuthInitData, AuthTokenResponse, UserProfileResponse,
    FoodEntryCreate, FoodEntryResponse, FoodEntryListResponse,
    WeightEntryCreate, WeightEntryResponse, WeightEntryListResponse,
    DashboardResponse, DashboardStats
)
from services import UserService, FoodService, ProgressService, DashboardService
from repositories import UserRepository

router = APIRouter(prefix="/api/v1", tags=["v1"])


def get_current_user_from_state(request: Request) -> Optional[str]:
    """Get user_id from request state (set by middleware)."""
    return getattr(request.state, "user_id", None)


# ========================================
# Health Endpoints
# ========================================

@router.get("/health/live")
async def health_live():
    """Liveness probe."""
    return {"status": "alive", "timestamp": datetime.utcnow().isoformat()}


@router.get("/health/ready")
async def health_ready(session: AsyncSession = Depends(get_db)):
    """Readiness probe."""
    try:
        from sqlalchemy import text
        await session.execute(text("SELECT 1"))
        db_status = "ready"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return {
        "status": "ready" if db_status == "ready" else "not_ready",
        "database": db_status,
        "timestamp": datetime.utcnow().isoformat()
    }


# ========================================
# Auth Endpoints
# ========================================

@router.post("/auth/telegram", response_model=AuthTokenResponse)
async def authenticate_telegram(
    data: AuthInitData,
    session: AsyncSession = Depends(get_db),
):
    """Authenticate with Telegram initData."""
    telegram_data = validate_telegram_init_data(data.init_data)

    if not telegram_data or not telegram_data.get("telegram_id"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired initData"
        )

    # Get or create user
    user = await UserService.get_or_create_user(
        session,
        telegram_id=telegram_data["telegram_id"],
        username=telegram_data.get("username"),
        first_name=telegram_data.get("first_name"),
    )

    await session.commit()

    # Create JWT token
    access_token = create_access_token(str(user.id), user.telegram_id)

    return AuthTokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=24 * 60 * 60,
    )


# ========================================
# TEST-ONLY Auth Endpoints (for development)
# ========================================

@router.post("/auth/register", response_model=AuthTokenResponse)
async def register_test_user(
    data: dict,
    session: AsyncSession = Depends(get_db),
):
    """TEST ONLY: Register user with simple telegram_id/username."""
    import traceback
    try:
        telegram_id = data.get("telegram_id")
        username = data.get("username")
        
        if not telegram_id:
            raise HTTPException(status_code=400, detail="telegram_id required")
        
        # Get or create user
        user = await UserService.get_or_create_user(
            session,
            telegram_id=telegram_id,
            username=username,
            first_name=username,
        )
        
        await session.commit()
        
        # Create JWT token
        access_token = create_access_token(str(user.id), user.telegram_id)
        
        return AuthTokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=24 * 60 * 60,
        )
    except Exception as e:
        print(f"ERROR in register_test_user: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/login", response_model=AuthTokenResponse)
async def login_test_user(
    data: dict,
    session: AsyncSession = Depends(get_db),
):
    """TEST ONLY: Login with telegram_id."""
    telegram_id = data.get("telegram_id")
    
    if not telegram_id:
        raise HTTPException(status_code=400, detail="telegram_id required")
    
    # Find user
    from repositories import UserRepository
    user = await UserRepository.get_by_telegram_id(session, telegram_id)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Create JWT token
    access_token = create_access_token(str(user.id), user.telegram_id)
    
    return AuthTokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=24 * 60 * 60,
    )


# ========================================
# User Profile Endpoints
# ========================================

@router.get("/me", response_model=UserProfileResponse)
async def get_me(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get current user profile."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        profile = await UserService.get_user_profile(session, user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")
        return profile
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/me/profile", response_model=UserProfileResponse)
async def get_me_profile(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get current user profile (alternate endpoint)."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        profile = await UserService.get_user_profile(session, user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")
        return profile
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# Food Entry Endpoints
# ========================================

@router.post("/food/entries", response_model=FoodEntryResponse)
async def create_food_entry(
    request: Request,
    entry_data: FoodEntryCreate,
    session: AsyncSession = Depends(get_db),
):
    """Create food entry."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        entry = FoodEntry(
            user_id=user_id,
            eaten_at=entry_data.eaten_at,
            meal_type=entry_data.meal_type,
            notes=entry_data.notes,
            source_type="manual",
        )
        session.add(entry)
        await session.flush()

        for item_data in entry_data.items:
            item = FoodEntryItem(
                food_entry_id=entry.id,
                food_id=item_data.food_id,
                portion_value=item_data.portion_value,
                portion_unit=item_data.portion_unit,
                ai_confidence=item_data.ai_confidence,
            )
            session.add(item)

        await session.commit()
        return FoodEntryResponse.model_validate(entry)
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/food/entries", response_model=FoodEntryListResponse)
async def list_food_entries(
    request: Request,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List food entries."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        result = await FoodService.list_food_entries(
            session, user_id, date_from, date_to, limit, offset
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/food/entries/{entry_id}")
async def delete_food_entry(
    request: Request,
    entry_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Delete food entry."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        await FoodService.delete_food_entry(session, UUID(entry_id), user_id)
        await session.commit()
        return {"status": "deleted"}
    except PermissionError as e:
        await session.rollback()
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# Weight Entry Endpoints
# ========================================

@router.post("/weight", response_model=WeightEntryResponse)
async def create_weight_entry(
    request: Request,
    entry_data: WeightEntryCreate,
    session: AsyncSession = Depends(get_db),
):
    """Create weight entry."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        entry = await ProgressService.create_weight_entry(session, user_id, entry_data)
        await session.commit()
        return entry
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/weight", response_model=WeightEntryListResponse)
async def list_weight_entries(
    request: Request,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List weight entries."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        result = await ProgressService.list_weight_entries(
            session, user_id, date_from, date_to, limit, offset
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/weight/{entry_id}")
async def delete_weight_entry(
    request: Request,
    entry_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Delete weight entry."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        await ProgressService.delete_weight_entry(session, UUID(entry_id), user_id)
        await session.commit()
        return {"status": "deleted"}
    except PermissionError as e:
        await session.rollback()
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# Dashboard Endpoints
# ========================================

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    request: Request,
    target_date: Optional[date] = None,
    session: AsyncSession = Depends(get_db),
):
    """Get dashboard stats."""
    user_id_str = get_current_user_from_state(request)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        user_id = UUID(user_id_str)
        result = await DashboardService.get_dashboard_stats(session, user_id, target_date)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
