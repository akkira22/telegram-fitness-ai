@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Перезапуск сервисов (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 🔄 TELEGRAM FITNESS AI — ПЕРЕЗАПУСК
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo Останавливаю сервисы...
docker compose stop

echo.
echo Запускаю сервисы...
docker compose up -d

if errorlevel 1 (
    echo.
    echo ❌ Ошибка при перезапуске
    pause
    exit /b 1
)

echo.
echo ✅ Перезапуск завершён
echo.
echo Жду 10 секунд пока сервисы запустятся...
timeout /t 10 /nobreak >nul

echo.
echo Проверяю статус:
docker compose ps

echo.
pause
