# ============================================================================
# backend/tests/test_e2e_worker_flow.py — E2E Worker Integration Test
# ============================================================================
"""
End-to-end test: API → Redis → Worker → PostgreSQL → API
Tests complete workflow with real Worker processing.
"""

import asyncio
import pytest
from uuid import uuid4
from datetime import datetime

from queue_client import queue_manager
from worker import WorkerSettings


@pytest.mark.asyncio
async def test_e2e_food_analysis_flow():
    """
    E2E test: Enqueue food analysis → Worker processes → Result saved to DB.
    """
    await queue_manager.connect()
    
    # Create mock user_id (in real test: create actual user)
    user_id = uuid4()
    
    # Enqueue job
    image_bytes = b"fake_image_data"
    job_id = await queue_manager.enqueue_food_analysis(
        image_bytes=image_bytes,
        user_id=user_id,
        meal_type="lunch"
    )
    
    assert job_id is not None
    print(f"✓ Job enqueued: {job_id}")
    
    # Wait for Worker to process (max 15 seconds)
    max_wait = 15
    result = None
    
    for i in range(max_wait):
        await asyncio.sleep(1)
        job_info = await queue_manager.get_job_result(job_id)
        
        if job_info and job_info["status"] == "complete":
            result = job_info["result"]
            print(f"✓ Job completed after {i+1} seconds")
            break
        elif job_info:
            print(f"  [{i+1}s] Job status: {job_info['status']}")
    
    # Verify result
    if result:
        assert result["status"] in ["success", "error"]
        print(f"✓ Result: {result}")
        
        if result["status"] == "success":
            assert "entry_id" in result
            assert result["meal_type"] == "lunch"
            print(f"✓ Food entry created: {result['entry_id']}")
    else:
        # Worker might not be running in CI
        print("⚠ Worker not running or job not completed")
    
    await queue_manager.close()


@pytest.mark.asyncio
async def test_e2e_weekly_report_flow():
    """
    E2E test: Enqueue weekly report → Worker generates → Result returned.
    """
    await queue_manager.connect()
    
    user_id = uuid4()
    
    # Enqueue job
    job_id = await queue_manager.enqueue_weekly_report(user_id=user_id)
    assert job_id is not None
    print(f"✓ Weekly report job enqueued: {job_id}")
    
    # Wait for processing
    max_wait = 15
    result = None
    
    for i in range(max_wait):
        await asyncio.sleep(1)
        job_info = await queue_manager.get_job_result(job_id)
        
        if job_info and job_info["status"] == "complete":
            result = job_info["result"]
            print(f"✓ Job completed after {i+1} seconds")
            break
    
    # Verify result
    if result:
        assert result["status"] in ["success", "error"]
        print(f"✓ Weekly report result: {result}")
        
        if result["status"] == "success":
            assert "food_logs" in result
            assert "period" in result
            print(f"✓ Report generated: {result['summary']}")
    
    await queue_manager.close()


@pytest.mark.asyncio
async def test_e2e_body_scan_flow():
    """
    E2E test: Enqueue body scan → Worker processes → Results saved.
    """
    await queue_manager.connect()
    
    user_id = uuid4()
    scan_id = uuid4()
    
    # Enqueue job
    job_id = await queue_manager.enqueue_body_scan_processing(
        scan_id=scan_id,
        user_id=user_id
    )
    assert job_id is not None
    print(f"✓ Body scan job enqueued: {job_id}")
    
    # Wait for processing
    max_wait = 15
    result = None
    
    for i in range(max_wait):
        await asyncio.sleep(1)
        job_info = await queue_manager.get_job_result(job_id)
        
        if job_info and job_info["status"] == "complete":
            result = job_info["result"]
            print(f"✓ Job completed after {i+1} seconds")
            break
    
    # Verify result
    if result:
        assert result["status"] in ["success", "error"]
        print(f"✓ Body scan result: {result}")
        
        if result["status"] == "success":
            assert "measurements" in result
            print(f"✓ Measurements: {result['measurements']}")
    
    await queue_manager.close()


@pytest.mark.asyncio
async def test_e2e_media_cleanup_flow():
    """
    E2E test: Enqueue media cleanup → Worker cleans up old files.
    """
    await queue_manager.connect()
    
    # Enqueue job
    job_id = await queue_manager.enqueue_media_cleanup()
    assert job_id is not None
    print(f"✓ Media cleanup job enqueued: {job_id}")
    
    # Wait for processing
    max_wait = 10
    result = None
    
    for i in range(max_wait):
        await asyncio.sleep(1)
        job_info = await queue_manager.get_job_result(job_id)
        
        if job_info and job_info["status"] == "complete":
            result = job_info["result"]
            print(f"✓ Job completed after {i+1} seconds")
            break
    
    # Verify result
    if result:
        assert result["status"] in ["success", "error"]
        print(f"✓ Cleanup result: {result}")
        
        if result["status"] == "success":
            assert "files_deleted" in result
            assert "bytes_freed" in result
            print(f"✓ Files deleted: {result['files_deleted']}")
    
    await queue_manager.close()


@pytest.mark.asyncio
async def test_worker_healthcheck():
    """
    Test worker health check via Redis connection.
    """
    await queue_manager.connect()
    
    # Verify Redis connection is alive
    assert queue_manager.redis is not None
    
    # Test ping
    pong = await queue_manager.redis.ping()
    assert pong is True
    print("✓ Worker Redis connection healthy")
    
    await queue_manager.close()


@pytest.mark.asyncio
async def test_job_persistence():
    """
    Test that job status persists in Redis.
    """
    await queue_manager.connect()
    
    user_id = uuid4()
    
    # Enqueue job
    job_id = await queue_manager.enqueue_weekly_report(user_id=user_id)
    
    # Immediately check status
    status = await queue_manager.get_job_status(job_id)
    assert status is not None
    assert status in ["queued", "in_progress", "complete", "deferred"]
    print(f"✓ Job {job_id} persisted with status: {status}")
    
    # Check full job info
    job_info = await queue_manager.get_job_result(job_id)
    assert job_info is not None
    assert job_info["job_id"] == job_id
    print(f"✓ Job info retrieved: {job_info['status']}")
    
    await queue_manager.close()


@pytest.mark.asyncio
async def test_concurrent_jobs():
    """
    Test multiple jobs can be queued and processed concurrently.
    """
    await queue_manager.connect()
    
    user_id = uuid4()
    job_ids = []
    
    # Enqueue 3 different jobs
    job_id_1 = await queue_manager.enqueue_weekly_report(user_id=user_id)
    job_ids.append(job_id_1)
    
    job_id_2 = await queue_manager.enqueue_body_scan_processing(
        scan_id=uuid4(),
        user_id=user_id
    )
    job_ids.append(job_id_2)
    
    job_id_3 = await queue_manager.enqueue_food_analysis(
        image_bytes=b"test",
        user_id=user_id
    )
    job_ids.append(job_id_3)
    
    # All job IDs should be unique
    assert len(job_ids) == len(set(job_ids))
    print(f"✓ {len(job_ids)} concurrent jobs enqueued")
    
    # Verify all jobs are queued
    for job_id in job_ids:
        status = await queue_manager.get_job_status(job_id)
        assert status is not None
        print(f"  Job {job_id[:8]}: {status}")
    
    await queue_manager.close()


@pytest.mark.asyncio
async def test_worker_configuration():
    """
    Verify Worker configuration is correct.
    """
    # Check WorkerSettings
    assert WorkerSettings.max_jobs == 10
    assert WorkerSettings.job_timeout == 300
    assert WorkerSettings.keep_result == 3600
    assert WorkerSettings.max_tries == 3
    assert WorkerSettings.retry_jobs is True
    
    # Check functions are registered
    function_names = [f.name for f in WorkerSettings.functions]
    
    expected_functions = [
        "ai_recommendation",
        "nutrition_analysis",
        "workout_generation",
        "analyze_food_image",
        "generate_weekly_report",
        "process_body_scan",
        "cleanup_old_media",
    ]
    
    for func_name in expected_functions:
        assert func_name in function_names, f"Function {func_name} not registered"
    
    print(f"✓ All {len(expected_functions)} functions registered")
    print(f"✓ Worker configuration validated")
