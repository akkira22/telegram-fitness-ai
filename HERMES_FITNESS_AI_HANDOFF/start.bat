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
echo [1/9] Проверяю конфигурацию...
if not exist ".env" (
    echo ❌ Файл .env не найден
    echo.
    echo 🔧 Запустите сначала configure.bat для первоначальной настройки
    echo.
    echo    configure.bat — интерактивная настройка
    echo    - Генерирует криптографически стойкие секреты
    echo    - Запрашивает Telegram Bot Token
    echo    - Создаёт .env файл
    echo.
    pause
    exit /b 1
)
echo ✅ Конфигурация найдена

REM =========================================================================
REM 2. Проверка Docker
REM =========================================================================
echo [2/9] Проверяю Docker...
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
        echo Возможные причины:
        echo    - Docker Desktop не установлен
        echo    - Virtualization отключена в BIOS
        echo    - WSL2 не установлен (для Windows 10/11)
        echo.
        echo 📋 Запустите Docker Desktop вручную и попробуйте снова
        echo.
        pause
        exit /b 1
    )
)
echo ✅ Docker Engine работает

REM =========================================================================
REM 3. Проверка docker-compose.yml
REM =========================================================================
echo [3/9] Проверяю docker-compose.yml...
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
echo [4/9] Запускаю контейнеры...
echo.
docker compose up -d --build
if errorlevel 1 (
    echo.
    echo ❌ Не удалось запустить контейнеры
    echo.
    echo Возможные причины:
    echo    - Порты 8000, 3000, 5432, 6379 уже заняты
    echo    - Недостаточно памяти для Docker
    echo    - Ошибка в .env файле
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
echo [5/9] Жду готовности PostgreSQL...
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
echo Возможные причины:
echo    - Контейнер postgres не запустился
echo    - Неверный DB_PASSWORD в .env
echo    - Нет места на диске для volume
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
echo [6/9] Жду готовности Redis...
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
echo [7/9] Жду готовности Backend API...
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
echo Возможные причины:
echo    - Backend контейнер не запустился
echo    - Ошибка в коде (проверьте логи)
echo    - PostgreSQL/Redis недоступны
echo    - Неверные секреты в .env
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
REM 9. Проверка Frontend
REM =========================================================================
echo [9/9] Проверяю Frontend...
set WAIT_COUNT=0

:wait_frontend
powershell -Command "try { $response = Invoke-WebRequest -Uri 'http://localhost:3000' -TimeoutSec 2; exit 0 } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 goto frontend_ready

timeout /t 2 /nobreak >nul
set /a WAIT_COUNT+=2
if %WAIT_COUNT% LSS 30 goto wait_frontend

echo.
echo ⚠️ Frontend не отвечает за 30 секунд (возможно ещё собирается)
goto frontend_check_done

:frontend_ready
echo ✅ Frontend готов (%WAIT_COUNT%s)

:frontend_check_done

REM =========================================================================
REM Финальная проверка статуса
REM =========================================================================
echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.
echo 📊 Статус всех сервисов:
echo.

REM Check each service
set ALL_RUNNING=1

docker compose ps --format "{{.Service}} {{.Status}}" | findstr "postgres" | findstr "Up" >nul
if errorlevel 1 (
    echo ❌ postgres: не работает
    set ALL_RUNNING=0
) else (
    echo ✅ postgres: работает
)

docker compose ps --format "{{.Service}} {{.Status}}" | findstr "redis" | findstr "Up" >nul
if errorlevel 1 (
    echo ❌ redis: не работает
    set ALL_RUNNING=0
) else (
    echo ✅ redis: работает
)

docker compose ps --format "{{.Service}} {{.Status}}" | findstr "backend" | findstr "Up" >nul
if errorlevel 1 (
    echo ❌ backend: не работает
    set ALL_RUNNING=0
) else (
    echo ✅ backend: работает
)

docker compose ps --format "{{.Service}} {{.Status}}" | findstr "worker" | findstr "Up" >nul
if errorlevel 1 (
    echo ❌ worker: не работает
    set ALL_RUNNING=0
) else (
    echo ✅ worker: работает
)

docker compose ps --format "{{.Service}} {{.Status}}" | findstr "frontend" | findstr "Up" >nul
if errorlevel 1 (
    echo ⚠️  frontend: не работает
) else (
    echo ✅ frontend: работает
)

REM Check API health
powershell -Command "try { $r = Invoke-RestMethod -Uri 'http://localhost:8000/api/v1/health/live'; if($r.status -eq 'alive') { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 (
    echo ✅ API Health Check: OK
) else (
    echo ❌ API Health Check: FAILED
    set ALL_RUNNING=0
)

echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

if %ALL_RUNNING%==0 (
    echo ⚠️  ВНИМАНИЕ: Некоторые сервисы не запустились
    echo.
    echo Используйте logs.bat для диагностики:
    echo    logs.bat backend   — логи Backend
    echo    logs.bat postgres  — логи PostgreSQL
    echo    logs.bat           — все логи
    echo.
) else (
    echo =========================================================================
    echo ✅ ЗАПУСК ЗАВЕРШЁН — ВСЕ СЕРВИСЫ РАБОТАЮТ
    echo =========================================================================
)

echo.
echo 🌐 Доступные сервисы:
echo.
echo    Frontend App: http://localhost:3000
echo    Backend API:  http://localhost:8000
echo    API Docs:     http://localhost:8000/docs
echo    Health:       http://localhost:8000/api/v1/health/live
echo.
echo 📊 База данных:
echo    PostgreSQL:   localhost:5432
echo    Redis:        localhost:6379
echo.

REM Try to get bot username from .env
for /f "tokens=2 delims==" %%i in ('findstr "TELEGRAM_BOT_USERNAME" .env') do set BOT_USERNAME=%%i

if not "!BOT_USERNAME!"=="" (
    echo 🤖 Telegram Bot:
    echo    https://t.me/!BOT_USERNAME!
    echo.
)

echo 💡 Следующие шаги:
echo.
echo    1. Откройте http://localhost:3000 — Frontend (Mini App)
echo    2. Откройте http://localhost:8000/docs — проверьте API
if not "!BOT_USERNAME!"=="" (
    echo    3. Откройте https://t.me/!BOT_USERNAME! — запустите бота
)
echo.
echo 📋 Команды управления:
echo    stop.bat      — остановить сервисы
echo    restart.bat   — перезапустить
echo    status.bat    — показать статус
echo    logs.bat      — показать логи
echo    backup.bat    — создать backup
echo.

REM Open browser automatically
echo 🌐 Открываю http://localhost:3000 в браузере...
timeout /t 2 /nobreak >nul
start http://localhost:3000

echo.
echo Нажмите любую клавишу для выхода (сервисы продолжат работать в фоне)
pause >nul
