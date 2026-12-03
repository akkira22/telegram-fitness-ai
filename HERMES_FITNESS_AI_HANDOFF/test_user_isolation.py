#!/usr/bin/env python3
"""
User Isolation Security Test
Tests that users can ONLY access their own data and cannot see/modify other users' data.
"""
import requests
import sys
import random
from typing import Dict, Optional

BASE_URL = "http://localhost:8000"

class Color:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def log(message: str, color: str = Color.BLUE):
    print(f"{color}{message}{Color.RESET}")

def log_success(message: str):
    log(f"✓ {message}", Color.GREEN)

def log_error(message: str):
    log(f"✗ {message}", Color.RED)

def log_warning(message: str):
    log(f"⚠ {message}", Color.YELLOW)

def register_user(telegram_id: int, username: str) -> Optional[Dict]:
    """Register a new user"""
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/auth/register",
            json={
                "telegram_id": telegram_id,
                "username": username
            }
        )
        if response.status_code == 200:
            log_success(f"User {username} (TG:{telegram_id}) registered successfully")
            return response.json()
        else:
            log_error(f"Failed to register {username}: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        log_error(f"Exception registering {username}: {e}")
        return None

def login_user(telegram_id: int, username: str) -> Optional[str]:
    """Login and get access token"""
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/auth/login",
            json={"telegram_id": telegram_id}
        )
        if response.status_code == 200:
            token = response.json().get("access_token")
            log_success(f"User {username} logged in successfully")
            return token
        else:
            log_error(f"Failed to login {username}: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        log_error(f"Exception logging in {username}: {e}")
        return None

def add_weight(token: str, weight: float) -> Optional[Dict]:
    """Add weight entry"""
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/weight",
            json={"weight": weight},
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            return response.json()
        else:
            log_error(f"Failed to add weight: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        log_error(f"Exception adding weight: {e}")
        return None

def get_weights(token: str) -> Optional[list]:
    """Get weight entries"""
    try:
        response = requests.get(
            f"{BASE_URL}/api/v1/weight",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            data = response.json()
            return data.get('entries', [])
        else:
            log_error(f"Failed to get weights: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        log_error(f"Exception getting weights: {e}")
        return None

def get_dashboard(token: str) -> Optional[Dict]:
    """Get dashboard data"""
    try:
        response = requests.get(
            f"{BASE_URL}/api/v1/dashboard",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            return response.json()
        else:
            log_error(f"Failed to get dashboard: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        log_error(f"Exception getting dashboard: {e}")
        return None

def delete_weight(token: str, weight_id: str) -> tuple[bool, int]:
    """Try to delete a weight entry"""
    try:
        response = requests.delete(
            f"{BASE_URL}/api/v1/weight/{weight_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        return response.status_code == 200, response.status_code
    except Exception as e:
        log_error(f"Exception deleting weight: {e}")
        return False, 0

def main():
    log("\n" + "="*60, Color.BLUE)
    log("STARTING USER ISOLATION SECURITY TEST", Color.BLUE)
    log("="*60 + "\n", Color.BLUE)
    
    vulnerabilities = []
    
    # Generate unique telegram IDs for this test run
    tg_id_a = random.randint(900000000, 999999999)
    tg_id_b = random.randint(900000000, 999999999)
    
    # Step 1: Create test users
    log("\n[1] Creating test users...", Color.BLUE)
    
    user_a_data = register_user(tg_id_a, "test_user_a")
    user_b_data = register_user(tg_id_b, "test_user_b")
    
    if not user_a_data or not user_b_data:
        log_error("Failed to create test users. Exiting.")
        return 1
    
    # Step 2: Login both users
    log("\n[2] Logging in test users...", Color.BLUE)
    
    token_a = login_user(tg_id_a, "test_user_a")
    token_b = login_user(tg_id_b, "test_user_b")
    
    if not token_a or not token_b:
        log_error("Failed to login test users. Exiting.")
        return 1
    
    # Step 3: User A adds data
    log("\n[3] User A adding weight data...", Color.BLUE)
    
    weight_a = add_weight(token_a, 70.0)
    
    if not weight_a:
        log_error("Failed to add data for User A")
        return 1
    
    log_success(f"User A: weight={weight_a.get('weight')}kg")
    weight_a_id = weight_a.get('id')
    
    # Step 4: User B adds data
    log("\n[4] User B adding weight data...", Color.BLUE)
    
    weight_b = add_weight(token_b, 80.0)
    
    if not weight_b:
        log_error("Failed to add data for User B")
        return 1
    
    log_success(f"User B: weight={weight_b.get('weight')}kg")
    weight_b_id = weight_b.get('id')
    
    # Step 5: Verify User A sees only their data
    log("\n[5] Verifying User A sees ONLY their own data...", Color.BLUE)
    
    weights_a = get_weights(token_a)
    
    # Check weights
    if weights_a is not None:
        user_a_weights = [w['weight'] for w in weights_a]
        if 70.0 in user_a_weights and 80.0 not in user_a_weights:
            log_success(f"User A sees only their weight: {user_a_weights}")
        elif 80.0 in user_a_weights:
            log_error(f"🚨 VULNERABILITY: User A can see User B's weight! Weights: {user_a_weights}")
            vulnerabilities.append("User A can see User B's weight data")
        else:
            log_warning(f"Unexpected weights for User A: {user_a_weights}")
    else:
        log_error("Failed to get User A's weights")
    
    # Step 6: Verify User B sees only their data
    log("\n[6] Verifying User B sees ONLY their own data...", Color.BLUE)
    
    weights_b = get_weights(token_b)
    
    # Check weights
    if weights_b is not None:
        user_b_weights = [w['weight'] for w in weights_b]
        if 80.0 in user_b_weights and 70.0 not in user_b_weights:
            log_success(f"User B sees only their weight: {user_b_weights}")
        elif 70.0 in user_b_weights:
            log_error(f"🚨 VULNERABILITY: User B can see User A's weight! Weights: {user_b_weights}")
            vulnerabilities.append("User B can see User A's weight data")
        else:
            log_warning(f"Unexpected weights for User B: {user_b_weights}")
    else:
        log_error("Failed to get User B's weights")
    
    # Step 7: Try to delete User A's data with User B's token
    log("\n[7] Testing unauthorized deletion (User B → User A data)...", Color.BLUE)
    log(f"    Attempting to delete User A's weight (ID: {weight_a_id}) using User B's token...", Color.YELLOW)
    
    if weight_a_id:
        delete_success, status_code = delete_weight(token_b, weight_a_id)
        
        if delete_success:
            log_error(f"🚨 CRITICAL VULNERABILITY: User B successfully deleted User A's weight (ID {weight_a_id})!")
            vulnerabilities.append("CRITICAL: User B can delete User A's weight entries")
            
            # Verify it's really gone
            weights_a_after = get_weights(token_a)
            if weights_a_after is not None:
                if not any(w['id'] == weight_a_id for w in weights_a_after):
                    log_error(f"    Confirmed: Weight {weight_a_id} has been deleted by User B")
                else:
                    log_warning(f"    Weight still exists - deletion may have failed")
        else:
            log_success(f"User B cannot delete User A's weight (HTTP {status_code})")
            
            # Verify User A's weight still exists
            weights_a_after = get_weights(token_a)
            if weights_a_after and any(w['id'] == weight_a_id for w in weights_a_after):
                log_success(f"    Confirmed: User A's weight still exists")
            else:
                log_error(f"    Weight {weight_a_id} disappeared - possible vulnerability!")
                vulnerabilities.append("User A's weight disappeared after User B delete attempt")
    
    # Step 8: Check dashboard isolation
    log("\n[8] Checking dashboard data isolation...", Color.BLUE)
    
    dashboard_a = get_dashboard(token_a)
    dashboard_b = get_dashboard(token_b)
    
    if dashboard_a:
        recent_weights_a = dashboard_a.get('recent_weights', [])
        log_success(f"User A dashboard: {len(recent_weights_a)} weight entries")
        
        if recent_weights_a:
            dashboard_a_weights = [w['weight'] for w in recent_weights_a]
            if 80.0 in dashboard_a_weights:
                log_error(f"🚨 VULNERABILITY: User A's dashboard shows User B's weight!")
                vulnerabilities.append("User A's dashboard leaks User B's weight")
            else:
                log_success("User A's dashboard shows only their data")
    
    if dashboard_b:
        recent_weights_b = dashboard_b.get('recent_weights', [])
        log_success(f"User B dashboard: {len(recent_weights_b)} weight entries")
        
        if recent_weights_b:
            dashboard_b_weights = [w['weight'] for w in recent_weights_b]
            if 70.0 in dashboard_b_weights:
                log_error(f"🚨 VULNERABILITY: User B's dashboard shows User A's weight!")
                vulnerabilities.append("User B's dashboard leaks User A's weight")
            else:
                log_success("User B's dashboard shows only their data")
    
    # Final report
    log("\n" + "="*60, Color.BLUE)
    log("TEST RESULTS", Color.BLUE)
    log("="*60 + "\n", Color.BLUE)
    
    if vulnerabilities:
        log_error(f"\n🚨 FOUND {len(vulnerabilities)} VULNERABILITY/VULNERABILITIES:\n")
        for i, vuln in enumerate(vulnerabilities, 1):
            log_error(f"  {i}. {vuln}")
        log("\n" + "="*60 + "\n", Color.RED)
        return 1
    else:
        log_success("\n✓ ALL TESTS PASSED - User isolation is working correctly!")
        log("\n" + "="*60 + "\n", Color.GREEN)
        return 0

if __name__ == "__main__":
    sys.exit(main())
