# ============================================================================
# backend/security.py — Telegram Auth & JWT Token Management
# ============================================================================
"""Telegram initData validation and JWT token generation/verification."""

import hashlib
import hmac
import json
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import parse_qs

from jose import JWTError, jwt
from config import get_settings

settings = get_settings()


def validate_telegram_init_data(init_data: str) -> Optional[dict]:
    """
    Validate Telegram initData signature per official Telegram documentation.
    
    Reference: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    
    Args:
        init_data: URL-encoded string from Telegram WebApp
        
    Returns:
        Parsed data dict if valid, None otherwise
    """
    if not settings.TELEGRAM_BOT_TOKEN:
        return None
    
    try:
        # Parse init_data
        parsed = parse_qs(init_data)
        hash_value = parsed.get("hash", [None])[0]
        auth_date_str = parsed.get("auth_date", [None])[0]
        
        if not hash_value or not auth_date_str:
            return None
        
        # Check auth_date is not older than 24 hours (86400 seconds)
        auth_date = int(auth_date_str)
        current_timestamp = int(datetime.utcnow().timestamp())
        if current_timestamp - auth_date > 86400:
            return None
        
        # Remove hash from data
        data_check_string = "\n".join(
            f"{k}={v[0]}" for k, v in sorted(parsed.items())
            if k != "hash"
        )
        
        # Calculate signature per Telegram spec:
        # secret_key = HMAC-SHA256("WebAppData", bot_token)
        # hash = HMAC-SHA256(data_check_string, secret_key)
        secret_key = hmac.new(
            b"WebAppData",
            settings.TELEGRAM_BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()
        
        expected_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        if hash_value != expected_hash:
            return None
        
        # Parse user data
        user_data = json.loads(parsed.get("user", [None])[0] or "{}")
        
        return {
            "telegram_id": user_data.get("id"),
            "username": user_data.get("username"),
            "first_name": user_data.get("first_name"),
        }
    except Exception:
        return None


def create_access_token(user_id: str, telegram_id: int) -> str:
    """Create JWT access token."""
    payload = {
        "sub": str(user_id),
        "telegram_id": telegram_id,
        "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRY_MINUTES),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )


def verify_access_token(token: str) -> Optional[dict]:
    """Verify and decode JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError:
        return None
