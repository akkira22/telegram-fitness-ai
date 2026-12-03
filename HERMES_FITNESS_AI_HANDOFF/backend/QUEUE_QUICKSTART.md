# Queue & Worker System — Quick Start

## 🚀 Быстрый запуск

### 1. Запустить всю систему

```bash
# Windows
start.bat

# Linux/Mac
docker-compose up -d
```

Будут запущены:
- ✅ PostgreSQL (port 5432)
- ✅ Redis (port 6379)
- ✅ FastAPI Backend (port 8000)
- ✅ ARQ Worker (background)

### 2. Проверить статус worker

```bash
docker compose logs worker --tail=20 -f
```

Ожидаемый вывод:
```
✓ ARQ Worker starting up...
✓ Redis URL: redis://redis:6379/0
✓ Database URL: postgres:5432
```

### 3. Протестировать очередь

#### Вариант A: API (Swagger UI)

1. Открыть http://localhost:8000/docs
2. Authorize с JWT token
3. Попробовать `POST /api/v1/queue/ai-task`:
```json
{
  "task_type": "meal_plan",
  "data": {
    "calories": 2000,
    "diet": "balanced"
  }
}
```
4. Скопировать `job_id` из ответа
5. Проверить статус: `GET /api/v1/queue/job/{job_id}`

#### Вариант B: Python скрипт

```bash
cd backend
python test_queue_flow.py
```

Выполнит полный цикл:
- Connect → Enqueue → Wait → Check result

#### Вариант C: Integration tests

```bash
cd backend
pytest tests/test_worker_integration.py -v
```

## 📋 Доступные Task Types

### 1. AI Recommendation
```python
POST /api/v1/queue/ai-task
{
  "task_type": "meal_plan",  # или "workout_plan"
  "data": {
    "calories": 2000,
    "goal": "muscle_gain"
  }
}
```

### 2. Nutrition Analysis
```python
POST /api/v1/queue/nutrition-analysis
{
  "image_url": "https://example.com/food.jpg",
  "timestamp": "2026-12-01T15:00:00Z"
}
```

### 3. Workout Generation
```python
POST /api/v1/queue/workout-generation
{
  "experience": "intermediate",
  "goal": "strength",
  "days_per_week": 4
}
```

## 🔍 Мониторинг

### Проверить очередь в Redis

```bash
# Подключиться к Redis
docker compose exec redis redis-cli

# Список всех ключей ARQ
keys arq:*

# Длина очереди (pending jobs)
llen arq:queue:default

# Результаты jobs
keys arq:result:*
```

### Логи worker

```bash
# Real-time логи
docker compose logs worker -f

# Последние 50 строк
docker compose logs worker --tail=50
```

### Метрики

```bash
# Статус всех контейнеров
docker compose ps

# Использование ресурсов
docker stats fitness-ai-worker
```

## 🛠️ Troubleshooting

### Worker не стартует

**Симптомы**: `docker compose ps` показывает worker как `Exited`

**Решение**:
```bash
# Смотрим логи
docker compose logs worker --tail=100

# Проверяем Redis
docker compose exec redis redis-cli ping

# Перезапускаем
docker compose restart worker
```

### Jobs не обрабатываются

**Симптомы**: Job status остаётся `queued`

**Проверка**:
```bash
# Worker работает?
docker compose ps worker

# Есть ли jobs в очереди?
docker compose exec redis redis-cli llen arq:queue:default

# Есть ли ошибки в логах?
docker compose logs worker --tail=50
```

**Решение**:
```bash
# Restart worker
docker compose restart worker

# Если не помогло - rebuild
docker compose up --build worker -d
```

### Job timeout

**Симптомы**: Job status = `failed`, error содержит "timeout"

**Решение**: Увеличить timeout в `worker.py`:
```python
class WorkerSettings:
    job_timeout = 600  # было 300 (5 мин), стало 10 мин
```

## 🧪 Development

### Локальная разработка (без Docker)

```bash
# 1. Запустить только Redis
docker compose up redis -d

# 2. Установить зависимости
cd backend
pip install -r requirements.txt

# 3. Настроить .env
export REDIS_URL=redis://localhost:6379/0
export DATABASE_URL=postgresql+asyncpg://app:changeme@localhost:5432/fitness_ai

# 4. Запустить worker
arq worker.WorkerSettings

# 5. В другом терминале - FastAPI
uvicorn main:app --reload
```

### Добавить новый тип задачи

1. **Создать функцию в `worker.py`**:
```python
async def process_my_task(ctx, user_id, data):
    # Your logic here
    return {"status": "success", "data": result}
```

2. **Зарегистрировать в WorkerSettings**:
```python
functions = [
    func(process_my_task, name="my_task", max_tries=3),
    # ... other tasks
]
```

3. **Добавить метод в QueueClient**:
```python
async def enqueue_my_task(self, user_id, data):
    return await self.redis.enqueue_job("my_task", str(user_id), data)
```

4. **Создать API endpoint** в `routes_queue.py`

5. **Тест**:
```python
pytest tests/test_worker_integration.py::test_my_task -v
```

## 📊 Конфигурация

### Worker Settings (worker.py)

```python
max_jobs = 10              # Параллельных jobs
job_timeout = 300          # Timeout (секунды)
keep_result = 3600         # Хранить результат (секунды)
max_tries = 3              # Попытки retry
health_check_interval = 60 # Health check (секунды)
```

### Redis Connection

Из env variable `REDIS_URL`:
```bash
REDIS_URL=redis://localhost:6379/0
         # схема://хост:порт/database
```

### Docker Resources

Ограничить ресурсы в `docker-compose.yml`:
```yaml
worker:
  deploy:
    resources:
      limits:
        cpus: '1.0'
        memory: 1G
      reservations:
        cpus: '0.5'
        memory: 512M
```

## 🔗 Ссылки

- **Документация**: [docs/WORKER_QUEUE.md](../docs/WORKER_QUEUE.md)
- **ARQ Docs**: https://arq-docs.helpmanual.io/
- **FastAPI Docs**: https://fastapi.tiangolo.com/

## ✅ Checklist перед deploy

- [ ] `.env` настроен с production credentials
- [ ] `REDIS_URL` указывает на production Redis
- [ ] Worker health check работает
- [ ] Integration tests проходят
- [ ] Логи настроены (stdout → aggregator)
- [ ] Мониторинг настроен (Prometheus/Grafana)
- [ ] Alerts настроены для failed jobs
- [ ] Backoff/retry параметры оптимизированы

## 📈 Production Checklist

### Scaling

```bash
# Horizontal scaling (больше workers)
docker compose up --scale worker=3 -d

# Проверка
docker compose ps | grep worker
```

### Monitoring

- Добавить Prometheus metrics
- Dashboard в Grafana
- Alerts для:
  - Worker down
  - Queue length > threshold
  - Job failure rate > threshold

### Security

- Redis password (`requirepass` в config)
- Network isolation (private network)
- Secrets management (AWS Secrets Manager / Vault)

---

**Статус**: ✅ Ready for testing
**Последнее обновление**: 2026-12-01
