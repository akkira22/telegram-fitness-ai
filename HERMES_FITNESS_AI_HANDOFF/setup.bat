@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

REM =========================================================================
REM Fitness AI — Первоначальная настройка (Windows)
REM =========================================================================

echo.
echo =========================================================================
echo 🚀 TELEGRAM FITNESS AI — ПЕРВОНАЧАЛЬНАЯ НАСТРОЙКА
echo =========================================================================
echo.

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

REM =========================================================================
REM 1. Проверка Docker Desktop
REM =========================================================================
echo [1/7] Проверяю Docker Desktop...
docker --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ❌ ОШИБКА: Docker не установлен или не доступен в PATH
    echo.
    echo 📥 Скачайте и установите Docker Desktop:
    echo    https://www.docker.com/products/docker-desktop/
    echo.
    pause
    exit /b 1
)

docker compose version >nul 2>&1
if errorlevel 1 (
    echo ❌ ОШИБКА: Docker Compose не доступен
    echo    Убедитесь что Docker Desktop установлен полностью
    pause
    exit /b 1
)

echo ✅ Docker Desktop установлен

REM =========================================================================
REM 2. Проверка что Docker работает
REM =========================================================================
echo [2/7] Проверяю что Docker Engine запущен...
docker info >nul 2>&1
if errorlevel 1 (
    echo ⚠️  Docker Engine не запущен
    echo.
    echo 🔄 Пытаюсь запустить Docker Desktop...
    start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    
    echo    Жду 30 секунд пока Docker запустится...
    timeout /t 30 /nobreak >nul
    
    docker info >nul 2>&1
    if errorlevel 1 (
        echo.
        echo ❌ Docker Engine всё ещё не доступен
        echo.
        echo Запустите Docker Desktop вручную и дождитесь зелёного индикатора
        echo Затем запустите setup.bat снова
        echo.
        pause
        exit /b 1
    )
)
echo ✅ Docker Engine работает

REM =========================================================================
REM 3. Проверка .env файла
REM =========================================================================
echo [3/7] Проверяю конфигурацию...
if not exist ".env" (
    echo ⚠️  Файл .env не найден
    echo 📋 Создаю из .env.example...
    copy ".env.example" ".env" >nul
    if errorlevel 1 (
        echo ❌ Не удалось создать .env
        pause
        exit /b 1
    )
    echo ✅ Создан .env из шаблона
) else (
    echo ✅ Файл .env уже существует
)

REM =========================================================================
REM 4. Генерация секретов
REM =========================================================================
echo [4/7] Генерирую случайные секреты...

REM JWT Secret (64 символа)
for /f "delims=" %%i in ('powershell -Command "[Convert]::ToBase64String((1..48 | ForEach-Object { Get-Random -Minimum 0 -Maximum 256 }))"') do set JWT_SECRET=%%i

REM Media Encryption Key (64 hex символа = 32 байта)
for /f "delims=" %%i in ('powershell -Command "-join ((1..32 | ForEach-Object { '{0:x2}' -f (Get-Random -Minimum 0 -Maximum 256) }))"') do set MEDIA_KEY=%%i

REM Media Backup Key
for /f "delims=" %%i in ('powershell -Command "-join ((1..32 | ForEach-Object { '{0:x2}' -f (Get-Random -Minimum 0 -Maximum 256) }))"') do set BACKUP_KEY=%%i

REM DB Password
for /f "delims=" %%i in ('powershell -Command "[Convert]::ToBase64String((1..24 | ForEach-Object { Get-Random -Minimum 0 -Maximum 256 })) -replace '[\+/=]',''"') do set DB_PASS=%%i

REM Redis Password
for /f "delims=" %%i in ('powershell -Command "[Convert]::ToBase64String((1..24 | ForEach-Object { Get-Random -Minimum 0 -Maximum 256 })) -replace '[\+/=]',''"') do set REDIS_PASS=%%i

echo ✅ Секреты сгенерированы

REM =========================================================================
REM 5. Замена placeholder в .env
REM =========================================================================
echo [5/7] Обновляю .env...

powershell -Command "(Get-Content .env) -replace 'CHANGE_ME_TO_STRONG_PASSWORD', '%DB_PASS%' -replace 'CHANGE_ME_TO_STRONG_REDIS_PASSWORD', '%REDIS_PASS%' -replace 'GENERATE_STRONG_RANDOM_STRING_MIN_32_CHARS', '%JWT_SECRET%' -replace 'GENERATE_64_CHAR_HEX_STRING_32_BYTES', '%MEDIA_KEY%' | Set-Content .env.tmp" 2>nul
if errorlevel 1 (
    echo ⚠️  Не удалось обновить .env автоматически, используйте текстовый редактор
) else (
    move /y .env.tmp .env >nul
    echo ✅ .env обновлён
)

REM =========================================================================
REM 6. Проверка обязательных настроек
REM =========================================================================
echo [6/7] Проверяю обязательные настройки...

findstr /C:"YOUR_BOT_TOKEN_HERE" .env >nul
if not errorlevel 1 (
    echo.
    echo ⚠️  ВНИМАНИЕ: Telegram Bot токен не настроен
    echo.
    echo 📱 Чтобы бот работал:
    echo    1. Откройте https://t.me/BotFather
    echo    2. Создайте бота командой /newbot
    echo    3. Скопируйте токен
    echo    4. Откройте .env в текстовом редакторе
    echo    5. Замените YOUR_BOT_TOKEN_HERE на ваш токен
    echo.
)

findstr /C:"OMNIROUTE_API_KEY_HERE" .env >nul
if not errorlevel 1 (
    echo.
    echo ⚠️  ВНИМАНИЕ: OmniRoute API key не настроен
    echo.
    echo 🤖 Для AI-функций:
    echo    1. Убедитесь что OmniRoute запущен на localhost:20128
    echo    2. Получите API key
    echo    3. Откройте .env
    echo    4. Замените OMNIROUTE_API_KEY_HERE на ваш ключ
    echo.
)

findstr /C:"YOUR_TELEGRAM_ID" .env >nul
if not errorlevel 1 (
    echo.
    echo ⚠️  ВНИМАНИЕ: Telegram Owner ID не настроен
    echo.
    echo 👤 Для получения вашего Telegram ID:
    echo    1. Откройте https://t.me/userinfobot
    echo    2. Нажмите /start
    echo    3. Скопируйте ваш ID
    echo    4. Откройте .env
    echo    5. Замените YOUR_TELEGRAM_ID на ваш ID
    echo.
)

REM =========================================================================
REM 7. Проверка портов
REM =========================================================================
echo [7/7] Проверяю доступность портов...

netstat -ano | findstr ":5432" | findstr "LISTENING" >nul
if not errorlevel 1 (
    echo ⚠️  Порт 5432 (PostgreSQL) уже занят
    echo    Остановите другие PostgreSQL или измените порт в docker-compose.yml
)

netstat -ano | findstr ":6379" | findstr "LISTENING" >nul
if not errorlevel 1 (
    echo ⚠️  Порт 6379 (Redis) уже занят
    echo    Остановите другие Redis или измените порт в docker-compose.yml
)

netstat -ano | findstr ":8000" | findstr "LISTENING" >nul
if not errorlevel 1 (
    echo ⚠️  Порт 8000 (Backend API) уже занят
    echo    Остановите другие сервисы или измените порт в docker-compose.yml
)

echo.
echo =========================================================================
echo ✅ НАСТРОЙКА ЗАВЕРШЕНА
echo =========================================================================
echo.
echo 📋 Следующие шаги:
echo.
echo    1. Откройте .env в текстовом редакторе
echo    2. Настройте TELEGRAM_BOT_TOKEN (обязательно для бота)
echo    3. Настройте OMNIROUTE_API_KEY (обязательно для AI)
echo    4. Настройте TELEGRAM_OWNER_IDS (ваш Telegram ID)
echo    5. Запустите start.bat
echo.
echo 💡 Подсказка: все секреты уже сгенерированы автоматически
echo.
pause
