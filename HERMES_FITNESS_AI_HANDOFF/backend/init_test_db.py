"""Quick script to create database schema and test user for /me endpoint debugging."""

import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

# Import models to register them with Base
from models import Base, User, Profile, UserSettings
from config import get_settings

settings = get_settings()

async def init_db():
    """Initialize database with schema."""
    engine = create_async_engine(settings.DATABASE_URL, echo=True)
    
    async with engine.begin() as conn:
        # Drop all tables
        await conn.run_sync(Base.metadata.drop_all)
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
    
    print("✓ Database schema created")
    
    # Create a test user
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        user = User(
            telegram_id=999888,
            username="testuser",
            first_name="Test",
            status="active"
        )
        session.add(user)
        await session.flush()
        
        # Create profile
        profile = Profile(user_id=user.id)
        session.add(profile)
        
        # Create settings
        settings_obj = UserSettings(user_id=user.id)
        session.add(settings_obj)
        
        await session.commit()
        
        print(f"✓ Test user created: id={user.id}, telegram_id={user.telegram_id}")
        return str(user.id)

if __name__ == "__main__":
    user_id = asyncio.run(init_db())
    print(f"\nTest user UUID: {user_id}")
    print("\nNow you can:")
    print("1. Register: curl -X POST http://127.0.0.1:8001/api/v1/auth/register -H 'Content-Type: application/json' -d '{\"telegram_id\": 999888}'")
    print("2. Extract the access_token from response")
    print("3. Test /me: curl -H 'Authorization: Bearer <token>' http://127.0.0.1:8001/api/v1/me")
