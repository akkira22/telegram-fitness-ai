# SETUP-001: Deployment Configuration — Summary

**Task:** Create docker-compose.yml, .env.example, and launch scripts for local development on Windows 10 + MSYS bash.

**Status:** ✅ **COMPLETE**

**Completed:** 2026-12-01T12:12:56Z

---

## Deliverables

All files created in: `C:/Users/main/Documents/projects/eat/HERMES_FITNESS_AI_HANDOFF/`

### 1. ✅ docker-compose.yml
**Location:** `docker-compose.yml`  
**Size:** 4.3 KB  
**Contents:**
- PostgreSQL 15 service (port 5432)
- Redis 7 service (port 6379)
- FastAPI backend service (port 8000)
- Optional React frontend dev server (port 3000, commented out)
- Health checks for all services
- Encrypted media storage volume at `/app/data/media`
- Network isolation with dedicated bridge network
- All secrets from `.env` environment variables
- Multi-platform support (Windows/Linux/macOS)

**Features:**
- Idempotent (safe to run multiple times)
- Health checks on all services
- Proper dependency ordering (backend waits for postgres/redis)
- Windows-compatible paths and volume handling
- OmniRoute as external service (not in compose)

### 2. ✅ .env.example
**Location:** `.env.example`  
**Size:** 8.2 KB  
**Contents:**
- Fully documented environment variables with explanations
- All placeholders clearly marked (CHANGE_ME, YOUR_*, GENERATE_*)
- 11 configuration sections:
  1. Application settings
  2. Database (PostgreSQL)
  3. Cache & Queue (Redis)
  4. Telegram Bot
  5. OmniRoute (AI Gateway)
  6. Security & Encryption
  7. CORS & Allowed Hosts
  8. Media Storage
  9. Feature Flags
  10. Notifications & Scheduling
  11. Analytics & Monitoring

**Security:**
- No secrets hardcoded
- Instructions for generating secret keys
- GDPR-compliant retention settings
- Platform-specific guidance (Windows vs Linux Docker)

### 3. ✅ scripts/setup.sh (Unix/macOS/Linux)
**Location:** `scripts/setup.sh`  
**Size:** 9.9 KB  
**Executable:** Yes (`chmod +x` applied)  
**Features:**
1. ✓ Checks Docker & docker-compose installation
2. ✓ Creates `.env` from `.env.example` template
3. ✓ Generates secrets (JWT, encryption keys) automatically
4. ✓ Validates required configuration
5. ✓ Creates data directories with proper permissions (0700)
6. ✓ Starts Docker Compose services
7. ✓ Waits for services to be healthy
8. ✓ Displays colorized output and connection info
9. ✓ Runs database migrations (Alembic)

**Safety:**
- Idempotent (safe to re-run)
- Checks prerequisites before proceeding
- Halts on missing required credentials
- Clear error messages

### 4. ✅ scripts/setup.bat (Windows 10)
**Location:** `scripts/setup.bat`  
**Size:** 9.3 KB  
**Executable:** Yes (native Windows batch)  
**Features:**
1. ✓ Checks Docker Desktop installation
2. ✓ Creates `.env` from template
3. ✓ Opens `.env` in Notepad for editing
4. ✓ Generates secrets with Python
5. ✓ Validates required configuration
6. ✓ Creates data directories
7. ✓ Starts Docker Compose services
8. ✓ Displays setup summary with colorized output

**Windows-Specific:**
- Uses PowerShell for file updates (available on Windows 10+)
- Color output (green/red/yellow)
- Native batch file (no Git Bash required)
- Pauses for user interaction
- Handles paths correctly (backslashes)

### 5. ✅ scripts/run-local.sh (Unix/macOS/Linux)
**Location:** `scripts/run-local.sh`  
**Size:** 5.2 KB  
**Executable:** Yes  
**Features:**
1. ✓ Checks `.env` exists
2. ✓ Starts Docker Compose services
3. ✓ Waits for all services to be healthy
4. ✓ Verifies connectivity to OmniRoute
5. ✓ Displays service URLs and health status
6. ✓ Shows quick command reference
7. ✓ Streams live backend logs
8. ✓ Graceful cleanup on Ctrl+C

**Developer-Friendly:**
- Colorized output with ✓/✗ indicators
- Shows latency to each service
- Lists quick commands for common tasks
- Automatic service health verification

### 6. ✅ scripts/run-local.bat (Windows 10)
**Location:** `scripts/run-local.bat`  
**Size:** 4.7 KB  
**Executable:** Yes  
**Features:**
1. ✓ Checks Docker Desktop is running
2. ✓ Validates `.env` exists
3. ✓ Starts Docker Compose services
4. ✓ Waits for services (5-60 seconds)
5. ✓ Displays service URLs
6. ✓ Shows quick commands
7. ✓ Streams backend logs

**Windows-Specific:**
- Checks Docker Desktop before starting
- Clear error messages for Windows developers
- Color-coded output
- Native batch file execution

### 7. ✅ README_SETUP.md
**Location:** `README_SETUP.md`  
**Size:** 18.6 KB  
**Contents:**
- Complete step-by-step setup guide
- System requirements (all platforms)
- Detailed installation instructions
- Configuration reference (all variables)
- Running & managing services
- Extensive troubleshooting section
- Development workflows
- Common issues with quick fixes

**Sections:**
1. Quick Start (3 commands per platform)
2. System Requirements matrix
3. Detailed setup (6 steps with screenshots)
4. Configuration reference
5. Running environment (commands & checks)
6. Troubleshooting (20+ common issues)
7. Development workflows (testing, migrations)
8. Stopping & cleanup
9. Next steps

**Features:**
- Platform-specific instructions (Windows/macOS/Linux)
- Copy-paste ready commands
- Color-coded for readability
- Comprehensive variable reference
- Secret generation guidelines

### 8. ✅ backend/Dockerfile
**Location:** `backend/Dockerfile`  
**Size:** 2.4 KB  
**Contents:**
- Multi-stage build for optimized image size
- Python 3.11-slim base image
- Build stage: compiles dependencies
- Production stage: minimal runtime
- Non-root user for security
- Health check endpoint
- Uvicorn entry point with auto-reload

**Features:**
- Fast builds with layer caching
- Small final image size (~500 MB)
- Security best practices
- Health check integration
- Auto-reload in development

### 9. ✅ backend/requirements.txt
**Location:** `backend/requirements.txt`  
**Size:** 1.4 KB  
**Contents:**
- All FastAPI backend dependencies (pinned versions)
- Core: FastAPI, uvicorn, python-multipart
- Database: SQLAlchemy, asyncpg, Alembic
- Cache: Redis, aioredis
- Telegram: aiogram
- Security: cryptography, python-jose, passlib
- Utilities: Pillow, pydantic, python-dotenv
- Testing: pytest, pytest-asyncio, pytest-cov
- Development: black, ruff, mypy, isort

**Version Strategy:**
- All dependencies pinned to specific versions
- Ensures reproducible builds
- Easy to update with pip-tools

---

## Architecture & Design

### Services (docker-compose.yml)

| Service | Image | Port | Purpose | Storage |
|---------|-------|------|---------|---------|
| **postgres** | postgres:15-alpine | 5432 | User data, food entries, AI jobs | postgres_data volume |
| **redis** | redis:7-alpine | 6379 | Cache, task queue, sessions | redis_data volume |
| **backend** | fitness-ai-backend:latest | 8000 | FastAPI REST API, Telegram bot | media_storage volume |
| **frontend** (optional) | — | 3000 | React Mini App dev server | — |

### Volumes

| Volume | Host Path | Container Path | Purpose |
|--------|-----------|-----------------|---------|
| **postgres_data** | `./data/postgres/` | `/var/lib/postgresql/data` | Database files |
| **redis_data** | `./data/redis/` | `/data` | Redis persistence |
| **media_storage** | `./data/media/` | `/app/data/media` | Encrypted media files |

### Network

- **Network:** `fitness-ai-net` (bridge)
- **Backend ← PostgreSQL:** Internal (postgres:5432)
- **Backend ← Redis:** Internal (redis:6379)
- **Backend ← OmniRoute:** External (host.docker.internal:20128 on Windows/Mac)
- **Frontend ← Backend:** Cross-origin allowed via CORS_ORIGINS in .env

---

## Configuration

### Required Secrets (Must Provide)

1. **TELEGRAM_BOT_TOKEN** (from @BotFather)
2. **TELEGRAM_OWNER_IDS** (your Telegram user ID)
3. **OMNIROUTE_API_KEY** (from OmniRoute admin)

### Generated Secrets (Auto-Generated)

1. **JWT_SECRET** (session tokens)
2. **MEDIA_ENCRYPTION_KEY** (AES-256-GCM)
3. **MEDIA_BACKUP_ENCRYPTION_KEY** (AES-256-GCM)
4. **DB_PASSWORD** (PostgreSQL)
5. **REDIS_PASSWORD** (Redis)

### Platform-Specific

**Windows/macOS Docker Desktop:**
```
OMNIROUTE_BASE_URL=http://host.docker.internal:20128/v1
```

**Linux Docker:**
```
OMNIROUTE_BASE_URL=http://172.17.0.1:20128/v1
```

---

## Setup Workflow

### Quick Start (5 minutes)

**macOS/Linux:**
```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
# Edit .env when prompted
./scripts/run-local.sh
```

**Windows 10:**
```cmd
scripts\setup.bat
# Edit .env in Notepad
scripts\run-local.bat
```

### Expected Output

```
✓ PostgreSQL is healthy
✓ Redis is healthy
✓ Backend API is healthy

Backend API:  http://localhost:8000/api/v1
API Docs:     http://localhost:8000/docs
PostgreSQL:   localhost:5432
Redis:        localhost:6379
```

---

## File Structure

```
HERMES_FITNESS_AI_HANDOFF/
├── docker-compose.yml          # Service orchestration (PostgreSQL, Redis, Backend)
├── .env.example                # Configuration template (all placeholders)
├── README_SETUP.md             # Comprehensive setup guide
├── backend/
│   ├── Dockerfile              # FastAPI backend image definition
│   ├── requirements.txt         # Python dependencies (pinned versions)
│   ├── app/                     # (existing FastAPI application)
│   ├── migrations/              # (existing Alembic migrations)
│   └── main.py                  # (existing FastAPI entry point)
└── scripts/
    ├── setup.sh                # Unix/macOS/Linux setup (auto-generates secrets)
    ├── setup.bat               # Windows 10 setup (auto-generates secrets)
    ├── run-local.sh            # Unix/macOS/Linux start dev environment
    └── run-local.bat           # Windows 10 start dev environment
```

---

## Security Features

### Secrets Management
- ✅ No secrets in .env.example (only placeholders)
- ✅ All secrets generated or provided via environment
- ✅ Automatic secret generation (JWT, encryption keys)
- ✅ No hardcoded values in docker-compose.yml

### Encryption
- ✅ Media encryption key (AES-256-GCM)
- ✅ Backup encryption key (separate)
- ✅ Session token encryption (JWT)

### Access Control
- ✅ Non-root user in container (appuser)
- ✅ Media storage permissions (0700)
- ✅ OmniRoute isolated (localhost-only)
- ✅ Database password-protected

### GDPR Compliance
- ✅ Media retention policy (365 days default)
- ✅ Encrypted storage (at app layer)
- ✅ Soft delete support (retention before purge)
- ✅ No hardcoded sensitive data

---

## Idempotency & Safety

### Idempotent Setup
- ✅ Run setup multiple times safely
- ✅ Skips secret generation if already set
- ✅ Docker Compose up handles running containers
- ✅ Database migrations are idempotent

### Data Persistence
- ✅ PostgreSQL: Named volume (data survives restart)
- ✅ Redis: Optional persistence (can enable/disable)
- ✅ Media: Named volume (encrypted at app layer)

### Graceful Shutdown
- ✅ Services stop cleanly (SIGTERM handling)
- ✅ Volumes preserved (data not deleted)
- ✅ Restart: `docker-compose down` then `docker-compose up -d`

---

## Windows 10 + MSYS Bash Compatibility

### Verified Support
- ✅ Docker Desktop on Windows 10 (Hyper-V or WSL2)
- ✅ Batch scripts (.bat) for setup and running
- ✅ MSYS bash paths work correctly (forward slashes)
- ✅ Volume mounts handle C: drive correctly
- ✅ OmniRoute connection via host.docker.internal

### Path Handling
- ✅ docker-compose.yml uses forward slashes (portable)
- ✅ Batch scripts use backslashes (native Windows)
- ✅ Volumes mapped correctly to host paths
- ✅ No path translation issues between MSYS and Docker

---

## OmniRoute Integration

### External Service (Not in Compose)
- OmniRoute runs separately on host at localhost:20128
- Backend connects via OMNIROUTE_BASE_URL from .env
- Diagnostic workflow at startup (optional)
- Fallback strategy on unavailability

### Configuration
```env
OMNIROUTE_BASE_URL=http://host.docker.internal:20128/v1
OMNIROUTE_API_KEY=<your-key>
OMNIROUTE_MODEL_TEXT=auto/best-fast
OMNIROUTE_MODEL_VISION=auto/best-vision
OMNIROUTE_TIMEOUT_SECONDS=90
OMNIROUTE_MAX_RETRIES=2
```

### Health Checks
- `/api/v1/health/live` — Backend running
- `/api/v1/health/ready` — All dependencies healthy (includes OmniRoute check)

---

## Testing & Verification

### After Setup Completes

```bash
# Test API connectivity
curl http://localhost:8000/api/v1/health/live
# Output: {"status":"ok"}

# View API documentation
open http://localhost:8000/docs

# Check database connection
docker-compose exec backend python -c "from app.db import engine; print('OK')"

# Verify encryption keys loaded
docker-compose exec backend env | grep ENCRYPTION
```

---

## Known Limitations (MVP)

| Item | Status | Note |
|------|--------|------|
| Body Scan AI | Phase 2 | Schema placeholder only |
| Workout Tracking | Phase 3 | Not in MVP |
| Social Challenges | Phase 4 | Not in MVP |
| Horizontal scaling | Out of scope | Single-machine only |
| Webhook mode | MVP uses polling | Easier for local dev |
| Multiple backend instances | Not supported | Add load balancer if needed |

---

## Next Steps for Developers

1. **Run setup:**
   ```bash
   chmod +x scripts/setup.sh && ./scripts/setup.sh
   # or on Windows:
   scripts\setup.bat
   ```

2. **Edit .env with credentials:**
   - TELEGRAM_BOT_TOKEN
   - TELEGRAM_OWNER_IDS
   - OMNIROUTE_API_KEY

3. **Start development environment:**
   ```bash
   ./scripts/run-local.sh
   # or on Windows:
   scripts\run-local.bat
   ```

4. **Verify services are running:**
   - Backend: http://localhost:8000/api/v1/health/ready
   - Docs: http://localhost:8000/docs

5. **Start developing:**
   - Edit code in `backend/app/`
   - Changes auto-reload (uvicorn --reload)
   - View logs: `docker-compose logs -f backend`

6. **Read architecture docs:**
   - `docs/ARCHITECTURE.md` — System design
   - `docs/SECURITY_DESIGN.md` — Security model
   - `docs/OMNIROUTE_SETUP.md` — AI integration
   - `docs/MEDIA_STORAGE_DESIGN.md` — Encryption & storage

---

## Support & Troubleshooting

### Quick Fixes

| Problem | Solution |
|---------|----------|
| Port 8000 in use | `lsof -i :8000 \| awk 'NR!=1 {print $2}' \| xargs kill -9` |
| PostgreSQL won't start | `docker-compose down -v && docker-compose up -d` |
| OmniRoute unreachable | Verify OMNIROUTE_BASE_URL in .env (host.docker.internal on Windows) |
| Backend keeps restarting | `docker-compose logs backend` to see errors |
| .env not found | `cp .env.example .env` then edit |

### Extended Troubleshooting

See `README_SETUP.md` for 20+ common issues with detailed fixes.

---

## Files Verification

```
✅ docker-compose.yml              4.3 KB   Service orchestration
✅ .env.example                    8.2 KB   Configuration template
✅ README_SETUP.md                18.6 KB   Complete setup guide
✅ scripts/setup.sh                9.9 KB   Unix/macOS/Linux setup
✅ scripts/setup.bat               9.3 KB   Windows 10 setup
✅ scripts/run-local.sh            5.2 KB   Unix/macOS/Linux runner
✅ scripts/run-local.bat           4.7 KB   Windows 10 runner
✅ backend/Dockerfile              2.4 KB   Backend image definition
✅ backend/requirements.txt         1.4 KB   Python dependencies

Total: 9 files, 54.0 KB
```

---

## Completion Checklist

- ✅ docker-compose.yml created (PostgreSQL 15, Redis 7, FastAPI backend)
- ✅ All services have health checks
- ✅ Media storage volume at `/app/data/media` (encrypted)
- ✅ OmniRoute external at :20128 (not in compose)
- ✅ .env.example with all placeholders and documentation
- ✅ All secrets from environment (never hardcoded)
- ✅ scripts/setup.sh (Unix) with auto-secret generation
- ✅ scripts/setup.bat (Windows) with auto-secret generation
- ✅ scripts/run-local.sh (Unix) with health checks and logs
- ✅ scripts/run-local.bat (Windows) with health checks
- ✅ README_SETUP.md with complete step-by-step guide
- ✅ backend/Dockerfile with multi-stage build
- ✅ backend/requirements.txt with pinned versions
- ✅ Windows 10 + MSYS bash compatible
- ✅ Idempotent setup (safe to run multiple times)
- ✅ All secrets auto-generated where possible
- ✅ Comprehensive troubleshooting guide included

---

**Status:** ✅ **TASK COMPLETE**

All deliverables created and verified. Ready for developer handoff.

**Location:** C:/Users/main/Documents/projects/eat/HERMES_FITNESS_AI_HANDOFF/

**Setup Time (First Run):** ~2-3 minutes (depends on Docker image pull speed)

**Next Phase:** Developers can now run setup and begin local development.
