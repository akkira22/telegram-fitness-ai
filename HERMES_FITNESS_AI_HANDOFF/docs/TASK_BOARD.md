# TASK_BOARD.md — доска задач

Правила статусов: `BACKLOG`, `READY`, `IN_PROGRESS`, `BLOCKED`, `REVIEW`, `DONE`, `DEFERRED`, `INTERRUPTED`, `UNKNOWN`.
`DONE` разрешён только после интеграции, успешной проверки и обновления `PROJECT_STATE.md`.

| Task ID | Этап | Приоритет | Задача / результат | Зависимости | Scope файлов | Owner / subagent | Route/model (факт) | Статус | Acceptance / test |
|---|---|---|---|---|---|---|---|---|---|
|| DISC-004 | 0 | P0 | Git инициализация и .gitignore | — | root | Hermes | — | ✅ DONE | Git + config готовы |
|| CONFIG-001 | 0.5 | P1 | Настроить advanced-delegation (model_map) | DISC-002 | .hermes-local.yaml, docs/ai | Hermes | — | ✅ REVIEW | Smoke tests: fast ✅, deep ✅, vision ⚠️ (catalog OK) |
|| DISC-003 | 0.5 | P1 | Проверить per-task delegation (результаты CONFIG-001) | CONFIG-001 | docs | Hermes | — | ⏳ PENDING | CONFIG-001 завершена |
|| ARCH-001 | 1 | P2 | Архитектура, API, диаграммы | CONFIG-001, DISC-003 | docs/ARCHITECTURE.md, docs/API_CONTRACT.md, docs/SECURITY_DESIGN.md | Sonnet (deep) | deep/kc-sonnet-4.5 | ✅ DONE | Architecture + API + Security |
|| SCHEMA-001 | 1 | P2 | PostgreSQL schema + Alembic | ARCH-001 | docs/DATABASE_SCHEMA.md, backend/migrations/ | Sonnet (deep) | deep/kc-sonnet-4.5 | ⏳ READY | Schema designed |
|| SETUP-001 | 1 | P2 | Docker Compose, scripts, .env.example | ARCH-001 | docker-compose.yml, scripts/, .env.example | Haiku (fast) | fast/kc-haiku-4.5 | ⏳ READY | Local setup ready |
|| MVP-PLAN | 1.5 | P3 | Декомпозиция MVP на bounded tasks | ARCH-001 approval | docs/TASK_BOARD.md update | Hermes | — | ⏳ BACKLOG | MVP tasks listed |

## Правила обновления

- Каждая реализуемая задача должна иметь уникальный ID.
- Перед делегацией указать scope файлов, зависимости, тестовую команду и желаемый model route.
- Не назначать двум агентам запись в один и тот же файл одновременно.
- Главный Hermes — единственный редактор этой доски.
- После завершения каждой партии синхронизировать статусы с реальными commits/diffs и тестами.
- Задачи с неясным результатом после аварии помечать `UNKNOWN`, а не `DONE`.
