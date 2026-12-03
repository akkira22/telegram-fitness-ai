# 🚀 Telegram Fitness AI — Quick Setup Guide

## Prerequisites

- **Windows 10/11**
- **Docker Desktop** — https://www.docker.com/products/docker-desktop/
- **Python 3.10+** — https://www.python.org/downloads/

## One-Click Setup

### Step 1: Configure
Run the interactive configuration:
```bash
configure.bat
```

This will:
- ✅ Generate cryptographically strong secrets (JWT, encryption keys)
- ✅ Prompt for Telegram Bot Token (from @BotFather)
- ✅ Prompt for your Telegram ID (admin access)
- ✅ Prompt for OmniRoute API Key (optional, for AI features)
- ✅ Create `.env` file with all settings

**Time:** ~2-3 minutes

---

### Step 2: Start
Run the one-click startup:
```bash
start.bat
```

This will:
- ✅ Check Docker is running (auto-starts if needed)
- ✅ Validate configuration
- ✅ Start all containers (PostgreSQL, Redis, Backend, Worker, Frontend)
- ✅ Wait for readiness of each service
- ✅ Perform health checks
- ✅ Open http://localhost:3000 in browser

**Time:** ~1-2 minutes (first run with build: ~5-10 minutes)

---

### Step 3: Use

**Frontend (Mini App Dev Server):**
- http://localhost:3000

**Backend API:**
- http://localhost:8000
- API Docs: http://localhost:8000/docs

**Telegram Bot:**
- If you configured `TELEGRAM_BOT_TOKEN`, open your bot: https://t.me/YourBotUsername

---

## Management Commands

| Command | Description |
|---------|-------------|
| `start.bat` | Start all services with health checks |
| `stop.bat` | Stop all services |
| `restart.bat` | Restart all services |
| `status.bat` | Show status of all services, health checks, logs |
| `logs.bat` | View logs (all or specific service) |
| `logs.bat backend` | View only backend logs |
| `backup.bat` | Create full backup (database + media) |
| `restore.bat` | Restore from backup |

---

## Troubleshooting

### "Docker не запущен"
1. Start Docker Desktop manually
2. Wait 30 seconds for it to fully start
3. Run `start.bat` again

### "PostgreSQL не готов"
- Check `.env` file: `DB_PASSWORD` must match
- Check disk space: PostgreSQL volume needs space
- Check logs: `logs.bat postgres`

### "Backend API не отвечает"
- Check secrets: `JWT_SECRET`, `MEDIA_ENCRYPTION_KEY` must be set
- Check database connection: PostgreSQL must be ready first
- Check logs: `logs.bat backend`

### "Порты уже заняты"
Ports used: `3000` (frontend), `8000` (backend), `5432` (postgres), `6379` (redis)
- Check what's using them: `netstat -ano | findstr :<port>`
- Stop the conflicting service or change ports in `docker-compose.yml`

### Services don't start after reboot
Docker Desktop might not auto-start:
1. Set Docker Desktop to start at login
2. Or manually start Docker Desktop before `start.bat`

---

## Configuration Updates

To change configuration after initial setup:

1. Edit `.env` file directly
2. Restart services: `restart.bat`

**Common changes:**
- Add Telegram Bot Token later
- Change OmniRoute API Key
- Enable feature flags (`ENABLE_BODY_SCAN`, `ENABLE_WORKOUT_TRACKING`)

---

## Production Deployment

**NOT recommended to use `.bat` scripts in production.**

For production:
1. Use strong secrets (rotate every 90 days)
2. Set `APP_ENV=production`, `APP_DEBUG=false`
3. Use HTTPS (Caddy, nginx, Cloudflare Tunnel)
4. Use managed PostgreSQL and Redis (AWS RDS, Redis Cloud)
5. Set up monitoring (`/api/v1/health/live`, `/api/v1/health/ready`)
6. Regular backups: `backup.bat` or `pg_dump` + media volume backup
7. Configure proper `CORS_ORIGINS` for your domain

---

## Need Help?

- **Status check:** `status.bat`
- **View logs:** `logs.bat`
- **Full logs:** `logs.bat all`
- **Backend logs:** `logs.bat backend`

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Telegram Bot + Mini App                                │
│  https://t.me/YourBot                                   │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  Frontend (React + Vite)                                │
│  http://localhost:3000                                  │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│  Backend API (FastAPI)                                  │
│  http://localhost:8000                                  │
└─────────┬─────────────────────────┬─────────────────────┘
          │                         │
          ▼                         ▼
┌──────────────────┐      ┌──────────────────┐
│  PostgreSQL      │      │  Redis Cache     │
│  localhost:5432  │      │  localhost:6379  │
└──────────────────┘      └──────────────────┘
          │                         │
          └────────┬────────────────┘
                   ▼
         ┌──────────────────┐
         │  ARQ Worker      │
         │  (Background)    │
         └──────────────────┘
                   │
                   ▼
         ┌──────────────────┐
         │  OmniRoute AI    │
         │  (Optional)      │
         └──────────────────┘
```

---

**Generated:** 2026-12-01
**Version:** Phase 3 Handoff
