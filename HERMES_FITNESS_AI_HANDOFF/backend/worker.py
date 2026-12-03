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
            
            # Real OmniRoute AI call
            from external.omniroute_client import OmniRouteTextClient, OmniRouteStatus
            client = OmniRouteTextClient()
            try:
                messages = [{"role": "user", "content": f"Process {task_type}: {data}"}]
                ai_result = await client.chat(messages)
            finally:
                await client.close()

            if ai_result.get("status") == OmniRouteStatus.BLOCKED:
                result = {
                    "status": "blocked",
                    "task_type": task_type,
                    "user_id": user_id,
                    "error": "OMNIROUTE_API_KEY not configured",
                    "timestamp": datetime.utcnow().isoformat()
                }
            elif ai_result.get("status") != OmniRouteStatus.SUCCESS:
                result = {
                    "status": "error",
                    "task_type": task_type,
                    "user_id": user_id,
                    "error": ai_result.get("error", "OmniRoute unavailable"),
                    "timestamp": datetime.utcnow().isoformat()
                }
            else:
                result = {
                    "status": "success",
                    "task_type": task_type,
                    "user_id": user_id,
                    "data": {
                        "processed": True,
                        "input": data,
                        "output": ai_result.get("response", ""),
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
        # Real OmniRoute vision call if image bytes available
        image_b64 = food_data.get("image_b64")
        if image_b64:
            import base64
            from external.omniroute_client import OmniRouteVisionClient, OmniRouteStatus
            client = OmniRouteVisionClient()
            try:
                image_bytes = base64.b64decode(image_b64)
                ai_result = await client.analyze_food_image(image_bytes)
            finally:
                await client.close()

            if ai_result.get("status") == OmniRouteStatus.SUCCESS:
                return {
                    "status": "success",
                    "task_type": "nutrition_analysis",
                    "user_id": user_id,
                    "data": {
                        "detected_foods": [i["name"] for i in ai_result.get("detected_items", [])],
                        "estimated_calories": ai_result.get("total_calories", 0),
                        "macros": {
                            "protein": ai_result.get("total_protein", 0),
                            "carbs": ai_result.get("total_carbs", 0),
                            "fat": ai_result.get("total_fats", 0),
                        },
                        "confidence": ai_result.get("confidence_level", "low"),
                        "detected_items": ai_result.get("detected_items", []),
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }
            else:
                return {
                    "status": ai_result.get("status", "error"),
                    "task_type": "nutrition_analysis",
                    "user_id": user_id,
                    "error": ai_result.get("error", "Vision model unavailable"),
                    "timestamp": datetime.utcnow().isoformat()
                }

        # No image — text-based analysis
        return {
            "status": "blocked",
            "task_type": "nutrition_analysis",
            "user_id": user_id,
            "error": "No image data provided for vision analysis",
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
            
            # Real OmniRoute workout generation
            from external.omniroute_client import OmniRouteTextClient, OmniRouteStatus
            client = OmniRouteTextClient()
            try:
                user_profile = {
                    "weight_kg": getattr(user, "weight_kg", 70),
                    "fitness_goal": preferences.get("goal", "general_fitness"),
                    "fitness_level": preferences.get("level", "beginner"),
                    "available_equipment": preferences.get("equipment", ["bodyweight"]),
                }
                ai_result = await client.generate_workout(user_profile)
            finally:
                await client.close()

            if ai_result.get("status") == OmniRouteStatus.BLOCKED:
                return {
                    "status": "blocked",
                    "task_type": "workout_generation",
                    "user_id": user_id,
                    "error": "OMNIROUTE_API_KEY not configured",
                    "timestamp": datetime.utcnow().isoformat()
                }
            elif ai_result.get("status") != OmniRouteStatus.SUCCESS:
                return {
                    "status": "error",
                    "task_type": "workout_generation",
                    "user_id": user_id,
                    "error": ai_result.get("error", "OmniRoute unavailable"),
                    "timestamp": datetime.utcnow().isoformat()
                }

            return {
                "status": "success",
                "task_type": "workout_generation",
                "user_id": user_id,
                "data": ai_result.get("workout_plan", {}),
                "timestamp": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Error generating workout: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


async def analyze_food_image_job(
    ctx: dict,
    image_bytes: bytes,
    user_id: str,
    meal_type: str = "other"
) -> dict[str, Any]:
    """
    Analyze food image and save FoodLog entry.
    
    Args:
        ctx: ARQ context
        image_bytes: Food image binary data
        user_id: User UUID as string
        meal_type: Type of meal
    
    Returns:
        Result with FoodEntry ID
    """
    logger.info(f"Analyzing food image for user {user_id}")
    
    try:
        from datetime import datetime
        from models import FoodEntry, FoodEntryItem, Food, FoodNutrient
        
        async with SessionLocal() as session:
            # Verify user exists
            user = await UserRepository.get_by_id(session, UUID(user_id))
            if not user:
                return {
                    "status": "error",
                    "error": "User not found",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Real OmniRoute vision call
            from external.omniroute_client import OmniRouteVisionClient, OmniRouteStatus
            vision_client = OmniRouteVisionClient()
            try:
                ai_result = await vision_client.analyze_food_image(image_bytes)
            finally:
                await vision_client.close()

            if ai_result.get("status") == OmniRouteStatus.BLOCKED:
                return {
                    "status": "blocked",
                    "error": "OMNIROUTE_API_KEY not configured — food vision unavailable",
                    "timestamp": datetime.utcnow().isoformat()
                }
            if ai_result.get("status") != OmniRouteStatus.SUCCESS:
                return {
                    "status": "error",
                    "error": ai_result.get("error", "Vision model failed"),
                    "timestamp": datetime.utcnow().isoformat()
                }

            detected_foods_ai = ai_result.get("detected_items", [])

            # Create FoodEntry
            entry = FoodEntry(
                user_id=UUID(user_id),
                eaten_at=datetime.utcnow(),
                meal_type=meal_type,
                source_type="food_vision",
                notes="Analyzed by AI"
            )
            session.add(entry)
            await session.flush()
            
            # Use AI-detected items (name + estimated portion)
            detected_foods = [
                {"name": item.get("name", "Unknown"), "portion": 100, "unit": "g"}
                for item in detected_foods_ai
            ] or [{"name": "Unknown food", "portion": 100, "unit": "g"}]
            
            for food_data in detected_foods:
                # Find or create food
                from sqlalchemy import select
                result = await session.execute(
                    select(Food).where(Food.canonical_name == food_data["name"]).limit(1)
                )
                food = result.scalar_one_or_none()
                
                if not food:
                    food = Food(
                        canonical_name=food_data["name"],
                        source="ai_estimate"
                    )
                    session.add(food)
                    await session.flush()
                
                # Create entry item
                item = FoodEntryItem(
                    food_entry_id=entry.id,
                    food_id=food.id,
                    portion_value=food_data["portion"],
                    portion_unit=food_data["unit"],
                    source_type="food_vision",
                    ai_confidence="medium"
                )
                session.add(item)
            
            await session.commit()
            
            logger.info(f"Created food entry {entry.id} for user {user_id}")
            
            return {
                "status": "success",
                "entry_id": str(entry.id),
                "meal_type": meal_type,
                "items_count": len(detected_foods),
                "timestamp": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Error analyzing food image: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


async def generate_weekly_report_job(
    ctx: dict,
    user_id: str
) -> dict[str, Any]:
    """
    Generate weekly report and send notification.
    
    Args:
        ctx: ARQ context
        user_id: User UUID as string
    
    Returns:
        Report summary
    """
    logger.info(f"Generating weekly report for user {user_id}")
    
    try:
        from datetime import datetime, timedelta
        from repositories import FoodEntryRepository, WeightEntryRepository
        
        async with SessionLocal() as session:
            user = await UserRepository.get_by_id(session, UUID(user_id))
            if not user:
                return {
                    "status": "error",
                    "error": "User not found",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Get data for last 7 days
            date_to = datetime.utcnow()
            date_from = date_to - timedelta(days=7)
            
            entries, total = await FoodEntryRepository.list_by_user_date(
                session, UUID(user_id), date_from, date_to
            )
            
            weight_entries, _ = await WeightEntryRepository.list_by_user_date(
                session, UUID(user_id), date_from, date_to
            )
            
            # Calculate statistics
            report = {
                "status": "success",
                "user_id": user_id,
                "period": {
                    "from": date_from.isoformat(),
                    "to": date_to.isoformat()
                },
                "food_logs": total,
                "weight_entries": len(weight_entries),
                "summary": f"You logged {total} meals this week!",
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # TODO: Send notification via Telegram/email
            logger.info(f"Weekly report generated for user {user_id}: {total} meals")
            
            return report
            
    except Exception as e:
        logger.error(f"Error generating weekly report: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


async def process_body_scan_job(
    ctx: dict,
    scan_id: str,
    user_id: str
) -> dict[str, Any]:
    """
    Process body scan and save results.
    
    Args:
        ctx: ARQ context
        scan_id: Body scan UUID as string
        user_id: User UUID as string
    
    Returns:
        Processing result
    """
    logger.info(f"Processing body scan {scan_id} for user {user_id}")
    
    try:
        from datetime import datetime
        
        async with SessionLocal() as session:
            user = await UserRepository.get_by_id(session, UUID(user_id))
            if not user:
                return {
                    "status": "error",
                    "error": "User not found",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Real OmniRoute body scan analysis (text-based estimation)
            from external.omniroute_client import OmniRouteTextClient, OmniRouteStatus
            client = OmniRouteTextClient()
            try:
                messages = [{"role": "user", "content": f"Analyze body scan {scan_id} for user {user_id}. Return JSON with body_fat_percentage and muscle_mass_kg estimates."}]
                ai_result = await client.chat(messages)
            finally:
                await client.close()

            result = {
                "status": "success" if ai_result.get("status") == OmniRouteStatus.SUCCESS else ai_result.get("status", "error"),
                "scan_id": scan_id,
                "user_id": user_id,
                "measurements": {
                    "ai_analysis": ai_result.get("response", ""),
                    "confidence": "ai_estimate",
                    "note": "AI estimate — not a medical measurement",
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Processed body scan {scan_id}")
            return result
            
    except Exception as e:
        logger.error(f"Error processing body scan: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


async def cleanup_old_media_job(ctx: dict) -> dict[str, Any]:
    """
    Cleanup old media files based on retention policy.
    
    Args:
        ctx: ARQ context
    
    Returns:
        Cleanup statistics
    """
    logger.info("Starting media cleanup job")
    
    try:
        from datetime import datetime, timedelta
        import os
        
        # Get retention period from settings (default 365 days)
        retention_days = int(os.getenv("MEDIA_RETENTION_DAYS", "365"))
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        # Real cleanup: scan media directory for old files
        import pathlib
        media_root = pathlib.Path(os.getenv("MEDIA_ROOT", "/app/data/media"))
        files_deleted = 0
        bytes_freed = 0
        if media_root.exists():
            for f in media_root.rglob("*"):
                if f.is_file():
                    mtime = datetime.fromtimestamp(f.stat().st_mtime)
                    if mtime < cutoff_date:
                        size = f.stat().st_size
                        f.unlink()
                        files_deleted += 1
                        bytes_freed += size

        result = {
            "status": "success",
            "files_deleted": files_deleted,
            "bytes_freed": bytes_freed,
            "cutoff_date": cutoff_date.isoformat(),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Media cleanup completed: {result['files_deleted']} files deleted")
        return result
        
    except Exception as e:
        logger.error(f"Error in media cleanup: {e}", exc_info=True)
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
    logger.info("Registered background tasks:")
    logger.info("  - analyze_food_image")
    logger.info("  - generate_weekly_report")
    logger.info("  - process_body_scan")
    logger.info("  - cleanup_old_media")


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
        func(analyze_food_image_job, name="analyze_food_image", max_tries=2),
        func(generate_weekly_report_job, name="generate_weekly_report", max_tries=2),
        func(process_body_scan_job, name="process_body_scan", max_tries=2),
        func(cleanup_old_media_job, name="cleanup_old_media", max_tries=1),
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
