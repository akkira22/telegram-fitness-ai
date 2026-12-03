# Security & Integration Gate — План исправлений

**Дата:** 2026-12-01  
**Статус:** 🔴 CRITICAL — Блокирует приёмку MVP  
**Приоритет:** P0 (обязательно перед продолжением)

---

## 🚨 Найденные критические проблемы

### 1. 🔴 BOLA — Не полностью закрыта
**Проблема:** Проверка `user_id` добавлена только в `WeightEntry` и `FoodEntry`, но:
- ❌ Training plans (UPDATE/DELETE) — нет проверки владения
- ❌ Body scans (UPDATE/DELETE) — нет проверки владения
- ❌ Recipes (UPDATE/DELETE) — нет проверки владения
- ❌ Goals (UPDATE/DELETE) — нет проверки владения

**Исправление:**
- Добавить `user_id` проверку во все UPDATE/DELETE методы репозиториев
- Добавить тесты для каждой сущности

---

### 2. 🔴 Telegram Authentication — Критические ошибки

**Проблема 1: Небезопасные dev endpoints доступны в production**
```python
# backend/app/routes.py:103
@router.post("/auth/register")  # ← Любой может зарегистрироваться с произвольным telegram_id
async def register_test_user(...)

@router.post("/auth/login")  # ← Любой может войти под чужим telegram_id
async def login_test_user(...)
```

**Проблема 2: TELEGRAM_BOT_SECRET не используется корректно**
```python
# backend/security.py:47
secret_key = hashlib.sha256(settings.TELEGRAM_BOT_SECRET.encode()).digest()
# ← Должно быть: sha256(TELEGRAM_BOT_TOKEN), а не отдельный секрет
```

**Исправление:**
- Удалить `/auth/register` и `/auth/login` из production
- Создать отдельный dev-only router с `if settings.DEBUG`
- Исправить `validate_telegram_init_data()` на корректную проверку через `TELEGRAM_BOT_TOKEN`
- Добавить тесты с поддельным initData

---

### 3. 🔴 JWT Secret — Неверная конфигурация

**Проблема:**
```python
# backend/config.py:44
JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
# ← Fallback на слабый секрет, если переменная не установлена
```

**Последствия:**
- В production может использоваться дефолтный секрет
- Токены можно подделать, зная дефолт

**Исправление:**
- Убрать fallback в production mode
- Добавить валидацию при старте: если `not DEBUG` и секрет == дефолт → refuse to start
- Генерировать случайный 32-байтный ключ в `setup.bat` при первом запуске

---

### 4. 🔴 Mini App — /me endpoint возвращает 400

**Проблема:** Frontend не может получить профиль пользователя

**Возможные причины:**
1. UUID parsing в `/me` endpoint
2. Несоответствие JWT payload и ожидаемого формата
3. Проблема с сериализацией `UserProfileResponse`

**Исправление:**
- Дебаг `/me` endpoint с реальным JWT токеном
- Проверить формат `sub` в JWT payload
- Добавить подробное логирование ошибок
- Исправить UUID parsing

---

### 5. 🔴 Worker — Только заглушки, нет реальной интеграции

**Проблема:**
```python
# backend/worker.py:150
async def process_ai_recommendation(ctx, user_id: str, task_type: str):
    # TODO: Integrate with OmniRoute
    result = {"mock": True, "task": task_type}  # ← Заглушка
```

**ARQ не подключён к FastAPI:**
```python
# backend/main.py — нет startup/shutdown hooks для queue_client
```

**Исправление:**
- Подключить `QueueClient` в `main.py` (startup/shutdown)
- Заменить все AI-заглушки реальными вызовами OmniRoute
- Проверить доступность `host.docker.internal:20128` из контейнера
- Запустить worker контейнер и протестировать полный workflow

---

### 6. 🔴 Food AI Vision — Не реализовано

**Проблема:**
```python
# backend/worker.py:200
async def process_nutrition_analysis(ctx, image_url: str, user_id: str):
    # TODO: Real vision API call
    return {"mock": True}  # ← Заглушка
```

**Исправление:**
- Реализовать вызов vision API через OmniRoute
- Добавить обработку изображений
- Парсинг результата в структурированный ответ
- Fallback если vision API недоступен

---

### 7. 🔴 Bot не включён в Docker Compose

**Проблема:**
```yaml
# docker-compose.yml — bot service закомментирован
# bot:
#   build: ./telegram_bot
#   ...
```

**Исправление:**
- Раскомментировать bot service
- Добавить health check
- Graceful handling если `TELEGRAM_BOT_TOKEN` отсутствует
- Проверить подключение к Backend API

---

### 8. 🔴 Backup/restore не проверен

**Проблема:** Скрипты существуют, но реальная работа не подтверждена

**Исправление:**
- Создать тестовую БД с данными
- Выполнить `backup.bat`
- Проверить созданный dump
- Восстановить на новую БД
- Проверить целостность данных

---

### 9. 🔴 Миграции — upgrade старых баз под вопросом

**Проблема:**
- Чистая установка работает
- Upgrade существующей БД не проверен
- Удалённые миграции (`002_*`) могут сломать историю

**Исправление:**
- Создать тестовую БД с "старой" ревизией
- Выполнить `alembic upgrade head`
- Проверить что все таблицы на месте
- Документировать безопасный путь миграции

---

## 📋 План исправлений (приоритизировано)

### PHASE 1: Security Critical (2-3 часа)

**1.1. Telegram Authentication Fix**
- [ ] Исправить `validate_telegram_init_data()` на корректную проверку через BOT_TOKEN
- [ ] Переместить dev endpoints в отдельный router с `if settings.DEBUG`
- [ ] Добавить тесты с поддельным initData
- [ ] Коммит: `security: fix Telegram initData validation and isolate dev auth`

**1.2. JWT Secret Fix**
- [ ] Убрать fallback на дефолтный секрет в production
- [ ] Добавить валидацию при старте приложения
- [ ] Генерировать случайный ключ в `setup.bat`
- [ ] Коммит: `security: enforce strong JWT secret in production`

**1.3. BOLA Complete Fix**
- [ ] Аудит всех UPDATE/DELETE операций
- [ ] Добавить `user_id` проверку в TrainingPlanRepository
- [ ] Добавить `user_id` проверку в BodyScanRepository
- [ ] Добавить `user_id` проверку в RecipeRepository
- [ ] Добавить `user_id` проверку в GoalRepository
- [ ] Написать тесты для каждой сущности
- [ ] Коммит: `security: complete BOLA fix for all user data`

### PHASE 2: Integration Critical (1-2 часа)

**2.1. /me Endpoint Fix**
- [ ] Дебаг с реальным JWT токеном
- [ ] Исправить UUID parsing
- [ ] Добавить подробное логирование
- [ ] Проверить `UserProfileResponse` serialization
- [ ] Коммит: `fix: resolve /me endpoint 400 error`

**2.2. Worker Integration**
- [ ] Подключить `QueueClient` в `main.py`
- [ ] Добавить startup/shutdown hooks
- [ ] Запустить worker контейнер
- [ ] Проверить Redis connection
- [ ] Тест: API → Redis → Worker → Result
- [ ] Коммит: `feat: integrate ARQ worker with FastAPI`

**2.3. OmniRoute Integration**
- [ ] Проверить доступность из контейнера (`host.docker.internal:20128`)
- [ ] Заменить AI-заглушки реальными вызовами
- [ ] Реализовать Food Vision через worker
- [ ] Добавить fallback если недоступен
- [ ] Коммит: `feat: integrate OmniRoute AI for real recommendations`

### PHASE 3: Infrastructure (1 час)

**3.1. Bot Integration**
- [ ] Раскомментировать bot service в docker-compose.yml
- [ ] Добавить health check
- [ ] Graceful handling без токена
- [ ] Проверить подключение к API
- [ ] Коммит: `feat: add Telegram Bot to Docker Compose`

**3.2. Backup/Restore Verification**
- [ ] Создать тестовую БД с данными
- [ ] Выполнить backup
- [ ] Восстановить на новую БД
- [ ] Проверить целостность
- [ ] Коммит: `test: verify backup and restore scripts`

**3.3. Migration Path**
- [ ] Создать БД со старой ревизией
- [ ] Тест upgrade
- [ ] Документировать безопасный путь
- [ ] Коммит: `docs: add safe migration upgrade guide`

---

## ✅ Definition of Done (Security Gate)

Работа считается завершённой только когда:

**Security:**
- [ ] ✅ Все dev-only endpoints изолированы от production
- [ ] ✅ Telegram initData validation корректна (через BOT_TOKEN)
- [ ] ✅ JWT secret enforcement в production
- [ ] ✅ BOLA закрыта для всех сущностей (6 тестов негативных)
- [ ] ✅ Нет публичных endpoints без auth

**Integration:**
- [ ] ✅ `/me` endpoint возвращает 200 OK
- [ ] ✅ Worker подключён к FastAPI (startup/shutdown)
- [ ] ✅ ARQ worker обрабатывает реальные задачи
- [ ] ✅ OmniRoute интегрирован (хотя бы text API)
- [ ] ✅ Food Vision работает или graceful fallback
- [ ] ✅ Bot включён в Docker Compose

**Infrastructure:**
- [ ] ✅ Backup/restore проверены реально
- [ ] ✅ Migration upgrade path задокументирован
- [ ] ✅ Все контейнеры запускаются без ошибок
- [ ] ✅ Windows `start.bat` работает end-to-end

**Testing:**
- [ ] ✅ Security tests проходят (10+ тестов)
- [ ] ✅ Integration tests проходят (worker, auth, CRUD)
- [ ] ✅ E2E test: регистрация → добавление данных → чтение → удаление

---

## 🎯 Ожидаемый результат

**До Security Gate:**
- 🔴 81/100 баллов
- 🔴 Критические уязвимости (BOLA, auth bypass)
- 🔴 Заглушки вместо реальной работы
- 🔴 MVP не готов к production

**После Security Gate:**
- ✅ 90+/100 баллов
- ✅ Все критические уязвимости закрыты
- ✅ Реальная интеграция (Worker, AI, Bot)
- ✅ MVP готов к тестированию пользователями

---

## 🚦 Приоритет выполнения

**СЕЙЧАС (Phase 1):** Security Critical — 2-3 часа
- Telegram auth fix
- JWT secret enforcement
- BOLA complete fix

**ПОСЛЕ (Phase 2):** Integration Critical — 1-2 часа
- /me endpoint
- Worker integration
- OmniRoute connection

**ЗАТЕМ (Phase 3):** Infrastructure — 1 час
- Bot в Compose
- Backup verification
- Migration docs

**Общее время:** ~5-6 часов работы

---

## 📝 Следующий шаг

Запустить PHASE 1 через субагентов (3 параллельно):
1. SubAgent A: Telegram Auth + JWT Secret Fix
2. SubAgent B: BOLA Complete Fix (все сущности)
3. SubAgent C: /me Endpoint Debug + Fix

После Phase 1 — повторный security audit перед продолжением.

---

**Статус:** 🔴 GATE CLOSED — Требует исправлений перед приёмкой
