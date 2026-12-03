# ============================================================================
# backend/tests/test_me_endpoint.py — E2E Test for /me Endpoint
# ============================================================================
"""
End-to-end test for the complete auth flow:
Telegram initData → validation → JWT → /me endpoint

Tests the full path:
1. Valid Telegram initData signature
2. Backend validates and creates JWT
3. JWT is used in Authorization header
4. /me endpoint returns correct user profile
"""

import hashlib
import hmac
import pytest
from datetime import datetime
from urllib.parse import urlencode
from uuid import UUID

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from main import app
from models import User, Profile, UserSettings
from repositories import UserRepository
from config import get_settings


@pytest.mark.asyncio
async def test_me_endpoint_e2e_flow(test_session: AsyncSession, monkeypatch):
    """
    E2E Test: Telegram initData → JWT → /me endpoint
    
    Flow:
    1. Create a valid Telegram initData with correct HMAC-SHA256 signature
    2. Send to /auth/telegram endpoint
    3. Receive JWT token
    4. Use JWT in Authorization header to call /me
    5. Verify /me returns correct user profile
    """
    settings = get_settings()
    
    # Mock bot token for test
    bot_token = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", bot_token)
    
    # Step 1: Create valid Telegram initData
    telegram_id = 999888777
    username = "e2e_testuser"
    first_name = "E2E Test"
    
    auth_date = int(datetime.utcnow().timestamp())
    user_data = f'{{"id":{telegram_id},"first_name":"{first_name}","username":"{username}"}}'
    
    # Calculate correct hash per Telegram spec
    data_check_dict = {
        "auth_date": str(auth_date),
        "user": user_data,
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(data_check_dict.items()))
    
    secret_key = hmac.new(
        b"WebAppData",
        bot_token.encode(),
        hashlib.sha256
    ).digest()
    
    hash_value = hmac.new(
        secret_key,
        data_check_string.encode(),
        hashlib.sha256
    ).hexdigest()
    
    init_data = urlencode({
        "auth_date": str(auth_date),
        "user": user_data,
        "hash": hash_value
    })
    
    # Step 2: Send initData to /auth/telegram
    async with AsyncClient(app=app, base_url="http://test") as client:
        auth_response = await client.post(
            "/api/v1/auth/telegram",
            json={"initData": init_data}
        )
    
    assert auth_response.status_code == 200, f"Auth failed: {auth_response.text}"
    auth_data = auth_response.json()
    
    assert "access_token" in auth_data
    assert auth_data["user"]["telegram_id"] == telegram_id
    assert auth_data["user"]["username"] == username
    
    access_token = auth_data["access_token"]
    user_id = auth_data["user"]["id"]
    
    # Step 3: Use JWT to call /me endpoint
    async with AsyncClient(app=app, base_url="http://test") as client:
        me_response = await client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
    
    assert me_response.status_code == 200, f"/me failed: {me_response.text}"
    me_data = me_response.json()
    
    # Step 4: Verify /me returns correct profile
    assert me_data["id"] == user_id
    assert me_data["telegram_id"] == telegram_id
    assert me_data["username"] == username
    assert me_data["first_name"] == first_name
    assert me_data["status"] == "active"
    
    # Verify profile exists
    assert "profile" in me_data
    
    print("✅ E2E Test passed: Telegram initData → JWT → /me endpoint")


@pytest.mark.asyncio
async def test_me_endpoint_requires_auth(test_session: AsyncSession):
    """Test: /me endpoint returns 401 without Authorization header."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/me")
    
    assert response.status_code == 401
    assert "Authorization" in response.json()["detail"] or "auth" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_me_endpoint_rejects_invalid_token(test_session: AsyncSession):
    """Test: /me endpoint returns 401 with invalid JWT."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/me",
            headers={"Authorization": "Bearer invalid.jwt.token"}
        )
    
    assert response.status_code == 401
    assert "token" in response.json()["detail"].lower() or "invalid" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_me_endpoint_rejects_expired_token(test_session: AsyncSession):
    """Test: /me endpoint returns 401 with expired JWT."""
    from jose import jwt
    from datetime import timedelta
    
    settings = get_settings()
    
    # Create expired token (expired 1 hour ago)
    expired_payload = {
        "sub": "00000000-0000-0000-0000-000000000000",
        "telegram_id": 123456,
        "exp": datetime.utcnow() - timedelta(hours=1),
        "iat": datetime.utcnow() - timedelta(hours=2),
    }
    
    expired_token = jwt.encode(
        expired_payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {expired_token}"}
        )
    
    assert response.status_code == 401
    assert "token" in response.json()["detail"].lower() or "expired" in response.json()["detail"].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
