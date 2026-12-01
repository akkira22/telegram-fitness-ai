# ============================================================================
# backend/app/dependencies.py — FastAPI Dependencies
# ============================================================================
"""Common dependencies for API endpoints."""

from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models import User
from backend.repositories import UserRepository
from backend.security import verify_access_token


async def get_current_user(
    token: Optional[str] = None,
    session: AsyncSession = Depends(get_db),
) -> User:
    """Extract and validate JWT token from Authorization header."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization token",
        )

    # Remove "Bearer " prefix if present
    if token.startswith("Bearer "):
        token = token[7:]

    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    user_id = UUID(payload.get("sub"))
    user = await UserRepository.get_by_id(session, user_id)

    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    return user
