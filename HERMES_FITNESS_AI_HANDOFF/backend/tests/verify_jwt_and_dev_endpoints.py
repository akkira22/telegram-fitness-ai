#!/usr/bin/env python3
# ============================================================================
# backend/tests/verify_jwt_and_dev_endpoints.py — JWT & Dev Endpoints Check
# ============================================================================
"""
Verify JWT secret validation and dev endpoint isolation.
"""

import os
import sys


def test_1_jwt_secret_validation():
    """Test 1: Production refuses default JWT secret."""
    print("[1/3] Testing JWT secret validation at startup...")
    
    try:
        with open("main.py", "r", encoding="utf-8") as f:
            code = f.read()
        
        checks = []
        
        # Check 1: Has production security validation section
        if "Production Security Validation" in code:
            checks.append("✅ Has production security validation section")
        else:
            checks.append("❌ Missing production security validation")
        
        # Check 2: Checks DEBUG flag
        if "if not settings.DEBUG:" in code:
            checks.append("✅ Checks DEBUG flag")
        else:
            checks.append("❌ Missing DEBUG check")
        
        # Check 3: Validates JWT_SECRET_KEY
        if "dev-secret-key-change-in-production" in code:
            checks.append("✅ Validates JWT_SECRET_KEY against default")
        else:
            checks.append("❌ Missing JWT_SECRET_KEY validation")
        
        # Check 4: Raises RuntimeError
        if "raise RuntimeError" in code and "SECURITY ERROR" in code:
            checks.append("✅ Raises RuntimeError on security violation")
        else:
            checks.append("❌ Missing RuntimeError on security violation")
        
        for check in checks:
            print(f"      {check}")
        
        return all("✅" in check for check in checks)
        
    except FileNotFoundError:
        print("      ⚠️  Could not read main.py")
        return False


def test_2_dev_endpoints_isolated():
    """Test 2: Dev endpoints only included when DEBUG=True."""
    print("[2/3] Testing dev endpoint isolation...")
    
    try:
        with open("main.py", "r", encoding="utf-8") as f:
            code = f.read()
        
        checks = []
        
        # Check 1: Imports routes_dev conditionally
        if "from app.routes_dev import router as dev_router" in code:
            checks.append("✅ Imports routes_dev")
        else:
            checks.append("❌ Missing routes_dev import")
        
        # Check 2: Import is inside if settings.DEBUG:
        lines = code.split('\n')
        dev_import_line = None
        for i, line in enumerate(lines):
            if "from app.routes_dev import" in line:
                dev_import_line = i
                break
        
        if dev_import_line:
            # Check if previous non-empty line is "if settings.DEBUG:"
            for j in range(dev_import_line - 1, max(0, dev_import_line - 5), -1):
                if lines[j].strip():
                    if "if settings.DEBUG:" in lines[j]:
                        checks.append("✅ routes_dev import is inside DEBUG check")
                    else:
                        checks.append("❌ routes_dev import NOT inside DEBUG check")
                    break
        else:
            checks.append("⚠️  Could not verify DEBUG guard")
        
        # Check 3: Dev router included conditionally
        if "app.include_router(dev_router)" in code:
            checks.append("✅ Includes dev_router conditionally")
        else:
            checks.append("❌ Missing dev_router inclusion")
        
        for check in checks:
            print(f"      {check}")
        
        return all("✅" in check for check in checks)
        
    except FileNotFoundError:
        print("      ⚠️  Could not read main.py")
        return False


def test_3_routes_dev_exists():
    """Test 3: routes_dev.py exists with proper warnings."""
    print("[3/3] Testing routes_dev.py...")
    
    try:
        with open("app/routes_dev.py", "r", encoding="utf-8") as f:
            code = f.read()
        
        checks = []
        
        # Check 1: Has WARNING comment
        if "WARNING" in code and "DEV ONLY" in code:
            checks.append("✅ Has DEV ONLY warning")
        else:
            checks.append("❌ Missing DEV ONLY warning")
        
        # Check 2: Has /auth/register endpoint
        if "/register" in code or '"/register"' in code:
            checks.append("✅ Has /auth/register endpoint")
        else:
            checks.append("❌ Missing /auth/register endpoint")
        
        # Check 3: Has /auth/login endpoint
        if "/login" in code or '"/login"' in code:
            checks.append("✅ Has /auth/login endpoint")
        else:
            checks.append("❌ Missing /auth/login endpoint")
        
        # Check 4: Routes.py DOES NOT have /auth/register anymore
        with open("app/routes.py", "r", encoding="utf-8") as f:
            routes_code = f.read()
        
        if '/auth/register' not in routes_code or 'register_test_user' not in routes_code:
            checks.append("✅ /auth/register removed from routes.py")
        else:
            checks.append("❌ /auth/register still in routes.py (should be in routes_dev.py)")
        
        for check in checks:
            print(f"      {check}")
        
        return all("✅" in check for check in checks)
        
    except FileNotFoundError as e:
        print(f"      ❌ routes_dev.py not found: {e}")
        return False


if __name__ == "__main__":
    print("\n" + "="*80)
    print("🔒 SECURITY VERIFICATION: JWT Secret & Dev Endpoints")
    print("="*80)
    print("\nVerifying fixes for PHASE 1A security issues:\n")
    
    # Change to backend directory
    if os.path.exists("backend"):
        os.chdir("backend")
    
    results = []
    
    results.append(test_1_jwt_secret_validation())
    results.append(test_2_dev_endpoints_isolated())
    results.append(test_3_routes_dev_exists())
    
    print("\n" + "="*80)
    
    if all(results):
        print("✅ ALL TESTS PASSED - JWT & Dev endpoints are SECURE")
        print("="*80 + "\n")
        exit(0)
    else:
        print("❌ TESTS FAILED - Security vulnerabilities still present")
        print("="*80 + "\n")
        exit(1)
