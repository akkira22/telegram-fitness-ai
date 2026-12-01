@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Просмотр логов (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 📋 TELEGRAM FITNESS AI — ЛОГИ
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo Доступные сервисы:
echo.
echo    1. backend    — Backend API
echo    2. postgres   — PostgreSQL
echo    3. redis      — Redis
echo    4. all        — Все сервисы
echo.
set /p SERVICE="Выберите сервис (1-4) или нажмите Enter для всех: "

if "%SERVICE%"=="1" (
    echo.
    echo 📋 Логи Backend:
    docker compose logs -f --tail=100 backend
    goto end
)

if "%SERVICE%"=="2" (
    echo.
    echo 📋 Логи PostgreSQL:
    docker compose logs -f --tail=100 postgres
    goto end
)

if "%SERVICE%"=="3" (
    echo.
    echo 📋 Логи Redis:
    docker compose logs -f --tail=100 redis
    goto end
)

echo.
echo 📋 Логи всех сервисов:
docker compose logs -f --tail=50

:end
