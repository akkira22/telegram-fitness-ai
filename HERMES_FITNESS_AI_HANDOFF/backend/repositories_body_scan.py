# ============================================================================
# backend/repositories_body_scan.py — Body Scan Data Access Layer
# ============================================================================
"""Repository pattern for body scan operations."""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, desc, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.models_body_scan import BodyScan, BodyMetric, BodyGoal


class BodyScanRepository:
    """Body scan data access."""
    
    @staticmethod
    async def create(session: AsyncSession, scan: BodyScan) -> BodyScan:
        """Create new body scan."""
        session.add(scan)
        await session.flush()
        return scan
    
    @staticmethod
    async def get_by_id(session: AsyncSession, scan_id: UUID) -> Optional[BodyScan]:
        """Get body scan by ID."""
        result = await session.execute(
            select(BodyScan).where(BodyScan.id == scan_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def update(session: AsyncSession, scan: BodyScan) -> BodyScan:
        """Update body scan."""
        await session.merge(scan)
        return scan
    
    @staticmethod
    async def get_by_user(
        session: AsyncSession,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[list[BodyScan], int]:
        """Get user's body scans with pagination."""
        # Get total count
        count_result = await session.execute(
            select(func.count(BodyScan.id)).where(
                and_(BodyScan.user_id == user_id, BodyScan.is_deleted == False)
            )
        )
        total = count_result.scalar() or 0
        
        # Get paginated results
        result = await session.execute(
            select(BodyScan)
            .where(and_(BodyScan.user_id == user_id, BodyScan.is_deleted == False))
            .order_by(desc(BodyScan.created_at))
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all(), total
    
    @staticmethod
    async def get_latest_by_type(
        session: AsyncSession,
        user_id: UUID,
        scan_type: str,
    ) -> Optional[BodyScan]:
        """Get latest scan of specific type."""
        result = await session.execute(
            select(BodyScan)
            .where(and_(
                BodyScan.user_id == user_id,
                BodyScan.scan_type == scan_type,
                BodyScan.status == "completed",
                BodyScan.is_deleted == False
            ))
            .order_by(desc(BodyScan.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()


class BodyMetricRepository:
    """Body metric data access."""
    
    @staticmethod
    async def create(session: AsyncSession, metric: BodyMetric) -> BodyMetric:
        """Create new body metric."""
        session.add(metric)
        await session.flush()
        return metric
    
    @staticmethod
    async def get_by_id(session: AsyncSession, metric_id: UUID) -> Optional[BodyMetric]:
        """Get body metric by ID."""
        result = await session.execute(
            select(BodyMetric).where(BodyMetric.id == metric_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_user(
        session: AsyncSession,
        user_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[BodyMetric], int]:
        """Get user's body metrics with optional date range."""
        conditions = [BodyMetric.user_id == user_id, BodyMetric.is_deleted == False]
        
        if start_date:
            conditions.append(BodyMetric.recorded_at >= start_date)
        if end_date:
            conditions.append(BodyMetric.recorded_at <= end_date)
        
        # Count total
        count_result = await session.execute(
            select(func.count(BodyMetric.id)).where(and_(*conditions))
        )
        total = count_result.scalar() or 0
        
        # Get paginated results
        result = await session.execute(
            select(BodyMetric)
            .where(and_(*conditions))
            .order_by(desc(BodyMetric.recorded_at))
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all(), total
    
    @staticmethod
    async def get_latest(
        session: AsyncSession,
        user_id: UUID,
    ) -> Optional[BodyMetric]:
        """Get latest body metric for user."""
        result = await session.execute(
            select(BodyMetric)
            .where(and_(BodyMetric.user_id == user_id, BodyMetric.is_deleted == False))
            .order_by(desc(BodyMetric.recorded_at))
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_closest_before(
        session: AsyncSession,
        user_id: UUID,
        target_date: date,
    ) -> Optional[BodyMetric]:
        """Get closest metric before target date."""
        result = await session.execute(
            select(BodyMetric)
            .where(and_(
                BodyMetric.user_id == user_id,
                BodyMetric.recorded_at <= datetime.combine(target_date, datetime.min.time()),
                BodyMetric.is_deleted == False
            ))
            .order_by(desc(BodyMetric.recorded_at))
            .limit(1)
        )
        return result.scalar_one_or_none()


class BodyGoalRepository:
    """Body goal data access."""
    
    @staticmethod
    async def create(session: AsyncSession, goal: BodyGoal) -> BodyGoal:
        """Create new body goal."""
        session.add(goal)
        await session.flush()
        return goal
    
    @staticmethod
    async def get_by_id(session: AsyncSession, goal_id: UUID) -> Optional[BodyGoal]:
        """Get body goal by ID."""
        result = await session.execute(
            select(BodyGoal).where(BodyGoal.id == goal_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_active_goal(
        session: AsyncSession,
        user_id: UUID,
    ) -> Optional[BodyGoal]:
        """Get user's active body goal."""
        result = await session.execute(
            select(BodyGoal)
            .where(and_(BodyGoal.user_id == user_id, BodyGoal.is_active == True))
            .order_by(desc(BodyGoal.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_user(
        session: AsyncSession,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[list[BodyGoal], int]:
        """Get user's body goals."""
        count_result = await session.execute(
            select(func.count(BodyGoal.id)).where(BodyGoal.user_id == user_id)
        )
        total = count_result.scalar() or 0
        
        result = await session.execute(
            select(BodyGoal)
            .where(BodyGoal.user_id == user_id)
            .order_by(desc(BodyGoal.created_at))
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all(), total
    
    @staticmethod
    async def deactivate_user_goals(session: AsyncSession, user_id: UUID) -> int:
        """Deactivate all user's active goals."""
        result = await session.execute(
            select(BodyGoal)
            .where(and_(BodyGoal.user_id == user_id, BodyGoal.is_active == True))
        )
        goals = result.scalars().all()
        
        for goal in goals:
            goal.is_active = False
        
        await session.flush()
        return len(goals)
    
    @staticmethod
    async def update(session: AsyncSession, goal: BodyGoal) -> BodyGoal:
        """Update body goal."""
        await session.merge(goal)
        return goal
