# 🚀 Руководство по запуску на Windows

## Быстрый старт

### 1. Первая настройка

Дважды кликните по **`setup.bat`**

Скрипт автоматически:
- ✅ Проверит Docker Desktop
- ✅ Создаст `.env` из шаблона
- ✅ Сгенерирует случайные секреты
- ✅ Проверит доступность портов

После этого **откройте `.env`** в текстовом редакторе и настройте:

```env
# Обязательно для работы бота:
TELEGRAM_BOT_TOKEN=123456789:ABC...  # От @BotFather
TELEGRAM_OWNER_IDS=123456789         # Ваш Telegram ID

# Обязательно для AI-функций:
OMNIROUTE_API_KEY=ваш_ключ_здесь
```

### 2. Запуск системы

Дважды кликните по **`start.bat`**

Скрипт автоматически:
- ✅ Проверит Docker Engine
- ✅ Запустит PostgreSQL, Redis, Backend
- ✅ Дождётся готовности всех сервисов
- ✅ Покажет доступные URL

После успешного запуска откроется окно со статусом:

```
✅ ЗАПУСК ЗАВЕРШЁН

🌐 Доступные сервисы:
   Backend API:  http://localhost:8000
   API Docs:     http://localhost:8000/docs
```

## Управление системой

### Остановка
```
stop.bat
```
Останавливает все сервисы. **Данные сохраняются** в Docker volumes.

### Перезапуск
```
restart.bat
```
Быстро перезапускает все сервисы.

### Статус
```
status.bat
```
Показывает состояние всех контейнеров и health checks.

### Логи
```
logs.bat
```
Интерактивный просмотр логов (можно выбрать конкретный сервис).

### Резервное копирование
```
backup.bat
```
Создаёт полный бэкап базы данных с временной меткой в `data/backups/`.

### Восстановление
```
restore.bat
```
Восстанавливает базу из выбранного бэкапа. **Требует подтверждения.**

## Telegram Bot

### Запуск бота

После того как Backend запущен через `start.bat`:

```bash
cd telegram_bot
python bot.py
```

Или создайте отдельный `start_bot.bat`:

```batch
@echo off
cd telegram_bot
python bot.py
pause
```

## Mini App (Frontend)

### Первый запуск

```bash
cd frontend
npm install
npm run dev
```

Или откройте `frontend/` и создайте `start_frontend.bat`:

```batch
@echo off
cd frontend
npm run dev
pause
```

### Production build

```bash
cd frontend
npm run build
```

Собранные файлы будут в `frontend/dist/`.

## Проверка работы системы

### 1. Backend API
Откройте: http://localhost:8000/docs

Должна загрузиться Swagger UI документация.

### 2. Health Check
```bash
curl http://localhost:8000/api/v1/health/live
```

Ответ:
```json
{
  "status": "alive",
  "timestamp": "2026-12-01T14:00:00Z"
}
```

### 3. База данных

Проверка PostgreSQL:
```bash
docker compose exec postgres psql -U app -d fitness_ai -c "\dt"
```

Должен показать список таблиц.

### 4. Redis

```bash
docker compose exec redis redis-cli ping
```

Ответ: `PONG`

## Порты

| Сервис | Порт | Описание |
|--------|------|----------|
| Backend API | 8000 | FastAPI |
| PostgreSQL | 5432 | База данных |
| Redis | 6379 | Кэш и очереди |
| Frontend (dev) | 3000 | React dev server |

## Требования

- ✅ Windows 10/11
- ✅ Docker Desktop 4.0+
- ✅ Python 3.12+
- ✅ Node.js 18+ (для Frontend)
- ✅ 8 GB RAM минимум

## Частые проблемы

### Docker Desktop не запускается
1. Перезапустите Windows
2. Запустите Docker Desktop вручную
3. Дождитесь зелёного индикатора
4. Запустите `start.bat` снова

### Порт 5432 занят
Возможно запущен другой PostgreSQL. Остановите его или измените порт в `docker-compose.yml`:

```yaml
postgres:
  ports:
    - "5433:5432"  # Используем 5433 вместо 5432
```

### Backend не запускается
Проверьте логи:
```
logs.bat
```

Выберите `1` для Backend логов.

### Ошибка "TELEGRAM_BOT_TOKEN not configured"
Откройте `.env` и добавьте токен от @BotFather:
```env
TELEGRAM_BOT_TOKEN=123456789:ABC-DEF...
```

### OmniRoute недоступен
Убедитесь что OmniRoute запущен на `localhost:20128`:
```bash
curl http://localhost:20128/v1/models
```

## Безопасность

⚠️ **Важно:**

1. Файл `.env` содержит секреты — **не коммитьте** его в Git
2. Все секреты генерируются `setup.bat` автоматически
3. Для production используйте сильные пароли
4. Регулярно создавайте бэкапы через `backup.bat`

## Следующие шаги

После успешного запуска:

1. ✅ Откройте http://localhost:8000/docs
2. ✅ Создайте бота через @BotFather
3. ✅ Настройте `.env` с токеном
4. ✅ Запустите `telegram_bot/bot.py`
5. ✅ Соберите frontend: `cd frontend && npm run build`
6. ✅ Настройте HTTPS для Telegram Mini App (см. документацию)

## Поддержка

Если что-то не работает:

1. Запустите `status.bat` — проверьте статус всех сервисов
2. Запустите `logs.bat` — посмотрите логи
3. Проверьте что Docker Desktop запущен
4. Проверьте что все порты свободны
5. Создайте issue в репозитории с логами

---

**Версия:** 1.0  
**Дата:** 2026-12-01  
**Проект:** Telegram Fitness AI
