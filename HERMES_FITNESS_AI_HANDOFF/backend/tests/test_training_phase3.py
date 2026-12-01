# ============================================================================
# backend/tests/test_training_phase3.py — Phase 3 Training Module Tests
# ============================================================================
"""Comprehensive tests for workout tracking, recovery, and training plans."""

import pytest
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.testclient import TestClient

from backend.main import app
from backend.models_training import (
    Exercise, Workout, WorkoutExercise, RecoveryLog, TrainingPlan, PlanDay, PlanExercise
)
from backend.repositories_training import (
    WorkoutRepository, RecoveryRepository, TrainingPlanRepository
)
from backend.services_training import (
    WorkoutService, RecoveryService, TrainingPlanService
)
from backend.schemas_training import (
    WorkoutCreate, WorkoutExerciseCreate, RecoveryLogCreate, TrainingPlanCreate, PlanDayCreate, PlanExerciseCreate
)


class TestWorkoutTracking:
    """Tests for workout logging and tracking."""

    @pytest.mark.asyncio
    async def test_create_workout(self, session: AsyncSession, user_id: UUID):
        """Test creating a workout entry."""
        workout_data = WorkoutCreate(
            started_at=datetime.utcnow(),
            completed_at=datetime.utcnow() + timedelta(hours=1),
            duration_minutes=50,
            intensity="moderate",
            exercises=[
                WorkoutExerciseCreate(
                    exercise_id=UUID("00000000-0000-0000-0000-000000000001"),
                    sets=3,
                    reps=8,
                    weight_kg=Decimal("100"),
                )
            ],
            notes="Good workout",
        )

        response = await WorkoutService.create_workout(session, user_id, workout_data)
        
        assert response.id is not None
        assert response.user_id == user_id
        assert response.duration_minutes == 50
        assert response.intensity == "moderate"
        assert len(response.exercises) == 1

    @pytest.mark.asyncio
    async def test_list_workouts(self, session: AsyncSession, user_id: UUID):
        """Test listing workouts for user."""
        # Create test workouts
        for i in range(3):
            workout = Workout(
                user_id=user_id,
                started_at=datetime.utcnow() - timedelta(days=i),
                duration_minutes=45 + i * 5,
                intensity="moderate",
            )
            session.add(workout)
        await session.flush()

        response = await WorkoutService.list_workouts(session, user_id, limit=10)
        
        assert response.total >= 3
        assert len(response.workouts) >= 3

    @pytest.mark.asyncio
    async def test_get_weekly_stats(self, session: AsyncSession, user_id: UUID):
        """Test weekly workout statistics."""
        # Create workouts for the week
        for i in range(5):
            workout = Workout(
                user_id=user_id,
                started_at=datetime.utcnow() - timedelta(days=i),
                duration_minutes=50,
                intensity="moderate",
                calories_burned=500,
            )
            session.add(workout)
        await session.flush()

        stats = await WorkoutService.get_weekly_stats(session, user_id)
        
        assert stats["workouts_completed"] >= 5
        assert stats["total_duration_minutes"] >= 250
        assert stats["total_calories_burned"] >= 2500

    @pytest.mark.asyncio
    async def test_delete_workout(self, session: AsyncSession, user_id: UUID):
        """Test deleting a workout."""
        workout = Workout(
            user_id=user_id,
            started_at=datetime.utcnow(),
            duration_minutes=45,
            intensity="moderate",
        )
        session.add(workout)
        await session.flush()
        workout_id = workout.id

        await WorkoutService.delete_workout(session, workout_id)
        
        # Verify soft delete
        deleted = await WorkoutRepository.get_by_id(session, workout_id)
        assert deleted is None or deleted.is_deleted


class TestRecoveryTracking:
    """Tests for recovery metrics logging."""

    @pytest.mark.asyncio
    async def test_log_recovery(self, session: AsyncSession, user_id: UUID):
        """Test logging recovery metrics."""
        recovery_data = RecoveryLogCreate(
            logged_at=datetime.utcnow(),
            sleep_hours=Decimal("7.5"),
            sleep_quality=8,
            stress_level=4,
            mood="good",
            hydration_ml=2500,
            soreness_level=3,
        )

        response = await RecoveryService.log_recovery(session, user_id, recovery_data)
        
        assert response.id is not None
        assert response.user_id == user_id
        assert response.sleep_hours == Decimal("7.5")
        assert response.mood == "good"

    @pytest.mark.asyncio
    async def test_list_recovery_logs(self, session: AsyncSession, user_id: UUID):
        """Test listing recovery logs."""
        # Create test logs
        for i in range(5):
            log = RecoveryLog(
                user_id=user_id,
                logged_at=datetime.utcnow() - timedelta(days=i),
                sleep_hours=Decimal("7"),
                sleep_quality=7,
                stress_level=5,
                mood="good",
            )
            session.add(log)
        await session.flush()

        response = await RecoveryService.list_recovery_logs(session, user_id, limit=10)
        
        assert response.total >= 5
        assert len(response.logs) >= 5

    @pytest.mark.asyncio
    async def test_recovery_score_calculation(self, session: AsyncSession, user_id: UUID):
        """Test recovery score calculation."""
        log = RecoveryLog(
            user_id=user_id,
            logged_at=datetime.utcnow(),
            sleep_hours=Decimal("8"),
            sleep_quality=9,
            stress_level=3,
            mood="excellent",
            hydration_ml=3000,
            soreness_level=2,
        )
        session.add(log)
        await session.flush()

        score = await RecoveryService.get_recovery_score(session, user_id)
        
        assert score > 70, "Good recovery metrics should yield high score"
        assert score <= 100

    @pytest.mark.asyncio
    async def test_recovery_score_low_sleep(self, session: AsyncSession, user_id: UUID):
        """Test recovery score with poor sleep."""
        log = RecoveryLog(
            user_id=user_id,
            logged_at=datetime.utcnow(),
            sleep_hours=Decimal("4"),
            sleep_quality=4,
            stress_level=8,
            mood="poor",
        )
        session.add(log)
        await session.flush()

        score = await RecoveryService.get_recovery_score(session, user_id)
        
        assert score < 60, "Poor recovery metrics should yield low score"


class TestTrainingPlans:
    """Tests for training plan management."""

    @pytest.mark.asyncio
    async def test_create_training_plan(self, session: AsyncSession, user_id: UUID):
        """Test creating a custom training plan."""
        plan_data = TrainingPlanCreate(
            name="Strength Foundation",
            description="4-week strength program",
            plan_type="strength",
            duration_days=28,
            difficulty="beginner",
            is_active=True,
            days=[
                PlanDayCreate(
                    day_number=1,
                    name="Upper Body",
                    focus="chest",
                    exercises=[
                        PlanExerciseCreate(
                            exercise_id=UUID("00000000-0000-0000-0000-000000000001"),
                            sets=3,
                            reps=8,
                            order=1,
                        )
                    ]
                )
            ]
        )

        response = await TrainingPlanService.create_plan(session, user_id, plan_data)
        
        assert response.id is not None
        assert response.name == "Strength Foundation"
        assert len(response.days) == 1

    @pytest.mark.asyncio
    async def test_activate_plan(self, session: AsyncSession, user_id: UUID):
        """Test activating a training plan."""
        # Create plan
        plan = TrainingPlan(
            user_id=user_id,
            name="Test Plan",
            plan_type="strength",
            duration_days=28,
        )
        session.add(plan)
        await session.flush()

        response = await TrainingPlanService.activate_plan(session, plan.id, user_id)
        
        assert response.is_active

    @pytest.mark.asyncio
    async def test_list_prebuilt_plans(self, session: AsyncSession):
        """Test listing pre-built plans."""
        # Create pre-built plans
        for i in range(3):
            plan = TrainingPlan(
                name=f"Prebuilt Plan {i}",
                plan_type="strength",
                duration_days=28,
                is_prebuilt=True,
            )
            session.add(plan)
        await session.flush()

        response = await TrainingPlanService.list_prebuilt_plans(session, limit=10)
        
        assert response.total >= 3

    @pytest.mark.asyncio
    async def test_list_user_plans(self, session: AsyncSession, user_id: UUID):
        """Test listing user's custom plans."""
        # Create plans
        for i in range(2):
            plan = TrainingPlan(
                user_id=user_id,
                name=f"Custom Plan {i}",
                plan_type="strength",
                duration_days=28,
            )
            session.add(plan)
        await session.flush()

        response = await TrainingPlanService.list_user_plans(session, user_id, limit=10)
        
        assert response.total >= 2


class TestAPIEndpoints:
    """Integration tests for API endpoints."""

    def test_post_workout(self, client: TestClient, auth_token: str):
        """Test POST /api/v1/training/workout endpoint."""
        response = client.post(
            "/api/v1/training/workout",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "started_at": datetime.utcnow().isoformat(),
                "duration_minutes": 45,
                "intensity": "moderate",
                "exercises": []
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] is not None
        assert data["duration_minutes"] == 45

    def test_get_workouts(self, client: TestClient, auth_token: str):
        """Test GET /api/v1/training/workouts endpoint."""
        response = client.get(
            "/api/v1/training/workouts",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "workouts" in data
        assert "total" in data

    def test_post_recovery(self, client: TestClient, auth_token: str):
        """Test POST /api/v1/training/recovery endpoint."""
        response = client.post(
            "/api/v1/training/recovery",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "logged_at": datetime.utcnow().isoformat(),
                "sleep_hours": 7.5,
                "sleep_quality": 8,
                "stress_level": 4,
                "mood": "good",
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["sleep_hours"] == 7.5

    def test_get_recovery_score(self, client: TestClient, auth_token: str):
        """Test GET /api/v1/training/recovery/score endpoint."""
        response = client.get(
            "/api/v1/training/recovery/score",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "score" in data
        assert 0 <= data["score"] <= 100

    def test_get_plans(self, client: TestClient, auth_token: str):
        """Test GET /api/v1/training/plans endpoint."""
        response = client.get(
            "/api/v1/training/plans",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "plans" in data

    def test_get_prebuilt_plans(self, client: TestClient):
        """Test GET /api/v1/training/plans/prebuilt endpoint."""
        response = client.get("/api/v1/training/plans/prebuilt")
        
        assert response.status_code == 200
        data = response.json()
        assert "plans" in data

    def test_post_workout_recommendation(self, client: TestClient, auth_token: str):
        """Test POST /api/v1/training/recommendations/workout endpoint."""
        response = client.post(
            "/api/v1/training/recommendations/workout",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"type": "workout"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "recommendation" in data
        assert "exercises" in data
        assert "confidence" in data


class TestErrorHandling:
    """Tests for error handling."""

    def test_missing_auth_header(self, client: TestClient):
        """Test missing authorization header."""
        response = client.get("/api/v1/training/workouts")
        assert response.status_code == 401

    def test_invalid_workout_intensity(self, client: TestClient, auth_token: str):
        """Test invalid workout intensity."""
        response = client.post(
            "/api/v1/training/workout",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "started_at": datetime.utcnow().isoformat(),
                "intensity": "invalid_intensity",
                "exercises": []
            }
        )
        
        assert response.status_code == 422  # Validation error

    def test_invalid_recovery_mood(self, client: TestClient, auth_token: str):
        """Test invalid recovery mood."""
        response = client.post(
            "/api/v1/training/recovery",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "logged_at": datetime.utcnow().isoformat(),
                "mood": "invalid_mood",
            }
        )
        
        assert response.status_code == 422  # Validation error
