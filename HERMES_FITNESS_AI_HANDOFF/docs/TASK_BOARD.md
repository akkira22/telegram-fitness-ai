# TASK_BOARD.md — доска задач

Правила статусов: `BACKLOG`, `READY`, `IN_PROGRESS`, `BLOCKED`, `REVIEW`, `DONE`, `DEFERRED`, `INTERRUPTED`, `UNKNOWN`.
`DONE` разрешён только после интеграции, успешной проверки и обновления `PROJECT_STATE.md`.

| Task ID | Этап | Приоритет | Задача / результат | Зависимости | Scope файлов | Owner / subagent | Route/model (факт) | Статус | Acceptance / test |
|---|---|---|---|---|---|---|---|---|---|
| DISC-001 | 0 | P0 | Исследовать workspace, git, OS и инструменты | — | docs, env inspection | Hermes | — | READY | Discovery report |
| DISC-002 | 0 | P0 | Проверить OmniRoute `/v1/models` и capabilities | DISC-001 | docs/ai | Hermes + worker | — | BACKLOG | Catalog + smoke tests |
| DISC-003 | 0 | P0 | Проверить per-task delegation и worktree isolation | DISC-001, DISC-002 | Hermes config, docs | Hermes | — | BACKLOG | Delegate smoke tests |
| ARCH-001 | 0 | P0 | Зафиксировать архитектуру, API и data model | DISC-* | docs | Hermes + parallel reviewers | — | BACKLOG | ADR + architecture docs |
| MVP-* | 1 | — | Заполнить после decomposition | ARCH-001 | assigned disjoint scopes | subagents | — | BACKLOG | Stage acceptance |

## Правила обновления

- Каждая реализуемая задача должна иметь уникальный ID.
- Перед делегацией указать scope файлов, зависимости, тестовую команду и желаемый model route.
- Не назначать двум агентам запись в один и тот же файл одновременно.
- Главный Hermes — единственный редактор этой доски.
- После завершения каждой партии синхронизировать статусы с реальными commits/diffs и тестами.
- Задачи с неясным результатом после аварии помечать `UNKNOWN`, а не `DONE`.
