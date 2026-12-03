# Worker & Queue System

## Обзор

Система очередей на базе **ARQ (Async Redis Queue)** для обработки AI-задач в фоне.

**Архитектура:**
- FastAPI Backend → Redis → ARQ Worker → PostgreSQL
- Async/await на всех уровнях
- Auto-retry (3 попытки)
- Job timeout: 5 минут
- Results хранятся 1 час

## Компоненты

### 1. Worker Service (`worker.py`)

Async worker на базе ARQ:

```python
from worker import queue_client

# Enqueue job from API
job_id = await queue_client.enqueue_ai_recommendation(
    user_id=current_user.id,
    task_type="meal_plan",
    data={"calories": 2000}
)

# Get job result
result = await queue_client.get_job_result(job_id)
```

### 2. Task Types

**AI Recommendation** (`ai_recommendation`):
- `meal_plan`: Generate meal plan
- `workout_plan`: Generate workout program
- `nutrition_analysis`: Analyze nutrition data

**Nutrition Analysis** (`nutrition_analysis`):
- Process food photos with vision model
- Estimate calories and macros

**Workout Generation** (`workout_generation`):
- Generate personalized workout plans
- Based on user preferences and goals

### 3. API Endpoints

**POST** `/api/v1/queue/ai-task`
```json
{
  "task_type": "meal_plan",
  "data": {
    "calories": 2000,
    "diet": "balanced"
  }
}
```

**GET** `/api/v1/queue/job/{job_id}`
```json
{
  "job_id": "abc123",
  "status": "complete",
  "result": {
    "status": "success",
    "data": {...}
  }
}
```

## Deployment

### Docker Compose

Worker запускается автоматически с `docker-compose up`:

```yaml
services:
  worker:
    build: ./backend
    command: arq worker.WorkerSettings
    depends_on:
      - redis
      - postgres
```

### Manual Start (Development)

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Run worker
arq worker.WorkerSettings
```

## Configuration

**Worker Settings** (`worker.py`):
```python
class WorkerSettings:
    max_jobs = 10              # Concurrent jobs
    job_timeout = 300          # 5 minutes
    keep_result = 3600         # 1 hour
    max_tries = 3              # Retry attempts
    health_check_interval = 60
```

**Redis Connection**:
- Парсится из `REDIS_URL` env variable
- По умолчанию: `redis://localhost:6379/0`

## Monitoring

### Check Worker Status

```bash
# View worker logs
docker compose logs worker --tail=50 -f

# Check Redis queue
redis-cli -h localhost -p 6379 keys "arq:*"

# Count pending jobs
redis-cli -h localhost -p 6379 llen arq:queue:default
```

### Health Check

Worker health check через Redis ping:
```bash
docker compose exec worker python -c "import redis; r=redis.from_url('redis://redis:6379/0'); print(r.ping())"
```

## Testing

### Integration Tests

```bash
cd backend
pytest tests/test_worker_integration.py -v
```

### Manual Flow Test

```bash
cd backend
python test_queue_flow.py
```

Тестирует полный цикл:
1. Connect to Redis
2. Enqueue job
3. Wait for processing
4. Verify result

### API Testing (via Swagger)

1. Open http://localhost:8000/docs
2. Authorize with JWT token
3. Try `POST /api/v1/queue/ai-task`
4. Check status with `GET /api/v1/queue/job/{job_id}`

## Retry Mechanism

ARQ автоматически повторяет failed jobs:

- **Max tries**: 3
- **Backoff**: Exponential (1s, 2s, 4s)
- **Status tracking**: В Redis

```python
@func(name="ai_recommendation", max_tries=3)
async def process_ai_recommendation(ctx, user_id, task_type, data):
    # Will retry up to 3 times on failure
    ...
```

## Error Handling

Errors записываются в:
1. Worker logs (`docker compose logs worker`)
2. Job result:
```json
{
  "status": "error",
  "error": "User not found",
  "timestamp": "2026-12-01T15:00:00Z"
}
```

## Performance

**Current Settings**:
- 10 concurrent jobs
- 5 min timeout per job
- Results stored 1 hour

**Scaling**:
- Add more worker containers: `docker compose up --scale worker=3`
- Each worker processes up to 10 jobs concurrently

## Troubleshooting

### Worker не стартует

```bash
# Check logs
docker compose logs worker --tail=100

# Check Redis connection
docker compose exec worker python -c "import redis; r=redis.from_url('redis://redis:6379/0'); r.ping()"
```

### Jobs не обрабатываются

```bash
# Check worker is running
docker compose ps worker

# Check queue length
redis-cli -h localhost -p 6379 llen arq:queue:default

# Restart worker
docker compose restart worker
```

### Job timeout

Увеличить `job_timeout` в `WorkerSettings`:
```python
job_timeout = 600  # 10 minutes
```

## Development Workflow

1. **Add new task type**:
   - Add function in `worker.py`
   - Register in `WorkerSettings.functions`
   - Add method in `QueueClient`

2. **Test locally**:
   ```bash
   # Start Redis
   docker compose up redis -d
   
   # Run worker
   cd backend
   arq worker.WorkerSettings
   
   # Test
   python test_queue_flow.py
   ```

3. **Deploy**:
   ```bash
   docker compose up --build worker -d
   ```

## Security

- Worker читает database credentials из env
- JWT не требуется (внутренний сервис)
- Доступ только к Redis и PostgreSQL

## Future Improvements

- [ ] Add job priority queue
- [ ] Implement scheduled/cron jobs
- [ ] Add Prometheus metrics
- [ ] WebSocket notifications on job completion
- [ ] Dead letter queue for permanently failed jobs
