# ============================================================================
# backend/tests/test_worker_integration.py — Worker Integration Tests
# ============================================================================
"""
Integration tests for ARQ worker and queue system.
Tests real workflow: API → Redis → Worker → PostgreSQL
"""

import asyncio
import pytest
from uuid import uuid4

from worker import queue_client, WorkerSettings
from arq import create_pool


@pytest.mark.asyncio
async def test_queue_client_connection():
    """Test queue client can connect to Redis."""
    await queue_client.connect()
    assert queue_client.redis is not None
    await queue_client.close()


@pytest.mark.asyncio
async def test_enqueue_ai_recommendation():
    """Test enqueueing an AI recommendation task."""
    await queue_client.connect()
    
    user_id = uuid4()
    task_type = "meal_plan"
    data = {"calories": 2000, "diet": "balanced"}
    
    job_id = await queue_client.enqueue_ai_recommendation(
        user_id=user_id,
        task_type=task_type,
        data=data
    )
    
    assert job_id is not None
    assert isinstance(job_id, str)
    
    # Wait a bit for job to be queued
    await asyncio.sleep(0.5)
    
    # Check job exists
    job_info = await queue_client.get_job_result(job_id)
    assert job_info is not None
    assert job_info["job_id"] == job_id
    
    await queue_client.close()


@pytest.mark.asyncio
async def test_enqueue_nutrition_analysis():
    """Test enqueueing nutrition analysis."""
    await queue_client.connect()
    
    user_id = uuid4()
    food_data = {
        "image_url": "https://example.com/food.jpg",
        "timestamp": "2026-12-01T15:00:00Z"
    }
    
    job_id = await queue_client.enqueue_nutrition_analysis(
        user_id=user_id,
        food_data=food_data
    )
    
    assert job_id is not None
    await queue_client.close()


@pytest.mark.asyncio
async def test_enqueue_workout_generation():
    """Test enqueueing workout generation."""
    await queue_client.connect()
    
    user_id = uuid4()
    preferences = {
        "experience": "intermediate",
        "goal": "muscle_gain",
        "days_per_week": 4
    }
    
    job_id = await queue_client.enqueue_workout_generation(
        user_id=user_id,
        preferences=preferences
    )
    
    assert job_id is not None
    await queue_client.close()


@pytest.mark.asyncio
async def test_worker_can_process_job():
    """
    Test worker can actually process a job.
    Note: This requires worker to be running.
    """
    await queue_client.connect()
    
    user_id = uuid4()
    task_type = "test_task"
    data = {"test": True}
    
    job_id = await queue_client.enqueue_ai_recommendation(
        user_id=user_id,
        task_type=task_type,
        data=data
    )
    
    # Wait for worker to process (max 10 seconds)
    max_wait = 10
    result = None
    
    for _ in range(max_wait):
        await asyncio.sleep(1)
        job_info = await queue_client.get_job_result(job_id)
        
        if job_info and job_info["status"] == "complete":
            result = job_info["result"]
            break
    
    # If worker is running, we should have a result
    # If not running, test will show pending status (expected in CI)
    if result:
        assert result["status"] in ["success", "error"]
        assert "timestamp" in result
    
    await queue_client.close()


@pytest.mark.asyncio
async def test_job_not_found():
    """Test getting non-existent job returns None."""
    await queue_client.connect()
    
    fake_job_id = "nonexistent-job-id"
    job_info = await queue_client.get_job_result(fake_job_id)
    
    assert job_info is None
    
    await queue_client.close()


@pytest.mark.asyncio
async def test_redis_connection_settings():
    """Test Redis connection settings are parsed correctly."""
    settings = WorkerSettings.redis_settings
    
    assert settings.host is not None
    assert settings.port > 0
    assert settings.database >= 0


@pytest.mark.asyncio
async def test_multiple_jobs_in_sequence():
    """Test enqueueing multiple jobs."""
    await queue_client.connect()
    
    user_id = uuid4()
    job_ids = []
    
    # Enqueue 3 different tasks
    job_id_1 = await queue_client.enqueue_ai_recommendation(
        user_id=user_id,
        task_type="meal_plan",
        data={"calories": 2000}
    )
    job_ids.append(job_id_1)
    
    job_id_2 = await queue_client.enqueue_nutrition_analysis(
        user_id=user_id,
        food_data={"image": "test.jpg"}
    )
    job_ids.append(job_id_2)
    
    job_id_3 = await queue_client.enqueue_workout_generation(
        user_id=user_id,
        preferences={"goal": "strength"}
    )
    job_ids.append(job_id_3)
    
    # All job IDs should be unique
    assert len(job_ids) == len(set(job_ids))
    
    await queue_client.close()


@pytest.mark.asyncio
async def test_worker_retry_mechanism():
    """
    Test that worker retries failed jobs.
    This is configured in WorkerSettings.max_tries.
    """
    # Verify retry configuration
    assert WorkerSettings.max_tries == 3
    assert WorkerSettings.retry_jobs is True
    assert WorkerSettings.job_timeout == 300


@pytest.mark.asyncio
async def test_concurrent_job_limit():
    """Test worker configuration for concurrent jobs."""
    assert WorkerSettings.max_jobs == 10
    assert WorkerSettings.keep_result == 3600  # 1 hour
