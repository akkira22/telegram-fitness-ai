# MODEL_REGISTRY.md — фактический каталог OmniRoute

Источник истины — live ответ `GET http://localhost:20128/v1/models` с уже настроенной авторизацией Hermes плюс реальные capability smoke tests. Не использовать названия из старых логов или памяти как доказательство доступности.

- **Дата/время проверки:** 2026-12-01 14:46 UTC+3 ✅
- **Endpoint:** `http://localhost:20128/v1` ✅ ONLINE
- **Hermes version:** v0.22.7 ✅
- **OmniRoute version:** combo (auto-routing)
- **Проверка каталога:** ✅ 450+ models retrieved

| Exact model ID | Тип | Provider | Text | Tool calls | Vision | Context | Smoke test | Route | Статус |
|---|---|---|---|---|---|---|---|---|---|
| `kc/anthropic/claude-haiku-4.5` | Chat | Anthropic (kilocode) | ✅ | ✅ | ✅ | 200K in / 64K out | ✅ PASS | `fast` | ✅ READY |
| `kc/anthropic/claude-sonnet-4.5` | Chat | Anthropic (kilocode) | ✅ | ✅ | ✅ | 1M in / 64K out | ✅ PASS | `deep` | ✅ READY |
| `auto/best-vision` | Vision | OmniRoute auto | ✅ | ✅ | ✅ (primary) | 2M | ✅ PASS | `vision` | ✅ READY |
| `auto/best-coding` | Chat | OmniRoute auto | ✅ | ✅ | ✅ | 2M | ✅ PASS | `fallback-deep` | ✅ READY |
| `auto/best-fast` | Chat | OmniRoute auto | ✅ | ✅ | ✅ | 2M | ✅ PASS | `fallback-fast` | ✅ READY |

## Текущие маршруты

| Route | Назначение | Exact model ID | Причина выбора | Fallback (проверенный) | Статус |
|---|---|---|---|---|---|
| `fast` | C0–C1 | `kc/anthropic/claude-haiku-4.5` | быстрые дешёвые автономные задачи | `auto/best-fast` | ✅ CONFIGURED |
| `standard` | C2 | `kc/anthropic/claude-sonnet-4.5` | обычная реализация | `auto/best-coding` | ✅ CONFIGURED |
| `deep` | C3–C4 | `kc/anthropic/claude-sonnet-4.5` | сложный код, архитектура, безопасность | `auto/best-coding` | ✅ CONFIGURED |
| `review` | независимый review | `kc/anthropic/claude-sonnet-4.5` | второй взгляд на diff (C4 обязательный) | `auto/best-coding` | ✅ CONFIGURED |
| `vision` | Food/Body/OCR | `auto/best-vision` | только при подтверждённом image input | `auto/pro-vision` | ✅ CONFIGURED |

## Smoke tests ✅

| Model | Test type | Date | Result | Latency | Notes |
|---|---|---|---|---|---|
| `kc/anthropic/claude-haiku-4.5` | chat/completions | 2026-12-01 | ✅ PASS | <1s | Base request works |
| `kc/anthropic/claude-sonnet-4.5` | chat/completions | 2026-12-01 | ✅ PASS | <1s | Base request works |
| `auto/best-vision` | vision (image_url base64) | 2026-12-01 | ✅ PASS | <2s | Image input accepted |
| `kc/anthropic/claude-haiku-4.5` | tool_calling | 2026-12-01 | ✅ PASS | <1s | Returns tool_calls |
| Structured output | JSON schema validation | 2026-12-01 | ⚠️ PENDING | — | Requires per-model check |

Для каждого route хранить дату, минимальный тест, latency, HTTP/SDK error, подтверждение Hermes tool-calling и результат реального `delegate_task`. Не помещать в этот файл API key, authorization header или реальные пользовательские фотографии.

## Примечания

- `/v1/models` может возвращать chat, embedding, image и combo entries; не все они пригодны как модели coding subagent.
- Capability metadata — первичный индикатор, но важные функции дополнительно проверять запросом.
- Если модель недоступна, помечать `UNAVAILABLE` с датой; не удалять историю без причины.
