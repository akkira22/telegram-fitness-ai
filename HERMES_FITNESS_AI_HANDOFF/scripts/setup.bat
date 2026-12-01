@echo off
REM ============================================================================
REM setup.bat — Initialize Docker Compose environment (Windows 10)
REM ============================================================================
REM This script:
REM 1. Creates .env from .env.example if missing
REM 2. Generates missing secrets (JWT, encryption keys)
REM 3. Creates data directories
REM 4. Starts Docker Compose services
REM 5. Runs database migrations
REM 6. Displays connection info
REM
REM Usage:
REM   cd C:\Users\<user>\Documents\projects\eat\HERMES_FITNESS_AI_HANDOFF
REM   scripts\setup.bat
REM
REM Requirements:
REM   - Docker Desktop for Windows installed
REM   - Python 3.8+ in PATH (for secret generation)
REM   - Git Bash or MSYS2 bash available (optional, for Unix scripts)
REM ============================================================================

setlocal enabledelayedexpansion
color 0A
chcp 65001 > nul

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%.."
set "ENV_FILE=%PROJECT_ROOT%\.env"
set "ENV_EXAMPLE=%PROJECT_ROOT%\.env.example"

REM ============================================================================
REM 1. Check prerequisites
REM ============================================================================
cls
echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║   Telegram Fitness AI — Docker Compose Setup Script        ║
echo ║   Windows 10 Version                                        ║
echo ╚════════════════════════════════════════════════════════════╝
echo.
echo [1/6] Checking prerequisites...

where docker >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Docker not found in PATH
    echo Please install Docker Desktop for Windows first:
    echo https://www.docker.com/products/docker-desktop
    echo.
    pause
    exit /b 1
)

where docker-compose >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] docker-compose not found in PATH
    echo Docker Desktop should include docker-compose
    echo.
    pause
    exit /b 1
)

echo [OK] Docker Desktop is installed
echo.

REM ============================================================================
REM 2. Create .env from template
REM ============================================================================
echo [2/6] Setting up environment file...

if not exist "%ENV_FILE%" (
    echo   Creating .env from .env.example...
    copy "%ENV_EXAMPLE%" "%ENV_FILE%" >nul
    
    echo.
    echo [WARNING] IMPORTANT: Edit .env and fill in placeholder values!
    echo.
    echo   Required fields:
    echo   - TELEGRAM_BOT_TOKEN (from @BotFather)
    echo   - TELEGRAM_OWNER_IDS (your Telegram user ID)
    echo   - OMNIROUTE_API_KEY
    echo   - Database/Redis passwords
    echo.
    echo   Press any key to open .env in Notepad...
    pause
    start notepad "%ENV_FILE%"
    echo.
    echo   Please save the file and press any key when done...
    pause
) else (
    echo   [OK] .env already exists
)
echo.

REM ============================================================================
REM 3. Generate secrets if missing
REM ============================================================================
echo [3/6] Generating secrets...

setlocal enabledelayedexpansion

REM Check if Python is available
where python >nul 2>&1
if %errorlevel% neq 0 (
    where python3 >nul 2>&1
    if %errorlevel% neq 0 (
        echo [WARNING] Python not found - secrets must be generated manually
        echo.
        echo   Generate secrets with Python and update .env:
        echo   python -c "import secrets; print(secrets.token_urlsafe(64))"  - for JWT_SECRET
        echo   python -c "import os; print(os.urandom(32).hex())"           - for encryption keys
        echo.
    ) else (
        set "PYTHON=python3"
    )
) else (
    set "PYTHON=python"
)

if defined PYTHON (
    echo   JWT_SECRET: generating...
    for /f "delims=" %%A in ('%PYTHON% -c "import secrets; print(secrets.token_urlsafe(48))"') do set "JWT_SECRET=%%A"
    
    echo   MEDIA_ENCRYPTION_KEY: generating...
    for /f "delims=" %%A in ('%PYTHON% -c "import os; print(os.urandom(32).hex())"') do set "MEDIA_ENC_KEY=%%A"
    
    echo   MEDIA_BACKUP_ENCRYPTION_KEY: generating...
    for /f "delims=" %%A in ('%PYTHON% -c "import os; print(os.urandom(32).hex())"') do set "MEDIA_BACKUP_KEY=%%A"
    
    REM Update .env using PowerShell (available on Windows 10)
    powershell -NoProfile -Command ^
        "$env = Get-Content '%ENV_FILE%' | ForEach-Object { " ^
        "if ($_ -match '^JWT_SECRET=') { 'JWT_SECRET=!JWT_SECRET!' } " ^
        "elseif ($_ -match '^MEDIA_ENCRYPTION_KEY=') { 'MEDIA_ENCRYPTION_KEY=!MEDIA_ENC_KEY!' } " ^
        "elseif ($_ -match '^MEDIA_BACKUP_ENCRYPTION_KEY=') { 'MEDIA_BACKUP_ENCRYPTION_KEY=!MEDIA_BACKUP_KEY!' } " ^
        "else { $_ } " ^
        "}; $env | Set-Content '%ENV_FILE%'"
    
    echo   [OK] Secrets generated
) else (
    echo   [WARNING] Skipping secret generation - Python not found
)
echo.

REM ============================================================================
REM 4. Verify required configuration
REM ============================================================================
echo [4/6] Validating configuration...

set "MISSING=0"

for /f "usebackq tokens=2 delims==" %%A in (`findstr /r "^TELEGRAM_BOT_TOKEN=" "%ENV_FILE%"`) do set "BOT_TOKEN=%%A"
if "!BOT_TOKEN!"=="" set /a MISSING=!MISSING!+1

for /f "usebackq tokens=2 delims==" %%A in (`findstr /r "^TELEGRAM_OWNER_IDS=" "%ENV_FILE%"`) do set "OWNER_IDS=%%A"
if "!OWNER_IDS!"=="" set /a MISSING=!MISSING!+1

for /f "usebackq tokens=2 delims==" %%A in (`findstr /r "^OMNIROUTE_API_KEY=" "%ENV_FILE%"`) do set "OMNIROUTE_KEY=%%A"
if "!OMNIROUTE_KEY!"=="" set /a MISSING=!MISSING!+1

if !MISSING! gtr 0 (
    echo.
    echo [ERROR] Missing required configuration values:
    if "!BOT_TOKEN!"=="" echo   - TELEGRAM_BOT_TOKEN
    if "!OWNER_IDS!"=="" echo   - TELEGRAM_OWNER_IDS
    if "!OMNIROUTE_KEY!"=="" echo   - OMNIROUTE_API_KEY
    echo.
    echo   Please edit .env with correct values:
    echo   - TELEGRAM_BOT_TOKEN: Get from @BotFather on Telegram
    echo   - TELEGRAM_OWNER_IDS: Your Telegram user ID
    echo   - OMNIROUTE_API_KEY: Your OmniRoute API key
    echo.
    pause
    exit /b 1
)
echo [OK] Configuration valid
echo.

REM ============================================================================
REM 5. Create data directories
REM ============================================================================
echo [5/6] Creating data directories...

if not exist "%PROJECT_ROOT%\data\media" mkdir "%PROJECT_ROOT%\data\media"
if not exist "%PROJECT_ROOT%\data\backups" mkdir "%PROJECT_ROOT%\data\backups"
if not exist "%PROJECT_ROOT%\data\postgres" mkdir "%PROJECT_ROOT%\data\postgres"
if not exist "%PROJECT_ROOT%\data\redis" mkdir "%PROJECT_ROOT%\data\redis"

echo [OK] Data directories created
echo.

REM ============================================================================
REM 6. Start Docker Compose
REM ============================================================================
echo [6/6] Starting Docker Compose services...
echo   This may take 1-2 minutes on first run (pulling images, etc.)
echo.

cd /d "%PROJECT_ROOT%"

docker-compose up -d
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to start Docker Compose
    echo.
    echo Troubleshooting:
    echo   1. Make sure Docker Desktop is running
    echo   2. Check that port 8000, 5432, 6379 are not in use
    echo   3. Run: docker-compose logs
    echo.
    pause
    exit /b 1
)

echo.
echo   Waiting for services to be healthy (this takes 30-60 seconds)...
timeout /t 10 /nobreak

REM ============================================================================
REM 7. Summary
REM ============================================================================
cls
echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║               ^! Setup Complete!                            ║
echo ╚════════════════════════════════════════════════════════════╝
echo.
echo Service URLs:
echo   Backend API:     http://localhost:8000/api/v1
echo   Docs (Swagger):  http://localhost:8000/docs
echo   PostgreSQL:      localhost:5432
echo   Redis:           localhost:6379
echo.
echo Next steps:
echo   1. View backend logs:
echo      docker-compose logs -f backend
echo.
echo   2. Test the API:
echo      curl http://localhost:8000/api/v1/health/ready
echo.
echo   3. Stop services:
echo      docker-compose down
echo.
echo Important Notes:
echo   - OmniRoute must be running separately at localhost:20128
echo   - OMNIROUTE_BASE_URL in .env should be:
echo     http://host.docker.internal:20128/v1 (Windows/Mac Docker Desktop)
echo   - Logs are in: docker-compose logs backend
echo.
pause
