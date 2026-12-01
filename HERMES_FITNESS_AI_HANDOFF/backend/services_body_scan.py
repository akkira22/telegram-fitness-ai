# ============================================================================
# backend/services_body_scan.py — Body Scan AI Service Layer
# ============================================================================
"""Body composition analysis and body scan processing."""

import asyncio
import base64
import io
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Optional, Dict, Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from backend.models_body_scan import BodyScan, BodyMetric, BodyGoal
from backend.models import User
from backend.repositories_body_scan import BodyScanRepository, BodyMetricRepository, BodyGoalRepository
from backend.integration.omniglot_client import OmniglotClient


class BodyScanService:
    """Body scan analysis and AI composition estimation."""
    
    def __init__(self):
        self.omniglot = OmniglotClient()
    
    async def process_body_scan(
        self,
        session: AsyncSession,
        user_id: UUID,
        scan_type: str,
        photo_data: str,  # base64 or URL
        notes: Optional[str] = None,
    ) -> BodyScan:
        """Process body scan photo and estimate composition."""
        
        # Create scan record
        scan = BodyScan(
            user_id=user_id,
            scan_type=scan_type,
            photo_url=photo_data,  # Simplified for demo
            status="processing",
            ai_model="omniglot_v2"
        )
        await BodyScanRepository.create(session, scan)
        
        try:
            # Call OmniRoute API for body composition analysis
            start_time = asyncio.get_event_loop().time()
            
            analysis = await self.omniglot.analyze_body_composition(
                image_data=photo_data,
                scan_type=scan_type
            )
            
            processing_time = int((asyncio.get_event_loop().time() - start_time) * 1000)
            
            # Update scan with results
            scan.body_composition = {
                "body_fat_pct": float(analysis.get("body_fat_pct", 0)),
                "muscle_pct": float(analysis.get("muscle_pct", 0)),
                "water_pct": float(analysis.get("water_pct", 0)),
            }
            scan.body_type_estimate = analysis.get("body_type")
            scan.posture_analysis = analysis.get("posture", {})
            scan.confidence_score = Decimal(str(analysis.get("confidence", 0.85)))
            scan.processing_time_ms = processing_time
            scan.status = "completed"
            
            await BodyScanRepository.update(session, scan)
            
            # Create body metric from scan results
            metric_data = {
                "user_id": user_id,
                "recorded_at": datetime.utcnow(),
                "body_fat_pct": Decimal(str(analysis.get("body_fat_pct", 0))),
                "muscle_mass_kg": Decimal(str(analysis.get("muscle_mass_kg", 0))),
                "water_pct": Decimal(str(analysis.get("water_pct", 0))),
                "source": "ai_scan",
                "scan_id": scan.id,
            }
            
            # Estimate measurements from body composition
            if analysis.get("estimated_measurements"):
                for key, value in analysis["estimated_measurements"].items():
                    metric_data[f"{key}_cm"] = Decimal(str(value))
            
            metric = BodyMetric(**metric_data)
            await BodyMetricRepository.create(session, metric)
            
            await session.commit()
            
            return scan
            
        except Exception as e:
            scan.status = "error"
            scan.error_message = str(e)
            await BodyScanRepository.update(session, scan)
            await session.commit()
            raise


class BodyMetricService:
    """Body measurement and composition tracking."""
    
    @staticmethod
    async def record_manual_metrics(
        session: AsyncSession,
        user_id: UUID,
        metrics_data: Dict[str, Any],
    ) -> BodyMetric:
        """Record manual body measurements."""
        
        metric = BodyMetric(
            user_id=user_id,
            recorded_at=metrics_data.get("recorded_at", datetime.utcnow()),
            body_fat_pct=metrics_data.get("body_fat_pct"),
            muscle_mass_kg=metrics_data.get("muscle_mass_kg"),
            water_pct=metrics_data.get("water_pct"),
            shoulders_cm=metrics_data.get("shoulders_cm"),
            chest_cm=metrics_data.get("chest_cm"),
            waist_cm=metrics_data.get("waist_cm"),
            hips_cm=metrics_data.get("hips_cm"),
            thigh_cm=metrics_data.get("thigh_cm"),
            calf_cm=metrics_data.get("calf_cm"),
            arm_cm=metrics_data.get("arm_cm"),
            neck_cm=metrics_data.get("neck_cm"),
            source=metrics_data.get("source", "manual"),
            notes=metrics_data.get("notes"),
        )
        
        # Estimate body type
        if metrics_data.get("body_fat_pct"):
            metric.body_type = BodyMetricService._estimate_body_type(
                body_fat_pct=float(metrics_data["body_fat_pct"]),
                waist_cm=float(metrics_data.get("waist_cm", 80)),
            )
        
        await BodyMetricRepository.create(session, metric)
        await session.commit()
        
        return metric
    
    @staticmethod
    async def get_metrics_history(
        session: AsyncSession,
        user_id: UUID,
        days: int = 90,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[BodyMetric], int]:
        """Get user's body metric history."""
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        metrics, total = await BodyMetricRepository.get_by_user(
            session,
            user_id,
            start_date=start_date,
            limit=limit,
            offset=offset,
        )
        
        return metrics, total
    
    @staticmethod
    async def calculate_progress(
        session: AsyncSession,
        user_id: UUID,
        start_date: date,
        end_date: date,
    ) -> Dict[str, Any]:
        """Calculate body composition progress."""
        
        # Get metrics at start and end
        start_metric = await BodyMetricRepository.get_closest_before(
            session, user_id, start_date
        )
        end_metric = await BodyMetricRepository.get_closest_before(
            session, user_id, end_date
        )
        
        if not start_metric or not end_metric:
            return {"error": "Insufficient data for comparison"}
        
        # Calculate changes
        progress = {
            "weight_change_kg": None,
            "body_fat_change_pct": None,
            "muscle_mass_change_kg": None,
            "waist_change_cm": None,
            "measurements_change": {},
        }
        
        # Basic composition changes
        if start_metric.body_fat_pct and end_metric.body_fat_pct:
            progress["body_fat_change_pct"] = float(
                end_metric.body_fat_pct - start_metric.body_fat_pct
            )
        
        if start_metric.muscle_mass_kg and end_metric.muscle_mass_kg:
            progress["muscle_mass_change_kg"] = float(
                end_metric.muscle_mass_kg - start_metric.muscle_mass_kg
            )
        
        # Measurement changes
        for attr in ["waist_cm", "chest_cm", "arm_cm", "thigh_cm", "hips_cm"]:
            start_val = getattr(start_metric, attr)
            end_val = getattr(end_metric, attr)
            if start_val and end_val:
                progress["measurements_change"][attr] = float(end_val - start_val)
        
        # Overall assessment
        progress["overall_progress"] = BodyMetricService._assess_progress(progress)
        progress["recommendations"] = BodyMetricService._generate_recommendations(progress)
        
        return progress
    
    @staticmethod
    def _estimate_body_type(body_fat_pct: float, waist_cm: float) -> str:
        """Estimate body type (ectomorph/mesomorph/endomorph)."""
        if body_fat_pct < 20 and waist_cm < 85:
            return "ectomorph"
        elif body_fat_pct < 25 and waist_cm < 90:
            return "mesomorph"
        else:
            return "endomorph"
    
    @staticmethod
    def _assess_progress(progress: Dict) -> str:
        """Assess overall progress."""
        if not progress or "body_fat_change_pct" not in progress:
            return "minimal"
        
        fat_change = progress.get("body_fat_change_pct", 0)
        muscle_change = progress.get("muscle_mass_change_kg", 0)
        
        if fat_change and fat_change < -2 and muscle_change and muscle_change > 1:
            return "excellent"
        elif (fat_change and fat_change < -1) or (muscle_change and muscle_change > 0.5):
            return "good"
        elif (fat_change and abs(fat_change) < 1) and (muscle_change and abs(muscle_change) < 0.5):
            return "minimal"
        else:
            return "moderate"
    
    @staticmethod
    def _generate_recommendations(progress: Dict) -> list[str]:
        """Generate AI recommendations based on progress."""
        recommendations = []
        
        fat_change = progress.get("body_fat_change_pct", 0)
        muscle_change = progress.get("muscle_mass_change_kg", 0)
        
        if fat_change and fat_change > 2:
            recommendations.append("Body fat increased. Increase caloric deficit or cardio volume.")
        elif fat_change and fat_change < -3:
            recommendations.append("Excellent fat loss! Maintain current nutrition and training.")
        
        if muscle_change and muscle_change < -0.5:
            recommendations.append("Muscle loss detected. Increase protein intake and strength training.")
        elif muscle_change and muscle_change > 1:
            recommendations.append("Great muscle gain! Continue progressive overload.")
        
        if not recommendations:
            recommendations.append("Progress is stable. Consider adjusting training or nutrition for new goals.")
        
        return recommendations


class BodyGoalService:
    """Body goal planning and tracking."""
    
    @staticmethod
    async def create_goal(
        session: AsyncSession,
        user_id: UUID,
        goal_data: Dict[str, Any],
    ) -> BodyGoal:
        """Create new body goal."""
        
        # Deactivate previous goals
        await BodyGoalRepository.deactivate_user_goals(session, user_id)
        
        goal = BodyGoal(
            user_id=user_id,
            target_body_fat_pct=goal_data.get("target_body_fat_pct"),
            target_muscle_mass_kg=goal_data.get("target_muscle_mass_kg"),
            target_weight_kg=goal_data.get("target_weight_kg"),
            target_waist_cm=goal_data.get("target_waist_cm"),
            target_hips_cm=goal_data.get("target_hips_cm"),
            target_thigh_cm=goal_data.get("target_thigh_cm"),
            target_arm_cm=goal_data.get("target_arm_cm"),
            target_date=goal_data.get("target_date"),
            priority=goal_data.get("priority", "balance"),
            is_active=True,
        )
        
        await BodyGoalRepository.create(session, goal)
        await session.commit()
        
        return goal
    
    @staticmethod
    async def get_active_goal(
        session: AsyncSession,
        user_id: UUID,
    ) -> Optional[BodyGoal]:
        """Get user's active body goal."""
        return await BodyGoalRepository.get_active_goal(session, user_id)
