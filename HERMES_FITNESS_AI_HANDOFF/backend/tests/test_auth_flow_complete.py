# ============================================================================
# backend/tests/test_auth_flow_complete.py — Complete Auth Flow Tests
# ============================================================================
"""Integration tests for complete authentication flow."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from main import app
from database import get_db
from models import User
from repositories import UserRepository


@pytest.mark.asyncio
async def test_complete_auth_flow(db_session: AsyncSession):
    """Test complete auth flow: register -> get token -> call /me."""
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Step 1: Register a new user
        register_data = {
            "telegram_id": 999888777,
            "username": "test_user_complete",
        }
        
        response = await client.post("/api/v1/auth/register", json=register_data)
        assert response.status_code == 200, f"Register failed: {response.text}"
        
        auth_data = response.json()
        assert "access_token" in auth_data
        assert auth_data["token_type"] == "bearer"
        
        access_token = auth_data["access_token"]
        print(f"\n✓ Registered user, got token: {access_token[:30]}...")
        
        # Step 2: Call /me with the token
        headers = {"Authorization": f"Bearer {access_token}"}
        
        me_response = await client.get("/api/v1/me", headers=headers)
        print(f"\n/me response status: {me_response.status_code}")
        print(f"/me response body: {me_response.text}")
        
        assert me_response.status_code == 200, f"/me failed: {me_response.text}"
        
        profile = me_response.json()
        
        # Step 3: Verify profile data
        assert profile["telegram_id"] == 999888777
        assert profile["username"] == "test_user_complete"
        assert profile["status"] == "active"
        assert "id" in profile
        assert "created_at" in profile
        
        # Check that profile/settings/goal were created
        assert profile.get("profile") is not None
        assert profile.get("settings") is not None
        # active_goal may be None initially
        
        print(f"\n✓ /me returned valid profile: {profile['id']}")


@pytest.mark.asyncio
async def test_me_without_token(db_session: AsyncSession):
    """Test /me without token returns 401."""
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/me")
        
        assert response.status_code == 401
        assert "detail" in response.json()
        
        print(f"\n✓ /me without token returns 401: {response.json()['detail']}")


@pytest.mark.asyncio
async def test_me_with_invalid_token(db_session: AsyncSession):
    """Test /me with invalid token returns 401."""
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        headers = {"Authorization": "Bearer invalid_token_12345"}
        response = await client.get("/api/v1/me", headers=headers)
        
        assert response.status_code == 401
        assert "detail" in response.json()
        
        print(f"\n✓ /me with invalid token returns 401: {response.json()['detail']}")


@pytest.mark.asyncio
async def test_me_with_malformed_header(db_session: AsyncSession):
    """Test /me with malformed Authorization header returns 401."""
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Missing "Bearer " prefix
        headers = {"Authorization": "token_without_bearer_prefix"}
        response = await client.get("/api/v1/me", headers=headers)
        
        assert response.status_code == 401
        assert "detail" in response.json()
        
        print(f"\n✓ /me with malformed header returns 401: {response.json()['detail']}")


@pytest.mark.asyncio
async def test_login_then_me(db_session: AsyncSession):
    """Test login with existing user, then call /me."""
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Step 1: Register user
        register_data = {
            "telegram_id": 111222333,
            "username": "login_test_user",
        }
        
        response = await client.post("/api/v1/auth/register", json=register_data)
        assert response.status_code == 200
        
        # Step 2: Login with same telegram_id
        login_data = {
            "telegram_id": 111222333,
        }
        
        response = await client.post("/api/v1/auth/login", json=login_data)
        assert response.status_code == 200
        
        auth_data = response.json()
        access_token = auth_data["access_token"]
        
        print(f"\n✓ Logged in, got token: {access_token[:30]}...")
        
        # Step 3: Call /me
        headers = {"Authorization": f"Bearer {access_token}"}
        me_response = await client.get("/api/v1/me", headers=headers)
        
        assert me_response.status_code == 200
        profile = me_response.json()
        
        assert profile["telegram_id"] == 111222333
        assert profile["username"] == "login_test_user"
        
        print(f"\n✓ /me after login returned valid profile: {profile['id']}")


@pytest.mark.asyncio
async def test_me_profile_alternate_endpoint(db_session: AsyncSession):
    """Test /me/profile alternate endpoint."""
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Register user
        register_data = {
            "telegram_id": 444555666,
            "username": "alternate_endpoint_test",
        }
        
        response = await client.post("/api/v1/auth/register", json=register_data)
        assert response.status_code == 200
        
        access_token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}
        
        # Call /me/profile
        response = await client.get("/api/v1/me/profile", headers=headers)
        
        assert response.status_code == 200
        profile = response.json()
        
        assert profile["telegram_id"] == 444555666
        assert profile["username"] == "alternate_endpoint_test"
        
        print(f"\n✓ /me/profile returned valid profile: {profile['id']}")
