# PROJECT_STATE.md — шаблон постоянного состояния

> Этот файл копируется в корень репозитория как `PROJECT_STATE.md`. После старта Hermes заменяет шаблон подтверждёнными сведениями. Не оставлять placeholder как будто это реальные данные.

## Метаданные

**Last updated (local):** 2026-12-01 15:09 UTC+3
**Last updated (UTC):** 2026-12-01 12:09 UTC
**Owner:** Илья (akira)
**Project root:** `C:/Users/main/Documents/projects/eat/HERMES_FITNESS_AI_HANDOFF`
**Git branch / commit:** main @ (pending: ARCH-001 Review commit)
**Hermes version:** v0.22.7 (stable)
**Current phase:** Phase 1 (Architecture) — REVIEW & GAP RESOLUTION ✅
**Phase status:** ARCH-001 APPROVED with contingencies → Ready for SCHEMA-001 & SETUP-001

## Краткий статус

- **Что уже работает:** ещё не проверено.
- **Что в разработке:** нет подтверждённых задач.
- **Главный блокер:** необходимо провести Discovery.
- **Следующий шаг:** проверить workspace, Hermes, OmniRoute и создать доску задач.

## Этапы

| Этап | Статус | Подтверждение / тесты | Блокер |
|---|---|---|---|
| 0. Discovery и настройка | NOT_STARTED | — | — |
| 1. MVP | NOT_STARTED | — | — |
| 1.1. Расширенный ввод питания | NOT_STARTED | — | — |
| 2. Body Scan AI beta | NOT_STARTED | — | — |
| 3. Тренировки и восстановление | NOT_STARTED | — | — |
| 4. Социальные функции | NOT_STARTED | — | — |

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

Пока нет подтверждённых пунктов. Добавлять сюда только интегрированные и протестированные функции со ссылками на тесты.

## В работе

| Task ID | Задача | Исполнитель | Route/model | Файлы | Статус | Ожидаемый результат |
|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — |

## Блокеры и риски

| ID | Приоритет | Описание | Что требуется | Ответственный | Статус |
|---|---|---|---|---|---|
| — | — | Discovery ещё не проведён | Проверить фактическое окружение | Hermes | OPEN |

## Окружение (только подтверждённые сведения)

- OS / версия: NOT DISCOVERED
- Python: NOT DISCOVERED
- Node.js / package manager: NOT DISCOVERED
- Docker / Compose: NOT DISCOVERED
- Database / Redis: NOT DISCOVERED
- Telegram bot: NOT CONFIGURED / NOT VERIFIED
- Public HTTPS URL: NOT CONFIGURED
- OmniRoute base URL: `http://localhost:20128/v1`
- OmniRoute reachability: NOT VERIFIED
- Последняя проверка OmniRoute: NOT RUN

## Маршруты моделей

Подробный актуальный список: `docs/ai/MODEL_REGISTRY.md`.

- Последняя синхронизация каталога: NOT RUN
- `fast`: NOT CONFIGURED
- `standard`: NOT CONFIGURED
- `deep`: NOT CONFIGURED
- `review`: NOT CONFIGURED
- `vision`: NOT CONFIGURED
- Per-task delegation: NOT VERIFIED

## Последние проверки

| Дата | Команда / сценарий | Результат | Артефакт / лог |
|---|---|---|---|
| — | — | NOT RUN | — |

## Следующие 3–7 действий

1. Провести Discovery и не менять секреты/настройки доступа.
2. Проверить подключение OmniRoute и получить точные model ID.
3. Проверить `advanced-delegation` и безопасную per-task маршрутизацию.
4. Сформировать `TASK_BOARD.md` с dependencies и acceptance criteria.
5. Начать реализацию только после фиксации архитектурных решений.

## Указатель на историю

- `docs/WORKLOG.md` — append-only журнал.
- `docs/TASK_BOARD.md` — полный backlog и статусы.
- `docs/DECISIONS.md` — архитектурные решения.
- `docs/deployment-decisions.md` — параметры локального развёртывания.
