@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Остановка сервисов (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo ⏹️  TELEGRAM FITNESS AI — ОСТАНОВКА СЕРВИСОВ
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo Останавливаю контейнеры...
echo.
docker compose stop

if errorlevel 1 (
    echo.
    echo ❌ Ошибка при остановке
    pause
    exit /b 1
)

echo.
echo ✅ Все сервисы остановлены
echo.
echo 💡 Данные сохранены в volumes и будут доступны при следующем запуске
echo    Для полного удаления используйте: docker compose down -v
echo.
pause
