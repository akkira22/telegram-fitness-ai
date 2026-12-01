# ROUTING_POLICY.md — маршрутизация субагентов

## Принцип

Использовать per-task маршрутизацию только если она реально включена и проверена. В обычном default backend `delegate_task` может использовать один общий model/provider для всех детей; не передавать выдуманный параметр `model` в каждую задачу.

## Уровни сложности

| Уровень | Тип работы | Model ID | Context size |
|---|---|---|---|
| C0 | Механика, извлечение данных, шаблоны | `kc/anthropic/claude-haiku-4.5` | 200K |
| C1 | Небольшая изолированная правка/тест/документация | `kc/anthropic/claude-haiku-4.5` | 200K |
| C2 | Обычная функция, один bounded context | `kc/anthropic/claude-sonnet-4.5` при сложности; иначе Haiku | 1M / 200K |
| C3 | Межмодульная логика, сложный debugging, AI flow | `kc/anthropic/claude-sonnet-4.5` | 1M |
| C4 | Auth, privacy, encryption, deletion, security | `kc/anthropic/claude-sonnet-4.5` x2 (double review) | 1M |

## Предпочтительные модели (Discovery 2026-12-01)

- **Haiku 4.5** (`kc/anthropic/claude-haiku-4.5`): основной fast worker для C0–C1 и простого C2.
  - Context: 200K input, 64K output
  - Capabilities: tool_calling ✅, vision ✅
  - Fallback: `auto/best-fast`

- **Sonnet 4.5** (`kc/anthropic/claude-sonnet-4.5`): сложный код, интеграции, архитектура, security и независимый review.
  - Context: 1M input, 64K output
  - Capabilities: tool_calling ✅, vision ✅
  - Fallback: `auto/best-coding`

- **Vision** (`auto/best-vision`): отдельная модель только при проверенном image input (Food Vision, Body Scan, OCR).
  - Context: 2M input
  - Capabilities: vision ✅ (primary), tool_calling ✅
  - Fallback: `auto/pro-vision`

Exact model IDs взяты из `MODEL_REGISTRY.md` и проверены smoke tests. Fallback модели готовы к использованию.

## Ограничения

- Не посылать секреты и реальные персональные данные в контекст субагента без необходимости.
- Fallback должен сохранять требуемые capabilities.
- Любой fallback и фактический route заносить в журнал.
- Повторные 429/502 — снизить concurrency и диагностировать OmniRoute.
- Не использовать vision модели для кодинга только потому, что они принимают изображения, и наоборот.
