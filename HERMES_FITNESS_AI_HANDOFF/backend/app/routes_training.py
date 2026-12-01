# ============================================================================
# backend/app/routes_training.py — Training & Recovery API Endpoints
# ============================================================================
"""API endpoints for workout tracking, recovery, and training plans."""

from datetime import datetime, date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.schemas_training import (
    WorkoutCreate, WorkoutResponse, WorkoutListResponse,
    RecoveryLogCreate, RecoveryLogResponse, RecoveryListResponse,
    TrainingPlanCreate, TrainingPlanResponse, TrainingPlanListResponse,
    RecommendationRequest, WorkoutRecommendation, RecoveryRecommendation, PlanRecommendation
)
from backend.services_training import (
    WorkoutService, RecoveryService, TrainingPlanService
)
from backend.ai_recommendations import AIRecommendationService

router = APIRouter(prefix="/api/v1/training", tags=["training"])


def get_current_user_id(request: Request) -> UUID:
    """Get authenticated user ID from request state."""
    user_id_str = getattr(request.state, "user_id", None)
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        return UUID(user_id_str)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid user ID")


# ========================================
# Workout Endpoints
# ========================================

@router.post("/workout", response_model=WorkoutResponse)
async def create_workout(
    request: Request,
    workout_data: WorkoutCreate,
    session: AsyncSession = Depends(get_db),
):
    """Create workout entry with exercises."""
    user_id = get_current_user_id(request)
    try:
        workout = await WorkoutService.create_workout(session, user_id, workout_data)
        await session.commit()
        return workout
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/workouts", response_model=WorkoutListResponse)
async def list_workouts(
    request: Request,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List user's workouts."""
    user_id = get_current_user_id(request)
    try:
        return await WorkoutService.list_workouts(session, user_id, date_from, date_to, limit, offset)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/workout/{workout_id}")
async def delete_workout(
    request: Request,
    workout_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Delete (soft) workout."""
    user_id = get_current_user_id(request)
    try:
        await WorkoutService.delete_workout(session, UUID(workout_id))
        await session.commit()
        return {"status": "deleted"}
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/workouts/stats/weekly")
async def get_weekly_stats(
    request: Request,
    target_date: Optional[date] = None,
    session: AsyncSession = Depends(get_db),
):
    """Get weekly workout statistics."""
    user_id = get_current_user_id(request)
    try:
        return await WorkoutService.get_weekly_stats(session, user_id, target_date)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# Recovery Endpoints
# ========================================

@router.post("/recovery", response_model=RecoveryLogResponse)
async def log_recovery(
    request: Request,
    recovery_data: RecoveryLogCreate,
    session: AsyncSession = Depends(get_db),
):
    """Log recovery metrics."""
    user_id = get_current_user_id(request)
    try:
        recovery = await RecoveryService.log_recovery(session, user_id, recovery_data)
        await session.commit()
        return recovery
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/recovery", response_model=RecoveryListResponse)
async def list_recovery_logs(
    request: Request,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List recovery logs."""
    user_id = get_current_user_id(request)
    try:
        return await RecoveryService.list_recovery_logs(session, user_id, date_from, date_to, limit, offset)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/recovery/score")
async def get_recovery_score(
    request: Request,
    target_date: Optional[date] = None,
    session: AsyncSession = Depends(get_db),
):
    """Get recovery score (0-100)."""
    user_id = get_current_user_id(request)
    try:
        score = await RecoveryService.get_recovery_score(session, user_id, target_date)
        return {"score": score, "timestamp": datetime.utcnow()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# Training Plan Endpoints
# ========================================

@router.post("/plan", response_model=TrainingPlanResponse)
async def create_plan(
    request: Request,
    plan_data: TrainingPlanCreate,
    session: AsyncSession = Depends(get_db),
):
    """Create custom training plan."""
    user_id = get_current_user_id(request)
    try:
        plan = await TrainingPlanService.create_plan(session, user_id, plan_data)
        await session.commit()
        return plan
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/plan/{plan_id}/activate")
async def activate_plan(
    request: Request,
    plan_id: str,
    session: AsyncSession = Depends(get_db),
):
    """Activate training plan."""
    user_id = get_current_user_id(request)
    try:
        plan = await TrainingPlanService.activate_plan(session, UUID(plan_id), user_id)
        await session.commit()
        return plan
    except Exception as e:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/plans", response_model=TrainingPlanListResponse)
async def list_user_plans(
    request: Request,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List user's training plans."""
    user_id = get_current_user_id(request)
    try:
        return await TrainingPlanService.list_user_plans(session, user_id, limit, offset)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/plans/prebuilt", response_model=TrainingPlanListResponse)
async def list_prebuilt_plans(
    plan_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_db),
):
    """List pre-built training plans."""
    try:
        return await TrainingPlanService.list_prebuilt_plans(session, plan_type, limit, offset)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ========================================
# AI Recommendations Endpoints
# ========================================

@router.post("/recommendations/workout", response_model=WorkoutRecommendation)
async def get_workout_recommendation(
    request: Request,
    req: RecommendationRequest,
    session: AsyncSession = Depends(get_db),
):
    """Get AI-powered workout recommendation."""
    user_id = get_current_user_id(request)
    try:
        recommendation = await AIRecommendationService.get_workout_recommendation(
            session, user_id, req
        )
        return recommendation
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/recommendations/recovery", response_model=RecoveryRecommendation)
async def get_recovery_recommendation(
    request: Request,
    req: RecommendationRequest,
    session: AsyncSession = Depends(get_db),
):
    """Get AI-powered recovery recommendation."""
    user_id = get_current_user_id(request)
    try:
        recommendation = await AIRecommendationService.get_recovery_recommendation(
            session, user_id, req
        )
        return recommendation
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/recommendations/plan", response_model=PlanRecommendation)
async def get_plan_recommendation(
    request: Request,
    req: RecommendationRequest,
    session: AsyncSession = Depends(get_db),
):
    """Get AI-powered training plan recommendation."""
    user_id = get_current_user_id(request)
    try:
        recommendation = await AIRecommendationService.get_plan_recommendation(
            session, user_id, req
        )
        return recommendation
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
