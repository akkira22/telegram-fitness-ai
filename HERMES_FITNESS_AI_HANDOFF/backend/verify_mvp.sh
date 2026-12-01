#!/bin/bash
# ============================================================================
# backend/verify_mvp.sh — MVP-BACKEND-CORE Verification Script
# ============================================================================
# Comprehensive endpoint verification for MVP acceptance criteria

set -e

echo "============================================================================"
echo "MVP-BACKEND-CORE Verification Script"
echo "============================================================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

ENDPOINT_COUNT=0
PASS_COUNT=0
FAIL_COUNT=0

# Test function
test_endpoint() {
    local method=$1
    local path=$2
    local data=$3
    local expected_code=$4
    local description=$5

    ENDPOINT_COUNT=$((ENDPOINT_COUNT + 1))
    
    echo -n "[$ENDPOINT_COUNT] $description ... "
    
    if [ -z "$data" ]; then
        response=$(curl -s -w "\n%{http_code}" -X $method "http://localhost:8000${path}")
    else
        response=$(curl -s -w "\n%{http_code}" -X $method "http://localhost:8000${path}" -H "Content-Type: application/json" -d "$data")
    fi
    
    http_code=$(echo "$response" | tail -1)
    body=$(echo "$response" | head -n -1)
    
    if [ "$http_code" = "$expected_code" ]; then
        echo -e "${GREEN}PASS${NC} (HTTP $http_code)"
        PASS_COUNT=$((PASS_COUNT + 1))
        echo "  Response: $(echo $body | head -c 100)"
        echo ""
    else
        echo -e "${RED}FAIL${NC} (Expected $expected_code, got $http_code)"
        FAIL_COUNT=$((FAIL_COUNT + 1))
        echo "  Response: $body"
        echo ""
    fi
}

# Wait for server
echo "Waiting for server on localhost:8000..."
for i in {1..30}; do
    if curl -s http://localhost:8000/ > /dev/null 2>&1; then
        echo "✓ Server is up"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "✗ Server failed to start"
        exit 1
    fi
    sleep 1
done

echo ""
echo "============================================================================"
echo "HEALTH ENDPOINTS"
echo "============================================================================"
echo ""

test_endpoint "GET" "/api/v1/health/live" "" "200" "Health: Live probe"
test_endpoint "GET" "/api/v1/health/ready" "" "200" "Health: Ready probe"
test_endpoint "GET" "/" "" "200" "Root endpoint"

echo ""
echo "============================================================================"
echo "AUTH ENDPOINTS"
echo "============================================================================"
echo ""

# Test auth with invalid data
test_endpoint "POST" "/api/v1/auth/telegram" '{"init_data":"invalid"}' "401" "Auth: Invalid initData (expect 401)"

echo ""
echo "============================================================================"
echo "PROTECTED ENDPOINTS (expect 401 without token)"
echo "============================================================================"
echo ""

test_endpoint "GET" "/api/v1/me" "" "401" "Protected: GET /me (no token)"
test_endpoint "GET" "/api/v1/food/entries" "" "401" "Protected: GET /food/entries (no token)"
test_endpoint "GET" "/api/v1/weight" "" "401" "Protected: GET /weight (no token)"
test_endpoint "GET" "/api/v1/dashboard" "" "401" "Protected: GET /dashboard (no token)"

echo ""
echo "============================================================================"
echo "SUMMARY"
echo "============================================================================"
echo ""
echo "Total endpoints tested: $ENDPOINT_COUNT"
echo -e "Passed: ${GREEN}$PASS_COUNT${NC}"
echo -e "Failed: ${RED}$FAIL_COUNT${NC}"
echo ""

if [ $FAIL_COUNT -eq 0 ]; then
    echo -e "${GREEN}✓ All MVP endpoints verified successfully!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some tests failed${NC}"
    exit 1
fi
