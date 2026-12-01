# ============================================================================
# backend/app/routes_ai.py — AI Assistant API Routes
# ============================================================================
"""AI-powered endpoints for chat assistant, meal plans, and workout generation."""

import logging
from typing import Optional, List, Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from database import get_db
from models import User
from services_ai import AIService
from external.omniroute_client import OmniRouteStatus

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


# ============================================================================
# Schemas
# ============================================================================

class FoodImageAnalysisResponse(BaseModel):
    """Response from food image analysis."""
    status: str
    detected_items: Optional[List[Dict[str, Any]]] = None
    total_calories: Optional[float] = None
    total_protein: Optional[float] = None
    total_carbs: Optional[float] = None
    total_fats: Optional[float] = None
    confidence_level: Optional[str] = None
    warnings: Optional[List[str]] = None
    error: Optional[str] = None


class ChatRequest(BaseModel):
    """AI assistant chat request."""
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_history: Optional[List[Dict[str, str]]] = None


class ChatResponse(BaseModel):
    """AI assistant chat response."""
    status: str
    response: Optional[str] = None
    error: Optional[str] = None


class WorkoutGenerationRequest(BaseModel):
    """Workout generation request."""
    workout_type: Optional[str] = None  # e.g., "upper_body", "cardio", "full_body"
    duration_minutes: Optional[int] = Field(None, ge=10, le=120)
    equipment_available: Optional[List[str]] = None


class WorkoutGenerationResponse(BaseModel):
    """Workout generation response."""
    status: str
    workout_plan: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class MealPlanRequest(BaseModel):
    """Meal plan generation request."""
    preferences: Optional[List[str]] = None  # e.g., ["vegetarian", "high_protein"]
    target_calories: Optional[int] = Field(None, ge=1000, le=5000)


class MealPlanResponse(BaseModel):
    """Meal plan generation response."""
    status: str
    meal_plan: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# ============================================================================
# Dependencies
# ============================================================================

async def get_current_user(request: Request, session: AsyncSession = Depends(get_db)) -> User:
    """Get authenticated user from request state."""
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    
    user = await session.get(User, UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


# ============================================================================
# Food Image Analysis Route
# ============================================================================

@router.post("/analyze-food-image", response_model=FoodImageAnalysisResponse)
async def analyze_food_image(
    image: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    """Analyze food image using AI vision model.
    
    Returns structured nutrition data with confidence scores.
    
    Status codes:
    - success: AI analysis completed
    - blocked: OMNIROUTE_API_KEY not configured
    - service_unavailable: OmniRoute service down
    - timeout: Request took too long
    """
    try:
        logger.info(f"Food image analysis for user {user.id}")
        
        # Read image data
        image_bytes = await image.read()
        
        # Validate image size (max 10MB)
        if len(image_bytes) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Image too large (max 10MB)"
            )
        
        # Call AI service
        result = await AIService.analyze_food_image(image_bytes)
        
        return FoodImageAnalysisResponse(**result)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Food image analysis failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image analysis failed"
        )


# ============================================================================
# AI Chat Assistant Route
# ============================================================================

@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(
    request: ChatRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Chat with AI nutrition and fitness assistant.
    
    The assistant provides:
    - Nutrition advice
    - Meal planning help
    - Calorie and macro guidance
    - Exercise recommendations
    
    User profile context is automatically included.
    """
    try:
        logger.info(f"AI chat for user {user.id}: {request.message[:50]}...")
        
        # Build user profile context
        user_profile = {
            "weight_kg": float(user.current_weight_kg) if user.current_weight_kg else None,
            "height_cm": float(user.height_cm) if user.height_cm else None,
            "age": user.age,
            "gender": user.gender,
            "fitness_goal": user.fitness_goal,
            "daily_calorie_target": float(user.daily_calorie_target) if user.daily_calorie_target else None,
        }
        
        # Call AI service
        result = await AIService.chat_assistant(
            user_message=request.message,
            user_profile=user_profile,
            conversation_history=request.conversation_history,
        )
        
        return ChatResponse(**result)
    
    except Exception as e:
        logger.error(f"AI chat failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Chat service failed"
        )


# ============================================================================
# Workout Generation Route
# ============================================================================

@router.post("/generate-workout", response_model=WorkoutGenerationResponse)
async def generate_workout(
    request: WorkoutGenerationRequest,
    user: User = Depends(get_current_user),
):
    """Generate personalized AI workout plan.
    
    Takes into account:
    - User fitness level and goals
    - Available equipment
    - Workout type preference
    - User physical stats
    
    Returns structured workout with exercises, sets, reps, and instructions.
    """
    try:
        logger.info(f"Workout generation for user {user.id}")
        
        # Build user profile
        user_profile = {
            "weight_kg": float(user.current_weight_kg) if user.current_weight_kg else 70,
            "height_cm": float(user.height_cm) if user.height_cm else 170,
            "age": user.age or 25,
            "gender": user.gender or "unknown",
            "fitness_goal": user.fitness_goal or "general_fitness",
            "fitness_level": user.fitness_level or "beginner",
            "available_equipment": request.equipment_available or ["bodyweight"],
        }
        
        if request.workout_type:
            user_profile["workout_type"] = request.workout_type
        if request.duration_minutes:
            user_profile["target_duration_minutes"] = request.duration_minutes
        
        # Call AI service
        result = await AIService.generate_workout_plan(user_profile)
        
        return WorkoutGenerationResponse(**result)
    
    except Exception as e:
        logger.error(f"Workout generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Workout generation failed"
        )


# ============================================================================
# Meal Plan Generation Route
# ============================================================================

@router.post("/generate-meal-plan", response_model=MealPlanResponse)
async def generate_meal_plan(
    request: MealPlanRequest,
    user: User = Depends(get_current_user),
):
    """Generate personalized AI meal plan.
    
    Takes into account:
    - Daily calorie target
    - Fitness goals
    - Dietary preferences and restrictions
    
    Returns full day meal plan with nutrition breakdown.
    """
    try:
        logger.info(f"Meal plan generation for user {user.id}")
        
        # Build user profile
        user_profile = {
            "daily_calorie_target": request.target_calories or float(user.daily_calorie_target) if user.daily_calorie_target else 2000,
            "fitness_goal": user.fitness_goal or "maintenance",
            "dietary_restrictions": user.dietary_restrictions or "none",
        }
        
        # Call AI service
        result = await AIService.suggest_meal_plan(
            user_profile=user_profile,
            meal_preferences=request.preferences,
        )
        
        return MealPlanResponse(**result)
    
    except Exception as e:
        logger.error(f"Meal plan generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Meal plan generation failed"
        )


# ============================================================================
# Health Check Route
# ============================================================================

@router.get("/health")
async def ai_health_check():
    """Check AI service availability.
    
    Returns API key status without exposing the key itself.
    """
    from config import get_settings
    settings = get_settings()
    
    has_api_key = bool(settings.OMNIROUTE_API_KEY)
    
    return {
        "service": "AI Assistant",
        "omniroute_configured": has_api_key,
        "omniroute_base_url": settings.OMNIROUTE_BASE_URL,
        "status": "ready" if has_api_key else "blocked",
        "message": "OmniRoute ready" if has_api_key else "OMNIROUTE_API_KEY not configured",
    }
