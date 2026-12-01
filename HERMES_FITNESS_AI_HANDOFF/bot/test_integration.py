# ============================================================================
# bot/test_integration.py — Bot-Backend Integration Test
# ============================================================================
"""Test script to verify bot-backend integration."""

import asyncio
import sys
from bot.client import BackendClient
from bot.config import config


async def test_bot_integration():
    """Test bot integration with backend."""
    print("=" * 60)
    print("Bot-Backend Integration Test")
    print("=" * 60)
    
    # Check configuration
    print("\n1. Configuration Check:")
    print(f"   Backend URL: {config.BACKEND_URL}")
    print(f"   Database URL: {'[SET]' if config.DATABASE_URL else '[MISSING]'}")
    print(f"   Redis URL: {config.REDIS_URL}")
    print(f"   Bot Token: {'[SET]' if config.TELEGRAM_BOT_TOKEN else '[MISSING]'}")
    
    if not config.TELEGRAM_BOT_TOKEN:
        print("\n❌ TELEGRAM_BOT_TOKEN not set!")
        return False
    
    # Create client
    client = BackendClient()
    
    try:
        # Test 1: Health check
        print("\n2. Backend Health Check:")
        try:
            health = await client.health_check()
            print(f"   ✅ Backend healthy: {health}")
        except Exception as e:
            print(f"   ❌ Health check failed: {e}")
            return False
        
        # Test 2: Authentication (test user)
        print("\n3. Authentication Test:")
        test_telegram_id = 999888777
        try:
            auth_data = await client.authenticate_telegram(test_telegram_id, "test_bot_user")
            print(f"   ✅ Authenticated: {auth_data.get('user_id', 'N/A')}")
        except Exception as e:
            print(f"   ❌ Authentication failed: {e}")
            return False
        
        # Test 3: Dashboard
        print("\n4. Dashboard Test:")
        try:
            dashboard = await client.get_dashboard()
            print(f"   ✅ Dashboard data: {len(dashboard)} fields")
            print(f"      Calories: {dashboard.get('calories_consumed', 0)}/{dashboard.get('calories_target', 0)}")
        except Exception as e:
            print(f"   ❌ Dashboard failed: {e}")
            return False
        
        # Test 4: Add water
        print("\n5. Add Water Test:")
        try:
            result = await client.add_water(250)
            print(f"   ✅ Water added: {result}")
        except Exception as e:
            print(f"   ❌ Add water failed: {e}")
            return False
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
        return True
    
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        await client.close()


if __name__ == "__main__":
    success = asyncio.run(test_bot_integration())
    sys.exit(0 if success else 1)
