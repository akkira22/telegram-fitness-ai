# ============================================================================
# backend/tests/test_mvp_integration.py — Full MVP Integration Tests
# ============================================================================
"""End-to-end integration tests for MVP-BACKEND-CORE."""

import asyncio
import pytest
from datetime import datetime, date, timedelta
from decimal import Decimal
from uuid import uuid4
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from httpx import AsyncClient

from backend.database import Base
from backend.main import app
from backend.models import User, Profile, UserSettings, FoodEntry, FoodEntryItem, Food, WeightEntry
from backend.security import create_access_token
from backend.repositories import UserRepository


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine):
    """Get test session."""
    async_session = sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def test_user(db_session):
    """Create test user."""
    user = User(
        id=uuid4(),
        telegram_id=123456789,
        username="testuser",
        first_name="Test",
        status="active"
    )
    profile = Profile(user_id=user.id)
    settings = UserSettings(user_id=user.id)
    
    db_session.add(user)
    db_session.add(profile)
    db_session.add(settings)
    await db_session.flush()
    return user


@pytest.mark.asyncio
async def test_health_live():
    """Test health/live endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/health/live")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "alive"


@pytest.mark.asyncio
async def test_health_ready():
    """Test health/ready endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/health/ready")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data


@pytest.mark.asyncio
async def test_root():
    """Test root endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "online"
