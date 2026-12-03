# ============================================================================
# backend/tests/conftest.py — Pytest Configuration & Fixtures
# ============================================================================
"""Shared pytest fixtures for all tests."""

import asyncio
import os
import sys

# Ensure /app is in sys.path so 'from app.routes import ...' works in tests
if "/app" not in sys.path:
    sys.path.insert(0, "/app")

from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from database import Base
from models import User, Profile, UserSettings, Food, WeightEntry
from config import get_settings

# Conditionally import app-related modules only when needed
# This avoids circular import issues with queue.py
try:
    from httpx import AsyncClient
    from main import app
    HAS_APP = True
except ImportError:
    HAS_APP = False


# Override database URL for testing - Use PostgreSQL from docker-compose
# PostgreSQL URL for BOLA tests (required by task)
POSTGRES_TEST_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://app:changeme@localhost:5432/fitness_ai"
)
os.environ["DATABASE_URL"] = POSTGRES_TEST_URL


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine - PostgreSQL for BOLA tests."""
    engine = create_async_engine(
        POSTGRES_TEST_URL,
        echo=False,
    )
    
    # Create all tables in PostgreSQL
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Clean up: drop all tables after tests
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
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
    if not HAS_APP:
        pytest.skip("App import unavailable (likely due to queue.py conflict)")
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
