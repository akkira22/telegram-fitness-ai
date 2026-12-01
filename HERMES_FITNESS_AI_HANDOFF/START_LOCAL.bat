@echo off
REM =========================================================================
REM Fitness AI Local Development Starter
REM Запускает Backend + Frontend в одном окне
REM =========================================================================

setlocal enabledelayedexpansion

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo.
echo =========================================================================
echo 🚀 STARTING FITNESS AI LOCAL ENVIRONMENT
echo =========================================================================
echo.
echo 📁 Project directory: %PROJECT_DIR%
echo.

REM Check if backend_env exists
if not exist "backend_env\Scripts\activate.bat" (
    echo ❌ ERROR: backend_env not found. Run: python -m venv backend_env
    pause
    exit /b 1
)

REM Check if frontend/node_modules exists
if not exist "frontend\node_modules" (
    echo ⚠️  Installing frontend dependencies...
    cd frontend
    call npm install
    cd ..
)

echo.
echo ✅ All checks passed. Starting services...
echo.

REM Start Backend in separate window
echo 📡 Starting Backend on http://127.0.0.1:8000
start "Fitness AI Backend" cmd /k ^
    "cd /d "%PROJECT_DIR%" && ^
    backend_env\Scripts\activate.bat && ^
    python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

REM Wait a bit for backend to start
timeout /t 5 /nobreak

REM Start Frontend in separate window
echo 💻 Starting Frontend on http://localhost:3000
start "Fitness AI Frontend" cmd /k ^
    "cd /d "%PROJECT_DIR%\frontend" && ^
    npm start"

REM Wait for frontend to start
timeout /t 8 /nobreak

echo.
echo =========================================================================
echo ✅ ALL SERVICES STARTED!
echo =========================================================================
echo.
echo 📡 Backend:  http://127.0.0.1:8000
echo 💻 Frontend: http://localhost:3000
echo 📖 API Docs: http://127.0.0.1:8000/docs
echo.
echo 🎯 Next steps:
echo    1. Open http://localhost:3000 in your browser
echo    2. Test the app
echo    3. Check Backend logs in the Backend window
echo    4. Check Frontend logs in the Frontend window
echo.
echo ⏹️  To stop: Close both windows or press Ctrl+C
echo.
pause
