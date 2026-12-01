# Hermes handoff package — AI Fitness Telegram

Пакет для передачи Hermes Agent. Главный документ — `TECHNICAL_SPEC_TELEGRAM_FITNESS_AI.md`; DOCX — удобная версия для чтения, Markdown — рабочая версия для агента.

## Состав

- `TECHNICAL_SPEC_TELEGRAM_FITNESS_AI.md` — полная спецификация продукта и автономной разработки.
- `TECHNICAL_SPEC_TELEGRAM_FITNESS_AI.docx` — та же спецификация в Word.
- `HERMES_START_HERE.md` — порядок передачи проекта и готовое стартовое сообщение Hermes.
- `PROJECT_STATE.md` — начальный шаблон постоянного статуса проекта; Hermes должен обновить его после Discovery.
- `.hermes.md` — короткие постоянные правила, которые должны наследовать субагенты.
- `docs/TASK_BOARD.md` — первичная доска задач.
- `docs/WORKLOG.md` — шаблон append-only журнала работ.
- `docs/DECISIONS.md` — журнал архитектурных решений.
- `docs/ai/MODEL_REGISTRY.md` — шаблон живого реестра моделей OmniRoute.
- `docs/ai/ROUTING_POLICY.md` — стартовая политика маршрутизации моделей по сложности.

## Как использовать

1. Распаковать пакет в корень нового проекта или перенести его содержимое в существующий репозиторий, не перезаписывая уже существующие файлы.
2. Открыть Hermes из корня проекта.
3. Передать Hermes инструкцию из `HERMES_START_HERE.md`.
4. Дать Hermes завершить Discovery: проверить локальный OmniRoute, точные model ID, возможности моделей, версию Hermes и доступность per-task delegation.
5. Убедиться, что он обновил `PROJECT_STATE.md`, `TASK_BOARD.md`, `WORKLOG.md` и `MODEL_REGISTRY.md` реальными данными.

## Важные ограничения

- `http://localhost:20128/v1` должен оставаться доступным только из локального backend/Hermes, не из Telegram Mini App и не из публичного интернета.
- В шаблонах намеренно нет реальных токенов, API keys, model IDs или домена. Они определяются на машине владельца.
- Не считать задачу завершённой только по отчёту субагента; главный агент обязан проверить diff и тесты.
- Не считать процент готовности по субъективному впечатлению: прогресс должен вытекать из проверенных acceptance criteria.
