# ============================================================================
# backend/bot_handlers_body_scan.py — Telegram Bot Handlers for Body Scan
# ============================================================================
"""Telegram bot commands for body scan, metrics, and goals."""

from datetime import datetime, date
from decimal import Decimal
from uuid import UUID
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.repositories_body_scan import BodyMetricRepository, BodyGoalRepository
from backend.services_body_scan import BodyScanService, BodyMetricService, BodyGoalService


class BodyScanBotHandlers:
    """Body scan handlers for Telegram bot."""
    
    @staticmethod
    async def handle_bodyscan_command(
        user_id: UUID,
        session: AsyncSession,
        message_text: str = "/bodyscan",
    ) -> str:
        """
        Handle /bodyscan command.
        Returns instruction text for user.
        """
        return (
            "📸 Body Scan Started\n\n"
            "Send photos from three angles for AI body composition analysis:\n"
            "1️⃣ Front view (face visible, full body)\n"
            "2️⃣ Side view (right side)\n"
            "3️⃣ Back view (full back)\n\n"
            "Tips for best results:\n"
            "✓ Good lighting\n"
            "✓ Minimal clothing\n"
            "✓ Straight posture\n"
            "✓ Camera at chest level\n\n"
            "Send photos one at a time. I'll analyze your body composition!"
        )
    
    @staticmethod
    async def handle_metrics_command(
        user_id: UUID,
        session: AsyncSession,
    ) -> str:
        """Handle /metrics command. Show latest body metrics."""
        
        metric = await BodyMetricRepository.get_latest(session, user_id)
        
        if not metric:
            return (
                "📊 No body metrics recorded yet.\n\n"
                "Record your measurements:\n"
                "/addmetrics - Add manual measurements\n"
                "/bodyscan - Analyze from photos"
            )
        
        # Format metrics response
        lines = ["📊 Latest Body Metrics\n"]
        lines.append(f"📅 Date: {metric.recorded_at.strftime('%Y-%m-%d')}\n")
        
        if metric.body_fat_pct:
            lines.append(f"🔥 Body Fat: {metric.body_fat_pct}%")
        if metric.muscle_mass_kg:
            lines.append(f"💪 Muscle Mass: {metric.muscle_mass_kg} kg")
        if metric.water_pct:
            lines.append(f"💧 Water: {metric.water_pct}%")
        
        lines.append("\n📏 Measurements (cm):")
        measurements = {
            "Waist": metric.waist_cm,
            "Chest": metric.chest_cm,
            "Arm": metric.arm_cm,
            "Thigh": metric.thigh_cm,
            "Hip": metric.hips_cm,
        }
        
        for name, value in measurements.items():
            if value:
                lines.append(f"  {name}: {value}")
        
        if metric.body_type:
            lines.append(f"\n🧬 Body Type: {metric.body_type}")
        
        lines.append("\n📈 Commands:")
        lines.append("/progress - View progress over time")
        lines.append("/goals - Set body composition goals")
        
        return "\n".join(lines)
    
    @staticmethod
    async def handle_goals_command(
        user_id: UUID,
        session: AsyncSession,
    ) -> str:
        """Handle /goals command. Show active goal."""
        
        goal = await BodyGoalRepository.get_active_goal(session, user_id)
        
        if not goal:
            return (
                "🎯 No active body goal.\n\n"
                "Set your body composition goal:\n"
                "/setgoal - Create new body goal\n\n"
                "Example goals:\n"
                "• Target body fat: 20%\n"
                "• Target muscle mass: 40 kg\n"
                "• Target waist: 80 cm"
            )
        
        lines = ["🎯 Active Body Goal\n"]
        lines.append(f"Priority: {goal.priority.upper()}\n")
        
        if goal.target_body_fat_pct:
            lines.append(f"🔥 Target Body Fat: {goal.target_body_fat_pct}%")
        if goal.target_muscle_mass_kg:
            lines.append(f"💪 Target Muscle: {goal.target_muscle_mass_kg} kg")
        if goal.target_weight_kg:
            lines.append(f"⚖️ Target Weight: {goal.target_weight_kg} kg")
        
        if goal.target_waist_cm:
            lines.append(f"📏 Target Waist: {goal.target_waist_cm} cm")
        if goal.target_arm_cm:
            lines.append(f"💪 Target Arm: {goal.target_arm_cm} cm")
        
        if goal.target_date:
            lines.append(f"📅 Target Date: {goal.target_date}")
        
        lines.append("\n📊 Commands:")
        lines.append("/metrics - View current metrics")
        lines.append("/progress - Track progress")
        
        return "\n".join(lines)
    
    @staticmethod
    async def handle_progress_command(
        user_id: UUID,
        session: AsyncSession,
        days: int = 30,
    ) -> str:
        """Handle /progress command. Show progress over last N days."""
        
        from datetime import datetime, timedelta
        
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        progress = await BodyMetricService.calculate_progress(
            session, user_id, start_date, end_date
        )
        
        if "error" in progress:
            return f"📈 Insufficient data for comparison.\nRecord metrics for {days} days first."
        
        lines = [f"📈 Progress Over Last {days} Days\n"]
        
        if progress.get("body_fat_change_pct") is not None:
            change = progress["body_fat_change_pct"]
            emoji = "📉" if change < 0 else "📈"
            lines.append(f"{emoji} Body Fat: {change:+.1f}%")
        
        if progress.get("muscle_mass_change_kg") is not None:
            change = progress["muscle_mass_change_kg"]
            emoji = "💪" if change > 0 else "⚠️"
            lines.append(f"{emoji} Muscle Mass: {change:+.1f} kg")
        
        measurements = progress.get("measurements_change", {})
        if measurements:
            lines.append("\n📏 Measurements Changes:")
            for key, value in measurements.items():
                emoji = "✅" if key in ["waist_cm", "hips_cm"] and value < 0 else "✓"
                lines.append(f"  {emoji} {key.replace('_', ' ').title()}: {value:+.1f}")
        
        lines.append(f"\n🎯 Overall Progress: {progress.get('overall_progress', 'unknown').upper()}")
        
        for rec in progress.get("recommendations", []):
            lines.append(f"💡 {rec}")
        
        return "\n".join(lines)


class BodyMetricsBotHandlers:
    """Body metrics update handlers for Telegram bot."""
    
    @staticmethod
    async def handle_add_metrics_start(user_id: UUID) -> str:
        """Start manual metrics entry flow."""
        return (
            "📏 Add Body Measurements\n\n"
            "I'll help you record your body metrics.\n"
            "Send measurements as follows:\n\n"
            "Example:\n"
            "waist: 82\n"
            "chest: 100\n"
            "arm: 32\n"
            "body_fat: 24.5\n"
            "muscle: 32\n\n"
            "Or use: /quickmetrics to log common measurements"
        )
    
    @staticmethod
    async def parse_metrics_input(user_id: UUID, text: str) -> dict:
        """Parse user input into metrics dictionary."""
        metrics = {}
        
        lines = text.strip().split('\n')
        for line in lines:
            if ':' not in line:
                continue
            
            key, value = line.split(':', 1)
            key = key.strip().lower()
            
            try:
                value = float(value.strip())
            except ValueError:
                continue
            
            # Map input to metric fields
            mapping = {
                'waist': 'waist_cm',
                'chest': 'chest_cm',
                'arm': 'arm_cm',
                'thigh': 'thigh_cm',
                'hip': 'hips_cm',
                'hips': 'hips_cm',
                'body_fat': 'body_fat_pct',
                'fat': 'body_fat_pct',
                'muscle': 'muscle_mass_kg',
                'water': 'water_pct',
                'shoulders': 'shoulders_cm',
                'neck': 'neck_cm',
            }
            
            field = mapping.get(key, key)
            metrics[field] = Decimal(str(value))
        
        return metrics


class BodyGoalsBotHandlers:
    """Body goals handlers for Telegram bot."""
    
    @staticmethod
    async def handle_set_goal_start(user_id: UUID) -> str:
        """Start goal creation flow."""
        return (
            "🎯 Set Body Composition Goal\n\n"
            "What's your priority?\n"
            "1️⃣ FAT_LOSS - Reduce body fat\n"
            "2️⃣ MUSCLE_GAIN - Build muscle\n"
            "3️⃣ BALANCE - Both\n\n"
            "Reply with: /setgoal fat_loss\n"
            "or /setgoal muscle_gain\n"
            "or /setgoal balance"
        )
    
    @staticmethod
    async def handle_set_goal(
        user_id: UUID,
        session: AsyncSession,
        priority: str,
    ) -> str:
        """Create new body goal with priority."""
        
        priority = priority.lower().strip()
        if priority not in ["fat_loss", "muscle_gain", "balance"]:
            return "Invalid priority. Use: fat_loss, muscle_gain, or balance"
        
        # Get current metrics for defaults
        current = await BodyMetricRepository.get_latest(session, user_id)
        
        goal_data = {
            "priority": priority,
            "target_date": None,
        }
        
        # Set default targets based on priority
        if priority == "fat_loss" and current:
            goal_data["target_body_fat_pct"] = Decimal(str(max(15, float(current.body_fat_pct or 25) - 5)))
            goal_data["target_weight_kg"] = Decimal(str(max(50, float(current.body_fat_pct or 70) - 5)))
        
        elif priority == "muscle_gain" and current:
            goal_data["target_muscle_mass_kg"] = Decimal(str(float(current.muscle_mass_kg or 30) + 5))
        
        goal = await BodyGoalService.create_goal(session, user_id, goal_data)
        
        return (
            f"✅ Goal Created!\n\n"
            f"Priority: {priority.upper()}\n"
            f"Target Body Fat: {goal.target_body_fat_pct or 'N/A'}\n"
            f"Target Muscle: {goal.target_muscle_mass_kg or 'N/A'} kg\n\n"
            f"Start tracking progress with /metrics and /progress!"
        )
