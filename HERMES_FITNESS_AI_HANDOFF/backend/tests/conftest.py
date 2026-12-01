# ============================================================================
# backend/tests/conftest.py — Pytest Configuration & Fixtures
# ============================================================================
"""Shared pytest fixtures for all tests."""

import asyncio
import os
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from httpx import AsyncClient

from backend.database import Base
from backend.main import app
from backend.models import User, Profile, UserSettings, Food, WeightEntry
from backend.config import get_settings


# Override database URL for testing
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    await engine.dispose()


@pytest.fixture
async def test_session(test_engine):
    """Create test database session."""
    async_session = sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def test_user(test_session):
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
    
    test_session.add(user)
    test_session.add(profile)
    test_session.add(settings)
    await test_session.flush()
    
    return user


@pytest.fixture
async def test_weight_entry(test_session, test_user):
    """Create test weight entry."""
    entry = WeightEntry(
        id=uuid4(),
        user_id=test_user.id,
        measured_at=datetime.utcnow(),
        weight_kg=Decimal("75.5"),
        source="manual"
    )
    
    test_session.add(entry)
    await test_session.flush()
    
    return entry


@pytest.fixture
async def async_client():
    """Create async HTTP client for testing."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
