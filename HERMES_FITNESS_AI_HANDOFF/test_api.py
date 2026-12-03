#!/usr/bin/env python3
"""
Comprehensive API testing script for Telegram Fitness AI Backend
Tests all endpoints with real HTTP requests
"""

import requests
import json
from datetime import datetime, date
import sys

BASE_URL = "http://localhost:8000"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def log_request(method, endpoint, data=None, headers=None):
    print(f"\n{Colors.BLUE}{'='*80}{Colors.END}")
    print(f"{Colors.BLUE}[REQUEST] {method} {endpoint}{Colors.END}")
    if headers:
        print(f"Headers: {json.dumps(headers, indent=2)}")
    if data:
        print(f"Data: {json.dumps(data, indent=2)}")

def log_response(response):
    status_color = Colors.GREEN if response.status_code < 400 else Colors.RED
    print(f"{status_color}[RESPONSE] Status: {response.status_code}{Colors.END}")
    try:
        print(f"Body: {json.dumps(response.json(), indent=2)}")
    except:
        print(f"Body: {response.text}")
    print(f"{Colors.BLUE}{'='*80}{Colors.END}")

def test_health_endpoints():
    """Test health check endpoints"""
    print(f"\n{Colors.YELLOW}### TESTING HEALTH ENDPOINTS ###{Colors.END}")
    
    # Test liveness
    log_request("GET", "/api/v1/health/live")
    response = requests.get(f"{BASE_URL}/api/v1/health/live")
    log_response(response)
    assert response.status_code == 200, "Liveness check failed"
    
    # Test readiness
    log_request("GET", "/api/v1/health/ready")
    response = requests.get(f"{BASE_URL}/api/v1/health/ready")
    log_response(response)
    assert response.status_code == 200, "Readiness check failed"
    
    print(f"{Colors.GREEN}✓ Health endpoints working{Colors.END}")

def register_user(username, telegram_id):
    """Register a new user"""
    log_request("POST", "/api/v1/auth/register", {
        "telegram_id": telegram_id,
        "username": username
    })
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/register",
        json={"telegram_id": telegram_id, "username": username}
    )
    log_response(response)
    return response

def login_user(telegram_id):
    """Login and get JWT token"""
    log_request("POST", "/api/v1/auth/login", {"telegram_id": telegram_id})
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={"telegram_id": telegram_id}
    )
    log_response(response)
    if response.status_code == 200:
        return response.json()["access_token"]
    return None

def test_auth():
    """Test authentication flow"""
    print(f"\n{Colors.YELLOW}### TESTING AUTHENTICATION ###{Colors.END}")
    
    # Register user A
    response = register_user("test_user_a", 111111)
    assert response.status_code in [200, 201], f"Registration failed for user A: {response.text}"
    
    # Register user B
    response = register_user("test_user_b", 222222)
    assert response.status_code in [200, 201], f"Registration failed for user B: {response.text}"
    
    # Login user A
    token_a = login_user(111111)
    assert token_a is not None, "Login failed for user A"
    
    # Login user B
    token_b = login_user(222222)
    assert token_b is not None, "Login failed for user B"
    
    print(f"{Colors.GREEN}✓ Authentication working{Colors.END}")
    return token_a, token_b

def test_food_crud(token):
    """Test CRUD operations for food"""
    print(f"\n{Colors.YELLOW}### TESTING FOOD CRUD ###{Colors.END}")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # CREATE - Add food entry
    food_data = {
        "meal_type": "lunch",
        "eaten_at": datetime.now().isoformat(),
        "items": [
            {
                "food_name": "Chicken Breast",
                "quantity": 100.0,
                "unit": "g",
                "calories": 165,
                "protein": 31.0,
                "carbs": 0.0,
                "fats": 3.6
            }
        ]
    }
    log_request("POST", "/api/v1/food/entries", food_data, headers)
    response = requests.post(f"{BASE_URL}/api/v1/food/entries", json=food_data, headers=headers)
    log_response(response)
    assert response.status_code in [200, 201], f"Failed to create food: {response.text}"
    food_id = response.json()["id"]
    
    # READ - Get all food entries
    log_request("GET", "/api/v1/food/entries", headers=headers)
    response = requests.get(f"{BASE_URL}/api/v1/food/entries", headers=headers)
    log_response(response)
    assert response.status_code == 200, f"Failed to get food entries: {response.text}"
    entries = response.json().get("entries", response.json())
    assert len(entries) > 0, "No food entries found"
    
    # DELETE - Remove food entry
    log_request("DELETE", f"/api/v1/food/entries/{food_id}", headers=headers)
    response = requests.delete(f"{BASE_URL}/api/v1/food/entries/{food_id}", headers=headers)
    log_response(response)
    assert response.status_code in [200, 204], f"Failed to delete food: {response.text}"
    
    print(f"{Colors.GREEN}✓ Food CRUD operations working{Colors.END}")
    return food_id

def test_water(token):
    """Test water tracking"""
    print(f"\n{Colors.YELLOW}### TESTING WATER TRACKING ###{Colors.END}")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Add water entry
    water_data = {
        "amount_ml": 500,
        "logged_at": datetime.now().isoformat()
    }
    log_request("POST", "/api/v1/water/entries", water_data, headers)
    response = requests.post(f"{BASE_URL}/api/v1/water/entries", json=water_data, headers=headers)
    log_response(response)
    assert response.status_code in [200, 201], f"Failed to add water: {response.text}"
    
    # Get water entries
    log_request("GET", "/api/v1/water/entries", headers=headers)
    response = requests.get(f"{BASE_URL}/api/v1/water/entries", headers=headers)
    log_response(response)
    assert response.status_code == 200, f"Failed to get water entries: {response.text}"
    entries = response.json().get("entries", response.json())
    assert len(entries) > 0, "No water entries found"
    
    print(f"{Colors.GREEN}✓ Water tracking working{Colors.END}")

def test_weight(token):
    """Test weight tracking"""
    print(f"\n{Colors.YELLOW}### TESTING WEIGHT TRACKING ###{Colors.END}")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Add weight entry
    weight_data = {
        "weight_kg": 75.5,
        "measured_at": datetime.now().isoformat()
    }
    log_request("POST", "/api/v1/weight/entries", weight_data, headers)
    response = requests.post(f"{BASE_URL}/api/v1/weight/entries", json=weight_data, headers=headers)
    log_response(response)
    assert response.status_code in [200, 201], f"Failed to add weight: {response.text}"
    
    # Get weight entries
    log_request("GET", "/api/v1/weight/entries", headers=headers)
    response = requests.get(f"{BASE_URL}/api/v1/weight/entries", headers=headers)
    log_response(response)
    assert response.status_code == 200, f"Failed to get weight entries: {response.text}"
    entries = response.json().get("entries", response.json())
    assert len(entries) > 0, "No weight entries found"
    
    print(f"{Colors.GREEN}✓ Weight tracking working{Colors.END}")

def test_statistics(token):
    """Test statistics endpoint"""
    print(f"\n{Colors.YELLOW}### TESTING STATISTICS ###{Colors.END}")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Get today's statistics
    today = date.today().isoformat()
    log_request("GET", f"/api/v1/stats/daily?date={today}", headers=headers)
    response = requests.get(f"{BASE_URL}/api/v1/stats/daily?date={today}", headers=headers)
    log_response(response)
    assert response.status_code == 200, f"Failed to get statistics: {response.text}"
    
    # Get weekly statistics
    log_request("GET", "/api/v1/stats/weekly", headers=headers)
    response = requests.get(f"{BASE_URL}/api/v1/stats/weekly", headers=headers)
    log_response(response)
    assert response.status_code == 200, f"Failed to get weekly stats: {response.text}"
    
    print(f"{Colors.GREEN}✓ Statistics working{Colors.END}")

def test_data_isolation(token_a, token_b):
    """Test that user A cannot see user B's data"""
    print(f"\n{Colors.YELLOW}### TESTING DATA ISOLATION ###{Colors.END}")
    
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    
    # User A adds food
    food_data_a = {
        "meal_type": "breakfast",
        "eaten_at": datetime.now().isoformat(),
        "items": [{
            "food_name": "User A Food",
            "quantity": 100.0,
            "unit": "g",
            "calories": 100,
            "protein": 10.0,
            "carbs": 10.0,
            "fats": 5.0
        }]
    }
    response = requests.post(f"{BASE_URL}/api/v1/food/entries", json=food_data_a, headers=headers_a)
    assert response.status_code in [200, 201], "Failed to create food for user A"
    
    # User B adds food
    food_data_b = {
        "meal_type": "dinner",
        "eaten_at": datetime.now().isoformat(),
        "items": [{
            "food_name": "User B Food",
            "quantity": 100.0,
            "unit": "g",
            "calories": 200,
            "protein": 20.0,
            "carbs": 20.0,
            "fats": 10.0
        }]
    }
    response = requests.post(f"{BASE_URL}/api/v1/food/entries", json=food_data_b, headers=headers_b)
    assert response.status_code in [200, 201], "Failed to create food for user B"
    
    # User A gets their food
    log_request("GET", "/api/v1/food/entries (User A)", headers=headers_a)
    response_a = requests.get(f"{BASE_URL}/api/v1/food/entries", headers=headers_a)
    log_response(response_a)
    foods_a = response_a.json().get("entries", response_a.json())
    
    # User B gets their food
    log_request("GET", "/api/v1/food/entries (User B)", headers=headers_b)
    response_b = requests.get(f"{BASE_URL}/api/v1/food/entries", headers=headers_b)
    log_response(response_b)
    foods_b = response_b.json().get("entries", response_b.json())
    
    # Verify isolation - extract food names from items
    user_a_names = []
    for entry in foods_a:
        for item in entry.get("items", []):
            user_a_names.append(item.get("food_name"))
    
    user_b_names = []
    for entry in foods_b:
        for item in entry.get("items", []):
            user_b_names.append(item.get("food_name"))
    
    assert "User A Food" in user_a_names, "User A cannot see their own food"
    assert "User B Food" not in user_a_names, "User A can see User B's food (DATA LEAK!)"
    assert "User B Food" in user_b_names, "User B cannot see their own food"
    assert "User A Food" not in user_b_names, "User B can see User A's food (DATA LEAK!)"
    
    print(f"{Colors.GREEN}✓ Data isolation working - users cannot see each other's data{Colors.END}")

def main():
    """Run all tests"""
    print(f"\n{Colors.YELLOW}{'='*80}{Colors.END}")
    print(f"{Colors.YELLOW}TELEGRAM FITNESS AI - COMPREHENSIVE API TEST{Colors.END}")
    print(f"{Colors.YELLOW}{'='*80}{Colors.END}")
    
    try:
        # 1. Health checks
        test_health_endpoints()
        
        # 2. Authentication
        token_a, token_b = test_auth()
        
        # 3. Food CRUD
        test_food_crud(token_a)
        
        # 4. Water tracking
        test_water(token_a)
        
        # 5. Weight tracking
        test_weight(token_a)
        
        # 6. Statistics
        test_statistics(token_a)
        
        # 7. Data isolation
        test_data_isolation(token_a, token_b)
        
        print(f"\n{Colors.GREEN}{'='*80}{Colors.END}")
        print(f"{Colors.GREEN}ALL TESTS PASSED ✓{Colors.END}")
        print(f"{Colors.GREEN}{'='*80}{Colors.END}")
        
    except AssertionError as e:
        print(f"\n{Colors.RED}{'='*80}{Colors.END}")
        print(f"{Colors.RED}TEST FAILED: {str(e)}{Colors.END}")
        print(f"{Colors.RED}{'='*80}{Colors.END}")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print(f"\n{Colors.RED}{'='*80}{Colors.END}")
        print(f"{Colors.RED}ERROR: Cannot connect to {BASE_URL}{Colors.END}")
        print(f"{Colors.RED}Make sure the backend is running!{Colors.END}")
        print(f"{Colors.RED}{'='*80}{Colors.END}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}{'='*80}{Colors.END}")
        print(f"{Colors.RED}UNEXPECTED ERROR: {str(e)}{Colors.END}")
        print(f"{Colors.RED}{'='*80}{Colors.END}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
