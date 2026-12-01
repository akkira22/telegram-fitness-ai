# ============================================================================
# backend/app/routes_body_scan.py — Body Scan API Endpoints
# ============================================================================
"""Body scan, composition analysis, and progress tracking endpoints."""

from datetime import date
from typing import Optional
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request, Form, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.schemas_body_scan import (
    BodyScanCreate, BodyScanResponse, BodyMetricCreate, BodyMetricResponse,
    BodyMetricListResponse, ProgressComparison, BodyGoalCreate, BodyGoalResponse
)
from backend.services_body_scan import BodyScanService, BodyMetricService, BodyGoalService
from backend.repositories_body_scan import BodyScanRepository, BodyMetricRepository, BodyGoalRepository


router = APIRouter(prefix="/api/v1/body", tags=["body-scan"])


def get_current_user_id(request: Request) -> UUID:
    """Get current user ID from request state."""
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        return UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")


# ========================================
# Body Scan Endpoints
# ========================================

@router.post("/scan", response_model=BodyScanResponse)
async def upload_body_scan(
    request: Request,
    scan_type: str = Form(..., pattern="^(front|side|back|full)$"),
    photo: Optional[UploadFile] = File(None),
    photo_url: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    session: AsyncSession = Depends(get_db),
):
    """Upload and analyze body scan photo."""
    user_id = get_current_user_id(request)
    
    # Get photo data
    if photo:
        content = await photo.read()
        photo_data = f"data:image/jpeg;base64,{content.hex()}"
    elif photo_url:
        photo_data = photo_url
    else:
        raise HTTPException(status_code=400, detail="Photo or photo_url required")
    
    try:
        service = BodyScanService()
        scan = await service.process_body_scan(
            session=session,
            user_id=user_id,
            scan_type=scan_type,
            photo_data=photo_data,
            notes=notes,
        )
        
        return BodyScanResponse.from_orm(scan)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scan/{scan_id}", response_model=BodyScanResponse)
async def get_body_scan(
    scan_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get body scan by ID."""
    user_id = get_current_user_id(request)
    
    scan = await BodyScanRepository.get_by_id(session, scan_id)
    if not scan or scan.user_id != user_id:
        raise HTTPException(status_code=404, detail="Body scan not found")
    
    return BodyScanResponse.from_orm(scan)


@router.get("/scans", response_model=dict)
async def list_body_scans(
    request: Request,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List user's body scans."""
    user_id = get_current_user_id(request)
    
    scans, total = await BodyScanRepository.get_by_user(
        session, user_id, limit=limit, offset=offset
    )
    
    return {
        "scans": [BodyScanResponse.from_orm(s) for s in scans],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


# ========================================
# Body Metrics Endpoints
# ========================================

@router.post("/metrics", response_model=BodyMetricResponse)
async def record_body_metrics(
    request: Request,
    metrics_data: BodyMetricCreate,
    session: AsyncSession = Depends(get_db),
):
    """Record manual body measurements."""
    user_id = get_current_user_id(request)
    
    try:
        metric = await BodyMetricService.record_manual_metrics(
            session=session,
            user_id=user_id,
            metrics_data=metrics_data.dict(exclude_unset=True),
        )
        
        return BodyMetricResponse.from_orm(metric)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics", response_model=BodyMetricListResponse)
async def get_body_metrics(
    request: Request,
    days: int = 90,
    limit: int = 100,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """Get user's body metrics history."""
    user_id = get_current_user_id(request)
    
    metrics, total = await BodyMetricService.get_metrics_history(
        session=session,
        user_id=user_id,
        days=days,
        limit=limit,
        offset=offset,
    )
    
    return BodyMetricListResponse(
        metrics=[BodyMetricResponse.from_orm(m) for m in metrics],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/metrics/latest", response_model=Optional[BodyMetricResponse])
async def get_latest_body_metric(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get latest body metric."""
    user_id = get_current_user_id(request)
    
    metric = await BodyMetricRepository.get_latest(session, user_id)
    if not metric:
        return None
    
    return BodyMetricResponse.from_orm(metric)


# ========================================
# Progress Tracking
# ========================================

@router.get("/progress", response_model=ProgressComparison)
async def get_progress(
    request: Request,
    start_date: date,
    end_date: date,
    session: AsyncSession = Depends(get_db),
):
    """Calculate body composition progress between two dates."""
    user_id = get_current_user_id(request)
    
    if start_date >= end_date:
        raise HTTPException(status_code=400, detail="start_date must be before end_date")
    
    try:
        progress = await BodyMetricService.calculate_progress(
            session=session,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
        )
        
        return ProgressComparison(**progress)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# Body Goals
# ========================================

@router.post("/goals", response_model=BodyGoalResponse)
async def create_body_goal(
    request: Request,
    goal_data: BodyGoalCreate,
    session: AsyncSession = Depends(get_db),
):
    """Create new body composition goal."""
    user_id = get_current_user_id(request)
    
    try:
        goal = await BodyGoalService.create_goal(
            session=session,
            user_id=user_id,
            goal_data=goal_data.dict(exclude_unset=True),
        )
        
        return BodyGoalResponse.from_orm(goal)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/goals/active", response_model=Optional[BodyGoalResponse])
async def get_active_goal(
    request: Request,
    session: AsyncSession = Depends(get_db),
):
    """Get user's active body goal."""
    user_id = get_current_user_id(request)
    
    goal = await BodyGoalService.get_active_goal(session, user_id)
    if not goal:
        return None
    
    return BodyGoalResponse.from_orm(goal)


@router.get("/goals", response_model=dict)
async def list_body_goals(
    request: Request,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List user's body goals."""
    user_id = get_current_user_id(request)
    
    goals, total = await BodyGoalRepository.get_by_user(
        session, user_id, limit=limit, offset=offset
    )
    
    return {
        "goals": [BodyGoalResponse.from_orm(g) for g in goals],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
