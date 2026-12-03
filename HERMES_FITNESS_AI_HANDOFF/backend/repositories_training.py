# ============================================================================
# backend/repositories_training.py — Training Data Access Layer
# ============================================================================
"""Repository pattern for workout, recovery, and training plan operations."""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import and_, desc, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models_training import (
    Exercise, Workout, WorkoutExercise, RecoveryLog,
    TrainingPlan, PlanDay, PlanExercise
)


class ExerciseRepository:
    """Exercise data access."""

    @staticmethod
    async def get_by_id(session: AsyncSession, exercise_id: UUID) -> Optional[Exercise]:
        """Get exercise by ID."""
        result = await session.execute(
            select(Exercise).where(Exercise.id == exercise_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_category(session: AsyncSession, category: str, limit: int = 50) -> list[Exercise]:
        """Get exercises by category."""
        result = await session.execute(
            select(Exercise)
            .where(Exercise.category == category)
            .limit(limit)
        )
        return result.scalars().all()

    @staticmethod
    async def list_all(session: AsyncSession, limit: int = 100, offset: int = 0) -> tuple[list[Exercise], int]:
        """List all exercises."""
        result = await session.execute(
            select(func.count(Exercise.id))
        )
        total = result.scalar() or 0

        result = await session.execute(
            select(Exercise)
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all(), total


class WorkoutRepository:
    """Workout data access."""

    @staticmethod
    async def create(session: AsyncSession, workout: Workout) -> Workout:
        """Create workout."""
        session.add(workout)
        await session.flush()
        return workout

    @staticmethod
    async def get_by_id(session: AsyncSession, workout_id: UUID) -> Optional[Workout]:
        """Get workout by ID."""
        result = await session.execute(
            select(Workout)
            .where(Workout.id == workout_id)
            .options(selectinload(Workout.exercises).selectinload(WorkoutExercise.exercise))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_by_user(
        session: AsyncSession,
        user_id: UUID,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Workout], int]:
        """List workouts for user."""
        query = select(Workout).where(
            and_(Workout.user_id == user_id, Workout.is_deleted == False)
        )

        if date_from and date_to:
            query = query.where(
                and_(Workout.started_at >= date_from, Workout.started_at <= date_to)
            )

        result = await session.execute(select(func.count(Workout.id)).where(
            and_(Workout.user_id == user_id, Workout.is_deleted == False)
        ))
        total = result.scalar() or 0

        result = await session.execute(
            query
            .order_by(desc(Workout.started_at))
            .offset(offset)
            .limit(limit)
            .options(selectinload(Workout.exercises).selectinload(WorkoutExercise.exercise))
        )
        return result.scalars().all(), total

    @staticmethod
    async def delete_soft(session: AsyncSession, workout_id: UUID, user_id: UUID) -> None:
        """Soft delete workout with ownership verification."""
        result = await session.execute(
            select(Workout).where(Workout.id == workout_id)
        )
        workout = result.scalar_one_or_none()
        if workout:
            # SECURITY: Verify ownership before deletion
            if workout.user_id != user_id:
                raise PermissionError(f"User {user_id} cannot delete workout {workout_id} owned by {workout.user_id}")
            workout.is_deleted = True
            await session.flush()


class RecoveryRepository:
    """Recovery log data access."""

    @staticmethod
    async def create(session: AsyncSession, recovery: RecoveryLog) -> RecoveryLog:
        """Create recovery log."""
        session.add(recovery)
        await session.flush()
        return recovery

    @staticmethod
    async def get_by_id(session: AsyncSession, recovery_id: UUID) -> Optional[RecoveryLog]:
        """Get recovery log by ID."""
        result = await session.execute(
            select(RecoveryLog).where(RecoveryLog.id == recovery_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_latest(session: AsyncSession, user_id: UUID) -> Optional[RecoveryLog]:
        """Get latest recovery log."""
        result = await session.execute(
            select(RecoveryLog)
            .where(and_(RecoveryLog.user_id == user_id, RecoveryLog.is_deleted == False))
            .order_by(desc(RecoveryLog.logged_at))
            .limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_by_user(
        session: AsyncSession,
        user_id: UUID,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[RecoveryLog], int]:
        """List recovery logs for user."""
        query = select(RecoveryLog).where(
            and_(RecoveryLog.user_id == user_id, RecoveryLog.is_deleted == False)
        )

        if date_from and date_to:
            query = query.where(
                and_(RecoveryLog.logged_at >= date_from, RecoveryLog.logged_at <= date_to)
            )

        result = await session.execute(select(func.count(RecoveryLog.id)).where(
            and_(RecoveryLog.user_id == user_id, RecoveryLog.is_deleted == False)
        ))
        total = result.scalar() or 0

        result = await session.execute(
            query
            .order_by(desc(RecoveryLog.logged_at))
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all(), total

    @staticmethod
    async def update(session: AsyncSession, recovery_id: UUID, user_id: UUID, recovery_data: dict) -> RecoveryLog:
        """Update recovery log with ownership verification."""
        result = await session.execute(
            select(RecoveryLog).where(RecoveryLog.id == recovery_id)
        )
        recovery = result.scalar_one_or_none()
        
        if not recovery:
            raise ValueError(f"Recovery log {recovery_id} not found")
        
        # SECURITY: Verify ownership before update
        if recovery.user_id != user_id:
            raise PermissionError(f"User {user_id} cannot update recovery log {recovery_id} owned by {recovery.user_id}")
        
        for key, value in recovery_data.items():
            if hasattr(recovery, key):
                setattr(recovery, key, value)
        
        await session.flush()
        return recovery

    @staticmethod
    async def delete_soft(session: AsyncSession, recovery_id: UUID, user_id: UUID) -> None:
        """Soft delete recovery log with ownership verification."""
        result = await session.execute(
            select(RecoveryLog).where(RecoveryLog.id == recovery_id)
        )
        recovery = result.scalar_one_or_none()
        
        if recovery:
            # SECURITY: Verify ownership before deletion
            if recovery.user_id != user_id:
                raise PermissionError(f"User {user_id} cannot delete recovery log {recovery_id} owned by {recovery.user_id}")
            recovery.is_deleted = True
            await session.flush()


class TrainingPlanRepository:
    """Training plan data access."""

    @staticmethod
    async def create(session: AsyncSession, plan: TrainingPlan) -> TrainingPlan:
        """Create training plan."""
        session.add(plan)
        await session.flush()
        return plan

    @staticmethod
    async def get_by_id(session: AsyncSession, plan_id: UUID) -> Optional[TrainingPlan]:
        """Get plan by ID."""
        result = await session.execute(
            select(TrainingPlan)
            .where(TrainingPlan.id == plan_id)
            .options(
                selectinload(TrainingPlan.days).selectinload(PlanDay.exercises)
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_active_for_user(session: AsyncSession, user_id: UUID) -> Optional[TrainingPlan]:
        """Get active plan for user."""
        result = await session.execute(
            select(TrainingPlan)
            .where(and_(TrainingPlan.user_id == user_id, TrainingPlan.is_active == True))
            .options(selectinload(TrainingPlan.days))
            .limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_prebuilt(
        session: AsyncSession,
        plan_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[TrainingPlan], int]:
        """List pre-built plans."""
        query = select(TrainingPlan).where(TrainingPlan.is_prebuilt == True)

        if plan_type:
            query = query.where(TrainingPlan.plan_type == plan_type)

        result = await session.execute(select(func.count(TrainingPlan.id)).where(TrainingPlan.is_prebuilt == True))
        total = result.scalar() or 0

        result = await session.execute(
            query
            .offset(offset)
            .limit(limit)
            .options(selectinload(TrainingPlan.days))
        )
        return result.scalars().all(), total

    @staticmethod
    async def list_by_user(
        session: AsyncSession,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[TrainingPlan], int]:
        """List user's plans."""
        query = select(TrainingPlan).where(TrainingPlan.user_id == user_id)

        result = await session.execute(select(func.count(TrainingPlan.id)).where(TrainingPlan.user_id == user_id))
        total = result.scalar() or 0

        result = await session.execute(
            query
            .offset(offset)
            .limit(limit)
            .options(selectinload(TrainingPlan.days))
        )
        return result.scalars().all(), total

    @staticmethod
    async def update(session: AsyncSession, plan_id: UUID, user_id: UUID, plan_data: dict) -> TrainingPlan:
        """Update training plan with ownership verification."""
        result = await session.execute(
            select(TrainingPlan).where(TrainingPlan.id == plan_id)
        )
        plan = result.scalar_one_or_none()
        
        if not plan:
            raise ValueError(f"Training plan {plan_id} not found")
        
        # SECURITY: Verify ownership before update
        if plan.user_id != user_id:
            raise PermissionError(f"User {user_id} cannot update plan {plan_id} owned by {plan.user_id}")
        
        for key, value in plan_data.items():
            if hasattr(plan, key):
                setattr(plan, key, value)
        
        await session.flush()
        return plan

    @staticmethod
    async def delete_soft(session: AsyncSession, plan_id: UUID, user_id: UUID) -> None:
        """Soft delete training plan with ownership verification."""
        result = await session.execute(
            select(TrainingPlan).where(TrainingPlan.id == plan_id)
        )
        plan = result.scalar_one_or_none()
        
        if plan:
            # SECURITY: Verify ownership before deletion
            if plan.user_id != user_id:
                raise PermissionError(f"User {user_id} cannot delete plan {plan_id} owned by {plan.user_id}")
            plan.is_deleted = True
            await session.flush()
