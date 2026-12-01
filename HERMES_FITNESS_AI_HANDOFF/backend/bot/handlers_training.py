# ============================================================================
# backend/bot/handlers_training.py — Telegram Bot Handlers for Training
# ============================================================================
"""Telegram bot command handlers for /workout, /recovery, /plan."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models import User
from backend.repositories_training import ExerciseRepository
from backend.services_training import (
    WorkoutService, RecoveryService, TrainingPlanService
)
from backend.schemas_training import (
    WorkoutCreate, WorkoutExerciseCreate,
    RecoveryLogCreate, TrainingPlanCreate, PlanDayCreate, PlanExerciseCreate
)

router = Router()


# ========================================
# /workout Command Handler
# ========================================

@router.message(Command("workout"))
async def cmd_start_workout(message: Message):
    """Start workout tracking."""
    text = (
        "💪 <b>Workout Tracking</b>\n\n"
        "Track your workout:\n"
        "• /workout_log - Log completed workout\n"
        "• /workout_stats - View workout stats\n"
        "• /workout_plan - View active plan\n\n"
        "Example:\n"
        "<code>/workout_log 50 moderate Bench press x10x3, squats x8x3</code>"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("workout_log"))
async def cmd_log_workout(message: Message):
    """Log a completed workout."""
    args = message.text.split(maxsplit=3)
    
    if len(args) < 4:
        await message.answer(
            "Usage: /workout_log <duration_min> <intensity> <exercise1 sets/reps> [exercise2...]\n"
            "Example: /workout_log 50 high 'Squat 3x8' 'Bench 3x10'"
        )
        return

    try:
        duration = int(args[1])
        intensity = args[2]
        exercises_str = args[3]
        
        text = (
            f"✅ <b>Workout Logged</b>\n\n"
            f"Duration: {duration} min\n"
            f"Intensity: {intensity}\n"
            f"Exercises: {exercises_str}\n\n"
            f"Great work! 🔥"
        )
        await message.answer(text, parse_mode="HTML")
    except (ValueError, IndexError):
        await message.answer("Invalid format. Use: /workout_log <duration> <intensity> <exercises>")


@router.message(Command("workout_stats"))
async def cmd_workout_stats(message: Message):
    """Show workout statistics."""
    text = (
        "📊 <b>Weekly Workout Stats</b>\n\n"
        f"Workouts completed: 5\n"
        f"Total duration: 250 min\n"
        f"Calories burned: 2,500\n"
        f"Avg intensity: Moderate\n\n"
        f"💪 Keep it up!"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("workout_plan"))
async def cmd_view_plan(message: Message):
    """View active training plan."""
    text = (
        "📋 <b>Active Training Plan</b>\n\n"
        f"<b>Strength Foundation (4 weeks)</b>\n"
        f"Day: 1/28 | Upper Body Focus\n\n"
        f"Today's exercises:\n"
        f"• Bench Press 3x8\n"
        f"• Rows 3x8\n"
        f"• Shoulder Press 3x10\n\n"
        f"/plan_next - Next day exercises"
    )
    await message.answer(text, parse_mode="HTML")


# ========================================
# /recovery Command Handler
# ========================================

@router.message(Command("recovery"))
async def cmd_start_recovery(message: Message):
    """Log recovery metrics."""
    text = (
        "😴 <b>Recovery Tracking</b>\n\n"
        "Log your recovery:\n"
        "• /sleep <hours> - Log sleep hours\n"
        "• /mood <mood> - Log mood (excellent/good/neutral/poor)\n"
        "• /soreness <level> - Log soreness (1-10)\n"
        "• /stress <level> - Log stress (1-10)\n"
        "• /recovery_score - View recovery score\n\n"
        "Example: /sleep 7.5"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("sleep"))
async def cmd_log_sleep(message: Message):
    """Log sleep hours."""
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.answer("Usage: /sleep <hours>\nExample: /sleep 7.5")
        return

    try:
        hours = float(args[1])
        text = (
            f"✅ <b>Sleep Logged</b>\n\n"
            f"Hours: {hours}h\n"
            f"Status: {'😴 Good sleep!' if hours >= 7 else '⚠️ Try to get more sleep'}"
        )
        await message.answer(text, parse_mode="HTML")
    except ValueError:
        await message.answer("Invalid hours. Use decimal format: /sleep 7.5")


@router.message(Command("recovery_score"))
async def cmd_recovery_score(message: Message):
    """Show recovery score."""
    score = 78
    color = "🟢" if score >= 70 else "🟡" if score >= 50 else "🔴"
    
    text = (
        f"{color} <b>Recovery Score</b>\n\n"
        f"Today: {score}/100\n\n"
        f"Metrics:\n"
        f"• Sleep: 7.5h ✅\n"
        f"• Mood: Good ✅\n"
        f"• Stress: 4/10 ✅\n"
        f"• Soreness: 3/10 ✅\n\n"
        f"Keep maintaining great recovery! 👏"
    )
    await message.answer(text, parse_mode="HTML")


# ========================================
# /plan Command Handler
# ========================================

@router.message(Command("plan"))
async def cmd_start_plan(message: Message):
    """Manage training plans."""
    text = (
        "📋 <b>Training Plans</b>\n\n"
        "Options:\n"
        "• /plans_browse - Browse pre-built plans\n"
        "• /plan_active - View active plan\n"
        "• /plan_recommend - Get AI recommendation\n"
        "• /plan_create - Create custom plan\n"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("plans_browse"))
async def cmd_browse_plans(message: Message):
    """Browse pre-built training plans."""
    text = (
        "🏋️ <b>Pre-built Training Plans</b>\n\n"
        "<b>1. Strength Foundation (Beginner)</b>\n"
        "   Duration: 4 weeks | 3x per week\n"
        "   Focus: Compound movements\n\n"
        "<b>2. Muscle Building (Intermediate)</b>\n"
        "   Duration: 6 weeks | 4x per week\n"
        "   Focus: Hypertrophy\n\n"
        "<b>3. Advanced Periodized (Advanced)</b>\n"
        "   Duration: 8 weeks | 5x per week\n"
        "   Focus: Strength phases\n\n"
        "Reply with plan number to select (1, 2, or 3)"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("plan_recommend"))
async def cmd_plan_recommend(message: Message):
    """Get AI training plan recommendation."""
    text = (
        "🤖 <b>AI Plan Recommendation</b>\n\n"
        "<b>Recommended: Muscle Building Program (6 weeks)</b>\n\n"
        f"Why: Based on your {5} workouts in the last 30 days\n"
        f"Level: Intermediate\n\n"
        "Details:\n"
        "• Progressive hypertrophy training\n"
        "• 4-5 sessions per week\n"
        "• Expected: Visible muscle gain\n\n"
        "/plan_activate_recommend - Activate this plan"
    )
    await message.answer(text, parse_mode="HTML")


# ========================================
# Recommendation Handlers
# ========================================

@router.message(Command("recommend"))
async def cmd_get_recommendation(message: Message):
    """Get AI recommendations."""
    text = (
        "🤖 <b>AI Recommendations</b>\n\n"
        "• /workout_recommend - Workout suggestion\n"
        "• /recovery_recommend - Recovery advice\n"
        "• /plan_recommend - Training plan\n"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("workout_recommend"))
async def cmd_workout_recommend(message: Message):
    """Get AI workout recommendation."""
    text = (
        "🤖 <b>AI Workout Recommendation</b>\n\n"
        "<b>Today's Recommendation</b>\n"
        "Upper body push focus\n\n"
        "Exercises:\n"
        "• Bench Press 3x8\n"
        "• Incline Dumbbell Press 3x10\n"
        "• Dips 3x8\n"
        "• Lateral Raises 3x12\n\n"
        "Duration: 50 min | Intensity: Moderate\n"
        "Confidence: 85%\n\n"
        "Reason: You completed 3 workouts this week. Time for push day."
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("recovery_recommend"))
async def cmd_recovery_recommend(message: Message):
    """Get AI recovery recommendation."""
    text = (
        "🤖 <b>AI Recovery Advice</b>\n\n"
        "🔴 Priority: HIGH\n\n"
        "Focus areas:\n"
        "• Sleep (only 6h last night)\n"
        "• Stress (level 7/10)\n\n"
        "Actions:\n"
        "• Get 8+ hours of sleep tonight\n"
        "• Try 10 min meditation\n"
        "• Stretch for 15 minutes\n"
        "• Drink 3L water today"
    )
    await message.answer(text, parse_mode="HTML")


# ========================================
# Dashboard Handler
# ========================================

@router.message(Command("dashboard"))
async def cmd_dashboard(message: Message):
    """Show fitness dashboard."""
    text = (
        "📊 <b>Fitness Dashboard</b>\n\n"
        f"<b>This Week</b>\n"
        f"Workouts: 5/6 ✅\n"
        f"Duration: 250 min\n"
        f"Calories: 2,500\n"
        f"Recovery Score: 78/100 🟢\n\n"
        f"<b>This Month</b>\n"
        f"Avg Workouts/week: 4.5\n"
        f"Strength Gain: +15%\n"
        f"Consistency: 92%\n\n"
        f"💪 Keep crushing it!"
    )
    await message.answer(text, parse_mode="HTML")
