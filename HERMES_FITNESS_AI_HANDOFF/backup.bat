@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Резервное копирование (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 💾 TELEGRAM FITNESS AI — РЕЗЕРВНОЕ КОПИРОВАНИЕ
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

REM Создаём директорию для бэкапов
if not exist "data\backups" mkdir "data\backups"

REM Генерируем имя файла с датой и временем
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set BACKUP_DATE=%%c-%%b-%%a)
for /f "tokens=1-2 delims=: " %%a in ('time /t') do (set BACKUP_TIME=%%a-%%b)
set BACKUP_TIME=!BACKUP_TIME::=-!

set BACKUP_NAME=backup-!BACKUP_DATE!-!BACKUP_TIME!
set BACKUP_DIR=data\backups\!BACKUP_NAME!

echo 📁 Создаю директорию: !BACKUP_DIR!
mkdir "!BACKUP_DIR!"

REM =========================================================================
REM 1. Бэкап PostgreSQL
REM =========================================================================
echo.
echo [1/3] Создаю дамп PostgreSQL...
docker compose exec -T postgres pg_dump -U app -d fitness_ai --format=custom > "!BACKUP_DIR!\postgres.dump"

if errorlevel 1 (
    echo ❌ Ошибка при создании дампа PostgreSQL
    pause
    exit /b 1
)
echo ✅ PostgreSQL дамп создан

REM =========================================================================
REM 2. Бэкап Redis (если нужно)
REM =========================================================================
echo [2/3] Создаю дамп Redis...
docker compose exec -T redis redis-cli --rdb - > "!BACKUP_DIR!\redis.rdb" 2>nul

if errorlevel 1 (
    echo ⚠️  Redis дамп не создан (возможно пустая БД)
) else (
    echo ✅ Redis дамп создан
)

REM =========================================================================
REM 3. Копируем .env (без секретов в открытом виде — только структура)
REM =========================================================================
echo [3/3] Сохраняю конфигурацию...
copy ".env.example" "!BACKUP_DIR!\.env.example" >nul 2>&1
echo ✅ Шаблон конфигурации сохранён

REM =========================================================================
REM Создаём manifest
REM =========================================================================
echo.
echo 📝 Создаю манифест...
(
    echo Backup created: %date% %time%
    echo Project: Telegram Fitness AI
    echo.
    echo Contents:
    echo - postgres.dump: PostgreSQL database dump
    echo - redis.rdb: Redis snapshot ^(if exists^)
    echo - .env.example: Configuration template
    echo.
    echo Restore instructions:
    echo 1. Run restore.bat
    echo 2. Select this backup
    echo 3. Reconfigure .env if needed
) > "!BACKUP_DIR!\MANIFEST.txt"

REM Вычисляем размер бэкапа
for /f "usebackq" %%A in (`dir /s "!BACKUP_DIR!" ^| findstr /C:"байт"`) do set BACKUP_SIZE=%%A

echo.
echo =========================================================================
echo ✅ РЕЗЕРВНОЕ КОПИРОВАНИЕ ЗАВЕРШЕНО
echo =========================================================================
echo.
echo 📁 Бэкап сохранён в: !BACKUP_DIR!
echo.
echo 📋 Содержимое:
dir /b "!BACKUP_DIR!"
echo.
echo 💡 Для восстановления используйте: restore.bat
echo.
pause
