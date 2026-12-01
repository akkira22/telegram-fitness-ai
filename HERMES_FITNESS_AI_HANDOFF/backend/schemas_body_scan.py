# ============================================================================
# backend/schemas_body_scan.py — Body Scan Request/Response Schemas
# ============================================================================
"""Pydantic models for body scan endpoints."""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ========================================
# Body Composition Analysis
# ========================================

class BodyCompositionAnalysis(BaseModel):
    """AI body composition analysis result."""
    body_fat_pct: Optional[Decimal] = Field(None, ge=5, le=60)
    muscle_pct: Optional[Decimal] = Field(None, ge=10, le=60)
    water_pct: Optional[Decimal] = Field(None, ge=35, le=70)
    bone_mass_kg: Optional[Decimal] = None
    visceral_fat_level: Optional[int] = None


class PostureAnalysis(BaseModel):
    """Posture and alignment assessment."""
    posture_score: Optional[int] = Field(None, ge=0, le=100)
    forward_head: Optional[bool] = None
    shoulder_alignment: Optional[str] = None  # "aligned", "forward", "uneven"
    spinal_alignment: Optional[str] = None


class BodyScanCreate(BaseModel):
    """Create body scan from photo upload."""
    scan_type: str = Field(..., pattern="^(front|side|back|full)$")
    photo_base64: Optional[str] = None
    photo_url: Optional[str] = None
    notes: Optional[str] = None


class BodyScanResponse(BaseModel):
    """Body scan response."""
    id: UUID
    user_id: UUID
    scan_type: str
    photo_url: str
    
    body_composition: Optional[BodyCompositionAnalysis] = None
    body_type_estimate: Optional[str] = None  # ectomorph, mesomorph, endomorph
    posture_analysis: Optional[PostureAnalysis] = None
    
    ai_model: str
    confidence_score: Optional[Decimal] = None
    processing_time_ms: Optional[int] = None
    
    status: str
    error_message: Optional[str] = None
    
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BodyMetricCreate(BaseModel):
    """Create or update body metrics (manual measurements)."""
    recorded_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Composition
    body_fat_pct: Optional[Decimal] = Field(None, ge=5, le=60)
    muscle_mass_kg: Optional[Decimal] = Field(None, ge=10)
    water_pct: Optional[Decimal] = Field(None, ge=35, le=70)
    
    # Measurements (cm)
    shoulders_cm: Optional[Decimal] = Field(None, ge=20)
    chest_cm: Optional[Decimal] = Field(None, ge=50)
    waist_cm: Optional[Decimal] = Field(None, ge=40)
    hips_cm: Optional[Decimal] = Field(None, ge=50)
    thigh_cm: Optional[Decimal] = Field(None, ge=30)
    calf_cm: Optional[Decimal] = Field(None, ge=20)
    arm_cm: Optional[Decimal] = Field(None, ge=15)
    neck_cm: Optional[Decimal] = Field(None, ge=15)
    
    source: str = Field(default="manual", pattern="^(manual|ai_scan|smart_scale|derived)$")
    notes: Optional[str] = None


class BodyMetricResponse(BaseModel):
    """Body metric response."""
    id: UUID
    user_id: UUID
    recorded_at: datetime
    
    body_fat_pct: Optional[Decimal] = None
    muscle_mass_kg: Optional[Decimal] = None
    water_pct: Optional[Decimal] = None
    bone_mass_kg: Optional[Decimal] = None
    
    shoulders_cm: Optional[Decimal] = None
    chest_cm: Optional[Decimal] = None
    waist_cm: Optional[Decimal] = None
    hips_cm: Optional[Decimal] = None
    thigh_cm: Optional[Decimal] = None
    calf_cm: Optional[Decimal] = None
    arm_cm: Optional[Decimal] = None
    neck_cm: Optional[Decimal] = None
    
    body_type: Optional[str] = None
    fitness_category: Optional[str] = None
    
    source: str
    notes: Optional[str] = None
    
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BodyMetricListResponse(BaseModel):
    """Paginated body metrics."""
    metrics: list[BodyMetricResponse]
    total: int
    limit: int
    offset: int


class ProgressComparison(BaseModel):
    """Before/after progress comparison."""
    start_date: date
    end_date: date
    
    weight_change_kg: Optional[Decimal] = None
    body_fat_change_pct: Optional[Decimal] = None
    muscle_mass_change_kg: Optional[Decimal] = None
    
    waist_change_cm: Optional[Decimal] = None
    chest_change_cm: Optional[Decimal] = None
    arm_change_cm: Optional[Decimal] = None
    thigh_change_cm: Optional[Decimal] = None
    
    # Progress summary
    overall_progress: str  # "excellent", "good", "moderate", "minimal", "regress"
    primary_achievement: Optional[str] = None
    recommendations: list[str] = []


class BodyGoalCreate(BaseModel):
    """Create body composition goal."""
    target_body_fat_pct: Optional[Decimal] = Field(None, ge=5, le=50)
    target_muscle_mass_kg: Optional[Decimal] = Field(None, ge=10)
    target_weight_kg: Optional[Decimal] = Field(None, ge=30)
    
    target_waist_cm: Optional[Decimal] = None
    target_hips_cm: Optional[Decimal] = None
    target_thigh_cm: Optional[Decimal] = None
    target_arm_cm: Optional[Decimal] = None
    
    target_date: Optional[date] = None
    priority: str = Field(default="balance", pattern="^(fat_loss|muscle_gain|balance)$")


class BodyGoalResponse(BaseModel):
    """Body goal response."""
    id: UUID
    user_id: UUID
    
    target_body_fat_pct: Optional[Decimal] = None
    target_muscle_mass_kg: Optional[Decimal] = None
    target_weight_kg: Optional[Decimal] = None
    
    target_waist_cm: Optional[Decimal] = None
    target_hips_cm: Optional[Decimal] = None
    target_thigh_cm: Optional[Decimal] = None
    target_arm_cm: Optional[Decimal] = None
    
    target_date: Optional[date] = None
    priority: str
    is_active: bool
    
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
