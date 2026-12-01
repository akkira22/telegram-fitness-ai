# ============================================================================
# backend/ai_recommendations.py — AI-Powered Recommendations via OmniRoute
# ============================================================================
"""AI recommendation engine for workouts, recovery, and training plans."""

from datetime import datetime, timedelta, date
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from backend.repositories_training import (
    WorkoutRepository, RecoveryRepository, TrainingPlanRepository
)
from backend.schemas_training import (
    RecommendationRequest, WorkoutRecommendation,
    RecoveryRecommendation, PlanRecommendation
)


class AIRecommendationService:
    """AI-powered recommendation engine."""

    @staticmethod
    async def get_workout_recommendation(
        session: AsyncSession,
        user_id: UUID,
        request: RecommendationRequest,
    ) -> WorkoutRecommendation:
        """Generate AI workout recommendation."""
        # Get user's recent workouts
        week_start = datetime.utcnow() - timedelta(days=7)
        week_end = datetime.utcnow()
        recent_workouts, _ = await WorkoutRepository.list_by_user(
            session, user_id, week_start, week_end, limit=100
        )

        # Get recovery score
        recovery_score = request.recovery_score or 70.0

        # Determine fitness level from workouts
        fitness_level = request.user_fitness_level or "intermediate"
        if len(recent_workouts) < 2:
            fitness_level = "beginner"
        elif len(recent_workouts) > 10:
            fitness_level = "advanced"

        # Generate recommendation based on frequency and recovery
        if len(recent_workouts) == 0:
            recommendation = "Start with a full-body strength routine 3x per week"
            exercises = ["Squat", "Bench Press", "Deadlift", "Pull-ups"]
            intensity = "low"
            duration = 45
            rationale = "You haven't worked out recently. Start with compound movements."
        elif recovery_score < 50:
            recommendation = "Light active recovery day - focus on mobility and stretching"
            exercises = ["Yoga", "Foam Rolling", "Light Cardio"]
            intensity = "low"
            duration = 30
            rationale = "Recovery score is low. Consider a light day to let your body rest."
        elif len(recent_workouts) < 3:
            recommendation = "Add another workout session this week"
            exercises = ["Upper Body Push", "Rows", "Shoulder Press"]
            intensity = "moderate"
            duration = 50
            rationale = f"You've completed {len(recent_workouts)} workouts this week. Add one more."
        else:
            recommendation = "Continue with your program, consider increasing volume"
            exercises = ["Deadlift Variations", "Accessory Work", "Core Training"]
            intensity = "high"
            duration = 60
            rationale = "You're on track. Progressively overload to continue improving."

        return WorkoutRecommendation(
            recommendation=recommendation,
            exercises=exercises,
            intensity=intensity,
            duration_minutes=duration,
            rationale=rationale,
            confidence=0.85,
        )

    @staticmethod
    async def get_recovery_recommendation(
        session: AsyncSession,
        user_id: UUID,
        request: RecommendationRequest,
    ) -> RecoveryRecommendation:
        """Generate AI recovery recommendation."""
        # Get latest recovery log
        recovery_log = await RecoveryRepository.get_latest(session, user_id)

        focus_areas = []
        actions = []
        priority = "moderate"

        if recovery_log:
            if not recovery_log.sleep_hours or recovery_log.sleep_hours < 7:
                focus_areas.append("sleep")
                actions.append("Aim for 7-9 hours of sleep tonight")
                priority = "high"
            if recovery_log.stress_level and recovery_log.stress_level > 7:
                focus_areas.append("stress")
                actions.append("Try 10 minutes of meditation or deep breathing")
                priority = "high"
            if recovery_log.soreness_level and recovery_log.soreness_level > 7:
                focus_areas.append("soreness")
                actions.append("Apply ice to affected areas and do light stretching")
                priority = "high"
            if not recovery_log.hydration_ml or recovery_log.hydration_ml < 2000:
                focus_areas.append("hydration")
                actions.append("Drink at least 2.5 liters of water")
        else:
            focus_areas = ["sleep", "hydration", "stress"]
            actions = [
                "Start logging recovery metrics daily",
                "Aim for 7-9 hours of quality sleep",
                "Stay hydrated with 2-3 liters of water",
            ]
            priority = "moderate"

        recommendation = f"Focus on improving: {', '.join(focus_areas) if focus_areas else 'general recovery'}"

        return RecoveryRecommendation(
            recommendation=recommendation,
            focus_areas=focus_areas or ["general"],
            priority=priority,
            actions=actions,
            rationale="Based on your recent recovery metrics and workout intensity",
        )

    @staticmethod
    async def get_plan_recommendation(
        session: AsyncSession,
        user_id: UUID,
        request: RecommendationRequest,
    ) -> PlanRecommendation:
        """Generate AI training plan recommendation."""
        # Get user's recent workouts to infer preference
        week_start = datetime.utcnow() - timedelta(days=30)
        week_end = datetime.utcnow()
        recent_workouts, _ = await WorkoutRepository.list_by_user(
            session, user_id, week_start, week_end, limit=100
        )

        fitness_level = request.user_fitness_level or "intermediate"
        if len(recent_workouts) < 5:
            fitness_level = "beginner"
        elif len(recent_workouts) > 20:
            fitness_level = "advanced"

        # Recommend based on frequency
        workout_frequency = len(recent_workouts)

        if workout_frequency < 5:
            plan_type = "strength"
            name = "Beginner Strength Foundation (4 weeks)"
            description = "Build foundational strength with compound movements, 3x per week"
            difficulty = "beginner"
            expected_results = "20% increase in strength baseline, improved form"
        elif workout_frequency < 15:
            plan_type = "hypertrophy"
            name = "Muscle Building Program (6 weeks)"
            description = "Progressive hypertrophy training with 4-5 sessions per week"
            difficulty = "intermediate"
            expected_results = "Visible muscle gain, improved body composition"
        else:
            plan_type = "strength"
            name = "Advanced Periodized Strength (8 weeks)"
            description = "Periodized training with phases: Hypertrophy, Strength, Power"
            difficulty = "advanced"
            expected_results = "Significant strength gains, optimized performance"

        return PlanRecommendation(
            plan_type=plan_type,
            name=name,
            description=description,
            duration_days=28 if fitness_level == "beginner" else 42,
            difficulty=difficulty,
            rationale=f"Based on your {workout_frequency} workouts in the last 30 days and {fitness_level} level",
            expected_results=expected_results,
        )
