#!/bin/bash
# MVP ACCEPTANCE TEST SUITE
# Verifies all three components (Backend, Bot, Frontend) work together
# Run after: Backend on :8000, Bot running, Frontend on :3000

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧪 MVP ACCEPTANCE TEST SUITE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test counters
TESTS_PASSED=0
TESTS_FAILED=0

# Helper function
test_endpoint() {
    local method=$1
    local endpoint=$2
    local expected_status=$3
    local data=$4
    local name=$5
    
    echo -n "Testing: $name ... "
    
    if [ "$method" = "POST" ]; then
        response=$(curl -s -w "\n%{http_code}" -X POST \
            -H "Content-Type: application/json" \
            -H "Authorization: Bearer mock-jwt-token" \
            -d "$data" \
            "http://localhost:8000$endpoint")
    else
        response=$(curl -s -w "\n%{http_code}" -X GET \
            -H "Authorization: Bearer mock-jwt-token" \
            "http://localhost:8000$endpoint")
    fi
    
    status_code=$(echo "$response" | tail -n 1)
    body=$(echo "$response" | sed '$d')
    
    if [[ "$status_code" == "$expected_status"* ]]; then
        echo -e "${GREEN}✅ PASS${NC} (HTTP $status_code)"
        ((TESTS_PASSED++))
    else
        echo -e "${RED}❌ FAIL${NC} (HTTP $status_code, expected $expected_status)"
        echo "Response: $body"
        ((TESTS_FAILED++))
    fi
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION 1: BACKEND HEALTH CHECKS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo -e "${YELLOW}📦 SECTION 1: Backend Health Checks${NC}"
echo ""

test_endpoint "GET" "/health/live" "200" "" "Backend health/live"
test_endpoint "GET" "/health/ready" "200" "" "Backend health/ready"

echo ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION 2: AUTHENTICATION (Mock Telegram)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo -e "${YELLOW}🔐 SECTION 2: Authentication${NC}"
echo ""

# Test Telegram auth endpoint (should fail without valid initData)
echo -n "Testing: Telegram auth validation (invalid data) ... "
response=$(curl -s -w "\n%{http_code}" -X POST \
    -H "Content-Type: application/json" \
    -d '{"init_data":"invalid"}' \
    "http://localhost:8000/api/v1/auth/telegram")
status_code=$(echo "$response" | tail -n 1)
if [[ "$status_code" == "401"* ]] || [[ "$status_code" == "422"* ]]; then
    echo -e "${GREEN}✅ PASS${NC} (HTTP $status_code - correctly rejected)"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ FAIL${NC} (HTTP $status_code)"
    ((TESTS_FAILED++))
fi

echo ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION 3: API ENDPOINTS (with mock token)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo -e "${YELLOW}📡 SECTION 3: API Endpoints${NC}"
echo ""

# Note: These will return 401 without valid JWT, which is correct behavior
test_endpoint "GET" "/api/v1/me" "401" "" "User profile (expects auth)"
test_endpoint "GET" "/api/v1/food/entries" "401" "" "Food entries list (expects auth)"
test_endpoint "POST" "/api/v1/food/entries" "401" '{"food_id":"1","quantity":100}' "Add food entry (expects auth)"
test_endpoint "GET" "/api/v1/weight" "401" "" "Weight history (expects auth)"
test_endpoint "GET" "/api/v1/dashboard" "401" "" "Dashboard stats (expects auth)"

echo ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION 4: DATABASE CONNECTIVITY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo -e "${YELLOW}🗄️  SECTION 4: Database Connectivity${NC}"
echo ""

echo -n "Checking: PostgreSQL connection ... "
if python3 -c "import asyncpg, asyncio; asyncio.run(asyncpg.connect('postgresql://localhost/fitness_ai').__aenter__())" 2>/dev/null; then
    echo -e "${GREEN}✅ CONNECTED${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ FAILED${NC}"
    ((TESTS_FAILED++))
fi

echo -n "Checking: Redis connection ... "
if python3 -c "import redis; redis.Redis(host='localhost', port=6379).ping()" 2>/dev/null; then
    echo -e "${GREEN}✅ CONNECTED${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ FAILED${NC}"
    ((TESTS_FAILED++))
fi

echo ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION 5: BOT INTEGRATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo -e "${YELLOW}🤖 SECTION 5: Bot Integration${NC}"
echo ""

echo -n "Checking: Bot handlers module ... "
if python3 -c "from telegram_bot.handlers import *" 2>/dev/null; then
    echo -e "${GREEN}✅ LOADED${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ FAILED${NC}"
    ((TESTS_FAILED++))
fi

echo -n "Checking: API client module ... "
if python3 -c "from telegram_bot.api_client import APIClient" 2>/dev/null; then
    echo -e "${GREEN}✅ LOADED${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ FAILED${NC}"
    ((TESTS_FAILED++))
fi

echo ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION 6: FRONTEND BUILD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo -e "${YELLOW}💻 SECTION 6: Frontend Build${NC}"
echo ""

echo -n "Checking: React app structure ... "
if [ -d "frontend/src" ] && [ -f "frontend/src/App.tsx" ]; then
    echo -e "${GREEN}✅ FOUND${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ MISSING${NC}"
    ((TESTS_FAILED++))
fi

echo -n "Checking: package.json ... "
if [ -f "frontend/package.json" ] && grep -q "\"react\"" frontend/package.json; then
    echo -e "${GREEN}✅ FOUND${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ MISSING${NC}"
    ((TESTS_FAILED++))
fi

echo ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SECTION 7: SECURITY CHECKS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo -e "${YELLOW}🔒 SECTION 7: Security Checks${NC}"
echo ""

echo -n "Checking: No secrets in git ... "
if ! git log --all -S "sk_live" -S "api_key" -S "password" --oneline 2>/dev/null | head -1 | grep -q .; then
    echo -e "${GREEN}✅ PASS${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}⚠️  WARNING${NC} (check git history for secrets)"
fi

echo -n "Checking: .env.example exists ... "
if [ -f ".env.example" ]; then
    echo -e "${GREEN}✅ FOUND${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}❌ MISSING${NC}"
    ((TESTS_FAILED++))
fi

echo ""

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FINAL SUMMARY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

TOTAL=$((TESTS_PASSED + TESTS_FAILED))
echo "Total tests run: $TOTAL"
echo -e "Passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Failed: ${RED}$TESTS_FAILED${NC}"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✅ ALL TESTS PASSED - MVP READY FOR RELEASE${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Deploy backend to production server"
    echo "2. Deploy bot with real Telegram token"
    echo "3. Deploy frontend to CDN or reverse proxy"
    echo "4. Set up monitoring and backups"
    echo "5. Begin Phase 1.1 (Advanced Food Input)"
    echo ""
    exit 0
else
    echo -e "${RED}❌ SOME TESTS FAILED - FIX ISSUES BEFORE RELEASE${NC}"
    exit 1
fi
