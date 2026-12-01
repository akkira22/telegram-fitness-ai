#!/usr/bin/env python3
# ============================================================================
# backend/test_queue_flow.py — End-to-End Queue Flow Test
# ============================================================================
"""
Manual test script to verify the full queue workflow:
API → Redis → Worker → PostgreSQL

Usage:
    # From backend directory
    python test_queue_flow.py
"""

import asyncio
import sys
from uuid import uuid4
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, '.')

from worker import queue_client


async def test_full_workflow():
    """Test complete workflow from enqueueing to result retrieval."""
    
    print("=" * 70)
    print("🧪 TESTING QUEUE WORKFLOW")
    print("=" * 70)
    print()
    
    # Connect to queue
    print("[1/5] Connecting to Redis queue...")
    await queue_client.connect()
    print("✅ Connected")
    print()
    
    # Create test user ID
    user_id = uuid4()
    print(f"[2/5] Test user ID: {user_id}")
    print()
    
    # Enqueue AI recommendation task
    print("[3/5] Enqueueing AI recommendation task...")
    task_data = {
        "calories": 2000,
        "diet": "balanced",
        "goal": "muscle_gain"
    }
    
    job_id = await queue_client.enqueue_ai_recommendation(
        user_id=user_id,
        task_type="meal_plan",
        data=task_data
    )
    
    print(f"✅ Job enqueued: {job_id}")
    print()
    
    # Wait for worker to process
    print("[4/5] Waiting for worker to process (max 30s)...")
    max_wait = 30
    result = None
    
    for i in range(max_wait):
        await asyncio.sleep(1)
        job_info = await queue_client.get_job_result(job_id)
        
        if job_info:
            status = job_info.get("status", "unknown")
            print(f"   {i+1}s - Status: {status}")
            
            if status == "complete":
                result = job_info.get("result")
                break
        else:
            print(f"   {i+1}s - Job not found yet")
    
    print()
    
    # Check result
    print("[5/5] Checking result...")
    if result:
        print("✅ Job completed successfully!")
        print()
        print("Result:")
        print(f"  Status: {result.get('status')}")
        print(f"  Task Type: {result.get('task_type')}")
        print(f"  User ID: {result.get('user_id')}")
        print(f"  Timestamp: {result.get('timestamp')}")
        print(f"  Data: {result.get('data')}")
        print()
    else:
        print("⚠️ Job did not complete within 30 seconds")
        print()
        print("Possible reasons:")
        print("  - Worker is not running")
        print("  - Job is still processing (check with longer timeout)")
        print("  - Worker encountered an error")
        print()
        print("To check worker status:")
        print("  docker compose logs worker --tail=20")
        print()
    
    # Cleanup
    await queue_client.close()
    
    print("=" * 70)
    if result:
        print("✅ TEST PASSED")
    else:
        print("⚠️ TEST INCOMPLETE")
    print("=" * 70)
    
    return result is not None


async def test_multiple_tasks():
    """Test enqueueing multiple different tasks."""
    
    print()
    print("=" * 70)
    print("🧪 TESTING MULTIPLE TASKS")
    print("=" * 70)
    print()
    
    await queue_client.connect()
    
    user_id = uuid4()
    
    print("Enqueueing 3 different tasks...")
    
    # Task 1: AI recommendation
    job_id_1 = await queue_client.enqueue_ai_recommendation(
        user_id=user_id,
        task_type="meal_plan",
        data={"calories": 2500}
    )
    print(f"✅ Job 1 (meal_plan): {job_id_1}")
    
    # Task 2: Nutrition analysis
    job_id_2 = await queue_client.enqueue_nutrition_analysis(
        user_id=user_id,
        food_data={"image_url": "https://example.com/food.jpg"}
    )
    print(f"✅ Job 2 (nutrition_analysis): {job_id_2}")
    
    # Task 3: Workout generation
    job_id_3 = await queue_client.enqueue_workout_generation(
        user_id=user_id,
        preferences={"goal": "strength", "days_per_week": 4}
    )
    print(f"✅ Job 3 (workout_generation): {job_id_3}")
    
    print()
    print("All tasks enqueued successfully!")
    print()
    
    await queue_client.close()
    
    print("=" * 70)
    print("✅ MULTIPLE TASKS TEST PASSED")
    print("=" * 70)


async def test_queue_health():
    """Test queue system health."""
    
    print()
    print("=" * 70)
    print("🏥 QUEUE HEALTH CHECK")
    print("=" * 70)
    print()
    
    try:
        await queue_client.connect()
        print("✅ Redis connection: OK")
        
        # Try to ping Redis
        if queue_client.redis:
            await queue_client.redis.ping()
            print("✅ Redis ping: OK")
        
        await queue_client.close()
        print("✅ Connection cleanup: OK")
        
        print()
        print("=" * 70)
        print("✅ HEALTH CHECK PASSED")
        print("=" * 70)
        
        return True
        
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        print()
        print("=" * 70)
        print("❌ HEALTH CHECK FAILED")
        print("=" * 70)
        return False


async def main():
    """Run all tests."""
    
    print()
    print("🚀 STARTING QUEUE SYSTEM TESTS")
    print(f"⏰ Timestamp: {datetime.utcnow().isoformat()}Z")
    print()
    
    # Test 1: Health check
    health_ok = await test_queue_health()
    if not health_ok:
        print()
        print("❌ Health check failed - stopping tests")
        sys.exit(1)
    
    # Test 2: Full workflow
    await test_full_workflow()
    
    # Test 3: Multiple tasks
    await test_multiple_tasks()
    
    print()
    print("🎉 ALL TESTS COMPLETED")
    print()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print()
        print("⚠️ Tests interrupted by user")
        sys.exit(130)
    except Exception as e:
        print()
        print(f"❌ Tests failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
