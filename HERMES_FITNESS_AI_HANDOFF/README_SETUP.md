# README_SETUP.md — Local Development Setup Guide

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** MVP Ready  
**Audience:** Developers, DevOps, Contributors

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [System Requirements](#system-requirements)
3. [Detailed Setup Instructions](#detailed-setup-instructions)
4. [Configuration](#configuration)
5. [Running the Environment](#running-the-environment)
6. [Troubleshooting](#troubleshooting)
7. [Development Workflows](#development-workflows)
8. [Stopping & Cleanup](#stopping--cleanup)

---

## Quick Start

### macOS / Linux

```bash
# 1. Clone the repository
cd ~/projects/fitness-ai

# 2. Run setup (generates secrets, creates directories, starts services)
chmod +x scripts/setup.sh
./scripts/setup.sh

# 3. When prompted, edit .env with your credentials
# Ctrl+C the setup when done

# 4. Start the dev environment
./scripts/run-local.sh
```

### Windows 10

```cmd
REM 1. Open Command Prompt or PowerShell
cd C:\Users\<your-username>\Documents\projects\eat\HERMES_FITNESS_AI_HANDOFF

REM 2. Run setup
scripts\setup.bat

REM 3. When prompted, Notepad opens with .env — fill in your credentials and save

REM 4. Start the dev environment
scripts\run-local.bat
```

**After setup completes:**
- Backend API: http://localhost:8000/api/v1
- API Docs: http://localhost:8000/docs
- PostgreSQL: localhost:5432
- Redis: localhost:6379

---

## System Requirements

### All Platforms

| Component | Requirement | Why |
|-----------|-------------|-----|
| **Docker Desktop** | Latest (2024+) | Run containerized PostgreSQL, Redis, backend |
| **Python** | 3.9+ (optional) | Secret key generation in setup scripts |
| **Git** | 2.30+ | Clone repo, work with version control |
| **Git Bash** (Windows only) | Latest | Run `.sh` scripts natively |
| **Disk Space** | 10 GB free | Docker images, volumes, media storage |
| **RAM** | 4 GB minimum, 8 GB recommended | Docker Desktop base + services |
| **CPU** | 2+ cores | Docker resource allocation |

### macOS

- **OS:** macOS 11.0+ (Big Sur or later)
- **Docker Desktop:** Available at https://www.docker.com/products/docker-desktop
- **Intel or Apple Silicon:** Both supported

### Linux (Ubuntu/Debian)

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add your user to docker group (avoid sudo)
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose
sudo apt-get install docker-compose
```

### Windows 10

- **Edition:** Home, Pro, or Enterprise
- **Build:** 18362 or later (check: `winver`)
- **Virtualization:** Hyper-V or WSL2 enabled in BIOS
- **Docker Desktop:** Download from https://www.docker.com/products/docker-desktop

#### Enable Virtualization (Windows 10)

If Docker Desktop won't start, enable Hyper-V:

```powershell
# Run as Administrator
Enable-WindowsOptionalFeature -Online -FeatureName Hyper-V -All
```

Then restart your computer.

---

## Detailed Setup Instructions

### Step 1: Prepare Your Machine

#### macOS / Linux

```bash
# Update package manager
sudo apt update && sudo apt upgrade  # Linux
brew update                           # macOS

# Install Docker Desktop
# macOS: Download from Docker.com or use Homebrew
brew install --cask docker

# Start Docker Desktop (macOS)
open /Applications/Docker.app
```

#### Windows 10

1. Download Docker Desktop from https://www.docker.com/products/docker-desktop
2. Run the installer and follow the prompts
3. When asked, choose **WSL2** as the backend (not Hyper-V, unless you need it)
4. Restart your computer
5. Launch Docker Desktop from Start Menu — wait for it to fully initialize

### Step 2: Prepare Your Local Repository

```bash
# Clone the repository (or navigate to existing folder)
git clone <repo-url> ~/projects/fitness-ai
cd ~/projects/fitness-ai

# (On Windows)
cd C:\Users\<username>\Documents\projects\eat\HERMES_FITNESS_AI_HANDOFF
```

### Step 3: Get Required Credentials

Before running setup, gather these credentials:

#### Telegram Bot Token

1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow prompts to create a new bot
4. Copy the token shown at the end (looks like: `123456789:ABCdefGHIjklmnoPQRstuvWXYZabcdefghI`)
5. Save this token — you'll need it for `.env`

#### Telegram Owner ID

1. Search for `@userinfobot` on Telegram
2. Send `/start` command
3. The bot shows your Telegram user ID
4. Save this number

#### OmniRoute API Key

1. Contact the OmniRoute administrator to get your API key
2. Save the key

### Step 4: Run Setup Script

#### macOS / Linux

```bash
# Make scripts executable
chmod +x scripts/setup.sh
chmod +x scripts/run-local.sh

# Run setup
./scripts/setup.sh
```

#### Windows 10

```cmd
# Run setup (batch files are executable by default)
scripts\setup.bat
```

**What the setup script does:**
1. ✓ Checks Docker is installed
2. ✓ Creates `.env` from `.env.example` template
3. ✓ Generates encryption keys and JWT secrets
4. ✓ Creates data directories with proper permissions
5. ✓ Starts PostgreSQL, Redis, and backend services
6. ✓ Runs database migrations
7. ✓ Displays service URLs and next steps

### Step 5: Configure Environment Variables

When setup runs, you'll be prompted to edit `.env` with your credentials.

#### Required Configuration

| Variable | Example | Where to Get | Notes |
|----------|---------|--------------|-------|
| `TELEGRAM_BOT_TOKEN` | `123456789:ABC...` | @BotFather | Never commit this |
| `TELEGRAM_OWNER_IDS` | `987654321` | @userinfobot | Your Telegram ID |
| `OMNIROUTE_API_KEY` | `sk-...` | OmniRoute admin | Never commit this |
| `OMNIROUTE_BASE_URL` | `http://host.docker.internal:20128/v1` | Local | See platform notes below |
| `DB_PASSWORD` | `strong-random-password` | Generated | Use what setup generates |
| `REDIS_PASSWORD` | `strong-random-password` | Generated | Use what setup generates |

#### Platform-Specific: OMNIROUTE_BASE_URL

- **Windows/macOS Docker Desktop:** `http://host.docker.internal:20128/v1`
  - Special hostname that Docker Desktop provides to reach host machine
  
- **Linux Docker:** `http://172.17.0.1:20128/v1`
  - Default gateway IP for Docker bridge network
  
- **Remote OmniRoute:** `http://192.168.1.100:20128/v1`
  - Replace with actual IP/hostname if OmniRoute is on another machine

#### Save Your Changes

```bash
# macOS / Linux: Use your preferred editor
nano .env

# Windows: Notepad opens automatically during setup
# or manually:
notepad .env
```

### Step 6: Start the Environment

#### macOS / Linux

```bash
./scripts/run-local.sh
```

#### Windows 10

```cmd
scripts\run-local.bat
```

**Expected output:**

```
✓ PostgreSQL is healthy
✓ Redis is healthy
✓ Backend API is healthy

Service URLs:
  Backend API:     http://localhost:8000/api/v1
  API Docs:        http://localhost:8000/docs
  PostgreSQL:      localhost:5432
  Redis:           localhost:6379
```

---

## Configuration

### .env Variables Reference

#### Application

```bash
# Environment: development | staging | production
APP_ENV=development

# Debug mode (verbose errors, disable in production)
APP_DEBUG=false

# Log level: DEBUG | INFO | WARNING | ERROR | CRITICAL
LOG_LEVEL=INFO
```

#### Database

```bash
# Docker Compose builds this URL from components:
DATABASE_URL=postgresql+asyncpg://app:password@postgres:5432/fitness_ai

# Or set components separately (used if DATABASE_URL not set):
DB_NAME=fitness_ai
DB_USER=app
DB_PASSWORD=changeme
```

#### Cache & Queue

```bash
# Redis connection (used for caching and task queue)
REDIS_URL=redis://:password@localhost:6379/0
REDIS_PASSWORD=changeme
```

#### Telegram

```bash
# Bot token (from @BotFather) — NEVER commit to Git
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklmnoPQRstuvWXYZ...

# Comma-separated Telegram user IDs with owner/admin privileges
TELEGRAM_OWNER_IDS=123456789,987654321
```

#### OmniRoute

```bash
# Base URL to OmniRoute gateway
OMNIROUTE_BASE_URL=http://host.docker.internal:20128/v1

# API key (from OmniRoute admin) — NEVER commit to Git
OMNIROUTE_API_KEY=sk-...

# Model IDs (run setup_omniroute.py --diagnose to see available)
OMNIROUTE_MODEL_TEXT=auto/best-fast
OMNIROUTE_MODEL_VISION=auto/best-vision

# Connection parameters
OMNIROUTE_TIMEOUT_SECONDS=90
OMNIROUTE_MAX_RETRIES=2

# Disable cache for personal data to prevent leakage
OMNIROUTE_DISABLE_CACHE_FOR_PERSONAL_DATA=true
```

#### Security

```bash
# JWT secret for session tokens (min 32 chars)
JWT_SECRET=YourGeneratedTokenHere...

# Media encryption key (64-char hex = 32 bytes)
MEDIA_ENCRYPTION_KEY=abcdef0123456789...

# Backup encryption key (separate key for backups)
MEDIA_BACKUP_ENCRYPTION_KEY=abcdef0123456789...
```

#### CORS & Security

```bash
# Frontend origins allowed to call API (JSON list)
CORS_ORIGINS=["http://localhost:3000", "http://localhost:8000"]

# Allowed Host headers (comma-separated)
ALLOWED_HOSTS=localhost,127.0.0.1
```

#### Media Storage

```bash
# Root directory for encrypted media files
MEDIA_ROOT=/app/data/media

# Data retention before purge (days) — GDPR compliance
MEDIA_RETENTION_DAYS=365
```

### Generating Secrets

If setup script doesn't generate them automatically, generate manually:

```bash
# JWT_SECRET (URL-safe random string, min 32 chars)
python3 -c "import secrets; print(secrets.token_urlsafe(64))"

# MEDIA_ENCRYPTION_KEY (64-character hex string)
python3 -c "import os; print(os.urandom(32).hex())"

# Strong password
openssl rand -base64 32
```

---

## Running the Environment

### Start Services

#### macOS / Linux

```bash
./scripts/run-local.sh
```

#### Windows 10

```cmd
scripts\run-local.bat
```

### Services Health Check

```bash
# From another terminal
curl http://localhost:8000/api/v1/health/live
# Output: {"status":"ok"}

curl http://localhost:8000/api/v1/health/ready
# Output: {"status":"ready","checks":{...}}
```

### Useful Commands

#### View Logs

```bash
# Backend logs (all recent output)
docker-compose logs backend

# Follow logs in real-time
docker-compose logs -f backend

# Logs from specific time
docker-compose logs --since 2024-01-01 backend

# Last 100 lines
docker-compose logs --tail=100 backend
```

#### Manage Services

```bash
# List running containers
docker-compose ps

# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes data!)
docker-compose down -v

# Restart backend
docker-compose restart backend

# Stop just backend (keep database)
docker-compose stop backend

# Start just backend
docker-compose start backend
```

#### Access Containers

```bash
# Open shell in backend container
docker-compose exec backend bash

# Open shell in PostgreSQL container
docker-compose exec postgres bash

# Run commands directly
docker-compose exec backend python -m pytest
docker-compose exec backend alembic upgrade head
```

#### Database Management

```bash
# Connect to PostgreSQL directly
docker-compose exec postgres psql -U app -d fitness_ai

# Then in psql:
\dt                    # List tables
SELECT COUNT(*) FROM users;  # Query
\q                     # Quit
```

#### Database Migrations

```bash
# View migration history
docker-compose exec backend alembic current

# Run all pending migrations
docker-compose exec backend alembic upgrade head

# Rollback last migration
docker-compose exec backend alembic downgrade -1

# Create new migration
docker-compose exec backend alembic revision --autogenerate -m "Add new table"
```

---

## Troubleshooting

### Docker Desktop Won't Start

**Windows:**
1. Check if Hyper-V is enabled: `systeminfo` → look for "Hyper-V Requirements"
2. If not enabled, run as Administrator:
   ```powershell
   Enable-WindowsOptionalFeature -Online -FeatureName Hyper-V -All
   ```
3. Restart your computer
4. Restart Docker Desktop

**macOS:**
1. Try restarting Docker: `Cmd+Q` then reopen from Applications
2. Check System Preferences → Security & Privacy → Docker may need approval
3. If still fails, reinstall Docker Desktop

### Port Already in Use

```bash
# If port 8000 is in use:
# Find what's using it
lsof -i :8000       # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Stop the conflicting service or use different port in docker-compose.yml
```

### PostgreSQL Won't Connect

```bash
# Check if container is running
docker-compose ps postgres

# Check logs
docker-compose logs postgres

# Common issue: volume corruption after hard shutdown
# Solution:
docker-compose down -v  # WARNING: deletes all data!
docker-compose up -d    # Recreates fresh volume
```

### Backend Container Keeps Restarting

```bash
# Check logs for errors
docker-compose logs backend

# Common causes:
# 1. Missing .env variables
# 2. OmniRoute not reachable
# 3. Database password wrong
# 4. Port 8000 already in use

# Verify .env has all required values
grep -E "TELEGRAM_BOT_TOKEN|OMNIROUTE_API_KEY|JWT_SECRET" .env
```

### OmniRoute Connection Fails

```bash
# Check OmniRoute is running on host machine
curl http://localhost:20128/v1/models

# If using Docker Desktop on Windows/macOS:
# Use special hostname: http://host.docker.internal:20128/v1
# Check .env:
grep OMNIROUTE_BASE_URL .env

# If on Linux, use gateway IP:
# OMNIROUTE_BASE_URL=http://172.17.0.1:20128/v1
```

### Database Migration Fails

```bash
# Check migration status
docker-compose exec backend alembic current

# View all migrations
docker-compose exec backend alembic history

# If corrupted, reset (WARNING: deletes schema)
docker-compose exec backend alembic downgrade base
docker-compose exec backend alembic upgrade head
```

### Permission Denied on Scripts

```bash
# macOS / Linux: Make scripts executable
chmod +x scripts/setup.sh
chmod +x scripts/run-local.sh

# Windows: Run as Administrator
# Right-click Command Prompt → Run as Administrator
```

### .env File Not Found After Setup

```bash
# Verify setup completed successfully
ls -la .env  # macOS/Linux
dir .env    # Windows

# If missing, copy from template manually
cp .env.example .env

# Then edit with credentials
nano .env   # macOS/Linux
notepad .env # Windows
```

### Docker Compose Up Hangs on "Waiting for PostgreSQL"

```bash
# Stop stuck process
docker-compose down -v

# Start fresh
docker-compose up -d

# If still hangs, check Docker Desktop resources
# Try increasing RAM/CPU in Docker Desktop preferences
```

### "Cannot connect to Redis"

```bash
# Check if Redis container is healthy
docker-compose exec redis redis-cli ping

# Check REDIS_PASSWORD is set correctly in .env
grep REDIS_PASSWORD .env

# If using password, connection string should be:
# redis://:PASSWORD@redis:6379/0
# (note the `:` before password)
```

---

## Development Workflows

### Local Backend Development

1. **Keep services running:**
   ```bash
   ./scripts/run-local.sh &  # Run in background
   ```

2. **Edit Python code** in `backend/app/` — changes detected automatically with uvicorn reload

3. **Restart backend:**
   ```bash
   docker-compose restart backend
   # or
   Ctrl+C in run-local terminal, then restart
   ```

### Running Tests

```bash
# Run all tests
docker-compose exec backend python -m pytest

# Run specific test file
docker-compose exec backend python -m pytest tests/unit/test_auth.py

# Run with coverage
docker-compose exec backend python -m pytest --cov=app tests/

# Run only fast tests (skip integration tests)
docker-compose exec backend python -m pytest -m "not integration"
```

### Database Changes

```bash
# After modifying models in app/domain/models.py:

# 1. Create migration
docker-compose exec backend alembic revision --autogenerate -m "Add new field"

# 2. Review migration in backend/migrations/versions/
# 3. Apply migration
docker-compose exec backend alembic upgrade head

# 4. Commit migration files to Git
git add backend/migrations/versions/
git commit -m "Migration: add new field"
```

### Environment Debugging

```bash
# Check which environment variables are loaded
docker-compose exec backend env | grep -i telegram

# Check backend can connect to database
docker-compose exec backend python -c "from app.db import engine; print(engine.url)"

# Test OmniRoute connectivity
docker-compose exec backend curl http://host.docker.internal:20128/v1/models
```

---

## Stopping & Cleanup

### Graceful Shutdown

```bash
# Stop all services (keeps data)
docker-compose down

# Stop with Ctrl+C in run-local terminal
# (data persists in volumes)
```

### Remove Data (WARNING: Irreversible)

```bash
# Remove containers and volumes
docker-compose down -v

# This deletes:
# - All database data
# - Redis cache/queue data
# - Media files in storage

# To start fresh:
./scripts/setup.sh
```

### Remove Docker Images

```bash
# Remove all fitness-ai images
docker rmi fitness-ai-backend:latest
docker rmi postgres:15-alpine
docker rmi redis:7-alpine

# Or remove all Docker images (WARNING: affects other projects)
docker system prune -a
```

---

## Next Steps

After setup completes successfully:

1. **Verify API is working:**
   ```bash
   curl http://localhost:8000/api/v1/health/ready
   ```

2. **View API documentation:**
   - Open http://localhost:8000/docs in browser
   - Interactive Swagger UI with all endpoints

3. **Check backend logs for Telegram bot:**
   ```bash
   docker-compose logs backend | grep -i "Bot started"
   ```

4. **Test Telegram bot:**
   - Open Telegram
   - Find your bot (search by name)
   - Send `/start` command
   - Should receive greeting from bot

5. **Start development:**
   - Edit code in `backend/app/` or `frontend/src/`
   - Changes auto-reload in development mode
   - View logs in real-time: `docker-compose logs -f backend`

6. **Read architecture docs:**
   - `docs/ARCHITECTURE.md` — System design
   - `docs/SECURITY_DESIGN.md` — Security model
   - `docs/OMNIROUTE_SETUP.md` — AI integration

---

## Common Issues Summary

| Issue | Quick Fix |
|-------|-----------|
| `port 8000 already in use` | Kill process: `lsof -i :8000 \| kill` |
| `permission denied` | `chmod +x scripts/*.sh` |
| `.env not found` | `cp .env.example .env` then edit |
| `PostgreSQL won't connect` | `docker-compose down -v && docker-compose up -d` |
| `OmniRoute unreachable` | Check `OMNIROUTE_BASE_URL` in `.env` |
| `backend keeps restarting` | `docker-compose logs backend` to see error |
| `can't execute .bat files` | Run Command Prompt as Administrator |

---

## Support

- **Documentation:** See `docs/` folder in project root
- **Telegram Bot Issues:** Check `docs/OMNIROUTE_SETUP.md`
- **Security Questions:** See `docs/SECURITY_DESIGN.md`
- **Architecture:** See `docs/ARCHITECTURE.md`

---

**Last Updated:** 2026-12-01  
**Status:** MVP Ready
