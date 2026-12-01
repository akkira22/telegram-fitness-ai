# MVP-PLAN.md — Telegram Fitness AI MVP Decomposition

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** Phase 1.5 (Planning before Phase 2 Implementation)  
**Target MVP Release:** 2026-12-20 (19 days from now)

---

## Overview

MVP (Minimal Viable Product) разбит на **5 независимых bounded streams**, каждый с собственным ownership, зависимостями и Definition of Done. Streams могут выполняться параллельно после завершения shared dependencies (SCHEMA-001, SETUP-001 ✅).

| Stream | Status | Complexity | Model | Route | Owner | Days |
|---|---|---|---|---|---|---|
| **MVP-BACKEND-CORE** | ⏳ BACKLOG | C3 | Sonnet 4.5 | deep | Backend Lead | 10 |
| **MVP-BOT-CORE** | ⏳ BACKLOG | C2 | Haiku 4.5 | fast | Bot Lead | 7 |
| **MVP-FRONTEND-CORE** | ⏳ BACKLOG | C3 | Sonnet 4.5 | deep | Frontend Lead | 10 |
| **MVP-AI-FOOD** | ⏳ BACKLOG | C2 | Sonnet 4.5 | deep | AI Lead | 5 |
| **MVP-TESTS** | ⏳ BACKLOG | C1 | Haiku 4.5 | fast | QA Lead | 3 |

---

## 1. MVP-BACKEND-CORE — FastAPI Backend & Services

### 1.1 Goal

Implement complete FastAPI backend with:
- Telegram authentication & session management
- User profile & goals CRUD
- Food diary entries & nutrition calculations
- Weight tracking & statistics
- OmniRoute integration (diagnostic, models available)
- Database migrations (applied)
- Error handling & logging
- Role-based access control (User, Admin)

**NOT in scope:** Body Scan, Training programs, Social features, Payment

### 1.2 Scope

**Files to create/modify:**
```
backend/app/
├── __init__.py
├── main.py                  # FastAPI app setup, middleware
├── config.py                # Settings from env
├── dependencies.py          # Shared: auth, DB session, pagination
├── domain/
│   ├── __init__.py
│   ├── models.py            # SQLAlchemy ORM entities (24 tables)
│   ├── enums.py             # MealType, GoalType, etc.
│   ├── exceptions.py        # DomainError, AccessDenied
│   └── value_objects.py     # Measurement, NutrientValue
├── api/
│   ├── __init__.py
│   ├── auth.py              # POST /auth/telegram
│   ├── users.py             # GET /me, PATCH /me/*
│   ├── food.py              # Food entries, search, analyze-image (AI job dispatch)
│   ├── nutrition.py         # /foods/search, nutrition calculations
│   ├── progress.py          # /dashboard, /stats, /weight, /water
│   ├── groups.py            # /groups, /groups/invites
│   ├── privacy.py           # /privacy/export, /privacy/delete-account
│   ├── health.py            # /health/live, /health/ready, /omniroute-diagnostic
│   └── schemas.py           # Pydantic request/response models
├── services/
│   ├── __init__.py
│   ├── user_service.py      # Profile CRUD, goals, settings
│   ├── food_service.py      # Food entries, search, retrieval
│   ├── nutrition_service.py # Deterministic macro/micro calculations
│   ├── progress_service.py  # Weight trends, dashboard stats, aggregations
│   ├── ai_service.py        # OmniRoute orchestration, Food Vision dispatch
│   ├── access_service.py    # Row-level auth, group membership checks
│   └── media_service.py     # Media encryption, storage refs (not full impl)
├── repositories/
│   ├── __init__.py
│   ├── user_repo.py
│   ├── food_repo.py
│   ├── food_entry_repo.py
│   ├── weight_entry_repo.py
│   ├── group_repo.py
│   └── ai_job_repo.py
└── integrations/
    ├── __init__.py
    └── omniroute.py         # OmniRoute HTTP client, diagnostic, Food Vision calls

alembic/
├── versions/
│   └── 001_initial_schema.py  # Already created ✅

database_url: postgresql+asyncpg://app:pass@localhost:5432/fitness_ai
```

### 1.3 Key Features

✅ **Telegram Authentication**
- Validate `initData` via HMAC-SHA256 (per Telegram docs)
- Create session token (JWT or opaque)
- Idempotent within 5-minute grace period
- Role model: User, Admin (allow-list in env)

✅ **User & Profile**
- GET /me → {user, profile, goals, consent_status}
- PATCH /me/profile → update height, dob, activity_level
- PATCH /me/settings → notifications, theme, timezone

✅ **Food Diary**
- POST /food/entries → manual add (after user confirmation)
- GET /food/entries?from=...&to=... → paginated entries
- GET /foods/search?q=... → search product DB
- POST /food/analyze-image → dispatch AI job, return job_id
- GET /food/jobs/{job_id} → poll AI analysis result

✅ **Nutrition Calculations** (Deterministic, NO LLM generation)
- Fetch nutrients from `food_nutrients` table (by quality: verified_database, label_ocr, ai_estimate)
- Multiply portion × nutrient per 100g
- Sum entries per day → macros, micros, calories
- Calculate adherence vs. user goal

✅ **Progress & Statistics**
- GET /dashboard?date=YYYY-MM-DD → daily summary (calories, macros, water, weight, meals)
- GET /stats/summary?period=week|month → trends, averages, adherence
- POST /weight → log weight (manual entry)
- POST /water → log water intake
- Charts-ready aggregation (weekly averages, trend direction)

✅ **OmniRoute Integration**
- Startup diagnostic: check connectivity, available models, cache policy
- Food Vision dispatch: async job to `ai_jobs` table
- Error handling: 429 backoff, 502 retry, 400 fail (no retry)
- Request sanitization: no user metadata in OmniRoute calls
- Response validation: Pydantic schema

✅ **Access Control & Row-Level Security**
- Every query filtered by `user_id` from session token
- Group membership check before accessing shared data
- Admin can view diagnostics, model status
- User cannot see other user's photos/diary

✅ **Logging & Audit**
- Request path, method, status, latency
- Auth decisions (allow/deny)
- Data deletion requests
- NO raw images, passwords, tokens logged

### 1.4 Dependencies

| Dependency | Status | Provides |
|---|---|---|
| PostgreSQL 15 | ✅ READY | Database, 24 tables via Alembic |
| Alembic Migration | ✅ READY | Schema (001_initial_schema.py) |
| .env.example | ✅ READY | Config template (secrets, database URL) |
| ТЗ Sections 13–16 | ✅ READY | Data model, API spec, security |
| ARCHITECTURE.md | ✅ READY | Bounded contexts, layers |
| SECURITY_DESIGN.md | ✅ READY | Auth, encryption, logging rules |
| OMNIROUTE_SETUP.md | ✅ READY | Diagnostic workflow, model discovery |

### 1.5 Acceptance Criteria

- [ ] All 25 API endpoints implemented per API_CONTRACT.md
- [ ] Telegram initData validation works (HMAC-SHA256)
- [ ] Session tokens expire correctly (900 sec)
- [ ] Food diary: manual entry, search, AI analysis dispatch
- [ ] Nutrition: deterministic calculations (no LLM generation)
- [ ] Weight/water tracking with proper aggregations
- [ ] Dashboard: daily summary with correct macros/calories
- [ ] OmniRoute diagnostic runs at startup, models available
- [ ] Access control: user cannot see other user's data
- [ ] Errors: 400 (bad request), 401 (auth), 403 (forbidden), 500 (internal)
- [ ] Logging: audit trail without PII/secrets
- [ ] Database: 24 tables created, indexes, FK constraints
- [ ] No hardcoded secrets anywhere

### 1.6 Tests

**Unit tests (pytest):**
- Telegram initData validation (valid, invalid, expired)
- Nutrition calculations (grams × density = calories)
- Access control (user A cannot see user B's food)
- Pagination (first page, last page, out of bounds)

**Integration tests (pytest + PostgreSQL):**
- End-to-end: register → add food → fetch diary → check calculations
- Food search: returns correct product IDs
- Weight tracking: trends, averages

**Smoke tests:**
- GET /health/live → 200
- POST /auth/telegram → creates session
- GET /me → returns user profile
- GET /dashboard → returns daily summary

### 1.7 Definition of Done

- ✅ All endpoints respond with correct HTTP status codes
- ✅ Pydantic validation on all requests/responses
- ✅ Database operations use transactions (all-or-nothing)
- ✅ No SQL injection vulnerabilities (use ORM, parameterized queries)
- ✅ Logging configured (INFO level, JSON format, no secrets)
- ✅ OmniRoute diagnostic passes (models available, auth works)
- ✅ All unit + integration tests pass
- ✅ Code lints without errors (ruff, mypy)
- ✅ Git commit with feature branch merged to `develop`
- ✅ Documented in BACKLOG-BACKEND.md (lessons learned, issues fixed)

---

## 2. MVP-BOT-CORE — Telegram Bot Commands & Notifications

### 2.1 Goal

Implement Telegram Bot using aiogram 3 with:
- /start — register user (or login if exists)
- /add — quick food add (voice → text → Food Vision)
- /weight — log weight
- /water — log water
- /report — daily/weekly summary
- /settings — manage notifications, timezone
- /help — command reference
- Inline keyboards for quick actions
- Notification dispatch (food reminders, weekly reports)

**NOT in scope:** Photo upload from bot (Mini App handles it), training plans

### 2.2 Scope

**Files to create:**
```
backend/app/bot/
├── __init__.py
├── main.py              # aiogram app setup, polling, error handling
├── handlers/
│   ├── __init__.py
│   ├── start.py         # /start, login/register, welcome
│   ├── food.py          # /add, voice message → text parser
│   ├── weight.py        # /weight, inline buttons for quick log
│   ├── water.py         # /water, +250ml buttons
│   ├── report.py        # /report, daily/weekly summary
│   ├── settings.py      # /settings, timezone, notifications
│   ├── help.py          # /help, /commands
│   └── common.py        # Shared error handler, middleware
├── keyboards.py         # InlineKeyboardMarkup, ReplyKeyboardMarkup
├── middleware.py        # Logging, idempotency, rate limiting
└── runner.py            # Long polling startup

scripts/
├── notify_scheduled.py  # Background: hourly reminders, weekly reports
```

**Configuration:**
- TELEGRAM_BOT_TOKEN from .env
- Backend API URL: http://localhost:8000/api/v1
- Long polling (no webhooks, no port exposed)

### 2.3 Key Features

✅ **/start**
- Extract `tg_id`, `username` from message
- Call backend POST /auth/telegram (Mini App login NOT needed for bot)
- Store session token in user state (aiogram FSM)
- Welcome message with /help

✅ **/add**
- Quick inline menu: "Photo 📸", "Text ✍️", "Voice 🎤", "Recent 🕐"
- Photo → (Mini App handles analysis, bot shows result)
- Text → Backend POST /food/parse-text
- Voice → Transcribe (future: Whisper) → parse text
- Confirm & save to diary

✅ **/weight**
- Inline buttons: "Now ⚖️", "Morning 🌅", "Evening 🌙"
- Ask for weight (kg)
- POST /weight, show trend (↓ vs last weigh-in)

✅ **/water**
- Quick buttons: "+250ml", "+500ml", "+1L", "Custom"
- POST /water, show daily total vs goal (2L default)

✅ **/report**
- Daily: "Today's summary: 1850/1800 kcal, 95/100g protein..."
- Weekly: "Week trend: weight ↓ 0.5kg, avg adherence 85%"
- Call backend GET /dashboard and GET /stats/summary

✅ **/settings**
- Timezone picker (dropdown, 5 most common)
- Notification toggles (food, water, weight, weekly report)
- Quiet hours (start/end time)

✅ **Notifications**
- Background job: check user preferences + quiet hours
- Send: "🍴 Lunch time! Log today's meals" (1 PM)
- Send: "💧 Drink water! +250ml to daily goal" (every 2 hours)
- Send: "📊 Weekly report: Good job! Adherence 85%" (Sunday 9 AM)
- POST via bot token (backend sends via telegram client library)

✅ **Error Handling**
- Invalid input → "Sorry, I didn't understand. Use /help"
- Backend error (500) → "Temporary problem, try again later"
- Network timeout → Retry up to 2 times

### 2.4 Dependencies

| Dependency | Status |
|---|---|
| aiogram 3 | ✅ in requirements.txt |
| Telegram Bot Token (from BotFather) | ⏳ User provides in .env |
| Backend API (MVP-BACKEND-CORE) | ⏳ BACKLOG |
| PostgreSQL (for user state) | ✅ READY |

### 2.5 Acceptance Criteria

- [ ] /start → creates user, shows welcome
- [ ] /add, /weight, /water, /report, /settings functional
- [ ] Long polling connects without errors
- [ ] Voice messages → transcribed to text (or skipped if Whisper unavailable)
- [ ] Inline buttons: quick actions work
- [ ] Error messages: user-friendly (no stack traces)
- [ ] Notifications: scheduled correctly (not during quiet hours)
- [ ] Rate limiting: max 10 requests/min per user (spam protection)
- [ ] Idempotency: duplicate messages handled (no double-log)

### 2.6 Tests

**Unit:**
- Handler logic: state transitions, button clicks
- Text parsing: "150g chicken" → {name, portion_g}
- Notification scheduling: respects timezone + quiet hours

**Integration:**
- Full flow: /start → /add → verify entry in DB
- Backend errors propagate to user (not crash bot)

### 2.7 Definition of Done

- ✅ All command handlers implemented
- ✅ Keyboard layouts user-friendly, responsive
- ✅ No hardcoded Telegram token (from .env)
- ✅ Long polling stable for 24+ hours
- ✅ Notifications sent on schedule
- ✅ Tests pass, code lints
- ✅ Documented in BACKLOG-BOT.md

---

## 3. MVP-FRONTEND-CORE — Telegram Mini App UI

### 3.1 Goal

Build React + Vite Mini App with:
- Login via Telegram initData (Backend verifies)
- User profile setup (height, weight, activity level, goal)
- Food diary (add, search, view entries, AI analysis result)
- Dashboard (daily summary, macros, calories, water)
- Weight tracking chart (line graph, weekly avg)
- Settings (timezone, notifications, theme)
- Responsive design (mobile-first, light/dark theme)

**NOT in scope:** Body Scan UI, Training UI, Social/groups UI

### 3.2 Scope

**Files to create:**
```
frontend/
├── src/
│   ├── App.jsx              # Router, theme provider
│   ├── main.jsx
│   ├── pages/
│   │   ├── LoginPage.jsx    # Telegram.WebApp.getMe(), auth
│   │   ├── SetupPage.jsx    # Onboarding: height, dob, activity, goal
│   │   ├── DashboardPage.jsx # Daily summary, quick actions
│   │   ├── FoodDiaryPage.jsx # List entries, add food
│   │   ├── FoodAddPage.jsx  # Manual entry or AI analysis
│   │   ├── StatsPage.jsx    # Weight chart, weekly trends
│   │   ├── SettingsPage.jsx # Timezone, notifications, theme
│   │   └── ProfilePage.jsx  # User info, goals
│   ├── components/
│   │   ├── Navbar.jsx
│   │   ├── FoodCard.jsx     # Single entry card
│   │   ├── NutrientBar.jsx  # Progress bar for macros
│   │   ├── WeightChart.jsx  # Recharts line graph
│   │   └── Modal.jsx        # Dialogs
│   ├── hooks/
│   │   ├── useAuth.js       # Session token, login state
│   │   └── useApi.js        # Fetch wrapper, error handling
│   ├── styles/
│   │   ├── theme.css        # Light/dark theme
│   │   ├── App.css
│   │   └── components.css
│   └── utils/
│       ├── telegram.js      # Telegram.WebApp integration
│       └── format.js        # Date, number formatting

public/index.html
vite.config.js
tailwind.config.js or similar

API base URL: http://localhost:8000/api/v1 (or via env)
```

**Tech stack:**
- React 18+
- Vite (build tool)
- Tailwind CSS or similar (responsive, light/dark)
- Recharts (simple charts)
- Telegram WebApp SDK

### 3.3 Key Features

✅ **Login Page**
- Call `Telegram.WebApp.getInitData()` (Mini App SDK)
- POST /auth/telegram with initData
- Save session token to localStorage
- Redirect to Dashboard or Setup (if first-time)

✅ **Setup Page** (First-time users)
- Form: height (cm), date of birth, activity level, goal (weight_loss, muscle_gain, etc.)
- POST /me/profile, POST /goals
- Redirect to Dashboard

✅ **Dashboard**
- GET /dashboard?date=today
- Display:
  - Date (with day swipe ← →)
  - Calories logged / target (progress bar)
  - Macros (protein, fat, carbs) with mini bars
  - Water (ml logged / 2L goal) with progress bar
  - Meals listed (breakfast, lunch, dinner, snack)
  - Quick actions: Add Meal 🍴, Log Water 💧, Log Weight ⚖️
- Smooth, mobile-optimized layout

✅ **Food Diary / Add**
- GET /food/entries?from=...&to=... (paginated)
- Display as cards (meal type, food names, portions, calories)
- Add button → modal with options:
  - Manual search: GET /foods/search?q=... + confirm portion + POST /food/entries
  - AI Photo: Upload → POST /food/analyze-image → poll GET /food/jobs/{job_id}
  - Text input: "150g chicken, 200ml milk" → parse

✅ **Stats / Weight Chart**
- GET /stats/summary?period=week
- Line chart: weight (kg) vs date (last 30 days)
- Summary: start weight, end weight, change, average
- Weekly averages shown

✅ **Settings**
- GET /me/settings
- Timezone selector (dropdown or search)
- Notification toggles
- Theme switcher (light / dark / auto)
- PATCH /settings on change

✅ **Responsive & Theme**
- Mobile-first (320px min width)
- Keyboard-aware (iOS)
- Light theme: white background, dark text
- Dark theme: dark background, light text
- Smooth transitions

### 3.4 Dependencies

| Dependency | Status |
|---|---|
| Node 20+ / npm | ✅ installed |
| React 18+ | ⏳ package.json |
| Vite | ⏳ package.json |
| Tailwind CSS | ⏳ package.json |
| Recharts | ⏳ package.json |
| Telegram WebApp SDK | ✅ CDN: https://telegram.org/js/telegram-web-app.js |
| Backend API (MVP-BACKEND-CORE) | ⏳ BACKLOG |

### 3.5 Acceptance Criteria

- [ ] Login works (Telegram.WebApp.getInitData() → backend auth)
- [ ] Dashboard displays correctly (responsive on 320px–1920px)
- [ ] Food diary: add, search, view entries
- [ ] AI analysis: upload photo, see FoodVisionResult, confirm items
- [ ] Calculations: macros, calories correct per logged foods
- [ ] Weight chart: displays trend line, correct scale
- [ ] Settings: timezone, theme changes persist
- [ ] Light & dark themes both usable
- [ ] No sensitive data in localStorage (only session token)
- [ ] Error messages clear (network errors, validation errors)
- [ ] Loading states: spinners, placeholders shown

### 3.6 Tests

**Component:**
- Dashboard renders with mocked API data
- Food add modal submission calls correct endpoint
- Chart renders correct data points

**E2E (Cypress/Playwright):**
- Login → verify redirected to Dashboard
- Add food → verify entry appears in diary
- Change theme → verify persists on page reload
- Logout → verify session cleared

### 3.7 Definition of Done

- ✅ All pages implemented, responsive
- ✅ No hardcoded URLs (use .env)
- ✅ No passwords/tokens in localStorage (session token only)
- ✅ Works on iOS and Android (via Telegram client)
- ✅ Lighthouse score > 80 (performance, accessibility)
- ✅ Tests pass
- ✅ Code lints
- ✅ Documented in BACKLOG-FRONTEND.md

---

## 4. MVP-AI-FOOD — Food Vision Analysis Integration

### 4.1 Goal

Integrate OmniRoute Food Vision model for async food photo analysis:
- Accept image upload from Mini App or Bot
- Dispatch async job to `ai_jobs` table
- Call OmniRoute vision model with Food Vision prompt
- Parse structured JSON response (Pydantic FoodVisionSchema)
- Return candidates to user (food DB matches + confidence)
- User confirms items → save to diary

**NOT in scope:** Training vision model, batch processing, caching

### 4.2 Scope

**Files to create/modify:**
```
backend/app/
├── domain/
│   └── schemas/
│       └── food_vision_schema.py  # Pydantic: FoodVisionRequest, FoodVisionResult
├── integrations/
│   └── omniroute.py               # OmniRoute HTTP client, Food Vision calls
├── services/
│   ├── ai_service.py              # Dispatch Food Vision job
│   └── food_vision_service.py     # Parse result, match DB candidates
├── api/
│   └── food.py                    # POST /food/analyze-image, GET /food/jobs/{job_id}

database: ai_jobs table (already in migration)
```

**OmniRoute integration:**
- Diagnostic at startup (check vision model available)
- Food Vision prompt version management (prompts/ directory)
- Request sanitization (no user metadata)
- Response validation (Pydantic schema)
- Error handling (429 backoff, 502 retry, 400 fail)

### 4.3 Key Features

✅ **Image Upload & Job Dispatch**
- POST /food/analyze-image (from Mini App)
- Normalize image (max 640x480, JPEG)
- Create AI job in DB (status: pending)
- Return job_id (202 Accepted)

✅ **Async Processing**
- Background worker polls `ai_jobs WHERE status='pending'`
- Build OmniRoute request with Food Vision prompt
- Call OmniRoute POST /chat/completions
- Parse response as FoodVisionResult (Pydantic validated)
- Update DB: status=success, result JSON

✅ **Result Query**
- GET /food/jobs/{job_id}
- If status=processing → return {status: "processing"}
- If status=success → return {status: "success", result: FoodVisionResult}
- If status=failed → return {status: "failed", error: "..."}

✅ **Candidate Matching**
- For each detected food (candidate_name):
  - Query DB: SELECT food_id FROM foods WHERE name ILIKE candidate_name
  - Return top 3 candidates with confidence scores
  - User selects one → save to food_entries

✅ **Error Handling**
- OmniRoute 429 (rate limit) → exponential backoff, max 2 retries
- OmniRoute 502/503 (temporary) → requeue for 5 min later
- OmniRoute 400 (bad request) → log error, mark job as failed (no retry)
- Timeout (>90s) → mark as failed

### 4.4 Dependencies

| Dependency | Status |
|---|---|
| OmniRoute endpoint | ✅ READY (localhost:20128) |
| OmniRoute diagnostic | ✅ in OMNIROUTE_SETUP.md |
| Food Vision schema | ✅ in FOOD_VISION_SCHEMA.md |
| PostgreSQL ai_jobs table | ✅ in migration |
| Backend API core | ⏳ MVP-BACKEND-CORE |

### 4.5 Acceptance Criteria

- [ ] Image upload via /food/analyze-image (< 7MB, JPEG/PNG/WebP)
- [ ] Job created in DB (idempotency_key prevents duplicates)
- [ ] OmniRoute Food Vision model called with correct prompt
- [ ] FoodVisionResult parsed without errors (Pydantic validation)
- [ ] Candidates matched from DB (top 3 results returned)
- [ ] Rate limiting: exponential backoff on 429
- [ ] Timeout: fail gracefully (no hang >90s)
- [ ] Result polling: returns status immediately
- [ ] Error logging: no images, no full prompts, only metadata

### 4.6 Tests

**Unit:**
- FoodVisionSchema parsing (valid, invalid, partial data)
- Database candidate matching (exact, fuzzy, no match)

**Integration:**
- Full flow: upload image → job created → poll → result returned
- OmniRoute unavailable → job requeued
- Rate limit 429 → retry with backoff

### 4.7 Definition of Done

- ✅ /food/analyze-image accepts image, returns job_id
- ✅ /food/jobs/{job_id} returns current status
- ✅ OmniRoute Food Vision model called correctly
- ✅ Results validated before saving to DB
- ✅ Error handling: exponential backoff, no infinite retries
- ✅ Tests pass
- ✅ Documented in BACKLOG-AI.md

---

## 5. MVP-TESTS — API & E2E Testing

### 5.1 Goal

Write comprehensive test suite covering:
- API endpoint contracts (request/response validation)
- Database operations (transactions, FK constraints, cascade)
- Business logic (nutrition calculations, access control)
- End-to-end flows (register → add food → check diary)
- Security (Telegram auth, row-level filtering)

### 5.2 Scope

**Test files:**
```
tests/
├── conftest.py              # Fixtures, test DB setup
├── unit/
│   ├── test_nutrition.py    # Calculations
│   ├── test_access.py       # Authorization
│   ├── test_telegram_auth.py # HMAC validation
│   └── test_parsing.py      # Text/voice parsing
├── integration/
│   ├── test_api_auth.py
│   ├── test_api_food.py
│   ├── test_api_progress.py
│   ├── test_database.py
│   └── test_omniroute.py
├── e2e/
│   ├── test_user_flow.py    # Register → add food → check stats
│   ├── test_ai_flow.py      # Upload photo → analyze → confirm
│   └── test_error_handling.py
└── fixtures/
    ├── users.json           # Test data
    ├── foods.json
    └── images/              # Test images (small)
```

**Tech:**
- pytest (Python testing framework)
- pytest-asyncio (async test support)
- pytest-postgresql (test DB)
- requests (API calls)
- Faker (random data generation)

### 5.3 Key Tests

✅ **Unit Tests (pytest)**
- Telegram initData validation: valid, invalid, expired
- Nutrition: 150g chicken @ 165 kcal/100g = 247.5 kcal
- Access: user A cannot query user B's food

✅ **Integration Tests (pytest + PostgreSQL)**
- POST /auth/telegram → creates user, returns session token
- POST /food/entries → saves entry, updates daily totals
- GET /dashboard → returns correct calculations
- DELETE /me → cascades to media objects, audit log

✅ **E2E Tests (Cypress or Playwright)**
- User flow: login → setup profile → add food entry → verify in dashboard
- AI flow: upload image → wait for analysis → confirm items
- Error handling: network timeout, 400 bad request, 500 server error

### 5.4 Acceptance Criteria

- [ ] 80%+ code coverage (backend API)
- [ ] All endpoints tested (happy path + error cases)
- [ ] Database constraints tested (FK, cascade, unique)
- [ ] User isolation tested (row-level security)
- [ ] All tests pass on clean DB (idempotent)
- [ ] No flaky tests (consistent results)
- [ ] Test runs < 60 seconds

### 5.5 Definition of Done

- ✅ pytest fixtures for common scenarios
- ✅ All critical paths tested
- ✅ CI integration: tests run on every commit
- ✅ Coverage report generated
- ✅ Documented in BACKLOG-TESTS.md

---

## Task Dependencies & Timeline

```
SCHEMA-001 ✅ → SETUP-001 ✅
    ↓
    ├→ MVP-BACKEND-CORE (10d) ─┐
    ├→ MVP-BOT-CORE (7d) ───────├→ Integration & Testing (3d)
    ├→ MVP-FRONTEND-CORE (10d) ─┤
    ├→ MVP-AI-FOOD (5d) ────────┘
    └→ MVP-TESTS (3d, can run parallel with others)

Timeline (19 days total):
Day 1-10: Parallel BACKEND, FRONTEND, AI development
Day 1-7: Parallel BOT development
Day 3-5: AI Food Vision testing
Day 10-13: Integration tests, bug fixes
Day 13-19: E2E testing, deployment prep, MVP demo

Critical path: BACKEND-CORE (10d) → MVP-PLAN complete
```

---

## Success Criteria (MVP Release)

✅ All 5 streams DONE per their Definition of Done  
✅ 80%+ test coverage, all tests pass  
✅ Zero hardcoded secrets  
✅ Telegram auth works, users authenticated  
✅ Food diary functional (manual + AI analysis)  
✅ Nutrition calculations correct  
✅ No data leaks (row-level security)  
✅ No crashes (error handling)  
✅ Docs updated (BACKLOG-*.md files)  
✅ Deployed to staging or local accessible via HTTPS tunnel  

---

## Known Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| OmniRoute unavailable | Low | High | Fallback to manual entry, diagnostics |
| Docker Compose issues | Medium | Medium | Use local Python dev environment (post-MVP containerize) |
| Telegram rate limit | Low | Low | Cache responses, rate limit locally |
| Body Scan scope creep | Medium | Medium | Explicitly deferred to Phase 3; schema supports it |
| Database migration errors | Low | High | Test migrations on clean DB before prod |

---

## Post-MVP (Phase 3)

- Body Scan AI module (image classification, % body fat estimate)
- Training journal (exercises, sets, reps, progress tracking)
- Social features (groups, challenges, leaderboards)
- Integrations (HealthKit, Health Connect, fitness wearables)
- Payment / premium features

---

**Next Step:** Launch MVP-BACKEND-CORE, MVP-BOT-CORE, MVP-FRONTEND-CORE in parallel (TODAY or 2026-12-02).

**MVP Target Release:** 2026-12-20 (19 days)

**Review This Plan:** Get approval before starting implementation. Ensure team agreement on scope, dependencies, and timelines.
