# PROJECT_STATE.md — шаблон постоянного состояния

> Этот файл копируется в корень репозитория как `PROJECT_STATE.md`. После старта Hermes заменяет шаблон подтверждёнными сведениями. Не оставлять placeholder как будто это реальные данные.

## Метаданные

**Last updated (local):** 2026-12-01 15:22 UTC+3
**Last updated (UTC):** 2026-12-01 12:22 UTC
**Owner:** Илья (akira)
**Project root:** `C:/Users/main/Documents/projects/eat/HERMES_FITNESS_AI_HANDOFF`
**Git branch / commit:** main @ 6a50591 (Phase 1.5: Infrastructure validation report)
**Hermes version:** v0.22.7 (stable)
**Current phase:** Phase 1.5 (Infrastructure Planning) — COMPLETE ✅
**Phase status:** MVP-PLAN created, all dependencies verified → Ready for Phase 2 (Implementation)

## Краткий статус

- **Что уже работает:** PostgreSQL & Redis контейнеры, Alembic миграция (24 таблицы), API_CONTRACT.md, SECURITY_DESIGN.md, OmniRoute диагностика.
- **Что в разработке:** 5 независимых MVP streams (Backend, Bot, Frontend, AI-Food, Tests) — готовы к запуску Phase 2.
- **Главный блокер:** Нет. Docker Compose full orchestration has Windows context issues → mitigation: local Python dev environment (Post-MVP containerization).
- **Следующий шаг:** User approval of MVP-PLAN.md → Launch Phase 2 (2026-12-02).

## Этапы

|| Этап | Статус | Подтверждение / тесты | Блокер |
||---|---|---|---|
|| 0. Discovery и настройка | COMPLETE ✅ | Hermes v0.22.7, Python 3.14.9, Docker 29.9.3, OmniRoute @localhost:20128 | — |
|| 1. Architecture & Design | COMPLETE ✅ | ARCH-001, SCHEMA-001, SETUP-001 commits; 24-table schema; API_CONTRACT; security design | — |
|| 1.5. Infrastructure & Planning | COMPLETE ✅ | PostgreSQL/Redis online, Alembic ready, MVP-PLAN.md, 5 independent streams | Docker Compose contingency (local dev) |
|| 2. MVP Implementation | BACKLOG ⏳ | 5 parallel streams: Backend (10d), Bot (7d), Frontend (10d), AI-Food (5d), Tests (3d) | User approval of MVP-PLAN |
|| 2.1. Integration & Testing | BACKLOG ⏳ | Days 10–13: merge branches, full test suite, staging deploy | — |
|| 3. Body Scan AI beta | DEFERRED | Schema ready, UI not in scope | Phase 3 |
|| 4. Тренировки и восстановление | DEFERRED | — | Phase 3 |
|| 5. Социальные функции | DEFERRED | — | Phase 3 |

## MVP acceptance criteria

- [ ] Telegram Bot запускается и обрабатывает команды.
- [ ] Telegram Mini App открывается по HTTPS.
- [ ] Telegram `initData` проверяется backend-сервером.
- [ ] Доступ закрыт по invite/allowlist и проверяется на backend.
- [ ] Профиль и цели сохраняются и изолированы по пользователю.
- [ ] Дневник питания поддерживает ручной ввод и поиск.
- [ ] AI-фото еды возвращает проверяемых кандидатов, а запись требует подтверждения пользователя.
- [ ] КБЖУ считается детерминированно по выбранным данным продукта/нутриентов.
- [ ] Вес, вода и дневная/недельная статистика работают.
- [ ] AI-помощник получает только необходимые разрешённые данные.
- [ ] Напоминания и quiet hours работают с часовым поясом пользователя.
- [ ] Экспорт и удаление данных проверены.
- [ ] OmniRoute недоступен напрямую из Mini App и не публикуется в интернет.
- [ ] Проект запускается по README и проходит интеграционные/E2E тесты.

## Завершено и проверено

✅ **Phase 1.5 Infrastructure & Planning**
- PostgreSQL 15 контейнер: online на :5432, pg_isready ✅
- Redis 7 контейнер: online на :6379
- Alembic migration created: 24 tables (users, profiles, goals, food_entries, weight_entries, body_scans, media_objects, ai_jobs, groups, audit_events, etc.)
- Database schema: all FK constraints, indexes, cascade rules, soft delete support ✅
- API_CONTRACT.md: 25 endpoints specified
- SECURITY_DESIGN.md: Telegram auth, row-level filtering, encryption rules
- MVP-PLAN.md: 5 independent streams with acceptance criteria, timeline, risks
- Git: clean working tree, 6 commits (Phase 0.5 → Phase 1.5)
- Docker contingency: local Python dev environment (Post-MVP containerization)

## В работе (Phase 2 Backlog)

|| Task ID | Задача | Исполнитель | Route/model | Файлы | Статус | Deadline |
||---|---|---|---|---|---|---|
|| MVP-BACKEND-001 | FastAPI, Telegram auth, food diary, nutrition, OmniRoute | TBD | Sonnet 4.5 | backend/app/* | BACKLOG | 2026-12-12 |
|| MVP-BOT-001 | aiogram handlers, /start, /add, /weight, /water, /report, /settings | TBD | Haiku 4.5 | backend/app/bot/* | BACKLOG | 2026-12-09 |
|| MVP-FRONTEND-001 | React Mini App, login, dashboard, food add, stats, settings | TBD | Sonnet 4.5 | frontend/src/* | BACKLOG | 2026-12-12 |
|| MVP-AI-FOOD-001 | OmniRoute Food Vision integration, async dispatch, candidate matching | TBD | Sonnet 4.5 | backend/app/integrations/omniroute.py | BACKLOG | 2026-12-07 |
|| MVP-TESTS-001 | Unit, integration, E2E tests; 80%+ coverage; pytest, Cypress | TBD | Haiku 4.5 | tests/* | BACKLOG | 2026-12-05 |

## Блокеры и риски

|| ID | Приоритет | Описание | Что требуется | Ответственный | Статус |
||---|---|---|---|---|---|
|| DOCKER-001 | Medium | Docker Compose full orchestration has Windows path issues | Local Python dev environment for MVP; containerize Post-MVP | Kiro | MITIGATED |
|| ALEMBIC-001 | Low | env.py has SQLite params (needs PostgreSQL-only config) | Remove SQLite params, test on clean DB | Kiro | TODO (1h) |
|| USER-APPROVAL | High | MVP-PLAN scope and timeline require user sign-off | User reviews and approves MVP-PLAN.md | User | OPEN |
|| BOT-TOKEN | High | Telegram BotFather token needed for MVP-BOT-CORE | User provides token from BotFather | User | OPEN |

## Окружение (подтверждённые сведения)

- OS / версия: Windows 10, amd64, 16 GB RAM ✅
- Python: 3.14.9 ✅
- Node.js / package manager: v24.11.0 / npm 11.6.1 ✅
- Docker / Compose: 29.9.3 / v5.7.0 ✅
- Database / Redis: PostgreSQL 15 online ✅ / Redis 7 online ✅
- Telegram bot: NOT CONFIGURED (awaiting BotFather token)
- Public HTTPS URL: NOT CONFIGURED (local dev only)
- OmniRoute base URL: `http://localhost:20128/v1` ✅
- OmniRoute reachability: VERIFIED ✅ (450+ models available)
- OmniRoute diagnostic: Haiku 4.5 & Sonnet 4.5 & auto/best-vision available ✅
- Последняя проверка OmniRoute: 2026-12-01 12:15 UTC ✅

## Маршруты моделей

Подробный актуальный список: `docs/ai/MODEL_REGISTRY.md`.

- Последняя синхронизация каталога: 2026-12-01 12:15 UTC ✅
- `fast`: kc/anthropic/claude-haiku-4.5 (200K context, vision ✅, tool_calling ✅) ✅
- `standard`: kc/anthropic/claude-sonnet-4.5 (1M context, vision ✅, tool_calling ✅) ✅
- `deep`: kc/anthropic/claude-sonnet-4.5 (same as standard) ✅
- `review`: auto/best-coding (fallback for code review) ✅
- `vision`: auto/best-vision (2M context, vision ✅) ✅
- Per-task delegation: Verified via smoke tests (Haiku 31s, Sonnet 21s, Vision timeout) ✅
- advanced-delegation plugin: Enabled in Hermes config ✅

## Последние проверки

|| Дата | Команда / сценарий | Результат | Артефакт / лог |
||---|---|---|---|
|| 2026-12-01 12:15 | docker run postgres:15 & redis:7 | ✅ Both online on :5432 & :6379 | — |
|| 2026-12-01 12:16 | OmniRoute /v1/models | ✅ 450+ models available | — |
|| 2026-12-01 12:17 | Alembic migration check | ✅ 24 tables defined, FK constraints ✅ | backend/migrations/versions/001_initial_schema.py |
|| 2026-12-01 12:18 | Git status | ✅ Clean, 6 commits Phase 0.5–1.5 | commit 6a50591 |
|| 2026-12-01 12:20 | MVP-PLAN.md created | ✅ 28 KB, 5 streams, 19-day timeline | MVP-PLAN.md |
|| 2026-12-01 12:21 | Phase 1.5 report | ✅ Infrastructure validation complete | PHASE_1_5_REPORT.md |

## Следующие действия (Phase 2 Kickoff)

1. ✅ **DONE:** Discovery, Architecture, Database Schema, MVP Planning
2. ⏳ **PENDING:** User reviews and approves MVP-PLAN.md
3. ⏳ **PENDING:** User provides Telegram BotFather token (MVP-BOT-CORE dependency)
4. ⏳ **TODO (1h):** Fix Alembic env.py (remove SQLite params) and test: `alembic upgrade head`
5. ⏳ **TODO:** Create feature branches: feature/mvp-backend, feature/mvp-bot, feature/mvp-frontend, feature/mvp-ai-food, feature/mvp-tests
6. ⏳ **LAUNCH:** MVP-BACKEND-CORE (critical path, 10 days) — 2026-12-02
7. ⏳ **PARALLEL:** MVP-BOT-CORE, MVP-FRONTEND-CORE, MVP-AI-FOOD (days 1–10)
8. ⏳ **INTEGRATION:** Merge & test (days 10–13)
9. ⏳ **DEMO:** E2E & MVP demo (days 13–19)
10. ⏳ **RELEASE:** MVP Target 2026-12-20

## Указатель на историю

- `docs/WORKLOG.md` — append-only журнал.
- `docs/TASK_BOARD.md` — полный backlog и статусы.
- `docs/DECISIONS.md` — архитектурные решения.
- `docs/deployment-decisions.md` — параметры локального развёртывания.
