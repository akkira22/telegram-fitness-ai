@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Interactive Configuration Setup (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 🔧 TELEGRAM FITNESS AI — ПЕРВОНАЧАЛЬНАЯ НАСТРОЙКА
echo =========================================================================
echo.
echo Этот скрипт поможет вам настроить приложение:
echo   - Сгенерирует криптографически стойкие секреты
echo   - Запросит необходимые параметры
echo   - Создаст .env файл
echo.
echo Процесс займёт 2-3 минуты.
echo.
pause

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

REM =========================================================================
REM 1. Проверка Python
REM =========================================================================
echo.
echo [1/8] Проверяю Python...

python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python не найден
    echo.
    echo 📥 Установите Python 3.10+: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VER=%%i
echo ✅ Python !PYTHON_VER! найден

REM =========================================================================
REM 2. Проверка Docker
REM =========================================================================
echo.
echo [2/8] Проверяю Docker...

docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker не установлен
    echo.
    echo 📥 Установите Docker Desktop: https://www.docker.com/products/docker-desktop/
    echo    После установки перезапустите этот скрипт.
    echo.
    pause
    exit /b 1
)

for /f "tokens=3" %%i in ('docker --version 2^>^&1') do set DOCKER_VER=%%i
set DOCKER_VER=!DOCKER_VER:,=!
echo ✅ Docker !DOCKER_VER! найден

REM =========================================================================
REM 3. Генерация секретов
REM =========================================================================
echo.
echo [3/8] Генерирую криптографически стойкие секреты...

REM JWT_SECRET (64 chars random)
for /f "delims=" %%i in ('python -c "import secrets; print(secrets.token_urlsafe(64)[:64])"') do set JWT_SECRET=%%i
echo ✅ JWT_SECRET: !JWT_SECRET:~0,16!... (64 chars)

REM MEDIA_ENCRYPTION_KEY (32 bytes hex = 64 hex chars)
for /f "delims=" %%i in ('python -c "import os; print(os.urandom(32).hex())"') do set MEDIA_ENCRYPTION_KEY=%%i
echo ✅ MEDIA_ENCRYPTION_KEY: !MEDIA_ENCRYPTION_KEY:~0,16!... (64 hex chars)

REM DB_PASSWORD (32 chars random)
for /f "delims=" %%i in ('python -c "import secrets; print(secrets.token_urlsafe(32)[:32])"') do set DB_PASSWORD=%%i
echo ✅ DB_PASSWORD: !DB_PASSWORD:~0,8!... (32 chars)

REM =========================================================================
REM 4. Telegram Bot Token
REM =========================================================================
echo.
echo [4/8] Настройка Telegram Bot
echo.
echo 🤖 Для работы Telegram бота нужен токен от @BotFather
echo.
echo 📋 Инструкция:
echo    1. Откройте https://t.me/BotFather
echo    2. Отправьте команду: /newbot
echo    3. Следуйте инструкциям
echo    4. Скопируйте токен (формат: 1234567890:ABCdef...)
echo.
echo ⚠️  Если у вас ещё нет бота, нажмите Enter чтобы пропустить
echo    (можно будет настроить позже в .env файле)
echo.
set /p TELEGRAM_BOT_TOKEN="Введите TELEGRAM_BOT_TOKEN (или Enter для пропуска): "

if "!TELEGRAM_BOT_TOKEN!"=="" (
    echo ⏭️  Пропущено — настройте позже в .env
    set TELEGRAM_BOT_USERNAME=
    set TELEGRAM_OWNER_IDS=
) else (
    echo ✅ Токен сохранён
    
    REM Bot Username
    echo.
    set /p TELEGRAM_BOT_USERNAME="Введите имя бота без @ (например: MyFitnessAIBot): "
    
    if "!TELEGRAM_BOT_USERNAME!"=="" (
        echo ⚠️  Имя бота не указано
    ) else (
        echo ✅ Username: @!TELEGRAM_BOT_USERNAME!
    )
    
    REM Owner IDs
    echo.
    echo 👤 Ваш Telegram User ID нужен для admin доступа
    echo.
    echo 📋 Узнать свой ID:
    echo    1. Откройте https://t.me/userinfobot
    echo    2. Отправьте любое сообщение
    echo    3. Скопируйте Your ID: 123456789
    echo.
    set /p TELEGRAM_OWNER_IDS="Введите ваш Telegram ID (или несколько через запятую): "
    
    if "!TELEGRAM_OWNER_IDS!"=="" (
        echo ⚠️  Owner ID не указан — у вас не будет admin доступа
    ) else (
        echo ✅ Owner IDs: !TELEGRAM_OWNER_IDS!
    )
)

REM =========================================================================
REM 5. OmniRoute API Key
REM =========================================================================
echo.
echo [5/8] Настройка AI Provider (OmniRoute)
echo.
echo 🤖 OmniRoute — это AI Gateway для работы с LLM моделями
echo.
echo Если у вас запущен Hermes Agent на localhost:20128, он будет
echo использован автоматически. API Key опциональный.
echo.
echo ⚠️  Без OmniRoute AI-фичи (анализ тренировок, коучинг) будут отключены
echo.
set /p OMNIROUTE_API_KEY="Введите OMNIROUTE_API_KEY (или Enter для пропуска): "

if "!OMNIROUTE_API_KEY!"=="" (
    echo ⏭️  Пропущено — AI фичи будут отключены
) else (
    echo ✅ API Key сохранён
)

REM =========================================================================
REM 6. Дополнительные параметры
REM =========================================================================
echo.
echo [6/8] Дополнительные параметры...

set APP_ENV=development
set LOG_LEVEL=INFO
set DB_NAME=fitness_ai
set DB_USER=app
set CORS_ORIGINS=[\"http://localhost:3000\"]
set ALLOWED_HOSTS=localhost,127.0.0.1
set MEDIA_ROOT=/app/data/media
set MEDIA_RETENTION_DAYS=365
set ENABLE_BODY_SCAN=false
set ENABLE_WORKOUT_TRACKING=false

echo ✅ Параметры по умолчанию установлены

REM =========================================================================
REM 7. Создание .env файла
REM =========================================================================
echo.
echo [7/8] Создаю .env файл...

if exist ".env" (
    echo.
    echo ⚠️  Файл .env уже существует!
    echo.
    set /p OVERWRITE="Перезаписать? Текущий файл будет сохранён как .env.backup (yes/no): "
    
    if /i not "!OVERWRITE!"=="yes" (
        echo.
        echo ❌ Отменено
        pause
        exit /b 0
    )
    
    REM Backup existing .env
    copy /y ".env" ".env.backup" >nul
    echo ✅ Создан backup: .env.backup
)

REM Write .env file
(
    echo # =========================================================================
    echo # Fitness AI — Environment Configuration
    echo # Generated by configure.bat on %date% %time%
    echo # =========================================================================
    echo.
    echo # -------------------------------------------------------------------------
    echo # APP SETTINGS
    echo # -------------------------------------------------------------------------
    echo APP_ENV=!APP_ENV!
    echo APP_DEBUG=false
    echo LOG_LEVEL=!LOG_LEVEL!
    echo.
    echo # -------------------------------------------------------------------------
    echo # DATABASE (PostgreSQL^)
    echo # -------------------------------------------------------------------------
    echo DB_NAME=!DB_NAME!
    echo DB_USER=!DB_USER!
    echo DB_PASSWORD=!DB_PASSWORD!
    echo SQLALCHEMY_ECHO=false
    echo.
    echo # -------------------------------------------------------------------------
    echo # CACHE ^& QUEUE (Redis^)
    echo # -------------------------------------------------------------------------
    echo REDIS_URL=redis://redis:6379/0
    echo.
    echo # -------------------------------------------------------------------------
    echo # TELEGRAM BOT
    echo # -------------------------------------------------------------------------
    echo TELEGRAM_BOT_TOKEN=!TELEGRAM_BOT_TOKEN!
    echo TELEGRAM_BOT_USERNAME=!TELEGRAM_BOT_USERNAME!
    echo TELEGRAM_OWNER_IDS=!TELEGRAM_OWNER_IDS!
    echo.
    echo # -------------------------------------------------------------------------
    echo # AI PROVIDER (OmniRoute^)
    echo # -------------------------------------------------------------------------
    echo OMNIROUTE_BASE_URL=http://host.docker.internal:20128/v1
    echo OMNIROUTE_API_KEY=!OMNIROUTE_API_KEY!
    echo OMNIROUTE_MODEL_TEXT=auto/best-fast
    echo OMNIROUTE_MODEL_VISION=auto/best-vision
    echo OMNIROUTE_TIMEOUT_SECONDS=90
    echo OMNIROUTE_MAX_RETRIES=2
    echo OMNIROUTE_DISABLE_CACHE_FOR_PERSONAL_DATA=true
    echo.
    echo # -------------------------------------------------------------------------
    echo # SECURITY ^& ENCRYPTION
    echo # -------------------------------------------------------------------------
    echo JWT_SECRET=!JWT_SECRET!
    echo MEDIA_ENCRYPTION_KEY=!MEDIA_ENCRYPTION_KEY!
    echo.
    echo # -------------------------------------------------------------------------
    echo # CORS ^& ALLOWED HOSTS
    echo # -------------------------------------------------------------------------
    echo CORS_ORIGINS=!CORS_ORIGINS!
    echo ALLOWED_HOSTS=!ALLOWED_HOSTS!
    echo.
    echo # -------------------------------------------------------------------------
    echo # MEDIA STORAGE
    echo # -------------------------------------------------------------------------
    echo MEDIA_ROOT=!MEDIA_ROOT!
    echo MEDIA_RETENTION_DAYS=!MEDIA_RETENTION_DAYS!
    echo.
    echo # -------------------------------------------------------------------------
    echo # FEATURE FLAGS
    echo # -------------------------------------------------------------------------
    echo ENABLE_BODY_SCAN=!ENABLE_BODY_SCAN!
    echo ENABLE_WORKOUT_TRACKING=!ENABLE_WORKOUT_TRACKING!
) > ".env"

echo ✅ Файл .env создан

REM =========================================================================
REM 8. Финальная проверка
REM =========================================================================
echo.
echo [8/8] Финальная проверка...

if not exist ".env" (
    echo ❌ Ошибка: .env не создан
    pause
    exit /b 1
)

REM Check Docker Compose config
docker compose config >nul 2>&1
if errorlevel 1 (
    echo ⚠️  Предупреждение: docker-compose.yml может содержать ошибки
) else (
    echo ✅ docker-compose.yml корректен
)

REM =========================================================================
REM ГОТОВО
REM =========================================================================
echo.
echo =========================================================================
echo ✅ НАСТРОЙКА ЗАВЕРШЕНА
echo =========================================================================
echo.
echo 📁 Созданные файлы:
echo    .env               — ваша конфигурация
if exist ".env.backup" echo    .env.backup        — backup предыдущего .env
echo.
echo 🔒 Сгенерированные секреты:
echo    JWT_SECRET         — !JWT_SECRET:~0,16!...
echo    MEDIA_ENCRYPTION   — !MEDIA_ENCRYPTION_KEY:~0,16!...
echo    DB_PASSWORD        — !DB_PASSWORD:~0,8!...
echo.
echo 📋 Настроенные параметры:
if not "!TELEGRAM_BOT_TOKEN!"=="" (
    echo    ✅ Telegram Bot    — настроен
    if not "!TELEGRAM_BOT_USERNAME!"=="" echo       @!TELEGRAM_BOT_USERNAME!
    if not "!TELEGRAM_OWNER_IDS!"=="" echo       Admin IDs: !TELEGRAM_OWNER_IDS!
) else (
    echo    ⏭️  Telegram Bot    — пропущено
)
if not "!OMNIROUTE_API_KEY!"=="" (
    echo    ✅ OmniRoute AI    — настроен
) else (
    echo    ⏭️  OmniRoute AI    — пропущено (AI фичи отключены^)
)
echo.
echo =========================================================================
echo 💡 СЛЕДУЮЩИЕ ШАГИ
echo =========================================================================
echo.
echo 1️⃣  Запустите приложение:
echo       start.bat
echo.
echo 2️⃣  Откройте в браузере:
echo       http://localhost:3000     — Frontend (Mini App^)
echo       http://localhost:8000/docs — Backend API
echo.
if not "!TELEGRAM_BOT_USERNAME!"=="" (
    echo 3️⃣  Откройте своего бота в Telegram:
    echo       https://t.me/!TELEGRAM_BOT_USERNAME!
    echo.
)
echo 📋 Команды управления:
echo    start.bat      — запустить все сервисы
echo    stop.bat       — остановить
echo    restart.bat    — перезапустить
echo    status.bat     — показать статус
echo    logs.bat       — показать логи
echo    backup.bat     — создать backup
echo    restore.bat    — восстановить из backup
echo.
echo ⚠️  ВАЖНО:
echo    - Не коммитьте .env в Git (он уже в .gitignore^)
echo    - Храните backup .env в безопасном месте
echo    - В продакшене используйте более сложные настройки
echo.
pause
