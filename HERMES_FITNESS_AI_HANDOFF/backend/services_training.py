# ============================================================================
# backend/services_training.py — Training Business Logic Layer
# ============================================================================
"""Service layer for workout, recovery, and training plan operations."""

from datetime import datetime, timedelta, date
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models_training import (
    Exercise, Workout, WorkoutExercise, RecoveryLog,
    TrainingPlan, PlanDay, PlanExercise
)
from backend.repositories_training import (
    ExerciseRepository, WorkoutRepository, RecoveryRepository, TrainingPlanRepository
)
from backend.schemas_training import (
    WorkoutCreate, WorkoutResponse, WorkoutListResponse,
    RecoveryLogCreate, RecoveryLogResponse, RecoveryListResponse,
    TrainingPlanCreate, TrainingPlanResponse, TrainingPlanListResponse,
    WorkoutExerciseResponse, PlanDayResponse
)


class WorkoutService:
    """Workout management."""

    @staticmethod
    async def create_workout(
        session: AsyncSession,
        user_id: UUID,
        workout_data: WorkoutCreate,
    ) -> WorkoutResponse:
        """Create workout entry with exercises."""
        workout = Workout(
            user_id=user_id,
            started_at=workout_data.started_at,
            completed_at=workout_data.completed_at,
            duration_minutes=workout_data.duration_minutes,
            intensity=workout_data.intensity,
            plan_id=workout_data.plan_id,
            notes=workout_data.notes,
        )
        session.add(workout)
        await session.flush()

        # Add exercises
        for idx, exercise_data in enumerate(workout_data.exercises):
            exercise = WorkoutExercise(
                workout_id=workout.id,
                exercise_id=exercise_data.exercise_id,
                sets=exercise_data.sets,
                reps=exercise_data.reps,
                weight_kg=exercise_data.weight_kg,
                duration_seconds=exercise_data.duration_seconds,
                distance_km=exercise_data.distance_km,
                rest_seconds=exercise_data.rest_seconds,
                notes=exercise_data.notes,
                order=idx + 1,
            )
            session.add(exercise)

        await session.flush()
        # Reload with relationships
        workout = await WorkoutRepository.get_by_id(session, workout.id)
        return WorkoutResponse.model_validate(workout)

    @staticmethod
    async def list_workouts(
        session: AsyncSession,
        user_id: UUID,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> WorkoutListResponse:
        """List workouts for user."""
        if not date_from:
            date_from = datetime.combine(date.today() - timedelta(days=30), datetime.min.time())
        if not date_to:
            date_to = datetime.combine(date.today(), datetime.max.time())

        workouts, total = await WorkoutRepository.list_by_user(
            session, user_id, date_from, date_to, limit, offset
        )

        return WorkoutListResponse(
            workouts=[WorkoutResponse.model_validate(w) for w in workouts],
            total=total,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    async def delete_workout(session: AsyncSession, workout_id: UUID) -> None:
        """Delete (soft) workout."""
        await WorkoutRepository.delete_soft(session, workout_id)

    @staticmethod
    async def get_weekly_stats(
        session: AsyncSession,
        user_id: UUID,
        target_date: Optional[date] = None,
    ) -> dict:
        """Get weekly workout statistics."""
        if not target_date:
            target_date = date.today()

        week_start = datetime.combine(target_date - timedelta(days=target_date.weekday()), datetime.min.time())
        week_end = datetime.combine(target_date + timedelta(days=6 - target_date.weekday()), datetime.max.time())

        workouts, _ = await WorkoutRepository.list_by_user(
            session, user_id, week_start, week_end, limit=1000
        )

        total_duration = sum(w.duration_minutes or 0 for w in workouts)
        total_calories = sum(w.calories_burned or 0 for w in workouts)
        workouts_count = len(workouts)

        return {
            "week_start": week_start.date(),
            "week_end": week_end.date(),
            "workouts_completed": workouts_count,
            "total_duration_minutes": total_duration,
            "total_calories_burned": total_calories,
            "avg_intensity": "moderate",  # Placeholder for aggregation
        }


class RecoveryService:
    """Recovery metrics management."""

    @staticmethod
    async def log_recovery(
        session: AsyncSession,
        user_id: UUID,
        recovery_data: RecoveryLogCreate,
    ) -> RecoveryLogResponse:
        """Create recovery log entry."""
        recovery = RecoveryLog(
            user_id=user_id,
            logged_at=recovery_data.logged_at,
            sleep_hours=recovery_data.sleep_hours,
            sleep_quality=recovery_data.sleep_quality,
            stress_level=recovery_data.stress_level,
            mood=recovery_data.mood,
            hydration_ml=recovery_data.hydration_ml,
            soreness_level=recovery_data.soreness_level,
            notes=recovery_data.notes,
        )
        recovery = await RecoveryRepository.create(session, recovery)
        return RecoveryLogResponse.model_validate(recovery)

    @staticmethod
    async def list_recovery_logs(
        session: AsyncSession,
        user_id: UUID,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> RecoveryListResponse:
        """List recovery logs for user."""
        if not date_from:
            date_from = datetime.combine(date.today() - timedelta(days=30), datetime.min.time())
        if not date_to:
            date_to = datetime.combine(date.today(), datetime.max.time())

        logs, total = await RecoveryRepository.list_by_user(
            session, user_id, date_from, date_to, limit, offset
        )

        return RecoveryListResponse(
            logs=[RecoveryLogResponse.model_validate(log) for log in logs],
            total=total,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    async def get_recovery_score(
        session: AsyncSession,
        user_id: UUID,
        target_date: Optional[date] = None,
    ) -> float:
        """Calculate recovery score (0-100)."""
        if not target_date:
            target_date = date.today()

        log = await RecoveryRepository.get_latest(session, user_id)
        if not log:
            return 50.0

        score = 50.0
        if log.sleep_hours:
            score += min(20.0, (float(log.sleep_hours) / 8.0) * 20.0)
        if log.sleep_quality:
            score += min(15.0, (log.sleep_quality / 10.0) * 15.0)
        if log.stress_level:
            score += max(0, (10.0 - log.stress_level) * 1.5)
        if log.soreness_level:
            score += max(0, (10.0 - log.soreness_level) * 1.0)

        return min(100.0, score)


class TrainingPlanService:
    """Training plan management."""

    @staticmethod
    async def create_plan(
        session: AsyncSession,
        user_id: Optional[UUID],
        plan_data: TrainingPlanCreate,
    ) -> TrainingPlanResponse:
        """Create training plan."""
        plan = TrainingPlan(
            user_id=user_id,
            name=plan_data.name,
            description=plan_data.description,
            plan_type=plan_data.plan_type,
            duration_days=plan_data.duration_days,
            difficulty=plan_data.difficulty,
            target_goal=plan_data.target_goal,
            is_active=plan_data.is_active,
            is_prebuilt=user_id is None,
        )
        session.add(plan)
        await session.flush()

        # Add days
        for day_data in plan_data.days:
            day = PlanDay(
                plan_id=plan.id,
                day_number=day_data.day_number,
                name=day_data.name,
                focus=day_data.focus,
                is_rest_day=day_data.is_rest_day,
            )
            session.add(day)
            await session.flush()

            # Add exercises to day
            for exercise_data in day_data.exercises:
                plan_exercise = PlanExercise(
                    plan_day_id=day.id,
                    exercise_id=exercise_data.exercise_id,
                    sets=exercise_data.sets,
                    reps=exercise_data.reps,
                    weight_kg=exercise_data.weight_kg,
                    duration_seconds=exercise_data.duration_seconds,
                    rest_seconds=exercise_data.rest_seconds,
                    order=exercise_data.order,
                )
                session.add(plan_exercise)

        await session.flush()
        plan = await TrainingPlanRepository.get_by_id(session, plan.id)
        return TrainingPlanResponse.model_validate(plan)

    @staticmethod
    async def activate_plan(
        session: AsyncSession,
        plan_id: UUID,
        user_id: UUID,
    ) -> TrainingPlanResponse:
        """Activate plan for user."""
        plan = await TrainingPlanRepository.get_by_id(session, plan_id)
        if not plan:
            raise ValueError("Plan not found")

        # Deactivate other plans
        active_plan = await TrainingPlanRepository.get_active_for_user(session, user_id)
        if active_plan:
            active_plan.is_active = False

        plan.is_active = True
        plan.user_id = user_id
        await session.flush()

        plan = await TrainingPlanRepository.get_by_id(session, plan_id)
        return TrainingPlanResponse.model_validate(plan)

    @staticmethod
    async def list_prebuilt_plans(
        session: AsyncSession,
        plan_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> TrainingPlanListResponse:
        """List pre-built plans."""
        plans, total = await TrainingPlanRepository.list_prebuilt(
            session, plan_type, limit, offset
        )

        return TrainingPlanListResponse(
            plans=[TrainingPlanResponse.model_validate(p) for p in plans],
            total=total,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    async def list_user_plans(
        session: AsyncSession,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> TrainingPlanListResponse:
        """List user's plans."""
        plans, total = await TrainingPlanRepository.list_by_user(
            session, user_id, limit, offset
        )

        return TrainingPlanListResponse(
            plans=[TrainingPlanResponse.model_validate(p) for p in plans],
            total=total,
            limit=limit,
            offset=offset,
        )
