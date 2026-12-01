@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Просмотр логов (Windows)
REM =========================================================================

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

REM Если передан аргумент командной строки, используем его
if not "%~1"=="" (
    set SERVICE=%~1
    goto show_logs
)

REM Интерактивный выбор
echo.
echo =========================================================================
echo 📋 TELEGRAM FITNESS AI — ЛОГИ
echo =========================================================================
echo.
echo Доступные сервисы:
echo.
echo    backend    — Backend API
echo    worker     — ARQ Background Worker
echo    postgres   — PostgreSQL Database
echo    redis      — Redis Cache
echo    frontend   — React Frontend
echo    all        — Все сервисы
echo.
set /p SERVICE="Выберите сервис (или нажмите Enter для all): "

if "%SERVICE%"=="" set SERVICE=all

:show_logs

REM Проверяем какой сервис запрошен
if /i "%SERVICE%"=="backend" (
    echo.
    echo 📋 Логи Backend (последние 100 строк, follow mode):
    echo    Нажмите Ctrl+C для выхода
    echo.
    timeout /t 2 /nobreak >nul
    docker compose logs -f --tail=100 backend
    goto end
)

if /i "%SERVICE%"=="worker" (
    echo.
    echo 📋 Логи Worker (последние 100 строк, follow mode):
    echo    Нажмите Ctrl+C для выхода
    echo.
    timeout /t 2 /nobreak >nul
    docker compose logs -f --tail=100 worker
    goto end
)

if /i "%SERVICE%"=="postgres" (
    echo.
    echo 📋 Логи PostgreSQL (последние 100 строк, follow mode):
    echo    Нажмите Ctrl+C для выхода
    echo.
    timeout /t 2 /nobreak >nul
    docker compose logs -f --tail=100 postgres
    goto end
)

if /i "%SERVICE%"=="redis" (
    echo.
    echo 📋 Логи Redis (последние 100 строк, follow mode):
    echo    Нажмите Ctrl+C для выхода
    echo.
    timeout /t 2 /nobreak >nul
    docker compose logs -f --tail=100 redis
    goto end
)

if /i "%SERVICE%"=="frontend" (
    echo.
    echo 📋 Логи Frontend (последние 100 строк, follow mode):
    echo    Нажмите Ctrl+C для выхода
    echo.
    timeout /t 2 /nobreak >nul
    docker compose logs -f --tail=100 frontend
    goto end
)

if /i "%SERVICE%"=="all" (
    echo.
    echo 📋 Логи всех сервисов (последние 50 строк каждого, follow mode):
    echo    Нажмите Ctrl+C для выхода
    echo.
    timeout /t 2 /nobreak >nul
    docker compose logs -f --tail=50
    goto end
)

REM Неизвестный сервис
echo.
echo ❌ Неизвестный сервис: %SERVICE%
echo.
echo Доступные: backend, worker, postgres, redis, frontend, all
echo.
pause
exit /b 1

:end
