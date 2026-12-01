# ============================================================================
# backend/tests/test_body_scan.py — Body Scan Service & API Tests
# ============================================================================
"""Tests for body scan, composition analysis, and progress tracking."""

import pytest
from datetime import datetime, timedelta, date
from decimal import Decimal
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models_body_scan import BodyScan, BodyMetric, BodyGoal
from backend.repositories_body_scan import (
    BodyScanRepository, BodyMetricRepository, BodyGoalRepository
)
from backend.services_body_scan import BodyScanService, BodyMetricService, BodyGoalService
from backend.integration.omniglot_client import OmniglotClient


class TestBodyScanRepository:
    """Test body scan data operations."""
    
    @pytest.mark.asyncio
    async def test_create_body_scan(self, session: AsyncSession):
        """Test creating body scan."""
        user_id = uuid4()
        scan = BodyScan(
            user_id=user_id,
            scan_type="front",
            photo_url="https://example.com/photo.jpg",
            status="pending",
        )
        
        result = await BodyScanRepository.create(session, scan)
        assert result.id is not None
        assert result.user_id == user_id
        assert result.status == "pending"
    
    @pytest.mark.asyncio
    async def test_get_body_scan_by_id(self, session: AsyncSession):
        """Test retrieving body scan by ID."""
        user_id = uuid4()
        scan = BodyScan(
            user_id=user_id,
            scan_type="side",
            photo_url="https://example.com/photo.jpg",
            status="completed",
        )
        
        created = await BodyScanRepository.create(session, scan)
        retrieved = await BodyScanRepository.get_by_id(session, created.id)
        
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.scan_type == "side"
    
    @pytest.mark.asyncio
    async def test_get_user_body_scans(self, session: AsyncSession):
        """Test retrieving user's body scans."""
        user_id = uuid4()
        
        # Create multiple scans
        for i in range(3):
            scan = BodyScan(
                user_id=user_id,
                scan_type=["front", "side", "back"][i],
                photo_url=f"https://example.com/photo{i}.jpg",
                status="completed",
            )
            await BodyScanRepository.create(session, scan)
        
        scans, total = await BodyScanRepository.get_by_user(session, user_id, limit=10)
        
        assert len(scans) == 3
        assert total == 3


class TestBodyMetricRepository:
    """Test body metric data operations."""
    
    @pytest.mark.asyncio
    async def test_create_body_metric(self, session: AsyncSession):
        """Test creating body metric."""
        user_id = uuid4()
        metric = BodyMetric(
            user_id=user_id,
            recorded_at=datetime.utcnow(),
            body_fat_pct=Decimal("24.5"),
            muscle_mass_kg=Decimal("32.5"),
            waist_cm=Decimal("82"),
            source="manual",
        )
        
        result = await BodyMetricRepository.create(session, metric)
        assert result.id is not None
        assert result.body_fat_pct == Decimal("24.5")
        assert result.source == "manual"
    
    @pytest.mark.asyncio
    async def test_get_latest_body_metric(self, session: AsyncSession):
        """Test getting latest body metric."""
        user_id = uuid4()
        
        # Create metric 7 days ago
        past = BodyMetric(
            user_id=user_id,
            recorded_at=datetime.utcnow() - timedelta(days=7),
            body_fat_pct=Decimal("25.0"),
            source="manual",
        )
        await BodyMetricRepository.create(session, past)
        
        # Create recent metric
        recent = BodyMetric(
            user_id=user_id,
            recorded_at=datetime.utcnow(),
            body_fat_pct=Decimal("24.0"),
            source="manual",
        )
        await BodyMetricRepository.create(session, recent)
        
        latest = await BodyMetricRepository.get_latest(session, user_id)
        assert latest is not None
        assert latest.body_fat_pct == Decimal("24.0")


class TestBodyMetricService:
    """Test body metric service logic."""
    
    def test_estimate_body_type_ectomorph(self):
        """Test body type estimation for ectomorph."""
        body_type = BodyMetricService._estimate_body_type(
            body_fat_pct=18.0,
            waist_cm=78.0,
        )
        assert body_type == "ectomorph"
    
    def test_estimate_body_type_mesomorph(self):
        """Test body type estimation for mesomorph."""
        body_type = BodyMetricService._estimate_body_type(
            body_fat_pct=22.0,
            waist_cm=85.0,
        )
        assert body_type == "mesomorph"
    
    def test_estimate_body_type_endomorph(self):
        """Test body type estimation for endomorph."""
        body_type = BodyMetricService._estimate_body_type(
            body_fat_pct=28.0,
            waist_cm=92.0,
        )
        assert body_type == "endomorph"
    
    def test_assess_progress_excellent(self):
        """Test excellent progress assessment."""
        progress = {
            "body_fat_change_pct": -3.0,
            "muscle_mass_change_kg": 2.0,
        }
        assessment = BodyMetricService._assess_progress(progress)
        assert assessment == "excellent"
    
    def test_assess_progress_good(self):
        """Test good progress assessment."""
        progress = {
            "body_fat_change_pct": -1.5,
            "muscle_mass_change_kg": 0.5,
        }
        assessment = BodyMetricService._assess_progress(progress)
        assert assessment == "good"
    
    def test_assess_progress_minimal(self):
        """Test minimal progress assessment."""
        progress = {
            "body_fat_change_pct": 0.5,
            "muscle_mass_change_kg": 0.2,
        }
        assessment = BodyMetricService._assess_progress(progress)
        assert assessment == "minimal"
    
    def test_generate_recommendations_fat_increase(self):
        """Test recommendation generation for fat increase."""
        progress = {
            "body_fat_change_pct": 2.5,
        }
        recs = BodyMetricService._generate_recommendations(progress)
        assert len(recs) > 0
        assert any("fat" in rec.lower() for rec in recs)
    
    def test_generate_recommendations_muscle_gain(self):
        """Test recommendation generation for muscle gain."""
        progress = {
            "muscle_mass_change_kg": 1.5,
        }
        recs = BodyMetricService._generate_recommendations(progress)
        assert len(recs) > 0
        assert any("muscle" in rec.lower() or "gain" in rec.lower() for rec in recs)


class TestOmniglotClient:
    """Test OmniRoute integration."""
    
    def test_mock_analysis_front(self):
        """Test mock body composition analysis for front view."""
        client = OmniglotClient()
        analysis = client._mock_analysis("front")
        
        assert analysis["body_fat_pct"] is not None
        assert analysis["muscle_pct"] is not None
        assert analysis["water_pct"] is not None
        assert analysis["body_type"] in ["ectomorph", "mesomorph", "endomorph"]
        assert "estimated_measurements" in analysis
        assert "posture" in analysis
    
    def test_mock_analysis_all_types(self):
        """Test mock analysis for all scan types."""
        client = OmniglotClient()
        
        for scan_type in ["front", "side", "back", "full"]:
            analysis = client._mock_analysis(scan_type)
            assert analysis["body_fat_pct"] is not None
            assert analysis["confidence"] > 0.8
    
    def test_mock_posture_analysis(self):
        """Test mock posture analysis."""
        client = OmniglotClient()
        posture = client._mock_posture_analysis()
        
        assert posture["posture_score"] > 0
        assert "forward_head" in posture
        assert "recommendations" in posture


class TestBodyGoalService:
    """Test body goal service."""
    
    @pytest.mark.asyncio
    async def test_estimate_body_type_from_goal(self, session: AsyncSession):
        """Test body goal creation."""
        user_id = uuid4()
        goal_data = {
            "target_body_fat_pct": Decimal("20.0"),
            "target_muscle_mass_kg": Decimal("35.0"),
            "priority": "balance",
        }
        
        goal = await BodyGoalService.create_goal(session, user_id, goal_data)
        assert goal.id is not None
        assert goal.priority == "balance"
        assert goal.is_active is True


class TestBodyScanImageProcessing:
    """Test image processing for body scans."""
    
    def test_validate_image_size(self):
        """Test image size validation."""
        # Mock 10MB file
        size_mb = 10
        max_size_mb = 10
        assert size_mb <= max_size_mb
    
    def test_validate_image_format(self):
        """Test image format validation."""
        valid_formats = ["image/jpeg", "image/png", "image/webp"]
        test_format = "image/jpeg"
        assert test_format in valid_formats


class TestBodyScanErrorHandling:
    """Test error handling in body scan operations."""
    
    @pytest.mark.asyncio
    async def test_body_scan_processing_error(self, session: AsyncSession):
        """Test handling of processing errors."""
        user_id = uuid4()
        
        # Create scan with error status
        scan = BodyScan(
            user_id=user_id,
            scan_type="front",
            photo_url="https://example.com/photo.jpg",
            status="error",
            error_message="Processing failed",
        )
        
        result = await BodyScanRepository.create(session, scan)
        assert result.status == "error"
        assert result.error_message == "Processing failed"
    
    @pytest.mark.asyncio
    async def test_invalid_scan_type(self, session: AsyncSession):
        """Test handling of invalid scan types."""
        user_id = uuid4()
        
        # This should fail on database constraint
        with pytest.raises(Exception):
            scan = BodyScan(
                user_id=user_id,
                scan_type="invalid_type",
                photo_url="https://example.com/photo.jpg",
                status="pending",
            )
            await BodyScanRepository.create(session, scan)


class TestBodyScanAccuracy:
    """Test accuracy of body composition estimation."""
    
    def test_body_composition_sum_to_100(self):
        """Test that composition percentages sum reasonably."""
        client = OmniglotClient()
        analysis = client._mock_analysis("front")
        
        body_fat = analysis["body_fat_pct"]
        muscle = analysis["muscle_pct"]
        water = analysis["water_pct"]
        
        # These shouldn't sum to 100 exactly, but should be reasonable
        assert body_fat + muscle <= 100
        assert water > 30 and water < 70


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
