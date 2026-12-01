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

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

echo 🌐 Доступные URL:
echo.
echo    Backend API:  http://localhost:8000
echo    API Docs:     http://localhost:8000/docs
echo    Health:       http://localhost:8000/api/v1/health/live
echo.
pause
