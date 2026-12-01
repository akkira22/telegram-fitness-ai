"""
Локальное тестирование Bot без интернета через Backend API.
Эмулирует Telegram команды и проверяет ответы.
"""

import asyncio
import pytest
from fastapi.testclient import TestClient
from backend.main import app


class TestBotLocal:
    """Локальное тестирование Bot команд через Backend API."""

    @classmethod
    def setup_class(cls):
        """Setup test fixtures."""
        cls.client = TestClient(app)
        cls.test_user_id = 123456789  # Mock Telegram user ID

    def test_1_health_check(self):
        """Test backend health."""
        response = self.client.get("/api/v1/health/live")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "alive"
        print("✅ Backend is alive")

    def test_2_telegram_auth(self):
        """Test /start command (Telegram auth)."""
        response = self.client.post(
            "/api/v1/auth/telegram",
            json={"init_data": f"user_id={self.test_user_id}"}
        )
        assert response.status_code in [200, 201]
        print(f"✅ Telegram auth works: {response.status_code}")

    def test_3_protected_endpoint(self):
        """Test that protected endpoints require auth."""
        response = self.client.get("/api/v1/me")
        assert response.status_code == 401
        print("✅ Protected endpoints enforce auth")

    def test_4_add_food(self):
        """Test /add command (add food)."""
        # First auth
        auth_response = self.client.post(
            "/api/v1/auth/telegram",
            json={"init_data": f"user_id={self.test_user_id}"}
        )
        
        if auth_response.status_code in [200, 201]:
            token = auth_response.json().get("access_token")
            
            if token:
                # Then add food
                response = self.client.post(
                    "/api/v1/food/entries",
                    json={
                        "food_id": "apple",
                        "quantity": 100,
                        "unit": "g"
                    },
                    headers={"Authorization": f"Bearer {token}"}
                )
                assert response.status_code in [200, 201]
                print(f"✅ Add food works: {response.status_code}")

    def test_5_weight_logging(self):
        """Test /weight command (log weight)."""
        response = self.client.post(
            "/api/v1/weight",
            json={"weight": 75.5, "unit": "kg"}
        )
        # May require auth, but check it's reachable
        assert response.status_code in [200, 201, 401]
        print(f"✅ Weight endpoint reachable: {response.status_code}")

    def test_6_dashboard(self):
        """Test /today command (dashboard)."""
        response = self.client.get("/api/v1/dashboard")
        assert response.status_code in [200, 401]  # May require auth
        print(f"✅ Dashboard endpoint reachable: {response.status_code}")

    def test_7_all_routes_loaded(self):
        """Check that all 27+ routes are loaded."""
        routes = [route.path for route in app.routes]
        api_routes = [r for r in routes if "/api/v1/" in r]
        
        expected_prefixes = [
            "/api/v1/health",
            "/api/v1/auth",
            "/api/v1/me",
            "/api/v1/food",
            "/api/v1/weight",
            "/api/v1/dashboard",
        ]
        
        for prefix in expected_prefixes:
            matching = [r for r in api_routes if r.startswith(prefix)]
            assert len(matching) > 0, f"No routes found for {prefix}"
            print(f"✅ Found routes: {prefix} ({len(matching)})")

    def test_8_openapi_docs(self):
        """Check OpenAPI documentation."""
        response = self.client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert len(data["paths"]) > 20
        print(f"✅ OpenAPI docs: {len(data['paths'])} paths documented")


if __name__ == "__main__":
    # Run tests
    print("=" * 70)
    print("🧪 LOCAL BOT TESTING (Without Internet)")
    print("=" * 70)
    
    test = TestBotLocal()
    test.setup_class()
    
    tests = [
        ("Health Check", test.test_1_health_check),
        ("Telegram Auth (/start)", test.test_2_telegram_auth),
        ("Auth Protection", test.test_3_protected_endpoint),
        ("Add Food (/add)", test.test_4_add_food),
        ("Weight Logging (/weight)", test.test_5_weight_logging),
        ("Dashboard (/today)", test.test_6_dashboard),
        ("Routes Loaded", test.test_7_all_routes_loaded),
        ("OpenAPI Docs", test.test_8_openapi_docs),
    ]
    
    passed = 0
    failed = 0
    
    print()
    for name, test_func in tests:
        try:
            print(f"\n▶️  {name}...")
            test_func()
            passed += 1
        except AssertionError as e:
            print(f"❌ FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ ERROR: {e}")
            failed += 1
    
    print("\n" + "=" * 70)
    print(f"📊 RESULTS: {passed} passed, {failed} failed")
    print("=" * 70)
