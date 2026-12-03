# ============================================================================
# backend/queue.py — Queue Management for Backend
# ============================================================================
"""
Queue client for enqueueing background jobs from FastAPI backend.
Provides high-level interface for job management.
"""

import logging
from typing import Any
from uuid import UUID

from arq import create_pool
from arq.connections import RedisSettings, ArqRedis

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class QueueManager:
    """
    Queue manager for enqueueing jobs and checking status.
    Singleton instance used across FastAPI app.
    """

    def __init__(self):
        self.redis: ArqRedis | None = None
        self._redis_settings = self._parse_redis_url()

    def _parse_redis_url(self) -> RedisSettings:
        """Parse Redis URL into RedisSettings."""
        redis_url_parts = settings.REDIS_URL.replace("redis://", "").split(":")
        redis_host = redis_url_parts[0] if len(redis_url_parts) > 0 else "localhost"
        redis_port_db = redis_url_parts[1] if len(redis_url_parts) > 1 else "6379/0"
        redis_port = int(redis_port_db.split("/")[0])
        redis_db = int(redis_port_db.split("/")[1]) if "/" in redis_port_db else 0

        return RedisSettings(
            host=redis_host,
            port=redis_port,
            database=redis_db,
        )

    async def connect(self) -> None:
        """Initialize Redis connection pool."""
        if self.redis is None:
            self.redis = await create_pool(self._redis_settings)
            logger.info("QueueManager connected to Redis")

    async def close(self) -> None:
        """Close Redis connection."""
        if self.redis:
            await self.redis.close(close_connection_pool=True)
            self.redis = None
            logger.info("QueueManager disconnected from Redis")

    async def enqueue_food_analysis(
        self,
        image_bytes: bytes,
        user_id: UUID,
        meal_type: str = "other",
    ) -> str:
        """
        Enqueue food image analysis job.

        Args:
            image_bytes: Food image binary data
            user_id: User UUID
            meal_type: Type of meal (breakfast, lunch, dinner, snack)

        Returns:
            Job ID
        """
        if not self.redis:
            await self.connect()

        job = await self.redis.enqueue_job(
            "analyze_food_image",
            image_bytes,
            str(user_id),
            meal_type,
        )
        logger.info(f"Enqueued food analysis job {job.job_id} for user {user_id}")
        return job.job_id

    async def enqueue_weekly_report(
        self,
        user_id: UUID,
    ) -> str:
        """
        Enqueue weekly report generation.

        Args:
            user_id: User UUID

        Returns:
            Job ID
        """
        if not self.redis:
            await self.connect()

        job = await self.redis.enqueue_job(
            "generate_weekly_report",
            str(user_id),
        )
        logger.info(f"Enqueued weekly report job {job.job_id} for user {user_id}")
        return job.job_id

    async def enqueue_body_scan_processing(
        self,
        scan_id: UUID,
        user_id: UUID,
    ) -> str:
        """
        Enqueue body scan processing.

        Args:
            scan_id: Body scan UUID
            user_id: User UUID

        Returns:
            Job ID
        """
        if not self.redis:
            await self.connect()

        job = await self.redis.enqueue_job(
            "process_body_scan",
            str(scan_id),
            str(user_id),
        )
        logger.info(f"Enqueued body scan job {job.job_id} for scan {scan_id}")
        return job.job_id

    async def enqueue_media_cleanup(self) -> str:
        """
        Enqueue media cleanup job (admin/cron).

        Returns:
            Job ID
        """
        if not self.redis:
            await self.connect()

        job = await self.redis.enqueue_job("cleanup_old_media")
        logger.info(f"Enqueued media cleanup job {job.job_id}")
        return job.job_id

    async def get_job_result(self, job_id: str) -> dict[str, Any] | None:
        """
        Get job result by ID.

        Returns:
            Job info dict with status and result, or None if not found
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

    async def get_job_status(self, job_id: str) -> str | None:
        """
        Get job status only (faster than get_job_result).

        Returns:
            Status string or None if not found
        """
        if not self.redis:
            await self.connect()

        job = await self.redis.get_job(job_id)
        if not job:
            return None

        return await job.status()


# Global queue manager instance
queue_manager = QueueManager()
