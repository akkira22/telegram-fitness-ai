# ============================================================================
# backend/models_body_scan.py — Body Scan & Composition Models
# ============================================================================
"""Body scan, composition analysis, and body measurements."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Column, Date, DateTime, ForeignKey, Integer, Numeric, String, 
    Text, Boolean, Index, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID, JSONB
from sqlalchemy.orm import relationship

from backend.database import Base


class BodyScan(Base):
    """Body scan session with photo and analysis."""
    __tablename__ = "body_scans"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    scan_type = Column(String(50), nullable=False)  # "front", "side", "back", "full"
    photo_url = Column(String(1024), nullable=False)
    photo_storage_key = Column(String(512), nullable=True)
    
    # Analysis results
    body_composition = Column(JSONB, nullable=True)  # {body_fat_pct, muscle_pct, water_pct}
    body_type_estimate = Column(String(50), nullable=True)  # "ectomorph", "mesomorph", "endomorph"
    posture_analysis = Column(JSONB, nullable=True)
    
    # AI metadata
    ai_model = Column(String(100), nullable=False, server_default="omniglot_v2")
    confidence_score = Column(Numeric(3, 2), nullable=True)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Status
    status = Column(String(50), nullable=False, server_default="pending")  # pending, processing, completed, error
    error_message = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP", index=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        CheckConstraint("scan_type IN ('front', 'side', 'back', 'full')", name="check_body_scans_type"),
        CheckConstraint("status IN ('pending', 'processing', 'completed', 'error')", name="check_body_scans_status"),
        Index("ix_body_scans_user_date", "user_id", "created_at"),
    )

    user = relationship("User", foreign_keys=[user_id])


class BodyMetric(Base):
    """Aggregated body metrics from scans and manual measurements."""
    __tablename__ = "body_metrics"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_at = Column(DateTime(timezone=True), nullable=False)
    
    # Body composition
    body_fat_pct = Column(Numeric(5, 2), nullable=True)
    muscle_mass_kg = Column(Numeric(6, 2), nullable=True)
    water_pct = Column(Numeric(5, 2), nullable=True)
    bone_mass_kg = Column(Numeric(6, 2), nullable=True)
    
    # Measurements (cm)
    shoulders_cm = Column(Numeric(5, 2), nullable=True)
    chest_cm = Column(Numeric(5, 2), nullable=True)
    waist_cm = Column(Numeric(5, 2), nullable=True)
    hips_cm = Column(Numeric(5, 2), nullable=True)
    thigh_cm = Column(Numeric(5, 2), nullable=True)
    calf_cm = Column(Numeric(5, 2), nullable=True)
    arm_cm = Column(Numeric(5, 2), nullable=True)
    neck_cm = Column(Numeric(5, 2), nullable=True)
    
    # Derived metrics
    body_type = Column(String(50), nullable=True)  # ectomorph, mesomorph, endomorph
    fitness_category = Column(String(50), nullable=True)  # sedentary, lightly_active, etc
    
    # Source & metadata
    source = Column(String(50), nullable=False, server_default="manual")  # manual, ai_scan, smart_scale
    scan_id = Column(PostgresUUID(as_uuid=True), ForeignKey("body_scans.id"), nullable=True)
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    is_deleted = Column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        CheckConstraint("source IN ('manual', 'ai_scan', 'smart_scale', 'derived')", name="check_metrics_source"),
        Index("ix_body_metrics_user_date", "user_id", "recorded_at"),
    )

    user = relationship("User", foreign_keys=[user_id])
    scan = relationship("BodyScan", foreign_keys=[scan_id])


class BodyGoal(Base):
    """Body composition and measurement goals."""
    __tablename__ = "body_goals"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, server_default="gen_random_uuid()")
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Goals
    target_body_fat_pct = Column(Numeric(5, 2), nullable=True)
    target_muscle_mass_kg = Column(Numeric(6, 2), nullable=True)
    target_weight_kg = Column(Numeric(6, 2), nullable=True)
    
    # Measurement goals (cm)
    target_waist_cm = Column(Numeric(5, 2), nullable=True)
    target_hips_cm = Column(Numeric(5, 2), nullable=True)
    target_thigh_cm = Column(Numeric(5, 2), nullable=True)
    target_arm_cm = Column(Numeric(5, 2), nullable=True)
    
    target_date = Column(Date, nullable=True)
    priority = Column(String(50), nullable=False, server_default="balance")  # fat_loss, muscle_gain, balance
    is_active = Column(Boolean, nullable=False, server_default="true")
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default="CURRENT_TIMESTAMP")

    __table_args__ = (
        CheckConstraint("priority IN ('fat_loss', 'muscle_gain', 'balance')", name="check_goals_priority"),
        Index("ix_body_goals_user_active", "user_id", "is_active"),
    )

    user = relationship("User", foreign_keys=[user_id])
