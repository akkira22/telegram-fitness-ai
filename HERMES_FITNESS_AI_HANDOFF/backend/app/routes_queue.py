# ============================================================================
# backend/app/routes_queue.py — Queue Management Endpoints
# ============================================================================
"""API endpoints for enqueueing and monitoring background tasks."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from uuid import UUID
from typing import Any

from worker import queue_client
from main import get_current_user
from models import User

router = APIRouter(prefix="/api/v1/queue", tags=["queue"])


# ============================================================================
# Request/Response Models
# ============================================================================

class EnqueueAITaskRequest(BaseModel):
    """Request to enqueue an AI task."""
    task_type: str = Field(description="meal_plan, workout_plan, nutrition_analysis")
    data: dict[str, Any] = Field(description="Task-specific data")


class EnqueueAITaskResponse(BaseModel):
    """Response with job ID."""
    job_id: str
    status: str = "queued"
    message: str


class JobStatusResponse(BaseModel):
    """Job status and result."""
    job_id: str
    status: str
    result: dict[str, Any] | None = None


# ============================================================================
# Endpoints
# ============================================================================

@router.post("/ai-task", response_model=EnqueueAITaskResponse)
async def enqueue_ai_task(
    request: EnqueueAITaskRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Enqueue an AI task for background processing.
    
    Supported task types:
    - meal_plan: Generate personalized meal plan
    - workout_plan: Generate workout program
    - nutrition_analysis: Analyze food from photo
    """
    try:
        job_id = await queue_client.enqueue_ai_recommendation(
            user_id=current_user.id,
            task_type=request.task_type,
            data=request.data
        )
        
        return EnqueueAITaskResponse(
            job_id=job_id,
            status="queued",
            message=f"Task {request.task_type} queued successfully"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to enqueue task: {str(e)}"
        )


@router.get("/job/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get status and result of a background job.
    
    Status values:
    - queued: Job is waiting in queue
    - in_progress: Job is being processed
    - complete: Job finished successfully
    - failed: Job failed with error
    """
    try:
        job_info = await queue_client.get_job_result(job_id)
        
        if not job_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )
        
        return JobStatusResponse(
            job_id=job_id,
            status=job_info["status"],
            result=job_info.get("result")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get job status: {str(e)}"
        )


@router.post("/nutrition-analysis", response_model=EnqueueAITaskResponse)
async def enqueue_nutrition_analysis(
    food_data: dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    Enqueue nutrition analysis from food photo.
    """
    try:
        job_id = await queue_client.enqueue_nutrition_analysis(
            user_id=current_user.id,
            food_data=food_data
        )
        
        return EnqueueAITaskResponse(
            job_id=job_id,
            status="queued",
            message="Nutrition analysis queued"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to enqueue analysis: {str(e)}"
        )


@router.post("/workout-generation", response_model=EnqueueAITaskResponse)
async def enqueue_workout_generation(
    preferences: dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    Enqueue workout plan generation.
    """
    try:
        job_id = await queue_client.enqueue_workout_generation(
            user_id=current_user.id,
            preferences=preferences
        )
        
        return EnqueueAITaskResponse(
            job_id=job_id,
            status="queued",
            message="Workout generation queued"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to enqueue generation: {str(e)}"
        )
