# ============================================================================
# backend/tests/test_auth_security.py — Security Tests for Auth
# ============================================================================
"""
Critical security tests for authentication vulnerabilities.

Tests:
1. Telegram authentication with invalid hash must be rejected
2. Telegram authentication with expired auth_date must be rejected  
3. Dev endpoints (/auth/register, /auth/login) blocked in production
"""

import hashlib
import hmac
import pytest
from datetime import datetime, timedelta
from urllib.parse import urlencode

from security import validate_telegram_init_data
from config import get_settings


class TestTelegramAuthValidation:
    """Test Telegram initData validation."""
    
    def test_invalid_hash_rejected(self, monkeypatch):
        """Forged initData with invalid hash must be rejected."""
        settings = get_settings()
        
        # Mock TELEGRAM_BOT_TOKEN
        monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11")
        
        # Create fake initData with wrong hash
        auth_date = int(datetime.utcnow().timestamp())
        user_data = '{"id":12345,"first_name":"Test","username":"testuser"}'
        
        init_data_dict = {
            "auth_date": str(auth_date),
            "user": user_data,
            "hash": "FAKE_HASH_12345"  # Invalid hash
        }
        init_data = urlencode(init_data_dict)
        
        # Validation should fail
        result = validate_telegram_init_data(init_data)
        assert result is None, "Invalid hash should be rejected"
    
    def test_expired_auth_date_rejected(self, monkeypatch):
        """initData older than 24 hours must be rejected."""
        settings = get_settings()
        bot_token = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
        monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", bot_token)
        
        # Create expired auth_date (25 hours ago)
        auth_date = int((datetime.utcnow() - timedelta(hours=25)).timestamp())
        user_data = '{"id":12345,"first_name":"Test","username":"testuser"}'
        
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
        
        init_data_dict = {
            "auth_date": str(auth_date),
            "user": user_data,
            "hash": hash_value
        }
        init_data = urlencode(init_data_dict)
        
        # Validation should fail due to expired auth_date
        result = validate_telegram_init_data(init_data)
        assert result is None, "Expired initData should be rejected"
    
    def test_valid_init_data_accepted(self, monkeypatch):
        """Valid, fresh initData with correct hash should be accepted."""
        settings = get_settings()
        bot_token = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
        monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", bot_token)
        
        # Create fresh auth_date
        auth_date = int(datetime.utcnow().timestamp())
        user_data = '{"id":12345,"first_name":"Test","username":"testuser"}'
        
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
        
        init_data_dict = {
            "auth_date": str(auth_date),
            "user": user_data,
            "hash": hash_value
        }
        init_data = urlencode(init_data_dict)
        
        # Validation should succeed
        result = validate_telegram_init_data(init_data)
        assert result is not None, "Valid initData should be accepted"
        assert result["telegram_id"] == 12345
        assert result["username"] == "testuser"
        assert result["first_name"] == "Test"


class TestDevEndpointsBlocked:
    """Test that dev endpoints are blocked in production."""
    
    def test_dev_endpoints_not_registered_in_production(self):
        """In production mode (DEBUG=False), dev endpoints should not be registered."""
        # This test verifies the router isn't included
        # In practice, we'd test with TestClient
        from config import get_settings
        settings = get_settings()
        
        # If DEBUG=False, dev router should not be in the app
        if not settings.DEBUG:
            from main import app
            routes = [route.path for route in app.routes]
            
            # Dev endpoints should not exist
            assert "/api/v1/auth/register" not in routes or settings.DEBUG, \
                "Dev endpoint /auth/register should not be registered in production"
            assert "/api/v1/auth/login" not in routes or settings.DEBUG, \
                "Dev endpoint /auth/login should not be registered in production"


class TestJWTSecretValidation:
    """Test JWT secret validation at startup."""
    
    def test_production_refuses_default_jwt_secret(self, monkeypatch):
        """Production mode (DEBUG=False) must refuse default JWT secret."""
        # This should raise RuntimeError when importing main.py with DEBUG=False and default secret
        import os
        monkeypatch.setenv("DEBUG", "False")
        monkeypatch.setenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
        
        with pytest.raises(RuntimeError, match="SECURITY ERROR"):
            # Force reload settings and trigger validation
            from importlib import reload
            import config
            reload(config)
            import main
            reload(main)
    
    def test_production_accepts_custom_jwt_secret(self, monkeypatch):
        """Production mode (DEBUG=False) with custom JWT secret should start."""
        import os
        monkeypatch.setenv("DEBUG", "False")
        monkeypatch.setenv("JWT_SECRET_KEY", "secure-random-key-32-bytes-long-at-least")
        
        # Should not raise
        try:
            from importlib import reload
            import config
            reload(config)
            import main
            reload(main)
        except RuntimeError as e:
            if "SECURITY ERROR" in str(e):
                pytest.fail("Should not raise security error with custom JWT secret")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
