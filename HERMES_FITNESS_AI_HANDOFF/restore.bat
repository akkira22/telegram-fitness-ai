@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Восстановление из резервной копии (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 🔄 TELEGRAM FITNESS AI — ВОССТАНОВЛЕНИЕ ИЗ БЭКАПА
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

REM Проверяем наличие бэкапов
if not exist "data\backups" (
    echo ❌ Директория data\backups не найдена
    echo.
    echo Создайте бэкап с помощью backup.bat
    pause
    exit /b 1
)

REM Показываем список бэкапов
echo 📂 Доступные бэкапы:
echo.
set COUNT=0
for /d %%d in (data\backups\backup-*) do (
    set /a COUNT+=1
    echo    !COUNT!. %%~nxd
    set "BACKUP_!COUNT!=%%d"
)

if !COUNT!==0 (
    echo    Нет доступных бэкапов
    echo.
    pause
    exit /b 1
)

echo.
set /p CHOICE="Выберите номер бэкапа для восстановления (1-!COUNT!): "

REM Проверяем выбор
if !CHOICE! LSS 1 goto invalid_choice
if !CHOICE! GTR !COUNT! goto invalid_choice

set BACKUP_DIR=!BACKUP_%CHOICE%!
echo.
echo 📁 Выбран бэкап: !BACKUP_DIR!
echo.

REM =========================================================================
REM ПРЕДУПРЕЖДЕНИЕ
REM =========================================================================
echo ⚠️  ВНИМАНИЕ: Это действие перезапишет текущую базу данных!
echo.
echo    Все текущие данные будут заменены данными из бэкапа.
echo    Убедитесь что вы создали актуальный бэкап перед восстановлением.
echo.
set /p CONFIRM="Продолжить? (yes/no): "

if /i not "%CONFIRM%"=="yes" (
    echo.
    echo ❌ Восстановление отменено
    pause
    exit /b 0
)

REM =========================================================================
REM 1. Останавливаем backend
REM =========================================================================
echo.
echo [1/4] Останавливаю backend...
docker compose stop backend

REM =========================================================================
REM 2. Восстанавливаем PostgreSQL
REM =========================================================================
echo [2/4] Восстанавливаю PostgreSQL...

if not exist "!BACKUP_DIR!\postgres.dump" (
    echo ❌ Файл postgres.dump не найден в бэкапе
    pause
    exit /b 1
)

REM Удаляем старую БД и создаём новую
docker compose exec -T postgres psql -U app -d postgres -c "DROP DATABASE IF EXISTS fitness_ai;" >nul 2>&1
docker compose exec -T postgres psql -U app -d postgres -c "CREATE DATABASE fitness_ai;" >nul 2>&1

REM Восстанавливаем дамп
docker compose exec -T postgres pg_restore -U app -d fitness_ai --verbose < "!BACKUP_DIR!\postgres.dump" 2>nul

if errorlevel 1 (
    echo ⚠️  Возможны ошибки при восстановлении PostgreSQL (проверьте логи)
) else (
    echo ✅ PostgreSQL восстановлен
)

REM =========================================================================
REM 3. Восстанавливаем Redis (если есть)
REM =========================================================================
echo [3/4] Восстанавливаю Redis...

if exist "!BACKUP_DIR!\redis.rdb" (
    docker compose stop redis
    docker compose cp "!BACKUP_DIR!\redis.rdb" redis:/data/dump.rdb
    docker compose start redis
    timeout /t 3 /nobreak >nul
    echo ✅ Redis восстановлен
) else (
    echo ⚠️  Redis дамп не найден в бэкапе (пропускаю)
)

REM =========================================================================
REM 4. Запускаем backend
REM =========================================================================
echo [4/4] Запускаю backend...
docker compose start backend

timeout /t 5 /nobreak >nul

echo.
echo =========================================================================
echo ✅ ВОССТАНОВЛЕНИЕ ЗАВЕРШЕНО
echo =========================================================================
echo.
echo 💡 Следующие шаги:
echo    1. Проверьте status.bat
echo    2. Проверьте что API отвечает: http://localhost:8000/docs
echo    3. Если нужно, обновите .env
echo.
pause
exit /b 0

:invalid_choice
echo.
echo ❌ Неверный выбор
pause
exit /b 1
