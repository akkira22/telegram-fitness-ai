# ============================================================================
# backend/worker.py — ARQ Worker for Background Tasks
# ============================================================================
"""
Async Redis Queue worker for processing AI tasks.
Runs independently from the FastAPI app.

Usage:
    arq worker.WorkerSettings
"""

import asyncio
import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from arq import create_pool
from arq.connections import RedisSettings, ArqRedis
from arq.worker import func
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from config import get_settings
from models import User
from repositories import UserRepository

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()

# Database setup for worker
engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    echo=False,
    pool_pre_ping=True,
)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# ============================================================================
# Worker Tasks
# ============================================================================

async def process_ai_recommendation(
    ctx: dict,
    user_id: str,
    task_type: str,
    data: dict[str, Any]
) -> dict[str, Any]:
    """
    Process AI recommendation task.
    
    Args:
        ctx: ARQ context with redis pool
        user_id: User UUID as string
        task_type: Type of AI task (meal_plan, workout_plan, nutrition_analysis)
        data: Task-specific data
    
    Returns:
        Result dict with status and data
    """
    logger.info(f"Processing AI task: {task_type} for user {user_id}")
    
    try:
        async with SessionLocal() as session:
            # Verify user exists
            user = await UserRepository.get_by_id(session, UUID(user_id))
            if not user:
                logger.error(f"User {user_id} not found")
                return {
                    "status": "error",
                    "error": "User not found",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Simulate AI processing (replace with actual OmniRoute call)
            await asyncio.sleep(2)  # Simulate API call
            
            result = {
                "status": "success",
                "task_type": task_type,
                "user_id": user_id,
                "data": {
                    "processed": True,
                    "input": data,
                    "output": f"AI result for {task_type}",
                    "model": "auto/best-fast",
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Successfully processed {task_type} for user {user_id}")
            return result
            
    except Exception as e:
        logger.error(f"Error processing AI task: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


async def process_nutrition_analysis(
    ctx: dict,
    user_id: str,
    food_data: dict[str, Any]
) -> dict[str, Any]:
    """
    Process nutrition analysis from food photo.
    
    Args:
        ctx: ARQ context
        user_id: User UUID as string
        food_data: Food photo and metadata
    
    Returns:
        Analysis result
    """
    logger.info(f"Processing nutrition analysis for user {user_id}")
    
    try:
        # Simulate vision model processing
        await asyncio.sleep(3)
        
        return {
            "status": "success",
            "task_type": "nutrition_analysis",
            "user_id": user_id,
            "data": {
                "detected_foods": ["chicken breast", "rice", "broccoli"],
                "estimated_calories": 450,
                "macros": {"protein": 45, "carbs": 40, "fat": 10}
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in nutrition analysis: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


async def process_workout_generation(
    ctx: dict,
    user_id: str,
    preferences: dict[str, Any]
) -> dict[str, Any]:
    """
    Generate personalized workout plan.
    
    Args:
        ctx: ARQ context
        user_id: User UUID as string
        preferences: Workout preferences and constraints
    
    Returns:
        Workout plan
    """
    logger.info(f"Generating workout plan for user {user_id}")
    
    try:
        async with SessionLocal() as session:
            user = await UserRepository.get_by_id(session, UUID(user_id))
            if not user:
                return {
                    "status": "error",
                    "error": "User not found",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Simulate AI workout generation
            await asyncio.sleep(2)
            
            return {
                "status": "success",
                "task_type": "workout_generation",
                "user_id": user_id,
                "data": {
                    "plan": "5-day split program",
                    "exercises": ["Bench Press", "Squats", "Deadlift"],
                    "duration_weeks": 8
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Error generating workout: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


async def startup(ctx: dict) -> None:
    """Worker startup hook."""
    logger.info("ARQ Worker starting up...")
    logger.info(f"Redis URL: {settings.REDIS_URL}")
    logger.info(f"Database URL: {settings.DATABASE_URL.split('@')[1] if '@' in settings.DATABASE_URL else 'local'}")


async def shutdown(ctx: dict) -> None:
    """Worker shutdown hook."""
    logger.info("ARQ Worker shutting down...")
    await engine.dispose()


# ============================================================================
# Worker Settings
# ============================================================================

class WorkerSettings:
    """ARQ worker configuration."""
    
    # Parse Redis URL
    redis_url_parts = settings.REDIS_URL.replace("redis://", "").split(":")
    redis_host = redis_url_parts[0] if len(redis_url_parts) > 0 else "localhost"
    redis_port_db = redis_url_parts[1] if len(redis_url_parts) > 1 else "6379/0"
    redis_port = int(redis_port_db.split("/")[0])
    redis_db = int(redis_port_db.split("/")[1]) if "/" in redis_port_db else 0
    
    redis_settings = RedisSettings(
        host=redis_host,
        port=redis_port,
        database=redis_db,
    )
    
    # Task functions
    functions = [
        func(process_ai_recommendation, name="ai_recommendation", max_tries=3),
        func(process_nutrition_analysis, name="nutrition_analysis", max_tries=3),
        func(process_workout_generation, name="workout_generation", max_tries=3),
    ]
    
    # Worker configuration
    max_jobs = 10  # Concurrent jobs
    job_timeout = 300  # 5 minutes per job
    keep_result = 3600  # Keep results for 1 hour
    
    # Health check interval
    health_check_interval = 60
    
    # Hooks
    on_startup = startup
    on_shutdown = shutdown
    
    # Retry configuration
    max_tries = 3
    retry_jobs = True


# ============================================================================
# Queue Client for FastAPI
# ============================================================================

class QueueClient:
    """
    Redis queue client for enqueueing tasks from FastAPI.
    """
    
    def __init__(self):
        self.redis: ArqRedis | None = None
    
    async def connect(self) -> None:
        """Initialize Redis connection pool."""
        if self.redis is None:
            self.redis = await create_pool(WorkerSettings.redis_settings)
            logger.info("Queue client connected to Redis")
    
    async def close(self) -> None:
        """Close Redis connection."""
        if self.redis:
            await self.redis.close(close_connection_pool=True)
            self.redis = None
            logger.info("Queue client disconnected")
    
    async def enqueue_ai_recommendation(
        self,
        user_id: UUID,
        task_type: str,
        data: dict[str, Any]
    ) -> str:
        """
        Enqueue AI recommendation task.
        
        Returns:
            Job ID
        """
        if not self.redis:
            await self.connect()
        
        job = await self.redis.enqueue_job(
            "ai_recommendation",
            str(user_id),
            task_type,
            data
        )
        logger.info(f"Enqueued job {job.job_id} for user {user_id}")
        return job.job_id
    
    async def enqueue_nutrition_analysis(
        self,
        user_id: UUID,
        food_data: dict[str, Any]
    ) -> str:
        """Enqueue nutrition analysis task."""
        if not self.redis:
            await self.connect()
        
        job = await self.redis.enqueue_job(
            "nutrition_analysis",
            str(user_id),
            food_data
        )
        logger.info(f"Enqueued nutrition analysis {job.job_id}")
        return job.job_id
    
    async def enqueue_workout_generation(
        self,
        user_id: UUID,
        preferences: dict[str, Any]
    ) -> str:
        """Enqueue workout generation task."""
        if not self.redis:
            await self.connect()
        
        job = await self.redis.enqueue_job(
            "workout_generation",
            str(user_id),
            preferences
        )
        logger.info(f"Enqueued workout generation {job.job_id}")
        return job.job_id
    
    async def get_job_result(self, job_id: str) -> dict[str, Any] | None:
        """
        Get job result by ID.
        
        Returns:
            Job result or None if not found/incomplete
        """
        if not self.redis:
            await self.connect()
        
        job = await self.redis.get_job(job_id)
        if not job:
            return None
        
        result = await job.result()
        status = await job.status()
        
        return {
            "job_id": job_id,
            "status": status,
            "result": result,
        }


# Global queue client instance
queue_client = QueueClient()
