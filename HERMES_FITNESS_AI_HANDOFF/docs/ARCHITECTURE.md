# ARCHITECTURE.md — Telegram Fitness AI Platform

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** Design Phase (ARCH-001)  
**Audience:** Development team, Tech Lead, Integrators

---

## 1. System Overview

A closed, privacy-first fitness tracking platform accessible via Telegram Mini App and Bot. Owner + invited friends/communities. Single-machine deployment with encrypted media storage, deterministic nutrition calculations, and specialized AI modes through local OmniRoute integration.

**Key principle:** Measurements ≠ AI estimates. All sources clearly marked.

---

## 2. Network Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                     Telegram Clients                              │
│         (Mobile/Desktop with Telegram app installed)              │
└───────────────────────────┬──────────────────────────────────────┘
                            │
                 ┌──────────┴──────────┐
                 │                     │
         ┌───────▼────────┐    ┌──────▼──────────┐
         │ Telegram Bot   │    │ Mini App        │
         │ (Long Polling) │    │ (HTTPS)         │
         └───────┬────────┘    └──────┬──────────┘
                 │                    │
                 └────────┬───────────┘
                          │
        ┌─────────────────▼─────────────────┐
        │  HTTPS Tunnel / Reverse Proxy    │
        │  (Cloudflare / local domain)     │
        └─────────────────┬─────────────────┘
                          │
        ┌─────────────────▼─────────────────────────────────────┐
        │          Local FastAPI Backend                        │
        │  ┌──────────────────────────────────────────────────┐ │
        │  │ • Auth & Session Management (Telegram initData)   │ │
        │  │ • User, Profile & Goal Services                   │ │
        │  │ • Food Diary & Nutrition Service                  │ │
        │  │ • Progress & Statistics Service                   │ │
        │  │ • AI Orchestration (food vision, text parsing)    │ │
        │  │ • Notification Scheduler                          │ │
        │  │ • Media Service (encryption, storage)             │ │
        │  │ • Admin / Group Management                        │ │
        │  └──────────────────────────────────────────────────┘ │
        │                      │                                  │
        │          ┌───────────┼───────────┐                     │
        │          ▼           ▼           ▼                     │
        │    ┌─────────┐  ┌─────────┐  ┌─────────┐              │
        │    │PostgreSQL│  │  Redis  │  │  Media  │              │
        │    │   (DB)   │  │ (Queue) │  │ Storage │              │
        │    └─────────┘  └─────────┘  └─────────┘              │
        │                                (encrypted)              │
        └──────────────────────┬──────────────────────────────────┘
                               │
                 ┌─────────────▼──────────────┐
                 │ OmniRoute http://localhost │
                 │ :20128/v1 (Local, NO NET)  │
                 └─────────────┬──────────────┘
                               │
         ┌─────────────────────┴──────────────────┐
         │                                        │
    ┌────▼─────┐  ┌────────────┐  ┌────────────┐
    │Text Model│  │Vision Model│  │Audio Model │
    │(Text     │  │(Food Photo │  │(Transcribe)│
    │parsing,  │  │analysis)   │  │(optional)  │
    │coaching) │  └────────────┘  └────────────┘
    └──────────┘
```

### Network Properties

- **Bot ← Telegram:** Long polling (outbound only, no webhook port).
- **Mini App ← Telegram:** HTTPS from public tunnel/domain to backend.
- **Frontend ← Backend:** Same origin (`/api/v1`), CORS configured for Mini App.
- **Backend ← OmniRoute:** Localhost-only, never exposed to internet.
- **Media storage:** Outside web root, encrypted on disk.
- **Availability:** Depends on owner's PC. UI shows graceful degradation if offline.

---

## 3. Bounded Contexts & Layers

### 3.1 Bounded Contexts (DDD)

| Context | Responsibility | Key Entities | Outbound | Inbound |
|---------|---|---|---|---|
| **User & Auth** | Telegram verification, session lifecycle, role model | `users`, `profiles`, `user_settings`, `consents` | — | Telegram initData, Mini App session |
| **Access & Groups** | Invites, role-based access, data isolation | `groups`, `group_members`, `invites` | queries to User | Group admin actions |
| **Food & Nutrition** | Products, entries, nutrient calculations | `foods`, `food_nutrients`, `food_entries` | Product DB lookups | Add food, edit portions |
| **Progress & Stats** | Weight, measurements, aggregation, trends | `weight_entries`, `body_measurements`, stats views | Queries to Food | Log weight, fetch dashboard |
| **AI Orchestration** | Vision, text parsing, coaching, structured output | `ai_jobs`, `ai_interactions`, prompts | OmniRoute HTTP calls | User requests food analysis |
| **Notifications** | Reminders, delivery, timezone handling | `notification_preferences`, scheduled tasks | Telegram Bot | Settings changes |
| **Media** | Photo upload, encryption, storage, deletion | `media_objects`, encrypted filesystem | Crypto lib, file I/O | Upload photo for analysis |
| **Admin** | Health checks, model discovery, user/group management | System diagnostics, audit logs | OmniRoute diagnostics | Admin queries |

### 3.2 Layered Architecture (Backend)

```
┌─────────────────────────────────────────────────────────┐
│                    API Layer                             │
│  ┌────────────────────────────────────────────────────┐ │
│  │ • FastAPI endpoints: /api/v1/*                      │ │
│  │ • Pydantic request/response schemas                 │ │
│  │ • Auth middleware: Telegram + session validation    │ │
│  │ • CORS, rate limiting, error handling               │ │
│  └────────────────────────────────────────────────────┘ │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│                 Services Layer                           │
│  ┌──────────────────────────────────────────────────┐  │
│  │ • UserService (profile CRUD, goals)               │  │
│  │ • FoodService (entries, search, composition)      │  │
│  │ • NutritionService (calculation, deterministic)   │  │
│  │ • ProgressService (stats, aggregation)            │  │
│  │ • AIService (router, orchestration)               │  │
│  │ • NotificationService (scheduler, delivery)       │  │
│  │ • MediaService (upload, encrypt, delete)          │  │
│  │ • AccessService (authorization, isolation)        │  │
│  └──────────────────────────────────────────────────┘  │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│              Domain & Repository Layer                   │
│  ┌──────────────────────────────────────────────────┐  │
│  │ • Domain models & value objects                   │  │
│  │ • Business logic (constraints, calculations)      │  │
│  │ • SQLAlchemy repository interfaces                │  │
│  │ • Database schema & migrations (Alembic)          │  │
│  └──────────────────────────────────────────────────┘  │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│          Infrastructure Layer                            │
│  ┌──────────────────────────────────────────────────┐  │
│  │ • PostgreSQL async driver (asyncpg)               │  │
│  │ • Redis (queue, cache)                            │  │
│  │ • Encrypted file I/O                              │  │
│  │ • OmniRoute HTTP client                           │  │
│  │ • Logging, monitoring, secrets                    │  │
│  └──────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────┘
```

### 3.3 Code Organization

```
backend/
├── app/
│   ├── api/
│   │   ├── auth.py              # /api/v1/auth/*
│   │   ├── users.py             # /api/v1/me, /api/v1/settings/*
│   │   ├── food.py              # /api/v1/food/entries, /food/analyze-image
│   │   ├── nutrition.py         # /api/v1/foods/search, /api/v1/stats/*
│   │   ├── progress.py          # /api/v1/dashboard, /api/v1/weight, /weight
│   │   ├── groups.py            # /api/v1/groups, /api/v1/groups/invites
│   │   ├── privacy.py           # /api/v1/privacy/export, /privacy/delete-account
│   │   ├── health.py            # /api/v1/health/live, /health/ready
│   │   ├── dependencies.py       # Shared auth, session, DB session
│   │   └── schemas.py            # Request/response Pydantic models
│   │
│   ├── bot/
│   │   ├── handlers.py           # Command handlers (/start, /add, /weight, etc.)
│   │   ├── keyboards.py          # Inline buttons, keyboards
│   │   ├── middleware.py         # Telegram update logging, idempotency
│   │   └── runner.py             # Long polling startup
│   │
│   ├── domain/
│   │   ├── models.py             # User, Profile, FoodEntry, etc. (SQLAlchemy ORM)
│   │   ├── enums.py              # MealType, GoalType, NutrientSource, etc.
│   │   ├── value_objects.py      # Measurement, NutrientValue, etc.
│   │   └── exceptions.py          # DomainError, AccessDenied, NotFound
│   │
│   ├── services/
│   │   ├── user_service.py       # Profile, goals, settings CRUD
│   │   ├── food_service.py       # Food entries, search, retrieval
│   │   ├── nutrition_service.py  # Calculations, macro/micro aggregation
│   │   ├── progress_service.py   # Weight trends, dashboard stats
│   │   ├── ai_service.py         # Orchestration, model selection, retries
│   │   ├── notification_service.py # Scheduler, delivery logic
│   │   ├── media_service.py      # Upload, encryption, thumbnails, deletion
│   │   ├── access_service.py     # Authorization, group membership
│   │   └── group_service.py      # Group CRUD, member management
│   │
│   ├── repositories/
│   │   ├── user_repo.py
│   │   ├── food_repo.py
│   │   ├── food_entry_repo.py
│   │   ├── weight_entry_repo.py
│   │   ├── ai_job_repo.py
│   │   ├── group_repo.py
│   │   └── invite_repo.py
│   │
│   ├── ai/
│   │   ├── omniroute_client.py   # HTTP wrapper, auth, error handling
│   │   ├── model_discovery.py    # GET /v1/models, capability checks
│   │   ├── food_vision.py        # Vision mode (image → structured items)
│   │   ├── food_text_parser.py   # Text mode (string → items)
│   │   ├── nutrition_coach.py    # Coaching mode (diary → advice)
│   │   ├── progress_analyst.py   # Trend analysis
│   │   ├── validators.py          # JSON schema validation, Pydantic
│   │   ├── prompts/
│   │   │   ├── food_vision_v1.txt
│   │   │   ├── food_text_v1.txt
│   │   │   ├── coach_v1.txt
│   │   │   └── body_scan_v1.txt   # (Phase 2)
│   │   └── routes.py             # Route selection by complexity/type
│   │
│   ├── tasks/
│   │   ├── ai_processor.py       # Queue consumer, food analysis workflow
│   │   ├── notification_scheduler.py
│   │   └── health_checker.py     # Periodic OmniRoute diagnostics
│   │
│   ├── middleware.py              # CORS, rate limiting, request ID
│   ├── config.py                  # Settings from env
│   └── main.py                    # FastAPI app, startup/shutdown
│
├── tests/
│   ├── unit/
│   │   ├── test_nutrition.py      # Nutrient calculations
│   │   ├── test_telegram_auth.py  # initData signature
│   │   ├── test_access_control.py # User isolation
│   │   └── ...
│   ├── integration/
│   │   ├── test_food_analysis_e2e.py
│   │   ├── test_omniroute_mock.py
│   │   └── ...
│   └── fixtures/
│       ├── user_factory.py
│       ├── food_factory.py
│       └── omniroute_responses.py
│
├── migrations/
│   └── alembic/
│       ├── versions/
│       │   ├── 001_initial_schema.py
│       │   └── ...
│       └── env.py
│
├── requirements.txt
└── pyproject.toml

frontend/
├── src/
│   ├── pages/
│   │   ├── Home.tsx              # Dashboard, quick actions
│   │   ├── Food.tsx              # Diary, add food flow
│   │   ├── Progress.tsx          # Weight graphs, stats
│   │   ├── AI.tsx                # Coaching chat
│   │   └── Profile.tsx           # Settings, groups, deletion
│   │
│   ├── components/
│   │   ├── NutritionBar.tsx       # Calories/macros display
│   │   ├── FoodEntry.tsx          # Meal card
│   │   ├── Graph.tsx              # Weight/calorie trends
│   │   ├── LoadingState.tsx
│   │   ├── ErrorState.tsx
│   │   └── ...
│   │
│   ├── hooks/
│   │   ├── useFoodAnalysis.ts     # AI photo submission
│   │   ├── useAuth.ts             # Telegram initData
│   │   ├── useDashboard.ts        # Fetch aggregates
│   │   └── ...
│   │
│   ├── api/
│   │   ├── client.ts              # HTTPX setup, auth header
│   │   ├── food.ts                # /api/v1/food/* calls
│   │   ├── auth.ts                # /api/v1/auth/telegram
│   │   └── ...
│   │
│   ├── types/
│   │   ├── domain.ts              # User, FoodEntry, Goal, etc. (match backend Pydantic)
│   │   └── api.ts                 # Request/response types
│   │
│   ├── App.tsx
│   ├── main.tsx
│   └── theme.ts                   # Light/dark, Liquid Glass styling
│
├── tests/
│   ├── e2e/
│   │   ├── auth.spec.ts           # Telegram login, Mini App initData
│   │   ├── food_diary.spec.ts     # Add food, see it in dashboard
│   │   └── ...
│   └── unit/
│       └── ...
│
├── package.json
├── vite.config.ts
└── playwright.config.ts
```

---

## 4. Data Model

### Core Entities

**Users & Identity**
- `users(id PK, telegram_id UNIQUE, username, status, created_at)`
- `profiles(user_id FK, height_cm, dob, activity_level, weight_unit, volume_unit)`
- `goals(user_id FK, goal_type ENUM, target_weight, calorie_target, macro_targets, algorithm_version)`
- `user_settings(user_id FK, theme, locale, timezone, quiet_hours_start, quiet_hours_end, privacy_opts)`
- `consents(user_id FK, consent_type, version, granted_at, revoked_at, provider_disclosure)`

**Access & Groups**
- `groups(id PK, name, owner_id FK, status, created_at)`
- `group_members(group_id FK, user_id FK, role ENUM, joined_at, visibility_settings)`
- `invites(token_hash UNIQUE, group_id FK, role, expires_at, max_uses, uses_count, revoked_at)`

**Food & Nutrition**
- `foods(id PK, canonical_name, brand, barcode, source, source_id, source_country, created_at)`
- `food_nutrients(food_id FK, nutrient_code, amount_per_100g, unit, data_quality ENUM, source ENUM, created_at)`
  - `data_quality`: verified_database, label_ocr_confirmed, label_ocr_unconfirmed, ai_estimate, missing
- `food_entries(id PK, user_id FK, eaten_at TIMESTAMP, meal_type ENUM, portion_value, portion_unit, source_type ENUM, notes)`
- `food_entry_items(food_entry_id FK, food_id FK, portion_component, calculated_nutrients JSONB)`
- `recipes(id PK, user_id FK, name, serving_count, instructions, created_at)`
- `recipe_ingredients(recipe_id FK, food_id FK, amount, unit)`

**Progress & Health**
- `weight_entries(id PK, user_id FK, measured_at TIMESTAMP, weight_kg, source, notes)`
- `body_measurements(id PK, user_id FK, measured_at TIMESTAMP, waist_cm, neck_cm, hips_cm, notes)`
- `body_scans(id PK, user_id FK, created_at TIMESTAMP, mode ENUM, result_json, model_id, prompt_version, confidence, image_hash, status ENUM)` (Phase 2)

**Media & Storage**
- `media_objects(id PK, owner_id FK, storage_key, encrypted BOOL, mime_type, size_bytes, hash, retention_until, deleted_at)`
  - Maps to encrypted local `/data/media/` directory
  - Used for body scan photos, food photos for reference

**AI & Jobs**
- `ai_jobs(id PK, idempotency_key UNIQUE, user_id FK, task_type ENUM, status, model_id, model_route, attempts, input_hash, output_hash, error_code, created_at, started_at, completed_at)`
  - `task_type`: food_vision, food_text_parser, label_ocr, nutrition_coach, progress_analyst, body_scan_analyst
  - Tracks retries, latency, failures for diagnostics
- `ai_interactions(id PK, user_id FK, ai_mode, prompt_version, input_metadata_json, output_metadata_json, model_route, latency_ms, tokens_used, created_at)`
  - Does NOT store raw images or full text inputs (privacy-first logging)

**Notifications**
- `notification_preferences(id PK, user_id FK, notification_type ENUM, enabled BOOL, local_time, weekdays JSONB)`
- Scheduled tasks stored in Redis or separate `scheduled_jobs` table

**Admin & Audit**
- `audit_events(id PK, actor_id FK, action, entity_type, entity_id, metadata_json, created_at)`
- OmniRoute diagnostics: `health_checks(id PK, timestamp, endpoint_url, status_code, latency_ms, available_models_count, error_msg)`

### Key Constraints

- **Isolation:** Every query filtered by `user_id` or checked via AccessService.
- **Timestamps:** UTC in DB, user's `timezone` for display/scheduling.
- **Nutrient sources:** Always tagged with quality (avoid presenting estimate as measurement).
- **Media deletion:** Cascading soft delete with GDPR retention policy.
- **IDs:** UUID for scalability; Telegram ID indexed separately for fast lookup.

---

## 5. API Contract Summary

### Authentication & Session

```
POST /api/v1/auth/telegram
  Request: { initData: string }
  Response: { session_token: string, user_id: string, expires_in: int }
  
  • Verifies HMAC-SHA256 signature per Telegram official procedure
  • Rejects if auth_date > TTL_SECONDS
  • Creates session, returns short-lived JWT or opaque token
  • Idempotent if same client/device retries within grace period
```

### User & Profile

```
GET /api/v1/me
  Response: { id, telegram_id, username, profile: { height, dob, activity }, goals: {...} }

PATCH /api/v1/me/profile
  Request: { height_cm?, dob?, activity_level?, ... }
  Response: { profile: {...} }

GET /api/v1/settings/notifications
  Response: [ { type, enabled, local_time, weekdays } ]

PATCH /api/v1/settings/notifications
  Request: [ { type, enabled, local_time, weekdays } ]
  Response: [ { type, enabled, ... } ]
```

### Food & Diary

```
GET /api/v1/food/entries?from=YYYY-MM-DD&to=YYYY-MM-DD
  Response: [ { id, eaten_at, meal_type, items: [ { food_name, portion, nutrients } ] } ]

POST /api/v1/food/entries
  Request: { eaten_at, meal_type, items: [ { food_id, portion_value, portion_unit } ] }
  Response: { id, ... }

POST /api/v1/food/analyze-image
  Request: { image_data: base64 | url, consent_to_external_processing: bool }
  Response: { job_id: uuid }
  • Returns immediately, processing async

GET /api/v1/food/jobs/{job_id}
  Response: { status: "pending|processing|success|failed", result?: {...}, error?: {...} }
  • Result schema: { items: [ { candidate_name, estimated_portion_g, portion_range, confidence, questions } ] }

POST /api/v1/food/parse-text
  Request: { text: "овсянка 70г, молоко 200мл", confirm_portion: bool }
  Response: { items: [ { name, portion, source: "text_parser" } ] }

GET /api/v1/foods/search?q=...
  Response: [ { id, name, brand, barcode, nutrients_count, source } ]

POST /api/v1/foods/custom
  Request: { name, nutrients: [ { code, amount_per_100g, unit } ] }
  Response: { id, ... }
```

### Progress & Statistics

```
GET /api/v1/dashboard?date=YYYY-MM-DD
  Response: {
    date,
    calories: { target, logged, remaining },
    macros: { protein: {...}, fat: {...}, carbs: {...} },
    water_ml: 2000,
    weight_kg?: 75.5,
    meals: [ { meal_type, entries: [...] } ],
    ai_insight?: { text, confidence, sources: [...] }
  }

POST /api/v1/water
  Request: { volume_ml: 250 }
  Response: { logged_at, total_ml_today }

POST /api/v1/weight
  Request: { weight_kg, measured_at?: timestamp }
  Response: { id, logged_at, change_vs_last }

GET /api/v1/stats/summary?period=week|month|all
  Response: {
    period,
    avg_calories, avg_macros, avg_weight,
    weight_trend: { start, end, change_kg, samples: [...] },
    adherence_pct: 85,
    notable_changes: [...]
  }
```

### Groups & Invites

```
POST /api/v1/groups/invites
  Request: { group_id, role: "Member|Admin", expires_in_days: 7, max_uses: 5 }
  Response: { invite_token, expires_at, max_uses }

POST /api/v1/groups/join
  Request: { invite_token }
  Response: { group_id, role, member_count }

GET /api/v1/groups
  Response: [ { id, name, member_count, your_role, shared_data_opts: {...} } ]
```

### Privacy & Export

```
POST /api/v1/privacy/export
  Request: { include_photos: bool, include_ai_logs: bool }
  Response: { job_id, estimated_size_mb, expires_in_hours }

GET /api/v1/privacy/export/{job_id}
  Response: { status, download_url? }

POST /api/v1/privacy/delete-account
  Request: { confirm_code, reason?: string }
  Response: { status: "scheduled", deletion_in_hours: 48 }
```

### Health & Admin

```
GET /api/v1/health/live
  Response: { status: "ok" }

GET /api/v1/health/ready
  Response: {
    status: "ready|degraded",
    checks: {
      database: { ok, latency_ms },
      redis: { ok, latency_ms },
      omniroute: { ok, available_models: N, latency_ms },
      telegram: { ok? }
    }
  }
```

---

## 6. AI Orchestration

### Mode Selection

Each AI task routes to a specialized mode + model based on input type and complexity:

| Task | Mode | Input | Model Capability | Output Schema |
|------|------|-------|---|---|
| Photo of food | FoodVision | Image (base64) | Vision, JSON | `{ items: [ { name, portion_g, confidence, questions } ] }` |
| Textual input | FoodTextParser | Text + optional context | Text, JSON | `{ items: [ { name, portion, unit } ], ambiguities: [...] }` |
| Label OCR | LabelOCRParser | Image of nutrition table | Vision, JSON | `{ nutrients: { code: amount_per_unit, ... }, detected_fields: [...] }` |
| Coaching | NutritionCoach | User diary + profile | Text, context-aware | `{ advice, reasoning, sources: [...] }` |
| Trend analysis | ProgressAnalyst | Weight/calorie history | Text, reasoning | `{ pattern, outlook, suggestions }` |

### Workflow: Food Photo

1. **User submits photo** → `POST /api/v1/food/analyze-image`
   - Backend validates image (size, format, EXIF removal)
   - Stores encrypted copy, generates thumbnail
   - Creates `ai_job(status=pending, task_type=food_vision)`

2. **Background processor picks up job** → ARQ queue
   - Calls `OmniRouteClient.chat_completions(model_id, prompt=FoodVision_v1, image_input=...)`
   - Receives JSON: `{ items: [ { candidate_name, estimated_portion_g, ... } ] }`
   - Validates JSON against Pydantic schema; retries if malformed

3. **Backend enriches** → `NutritionService`
   - For each candidate, search `foods` table by `canonical_name + brand`
   - If found, fetch `food_nutrients` per 100g
   - Calculate totals for user's chosen portion
   - Build confirmation UI payload

4. **User confirms** → `POST /api/v1/food/entries` (idempotent via `food_analysis_job_id`)
   - System creates `food_entry`, `food_entry_items`, updates daily aggregates

5. **Dashboard reflects change** immediately (optimistic + server state sync)

### Deterministic Calculation

```
nutrient_amount = nutrient_per_100g * portion_g / 100
  or
nutrient_amount = nutrient_per_portion * portion_count

daily_total = SUM(all_entries[nutrient_code])

no nutrition values are generated by LLM for final record
```

### Prompt Management

- All prompts stored in `backend/app/ai/prompts/` as `.txt` or `.md` files
- Versioned: `food_vision_v1.txt`, `food_vision_v2.txt`, etc.
- Not embedded in code
- When model/prompt changes, increment version
- `ai_interactions` table logs prompt_version for auditability

---

## 7. Security & Privacy

### Authentication

- **Telegram initData**: HMAC-SHA256 signature verification per [Telegram official](https://core.telegram.org/bots/webapps#validating-data-received-from-the-web-app)
- **Session TTL**: 15 minutes; refresh tokens issued for Mini App persistence
- **Bot token**: Stored in env secret, never logged or exposed
- **API key (OmniRoute)**: Stored in env, only backend has access

### Authorization

- **User isolation**: Every endpoint filters by current session's `user_id`
- **Group roles**: RBAC check in `AccessService` before exposing shared data
- **Media access**: Signed/time-limited URLs or backend proxy + ownership check

### Media Storage

- **Encryption**: AES-256-GCM, unique nonce per object
- **Location**: `/data/media/` outside web root; never served directly by web server
- **Deletion**: Soft delete with GDPR-compliant retention (default 365 days)
- **EXIF removal**: Done immediately on upload; original metadata discarded
- **AI processing**: Only normalized, minimal-resolution copy sent to OmniRoute

### Secrets Management

```env
# .env (NOT in Git)
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/fitness_ai
REDIS_URL=redis://localhost:6379/0
TELEGRAM_BOT_TOKEN=...
TELEGRAM_OWNER_IDS=123456789
OMNIROUTE_BASE_URL=http://localhost:20128/v1
OMNIROUTE_API_KEY=...
MEDIA_ENCRYPTION_KEY=... (32 bytes random)
SESSION_SECRET=... (random)
LOG_LEVEL=INFO
```

- `.env.example`: Placeholders only
- Rotation: Store new key, decrypt old objects, re-encrypt; old key kept for grace period

### Privacy & GDPR

- **Data collection consent**: Explicit, versioned in `consents` table
- **Photo body scan consent**: Separate, explicit, mentions external AI processing
- **Deletion**: User-initiated `/api/v1/privacy/delete-account` → cascading soft delete
- **Export**: User-initiated `/api/v1/privacy/export` → generates encrypted archive
- **Logging**: No images, no full prompts, no personal data in logs (only user_id, model_id, timestamps)
- **Retention**: Media files kept per policy; logs rotated/pruned; backups encrypted separately

---

## 8. Deployment & Infrastructure

### Local Stack (MVP)

```bash
# Services
- PostgreSQL (Docker Compose or native)
- Redis (Docker Compose or native)
- FastAPI backend (Python venv or native)
- React Mini App (dev server or built static assets)
- Telegram Bot (aiogram, long polling, runs in backend)

# HTTPS access
- Cloudflare Quick Tunnel (developer, temporary)
  or
- Caddy reverse proxy + local domain

# File storage
- Encrypted local directory `/data/media/`
```

### Docker Compose Layout

```yaml
version: '3.8'
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: fitness_ai
      POSTGRES_USER: app
      POSTGRES_PASSWORD: ...
    volumes:
      - postgres_data:/var/lib/postgresql/data
    
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    
  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql+asyncpg://app:...@postgres:5432/fitness_ai
      REDIS_URL: redis://redis:6379/0
      OMNIROUTE_BASE_URL: http://host.docker.internal:20128/v1
      ...
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
    volumes:
      - ./backend/data/media:/app/data/media
  
  # Mini App served by backend as static files OR separate nginx
  
volumes:
  postgres_data:
  redis_data:
```

### Windows Deployment

- Backend can run natively (Python 3.12+) or in WSL2 Docker
- OmniRoute: Native Windows or Docker Desktop
- Database/Redis: Docker Desktop or Windows Service
- HTTPS tunnel: Cloudflare CLI or Caddy on Windows

---

## 9. Observability & Diagnostics

### Logging

- **Format**: JSON structured logs with request_id / correlation_id
- **Fields**: timestamp, level, module, action, user_id, model_id, latency, error_code
- **Redaction**: No tokens, images (base64), passwords, full initData, raw prompts
- **Rotation**: Daily, 30-day retention for logs

### Metrics

- **Queue depth**: Active AI jobs, pending tasks
- **API latency**: p50/p95 by endpoint
- **OmniRoute**: Availability, model uptime, error rate by route
- **Database**: Query latency, connection pool, slow queries
- **Bot**: Message rate, command distribution, failures

### Health Checks

```python
# /api/v1/health/ready periodically calls:
- SELECT 1 FROM users LIMIT 1  # PostgreSQL
- PING on Redis
- GET /v1/models with OmniRoute (non-secret diagnostic)
- Telegram Bot polling loop status

# Returns degraded if any check fails (without exposing secrets)
```

### Admin Dashboard

- Backend CLI command or private `/api/v1/admin/status` endpoint
- Shows: DB size, media storage usage, OmniRoute model list (cached), queue status
- Never exposed to internet; local only or via SSH tunnel

---

## 10. Testing Strategy

### Unit Tests

- Nutrient calculation logic (portion conversion, macro/micro aggregation)
- Telegram initData signature validation
- Access control rules (user isolation, group membership)
- Pydantic schema validation
- Encryption/decryption round-trip

### Integration Tests

- PostgreSQL ↔ SQLAlchemy ORM
- Redis queue → task processor
- OmniRoute mock (not real API for security)
- Food analysis workflow end-to-end (image → job → confirmation → entry)
- Notification scheduling + delivery

### E2E Tests (Playwright)

- Telegram Mini App initData → session
- Dashboard load with real user data
- Add food manually
- Add food via photo + AI confirmation
- Weight tracking
- Delete account (verify cascade)

### Security Tests

- Unauthorized requests rejected (missing/invalid session)
- User A cannot see user B's data
- Media access via URL only with valid signature
- Invite token validation (expiration, one-time use)
- EXIF removal verified on upload

---

## 11. Known Limitations (MVP)

- Body Scan AI: Phase 2 (not in MVP; placeholder schema only)
- Workout tracking: Phase 3 (not in MVP)
- Social challenges: Phase 4 (not in MVP)
- Apple Health / Health Connect: Out of scope for MVP
- Multiple backend instances: Single-machine only; no horizontal scaling
- Telegram webhooks: MVP uses long polling (simpler, no exposed port)
- Barcode / QR scanning: Optional Phase 1.1
- Voice message transcription: Optional Phase 1.1 (audio parsing route optional)

---

## 12. References & External Integrations

- **Telegram Bot API**: https://core.telegram.org/bots/api
- **Telegram Mini Apps**: https://core.telegram.org/bots/webapps
- **OmniRoute API**: http://localhost:20128/v1 (discover models dynamically)
- **FastAPI**: https://fastapi.tiangolo.com/
- **SQLAlchemy 2**: https://docs.sqlalchemy.org/
- **aiogram 3**: https://docs.aiogram.dev/
- **Playwright**: https://playwright.dev/

---

**End of ARCHITECTURE.md**
