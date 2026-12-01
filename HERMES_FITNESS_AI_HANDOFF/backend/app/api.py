# ============================================================================
# backend/app/api.py — FastAPI API Endpoints
# ============================================================================
"""All API endpoints for MVP-BACKEND-CORE."""

from datetime import datetime, date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models import User
from backend.security import validate_telegram_init_data, create_access_token
from backend.schemas import (
    AuthInitData, AuthTokenResponse, UserProfileResponse,
    FoodEntryCreate, FoodEntryResponse, FoodEntryListResponse,
    WeightEntryCreate, WeightEntryResponse, WeightEntryListResponse,
    DashboardResponse
)
from backend.services import UserService, FoodService, ProgressService, DashboardService
from backend.repositories import UserRepository
from backend.app import routes_social

# Create router
router = APIRouter(prefix="/api/v1", tags=["v1"])

# Include social routes
router.include_router(routes_social.router)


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
        # Check database connection
        await session.execute("SELECT 1")
        db_status = "ready"
    except Exception:
        db_status = "unavailable"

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
    # Validate Telegram signature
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
        expires_in=24 * 60 * 60,  # 24 hours in seconds
    )


# ========================================
# User Profile Endpoints
# ========================================

@router.get("/me", response_model=UserProfileResponse)
async def get_me(
    current_user: User = Depends(lambda session: UserRepository.get_by_id(session, None)),
    session: AsyncSession = Depends(get_db),
):
    """Get current user profile."""
    profile = await UserService.get_user_profile(session, current_user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="User not found")
    return profile


@router.get("/me/profile", response_model=UserProfileResponse)
async def get_me_profile(
    session: AsyncSession = Depends(get_db),
):
    """Get current user profile (requires auth in header)."""
    # This will be handled via middleware in main.py
    raise HTTPException(status_code=401, detail="Requires Authorization header")


# ========================================
# Food Entry Endpoints
# ========================================

@router.post("/food/entries", response_model=FoodEntryResponse)
async def create_food_entry(
    entry_data: FoodEntryCreate,
    session: AsyncSession = Depends(get_db),
):
    """Create food entry."""
    # Will be authenticated via middleware
    raise HTTPException(status_code=401, detail="Requires Authorization header")


@router.get("/food/entries", response_model=FoodEntryListResponse)
async def list_food_entries(
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List food entries."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")


@router.get("/food/entries/{entry_id}", response_model=FoodEntryResponse)
async def get_food_entry(
    entry_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Get specific food entry."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")


@router.delete("/food/entries/{entry_id}")
async def delete_food_entry(
    entry_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Delete food entry."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")


# ========================================
# Weight Entry Endpoints
# ========================================

@router.post("/weight", response_model=WeightEntryResponse)
async def create_weight_entry(
    entry_data: WeightEntryCreate,
    session: AsyncSession = Depends(get_db),
):
    """Create weight entry."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")


@router.get("/weight", response_model=WeightEntryListResponse)
async def list_weight_entries(
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List weight entries."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")


@router.get("/weight/{entry_id}", response_model=WeightEntryResponse)
async def get_weight_entry(
    entry_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Get specific weight entry."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")


@router.delete("/weight/{entry_id}")
async def delete_weight_entry(
    entry_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Delete weight entry."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")


# ========================================
# Dashboard Endpoints
# ========================================

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    target_date: Optional[date] = None,
    session: AsyncSession = Depends(get_db),
):
    """Get dashboard stats."""
    raise HTTPException(status_code=401, detail="Requires Authorization header")
