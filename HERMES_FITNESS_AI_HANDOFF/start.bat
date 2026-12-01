@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Запуск всего стека (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 🚀 TELEGRAM FITNESS AI — ЗАПУСК
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

REM =========================================================================
REM 1. Проверка .env
REM =========================================================================
echo [1/8] Проверяю конфигурацию...
if not exist ".env" (
    echo ❌ Файл .env не найден
    echo.
    echo 🔧 Запустите сначала setup.bat для первоначальной настройки
    echo.
    pause
    exit /b 1
)
echo ✅ Конфигурация найдена

REM =========================================================================
REM 2. Проверка Docker
REM =========================================================================
echo [2/8] Проверяю Docker...
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker не установлен
    echo.
    echo 📥 Установите Docker Desktop: https://www.docker.com/products/docker-desktop/
    echo.
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo ⚠️  Docker Engine не запущен
    echo.
    echo 🔄 Пытаюсь запустить Docker Desktop...
    start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    
    echo    Жду 30 секунд...
    timeout /t 5 /nobreak >nul
    echo    25 секунд...
    timeout /t 5 /nobreak >nul
    echo    20 секунд...
    timeout /t 5 /nobreak >nul
    echo    15 секунд...
    timeout /t 5 /nobreak >nul
    echo    10 секунд...
    timeout /t 5 /nobreak >nul
    echo    5 секунд...
    timeout /t 5 /nobreak >nul
    
    docker info >nul 2>&1
    if errorlevel 1 (
        echo.
        echo ❌ Docker Engine не запустился
        echo.
        echo Запустите Docker Desktop вручную и попробуйте снова
        echo.
        pause
        exit /b 1
    )
)
echo ✅ Docker Engine работает

REM =========================================================================
REM 3. Проверка docker-compose.yml
REM =========================================================================
echo [3/8] Проверяю docker-compose.yml...
docker compose config >nul 2>&1
if errorlevel 1 (
    echo ❌ Ошибка в docker-compose.yml
    echo.
    docker compose config
    echo.
    pause
    exit /b 1
)
echo ✅ docker-compose.yml корректен

REM =========================================================================
REM 4. Запуск контейнеров
REM =========================================================================
echo [4/8] Запускаю контейнеры...
echo.
docker compose up -d --build
if errorlevel 1 (
    echo.
    echo ❌ Не удалось запустить контейнеры
    echo.
    echo 📋 Смотрю логи последних ошибок:
    docker compose logs --tail=20
    echo.
    pause
    exit /b 1
)
echo.
echo ✅ Контейнеры запущены

REM =========================================================================
REM 5. Ожидание готовности PostgreSQL
REM =========================================================================
echo [5/8] Жду готовности PostgreSQL...
set MAX_WAIT=60
set WAIT_COUNT=0

:wait_postgres
docker compose exec -T postgres pg_isready -U app -d fitness_ai >nul 2>&1
if not errorlevel 1 goto postgres_ready

timeout /t 2 /nobreak >nul
set /a WAIT_COUNT+=2
if %WAIT_COUNT% LSS %MAX_WAIT% goto wait_postgres

echo.
echo ❌ PostgreSQL не готов за %MAX_WAIT% секунд
echo.
echo 📋 Логи PostgreSQL:
docker compose logs postgres --tail=20
echo.
pause
exit /b 1

:postgres_ready
echo ✅ PostgreSQL готов (%WAIT_COUNT%s)

REM =========================================================================
REM 6. Ожидание готовности Redis
REM =========================================================================
echo [6/8] Жду готовности Redis...
set WAIT_COUNT=0

:wait_redis
docker compose exec -T redis redis-cli ping >nul 2>&1
if not errorlevel 1 goto redis_ready

timeout /t 2 /nobreak >nul
set /a WAIT_COUNT+=2
if %WAIT_COUNT% LSS %MAX_WAIT% goto wait_redis

echo.
echo ❌ Redis не готов за %MAX_WAIT% секунд
echo.
echo 📋 Логи Redis:
docker compose logs redis --tail=20
echo.
pause
exit /b 1

:redis_ready
echo ✅ Redis готов (%WAIT_COUNT%s)

REM =========================================================================
REM 7. Ожидание готовности Backend API
REM =========================================================================
echo [7/8] Жду готовности Backend API...
set WAIT_COUNT=0

:wait_backend
powershell -Command "try { $response = Invoke-WebRequest -Uri 'http://localhost:8000/api/v1/health/live' -TimeoutSec 2; exit 0 } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 goto backend_ready

timeout /t 2 /nobreak >nul
set /a WAIT_COUNT+=2
if %WAIT_COUNT% LSS 90 goto wait_backend

echo.
echo ❌ Backend API не отвечает за 90 секунд
echo.
echo 📋 Логи Backend:
docker compose logs backend --tail=30
echo.
pause
exit /b 1

:backend_ready
echo ✅ Backend API готов (%WAIT_COUNT%s)

REM =========================================================================
REM 8. Проверка Worker
REM =========================================================================
echo [8/9] Проверяю Worker...
set WAIT_COUNT=0

:wait_worker
docker compose exec -T worker python -c "import redis; r=redis.from_url('redis://redis:6379/0'); r.ping()" >nul 2>&1
if not errorlevel 1 goto worker_ready

timeout /t 2 /nobreak >nul
set /a WAIT_COUNT+=2
if %WAIT_COUNT% LSS 30 goto wait_worker

echo.
echo ⚠️ Worker не готов за 30 секунд (будет работать в фоне)
goto worker_check_done

:worker_ready
echo ✅ Worker готов (%WAIT_COUNT%s)

:worker_check_done

REM =========================================================================
REM 9. Проверка статуса всех сервисов
REM =========================================================================
echo [9/9] Проверяю статус сервисов...
echo.

REM Получаем статусы контейнеров
for /f "tokens=1,2" %%a in ('docker compose ps --format "{{.Service}} {{.Status}}"') do (
    set SERVICE=%%a
    set STATUS=%%b
    
    if "%%b"=="running" (
        echo ✅ %%a: работает
    ) else (
        echo ⚠️  %%a: !STATUS!
    )
)

REM Проверяем доступность API
powershell -Command "try { $r = Invoke-RestMethod -Uri 'http://localhost:8000/api/v1/health/live'; if($r.status -eq 'alive') { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 (
    echo ✅ API Health Check: OK
) else (
    echo ⚠️  API Health Check: FAILED
)

echo.
echo =========================================================================
echo ✅ ЗАПУСК ЗАВЕРШЁН
echo =========================================================================
echo.
echo =========================================================================
echo ✅ ЗАПУСК ЗАВЕРШЁН
echo =========================================================================
echo.
echo 🌐 Доступные сервисы:
echo.
echo    Backend API:  http://localhost:8000
echo    API Docs:     http://localhost:8000/docs
echo    Health:       http://localhost:8000/api/v1/health/live
echo    Frontend App: http://localhost:3000
echo.
echo 📊 База данных:
echo    PostgreSQL:   localhost:5432
echo    Redis:        localhost:6379
echo.
echo 💡 Следующие шаги:
echo.
echo    1. Откройте http://localhost:3000 для Mini App (dev mode)
echo    2. Откройте http://localhost:8000/docs для проверки API
echo    3. Запустите бота отдельно (если настроен TELEGRAM_BOT_TOKEN)
echo.
echo 📋 Команды управления:
echo    stop.bat      — остановить сервисы
echo    restart.bat   — перезапустить
echo    status.bat    — показать статус
echo    logs.bat      — показать логи
echo.
echo Нажмите любую клавишу для выхода (сервисы продолжат работать в фоне)
pause >nul
