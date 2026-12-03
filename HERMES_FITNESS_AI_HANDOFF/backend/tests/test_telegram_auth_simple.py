# ============================================================================
# backend/tests/test_telegram_auth_simple.py — Standalone Auth Tests
# ============================================================================
"""
Standalone security tests for Telegram authentication (no DB required).
"""

import hashlib
import hmac
import sys
import os
from datetime import datetime, timedelta
from urllib.parse import urlencode

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from security import validate_telegram_init_data


def test_invalid_hash_rejected():
    """Forged initData with invalid hash must be rejected."""
    # Mock bot token temporarily
    import config
    original_token = config.get_settings().TELEGRAM_BOT_TOKEN
    config.get_settings.cache_clear()
    os.environ["TELEGRAM_BOT_TOKEN"] = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
    
    try:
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
        assert result is None, "❌ FAIL: Invalid hash should be rejected"
        print("✅ PASS: Invalid hash rejected")
        
    finally:
        config.get_settings.cache_clear()


def test_expired_auth_date_rejected():
    """initData older than 24 hours must be rejected."""
    import config
    bot_token = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
    config.get_settings.cache_clear()
    os.environ["TELEGRAM_BOT_TOKEN"] = bot_token
    
    try:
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
        assert result is None, "❌ FAIL: Expired initData should be rejected"
        print("✅ PASS: Expired initData rejected")
        
    finally:
        config.get_settings.cache_clear()


def test_valid_init_data_accepted():
    """Valid, fresh initData with correct hash should be accepted."""
    import config
    bot_token = "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
    config.get_settings.cache_clear()
    os.environ["TELEGRAM_BOT_TOKEN"] = bot_token
    
    try:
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
        assert result is not None, "❌ FAIL: Valid initData should be accepted"
        assert result["telegram_id"] == 12345, f"❌ FAIL: telegram_id mismatch: {result['telegram_id']}"
        assert result["username"] == "testuser", f"❌ FAIL: username mismatch: {result['username']}"
        assert result["first_name"] == "Test", f"❌ FAIL: first_name mismatch: {result['first_name']}"
        print("✅ PASS: Valid initData accepted with correct parsing")
        
    finally:
        config.get_settings.cache_clear()


if __name__ == "__main__":
    print("\n" + "="*70)
    print("🔒 SECURITY TEST: Telegram Authentication Validation")
    print("="*70 + "\n")
    
    try:
        test_invalid_hash_rejected()
        test_expired_auth_date_rejected()
        test_valid_init_data_accepted()
        
        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED")
        print("="*70 + "\n")
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
