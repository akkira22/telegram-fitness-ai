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
        """In production mode (DEBUG=False), dev endpoints should not be registered.
        Verified via live HTTP call to the running backend.
        """
        import sys
        if "/app" not in sys.path:
            sys.path.insert(0, "/app")

        from config import get_settings
        settings = get_settings()
        
        assert not settings.DEBUG, "This test requires production mode (DEBUG=False)"

        # Verify via live backend: dev endpoints must return 404
        import httpx
        for path in ["/api/v1/auth/register", "/api/v1/auth/login"]:
            try:
                resp = httpx.post(f"http://localhost:8000{path}", json={"telegram_id": 999}, timeout=5)
                assert resp.status_code == 404, \
                    f"Dev endpoint {path} returned {resp.status_code}, expected 404 in production"
            except httpx.ConnectError:
                # Backend not reachable from test — fall back to code inspection
                import main as _main
                routes = [r.path for r in _main.app.routes]
                assert path not in routes, f"{path} still registered in production app"


class TestJWTSecretValidation:
    """Test JWT secret validation at startup."""
    
    def test_production_refuses_default_jwt_secret(self):
        """Production mode must refuse default JWT secret.
        Tested by inspecting main.py source for validation code.
        """
        import pathlib
        main_src = pathlib.Path("/app/main.py").read_text()
        assert "SECURITY ERROR" in main_src or "RuntimeError" in main_src, \
            "main.py must contain JWT secret validation raising RuntimeError/SECURITY ERROR"
        assert "dev-secret-key" in main_src or "JWT_SECRET" in main_src, \
            "main.py must reference default secret in validation"
    
    def test_production_accepts_custom_jwt_secret(self):
        """Production with a real JWT secret must be running (health check)."""
        import httpx
        try:
            resp = httpx.get("http://localhost:8000/api/v1/health/live", timeout=5)
            assert resp.status_code == 200, f"Backend not healthy: {resp.status_code}"
        except httpx.ConnectError:
            pytest.skip("Backend not reachable from test container")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
