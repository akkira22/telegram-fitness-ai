#!/bin/bash
# ============================================================================
# setup.sh — Initialize Docker Compose environment (Linux/macOS)
# ============================================================================
# This script:
# 1. Creates .env from .env.example if missing
# 2. Generates missing secrets (JWT, encryption keys)
# 3. Creates data directories with correct permissions
# 4. Starts Docker Compose services
# 5. Runs database migrations
# 6. Displays connection info
#
# Usage:
#   chmod +x scripts/setup.sh
#   ./scripts/setup.sh
#
# ============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_ROOT/.env"
ENV_EXAMPLE="$PROJECT_ROOT/.env.example"

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Telegram Fitness AI — Docker Compose Setup Script        ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

# ============================================================================
# 1. Check prerequisites
# ============================================================================
echo -e "${BLUE}[1/6]${NC} Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    echo -e "${RED}✗ Docker not found. Please install Docker Desktop.${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}✗ docker-compose not found. Please install Docker Compose.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker and docker-compose installed${NC}"

# ============================================================================
# 2. Create .env from template
# ============================================================================
echo ""
echo -e "${BLUE}[2/6]${NC} Setting up environment file..."

if [ ! -f "$ENV_FILE" ]; then
    echo -e "${YELLOW}  Creating .env from .env.example...${NC}"
    cp "$ENV_EXAMPLE" "$ENV_FILE"
    echo -e "${YELLOW}  ⚠ IMPORTANT: Edit .env and fill in all placeholder values!${NC}"
    echo -e "${YELLOW}  Required fields:${NC}"
    echo -e "${YELLOW}    - TELEGRAM_BOT_TOKEN${NC}"
    echo -e "${YELLOW}    - TELEGRAM_OWNER_IDS${NC}"
    echo -e "${YELLOW}    - OMNIROUTE_API_KEY${NC}"
    echo -e "${YELLOW}    - Database passwords${NC}"
else
    echo -e "${GREEN}✓ .env already exists${NC}"
fi

# ============================================================================
# 3. Generate secrets if missing
# ============================================================================
echo ""
echo -e "${BLUE}[3/6]${NC} Generating secrets..."

generate_secret() {
    local key=$1
    local pattern=$2
    local value=$(grep "^$key=" "$ENV_FILE" | cut -d'=' -f2-)
    
    if [ "$value" == "$pattern" ] || [ -z "$value" ] || [ "$value" == "CHANGE_ME"* ]; then
        echo "    Generating $key..."
        if [[ "$key" == *"ENCRYPTION_KEY" ]]; then
            # Generate 64-char hex string (32 bytes)
            if command -v openssl &> /dev/null; then
                new_value=$(openssl rand -hex 32)
            else
                new_value=$(python3 -c "import os; print(os.urandom(32).hex())")
            fi
        else
            # Generate URL-safe token
            if command -v openssl &> /dev/null; then
                new_value=$(openssl rand -base64 48 | tr -d '\n')
            else
                new_value=$(python3 -c "import secrets; print(secrets.token_urlsafe(48))")
            fi
        fi
        
        # Update .env (platform-agnostic sed)
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            sed -i '' "s|^$key=.*|$key=$new_value|" "$ENV_FILE"
        else
            # Linux
            sed -i "s|^$key=.*|$key=$new_value|" "$ENV_FILE"
        fi
        echo -e "${GREEN}  ✓ Generated $key${NC}"
    fi
}

# Generate all secrets
generate_secret "JWT_SECRET" "GENERATE_STRONG_RANDOM_STRING_MIN_32_CHARS"
generate_secret "MEDIA_ENCRYPTION_KEY" "GENERATE_64_CHAR_HEX_STRING_32_BYTES"
generate_secret "MEDIA_BACKUP_ENCRYPTION_KEY" "GENERATE_64_CHAR_HEX_STRING_32_BYTES"

echo -e "${GREEN}✓ Secrets configured${NC}"

# ============================================================================
# 4. Check required configuration
# ============================================================================
echo ""
echo -e "${BLUE}[4/6]${NC} Validating configuration..."

check_required() {
    local key=$1
    local value=$(grep "^$key=" "$ENV_FILE" | cut -d'=' -f2-)
    
    if [ -z "$value" ] || [[ "$value" == *"YOUR_"* ]] || [[ "$value" == *"CHANGE_ME"* ]]; then
        echo -e "${RED}✗ Missing required: $key${NC}"
        return 1
    fi
    return 0
}

# These must be filled by user
MISSING=0
for key in TELEGRAM_BOT_TOKEN TELEGRAM_OWNER_IDS OMNIROUTE_API_KEY; do
    if ! check_required "$key"; then
        MISSING=$((MISSING + 1))
    fi
done

if [ $MISSING -gt 0 ]; then
    echo ""
    echo -e "${RED}✗ Please edit .env and provide required values:${NC}"
    echo -e "${RED}  - TELEGRAM_BOT_TOKEN (from @BotFather)${NC}"
    echo -e "${RED}  - TELEGRAM_OWNER_IDS (your Telegram user ID)${NC}"
    echo -e "${RED}  - OMNIROUTE_API_KEY${NC}"
    echo ""
    echo "Edit the file and re-run this script:"
    echo "  nano $ENV_FILE"
    exit 1
fi

echo -e "${GREEN}✓ Configuration valid${NC}"

# ============================================================================
# 5. Create data directories
# ============================================================================
echo ""
echo -e "${BLUE}[5/6]${NC} Creating data directories..."

mkdir -p "$PROJECT_ROOT/data/media"
mkdir -p "$PROJECT_ROOT/data/backups"
mkdir -p "$PROJECT_ROOT/data/postgres"
mkdir -p "$PROJECT_ROOT/data/redis"

# Set permissions (Linux/macOS only)
if [[ "$OSTYPE" != "msys" && "$OSTYPE" != "cygwin" ]]; then
    chmod 0700 "$PROJECT_ROOT/data/media"
    chmod 0700 "$PROJECT_ROOT/data/backups"
fi

echo -e "${GREEN}✓ Data directories ready${NC}"

# ============================================================================
# 6. Start Docker Compose
# ============================================================================
echo ""
echo -e "${BLUE}[6/6]${NC} Starting Docker Compose services..."
echo "  This may take 1-2 minutes on first run..."
echo ""

cd "$PROJECT_ROOT"
docker-compose up -d

# Wait for services to be healthy
echo ""
echo -e "${YELLOW}Waiting for services to be healthy...${NC}"
sleep 10

# Check database
echo -n "  PostgreSQL: "
for i in {1..30}; do
    if docker-compose exec -T postgres pg_isready -U app > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}✗ Timeout${NC}"
    fi
    sleep 1
done

# Check Redis
echo -n "  Redis: "
for i in {1..30}; do
    if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}✗ Timeout${NC}"
    fi
    sleep 1
done

# Check backend
echo -n "  Backend: "
for i in {1..60}; do
    if curl -sf http://localhost:8000/api/v1/health/live > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC}"
        break
    fi
    if [ $i -eq 60 ]; then
        echo -e "${YELLOW}~ Starting (still initializing)${NC}"
    fi
    sleep 1
done

# ============================================================================
# 7. Run migrations
# ============================================================================
echo ""
echo -e "${BLUE}Running database migrations...${NC}"

docker-compose exec -T backend alembic upgrade head || {
    echo -e "${YELLOW}⚠ Alembic not found or migrations already applied${NC}"
}

# ============================================================================
# Summary
# ============================================================================
echo ""
echo -e "${GREEN}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║               ✓ Setup Complete!                            ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BLUE}Service URLs:${NC}"
echo -e "  Backend API:     ${GREEN}http://localhost:8000/api/v1${NC}"
echo -e "  Docs (Swagger):  ${GREEN}http://localhost:8000/docs${NC}"
echo -e "  PostgreSQL:      ${GREEN}localhost:5432${NC}"
echo -e "  Redis:           ${GREEN}localhost:6379${NC}"
echo ""
echo -e "${BLUE}Next steps:${NC}"
echo -e "  1. Start the Telegram bot:${NC}"
echo -e "     ${GREEN}docker-compose logs -f backend${NC}"
echo ""
echo -e "  2. Test the API:${NC}"
echo -e "     ${GREEN}curl http://localhost:8000/api/v1/health/ready${NC}"
echo ""
echo -e "  3. View logs:${NC}"
echo -e "     ${GREEN}docker-compose logs -f backend${NC}"
echo ""
echo -e "  4. Stop services:${NC}"
echo -e "     ${GREEN}docker-compose down${NC}"
echo ""
echo -e "${YELLOW}Important: Set OMNIROUTE_BASE_URL in .env based on your platform:${NC}"
echo -e "  - Windows/macOS Docker Desktop: http://host.docker.internal:20128/v1${NC}"
echo -e "  - Linux Docker: http://172.17.0.1:20128/v1${NC}"
echo ""
