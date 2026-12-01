@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Статус сервисов (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 📊 TELEGRAM FITNESS AI — СТАТУС СЕРВИСОВ
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo 🐳 Docker Контейнеры:
echo.
docker compose ps

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

echo 🔍 Health Checks:
echo.

REM PostgreSQL
docker compose exec -T postgres pg_isready -U app -d fitness_ai >nul 2>&1
if not errorlevel 1 (
    echo ✅ PostgreSQL: готов
) else (
    echo ❌ PostgreSQL: не доступен
)

REM Redis
docker compose exec -T redis redis-cli ping >nul 2>&1
if not errorlevel 1 (
    echo ✅ Redis: готов
) else (
    echo ❌ Redis: не доступен
)

REM Backend API
powershell -Command "try { $r = Invoke-RestMethod -Uri 'http://localhost:8000/api/v1/health/live' -TimeoutSec 3; if($r.status -eq 'alive') { Write-Host '✅ Backend API: готов'; exit 0 } else { Write-Host '❌ Backend API: не готов'; exit 1 } } catch { Write-Host '❌ Backend API: не доступен'; exit 1 }"

REM Worker
docker compose exec -T worker python -c "import redis; r=redis.from_url('redis://redis:6379/0'); r.ping()" >nul 2>&1
if not errorlevel 1 (
    echo ✅ Worker: готов
) else (
    echo ❌ Worker: не доступен
)

REM Frontend
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:3000' -TimeoutSec 3; Write-Host '✅ Frontend: готов'; exit 0 } catch { Write-Host '❌ Frontend: не доступен'; exit 1 }" 2>nul

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

echo 💾 Disk Usage:
echo.
docker system df

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

echo 📋 Recent Logs (последние 5 строк каждого сервиса):
echo.

echo --- PostgreSQL ---
docker compose logs postgres --tail=5 2>nul
echo.

echo --- Redis ---
docker compose logs redis --tail=5 2>nul
echo.

echo --- Backend ---
docker compose logs backend --tail=5 2>nul
echo.

echo --- Worker ---
docker compose logs worker --tail=5 2>nul
echo.

echo --- Frontend ---
docker compose logs frontend --tail=5 2>nul

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

echo 🌐 Доступные URL:
echo.
echo    Frontend:     http://localhost:3000
echo    Backend API:  http://localhost:8000
echo    API Docs:     http://localhost:8000/docs
echo    Health:       http://localhost:8000/api/v1/health/live
echo.

REM Try to get bot username from .env
for /f "tokens=2 delims==" %%i in ('findstr "TELEGRAM_BOT_USERNAME" .env 2^>nul') do set BOT_USERNAME=%%i

if not "!BOT_USERNAME!"=="" (
    echo    Telegram Bot: https://t.me/!BOT_USERNAME!
    echo.
)

echo 💡 Команды:
echo    logs.bat [service]  — показать полные логи
echo    restart.bat         — перезапустить сервисы
echo    stop.bat            — остановить сервисы
echo.
pause
