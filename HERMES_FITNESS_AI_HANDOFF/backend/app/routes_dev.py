# ============================================================================
# backend/app/routes_dev.py — DEV-ONLY Endpoints
# ============================================================================
"""
⚠️  WARNING: DEV ONLY - INSECURE AUTHENTICATION ⚠️

These endpoints bypass Telegram authentication for local development.
They allow authentication with arbitrary telegram_id without validation.

NEVER expose these endpoints in production:
- These routes are ONLY included when settings.DEBUG == True
- Production builds MUST set DEBUG=False
- Access to these endpoints in production = complete auth bypass
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from security import create_access_token
from schemas import AuthTokenResponse
from services import UserService
from repositories import UserRepository

router = APIRouter(prefix="/api/v1/auth", tags=["dev-auth"])


@router.post("/register", response_model=AuthTokenResponse)
async def register_test_user(
    data: dict,
    session: AsyncSession = Depends(get_db),
):
    """
    ⚠️  DEV ONLY: Register user with simple telegram_id/username.
    
    INSECURE: Accepts any telegram_id without validation.
    Available ONLY when DEBUG=True.
    """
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


@router.post("/login", response_model=AuthTokenResponse)
async def login_test_user(
    data: dict,
    session: AsyncSession = Depends(get_db),
):
    """
    ⚠️  DEV ONLY: Login with telegram_id.
    
    INSECURE: Accepts any telegram_id without validation.
    Available ONLY when DEBUG=True.
    """
    telegram_id = data.get("telegram_id")
    
    if not telegram_id:
        raise HTTPException(status_code=400, detail="telegram_id required")
    
    # Find user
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
