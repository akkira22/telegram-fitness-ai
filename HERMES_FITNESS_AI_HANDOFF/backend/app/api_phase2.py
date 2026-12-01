# ============================================================================
# backend/app/api.py — Include Body Scan Routes
# ============================================================================
"""API router including all endpoints."""

from fastapi import APIRouter

from backend.app.routes import router as main_router
from backend.app.routes_body_scan import router as body_scan_router

# Combine all routers
api_router = APIRouter()
api_router.include_router(main_router)
api_router.include_router(body_scan_router)

__all__ = ["api_router"]
