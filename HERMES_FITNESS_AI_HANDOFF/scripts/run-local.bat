@echo off
REM ============================================================================
REM run-local.bat — Start development environment (Windows 10)
REM ============================================================================
REM This script starts the already-configured Docker Compose environment.
REM 
REM Usage:
REM   cd C:\Users\<user>\Documents\projects\eat\HERMES_FITNESS_AI_HANDOFF
REM   scripts\run-local.bat
REM
REM Press Ctrl+C to stop displaying logs (services keep running)
REM ============================================================================

setlocal enabledelayedexpansion
color 0A
chcp 65001 > nul

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%.."
set "ENV_FILE=%PROJECT_ROOT%\.env"

echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║   Telegram Fitness AI — Local Development Environment      ║
echo ║   Windows 10 Version                                        ║
echo ╚════════════════════════════════════════════════════════════╝
echo.

REM Check if .env exists
if not exist "%ENV_FILE%" (
    echo [ERROR] .env file not found!
    echo.
    echo Please run setup first:
    echo   scripts\setup.bat
    echo.
    pause
    exit /b 1
)

cd /d "%PROJECT_ROOT%"

REM Check if Docker is running
echo Checking Docker Desktop status...
docker version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Docker Desktop is not running
    echo Please start Docker Desktop and try again
    echo.
    pause
    exit /b 1
)

REM Start services
echo.
echo Starting Docker Compose services...
docker-compose up -d
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to start Docker Compose
    echo.
    pause
    exit /b 1
)

echo.
echo Waiting for services to become healthy...
timeout /t 5 /nobreak

REM Check database
set "DB_OK=0"
for /L %%i in (1,1,30) do (
    docker-compose exec -T postgres pg_isready -U app >nul 2>&1
    if !errorlevel! equ 0 (
        set "DB_OK=1"
        goto db_done
    )
    timeout /t 1 /nobreak >nul
)
:db_done

if %DB_OK% equ 1 (
    echo [OK] PostgreSQL is healthy
) else (
    echo [*] PostgreSQL still initializing
)

REM Check Redis
set "REDIS_OK=0"
for /L %%i in (1,1,30) do (
    docker-compose exec -T redis redis-cli ping >nul 2>&1
    if !errorlevel! equ 0 (
        set "REDIS_OK=1"
        goto redis_done
    )
    timeout /t 1 /nobreak >nul
)
:redis_done

if %REDIS_OK% equ 1 (
    echo [OK] Redis is healthy
) else (
    echo [*] Redis still initializing
)

REM Check backend
set "BACKEND_OK=0"
for /L %%i in (1,1,60) do (
    curl -sf http://localhost:8000/api/v1/health/live >nul 2>&1
    if !errorlevel! equ 0 (
        set "BACKEND_OK=1"
        goto backend_done
    )
    timeout /t 1 /nobreak >nul
)
:backend_done

if %BACKEND_OK% equ 1 (
    echo [OK] Backend API is healthy
) else (
    echo [*] Backend API still initializing
)

echo.
echo ════════════════════════════════════════════════════════════
echo Environment is ready!
echo ════════════════════════════════════════════════════════════
echo.

for /f "usebackq tokens=2 delims==" %%A in (`findstr /r "^OMNIROUTE_BASE_URL=" "%ENV_FILE%"`) do set "OMNIROUTE_URL=%%A"

echo Service URLs:
echo   Backend API:     http://localhost:8000/api/v1
echo   API Docs:        http://localhost:8000/docs
echo   ReDoc:           http://localhost:8000/redoc
echo   PostgreSQL:      localhost:5432
echo   Redis:           localhost:6379
echo   OmniRoute:       %OMNIROUTE_URL%
echo.
echo Quick Commands:
echo   View logs:         docker-compose logs -f backend
echo   Stop services:     docker-compose down
echo   Restart backend:   docker-compose restart backend
echo   Open shell:        docker-compose exec backend bash
echo.
echo Display Services:
echo   docker-compose ps
echo.
echo Showing backend logs (Ctrl+C to stop, services keep running)...
echo ════════════════════════════════════════════════════════════
echo.

docker-compose logs -f backend

REM If we reach here, user pressed Ctrl+C
echo.
echo Services are still running in the background.
echo To stop them, run: docker-compose down
echo.
pause
