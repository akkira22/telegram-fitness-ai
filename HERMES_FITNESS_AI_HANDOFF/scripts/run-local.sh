#!/bin/bash
# ============================================================================
# run-local.sh — Start development environment (Linux/macOS)
# ============================================================================
# This script starts the already-configured Docker Compose environment.
# 
# Usage:
#   chmod +x scripts/run-local.sh
#   ./scripts/run-local.sh
#
# Press Ctrl+C to stop all services
# ============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_ROOT/.env"

# Color output
BLUE='\033[0;34m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Telegram Fitness AI — Local Development Environment      ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if .env exists
if [ ! -f "$ENV_FILE" ]; then
    echo -e "${RED}✗ .env file not found!${NC}"
    echo ""
    echo "Please run setup first:"
    echo "  chmod +x scripts/setup.sh"
    echo "  ./scripts/setup.sh"
    exit 1
fi

# Check if services are already running
echo -e "${BLUE}Checking service status...${NC}"
cd "$PROJECT_ROOT"

docker-compose ps --format "table {{.Service}}\t{{.State}}" 2>/dev/null || {
    echo -e "${YELLOW}Services not running, starting now...${NC}"
}

# Start services
echo ""
echo -e "${BLUE}Starting Docker Compose services...${NC}"
docker-compose up -d

# Wait for services to be healthy
echo ""
echo -e "${YELLOW}Waiting for services to become healthy...${NC}"
sleep 5

# Check database
echo -n "  PostgreSQL: "
for i in {1..30}; do
    if docker-compose exec -T postgres pg_isready -U app > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${YELLOW}~ (still initializing)${NC}"
    fi
    sleep 1
done

# Check Redis
echo -n "  Redis:      "
for i in {1..30}; do
    if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${YELLOW}~ (still initializing)${NC}"
    fi
    sleep 1
done

# Check backend
echo -n "  Backend:    "
for i in {1..60}; do
    if curl -sf http://localhost:8000/api/v1/health/live > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    if [ $i -eq 60 ]; then
        echo -e "${YELLOW}~ (still initializing)${NC}"
    fi
    sleep 1
done

# Display connection info
echo ""
echo -e "${GREEN}✓ Environment is ready!${NC}"
echo ""
echo -e "${BLUE}Service URLs:${NC}"
echo -e "  Backend API:     ${GREEN}http://localhost:8000/api/v1${NC}"
echo -e "  API Docs:        ${GREEN}http://localhost:8000/docs${NC}"
echo -e "  ReDoc:           ${GREEN}http://localhost:8000/redoc${NC}"
echo -e "  PostgreSQL:      ${GREEN}localhost:5432${NC}"
echo -e "  Redis:           ${GREEN}localhost:6379${NC}"
echo ""

# Check if OmniRoute is accessible
echo -n "  OmniRoute:       "
OMNIROUTE_BASE_URL=$(grep "^OMNIROUTE_BASE_URL=" "$ENV_FILE" | cut -d'=' -f2-)
OMNIROUTE_HOST=$(echo "$OMNIROUTE_BASE_URL" | sed -E 's|http://||' | cut -d':' -f1)
OMNIROUTE_PORT=$(echo "$OMNIROUTE_BASE_URL" | grep -oE '[0-9]+/v1$' | sed 's|/v1||')

if timeout 2 bash -c "cat < /dev/null > /dev/tcp/$OMNIROUTE_HOST/$OMNIROUTE_PORT" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} ($OMNIROUTE_BASE_URL)"
else
    echo -e "${YELLOW}~ (not accessible yet)${NC} ($OMNIROUTE_BASE_URL)"
    echo -e "${YELLOW}  Make sure OmniRoute is running on the host machine${NC}"
fi

echo ""
echo -e "${BLUE}Quick Commands:${NC}"
echo -e "  View logs:         ${GREEN}docker-compose logs -f backend${NC}"
echo -e "  Stop services:     ${GREEN}docker-compose down${NC}"
echo -e "  Restart backend:   ${GREEN}docker-compose restart backend${NC}"
echo -e "  Run migrations:    ${GREEN}docker-compose exec backend alembic upgrade head${NC}"
echo -e "  Open shell:        ${GREEN}docker-compose exec backend bash${NC}"
echo ""
echo -e "${BLUE}Development:${NC}"
echo -e "  Watch logs:        docker-compose logs -f backend"
echo -e "  Test API:          curl http://localhost:8000/api/v1/health/ready"
echo -e "  Telegram bot status: Check logs for 'Bot started' message"
echo ""
echo -e "${YELLOW}Press Ctrl+C to view additional options (Ctrl+C again to exit)${NC}"
echo ""

# Keep containers running and show logs
trap 'echo ""; echo "Stopping services..."; docker-compose down; exit 0' INT

echo "Services are running. Showing logs (Ctrl+C to stop):"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
docker-compose logs -f backend
