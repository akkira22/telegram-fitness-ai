#!/usr/bin/env python3
"""Simple test to debug registration issue."""

import requests
import traceback

BASE_URL = "http://localhost:8000"

try:
    print("Testing registration...")
    response = requests.post(
        f"{BASE_URL}/api/v1/auth/register",
        json={"telegram_id": 999999, "username": "debug_user"}
    )
    print(f"Status: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")
    print(f"Body: {response.text}")
except Exception as e:
    print(f"Error: {e}")
    traceback.print_exc()
