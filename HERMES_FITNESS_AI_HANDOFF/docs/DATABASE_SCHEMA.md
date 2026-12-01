# DATABASE_SCHEMA.md — Telegram Fitness AI Platform

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** SCHEMA-001 Deliverable  
**Database:** PostgreSQL 15+  
**ORM:** SQLAlchemy 2.0 + asyncpg  

---

## 1. Overview

This document defines the complete database schema for the Telegram Fitness AI platform. All tables use UUID primary keys, UTC timestamps, row-level filtering via `user_id`, soft-delete patterns for GDPR compliance, and cascading deletes where appropriate.

**Key principles:**
- Every query includes `user_id` filter (row-level security)
- Soft-delete with retention policy for GDPR
- Cascading deletes on user deletion
- Encrypted media stored on filesystem, not in database
- Deterministic nutrition calculations (no AI-generated nutrient values stored)
- Nonce storage for media file decryption

---

## 2. Entity Relationship Diagram (ASCII)

```
┌─────────────────────────────────────────────────────────────────────┐
│                           USERS & AUTH                               │
├──────────────────────────────────────────────────────────────────────┤
│ users (PK: id)                                                        │
│  ├─ id: UUID                                                          │
│  ├─ telegram_id: BIGINT (UNIQUE)                                      │
│  ├─ username: VARCHAR (nullable)                                      │
│  ├─ first_name: VARCHAR (nullable)                                    │
│  ├─ status: ENUM(active, suspended, deleted)                          │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ deleted_at: TIMESTAMP UTC (soft-delete)                           │
│                                                                        │
│ profiles (FK: user_id → users.id, ON DELETE CASCADE)                  │
│  ├─ user_id: UUID (PK)                                                │
│  ├─ height_cm: DECIMAL (nullable)                                     │
│  ├─ date_of_birth: DATE (nullable)                                    │
│  ├─ activity_level: ENUM (nullable)                                   │
│  ├─ weight_unit: VARCHAR (kg|lb, default: kg)                         │
│  ├─ volume_unit: VARCHAR (ml|fl_oz, default: ml)                      │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  └─ updated_at: TIMESTAMP UTC                                         │
│                                                                        │
│ goals (FK: user_id → users.id, ON DELETE CASCADE)                     │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK, indexed)                                       │
│  ├─ goal_type: ENUM(weight_loss|muscle_gain|recomposition|maintain)   │
│  ├─ target_weight_kg: DECIMAL (nullable)                              │
│  ├─ target_date: DATE (nullable)                                      │
│  ├─ calorie_target: INT (nullable)                                    │
│  ├─ macro_targets: JSONB {protein_g, fat_g, carbs_g}                  │
│  ├─ algorithm_version: VARCHAR (e.g., "tdee_v1")                      │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ is_active: BOOLEAN                                                │
│                                                                        │
│ user_settings (FK: user_id → users.id, ON DELETE CASCADE)             │
│  ├─ user_id: UUID (PK)                                                │
│  ├─ theme: ENUM(light|dark|auto)                                      │
│  ├─ locale: VARCHAR (e.g., "ru", "en")                                │
│  ├─ timezone: VARCHAR (e.g., "UTC", "Europe/Moscow")                  │
│  ├─ quiet_hours_start: TIME (nullable)                                │
│  ├─ quiet_hours_end: TIME (nullable)                                  │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ privacy_flags: JSONB {show_weight, show_progress}                 │
│                                                                        │
│ consents (FK: user_id → users.id, ON DELETE CASCADE)                  │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK, indexed)                                       │
│  ├─ consent_type: ENUM (enum ConsentType, see below)                  │
│  ├─ version: INT (consent doc version)                                │
│  ├─ granted_at: TIMESTAMP UTC                                         │
│  ├─ revoked_at: TIMESTAMP UTC (nullable)                              │
│  ├─ provider_disclosure: TEXT (which provider, purpose)               │
│  └─ metadata_json: JSONB (scope, retention_days, etc.)                │
└──────────────────────────────────────────────────────────────────────┘

                                    │
                                    ▼

┌──────────────────────────────────────────────────────────────────────┐
│                      ACCESS & GROUPS                                 │
├──────────────────────────────────────────────────────────────────────┤
│ groups (PK: id)                                                       │
│  ├─ id: UUID (PK)                                                     │
│  ├─ name: VARCHAR (not null)                                          │
│  ├─ owner_id: UUID (FK → users.id, ON DELETE CASCADE)                 │
│  ├─ status: ENUM(active, archived, deleted)                           │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ deleted_at: TIMESTAMP UTC (nullable, soft-delete)                 │
│                                                                        │
│ group_members (PK: group_id + user_id)                                │
│  ├─ group_id: UUID (FK → groups.id, ON DELETE CASCADE)                │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE)                  │
│  ├─ role: ENUM(owner|admin|member)                                    │
│  ├─ joined_at: TIMESTAMP UTC                                          │
│  ├─ visibility_settings: JSONB {can_see_weight, can_see_food}         │
│  └─ updated_at: TIMESTAMP UTC                                         │
│                                                                        │
│ invites (PK: token_hash)                                              │
│  ├─ token_hash: VARCHAR(64) (SHA256, PK)                              │
│  ├─ group_id: UUID (FK → groups.id, ON DELETE CASCADE)                │
│  ├─ role: ENUM(admin|member)                                          │
│  ├─ expires_at: TIMESTAMP UTC                                         │
│  ├─ max_uses: INT (nullable, unlimited if null)                       │
│  ├─ uses_count: INT (default 0)                                       │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ used_at: TIMESTAMP UTC (nullable, first use time)                 │
│  └─ revoked_at: TIMESTAMP UTC (nullable)                              │
└──────────────────────────────────────────────────────────────────────┘

                                    │
                                    ▼

┌──────────────────────────────────────────────────────────────────────┐
│                   FOOD & NUTRITION                                    │
├──────────────────────────────────────────────────────────────────────┤
│ foods (PK: id)                                                        │
│  ├─ id: UUID (PK)                                                     │
│  ├─ canonical_name: VARCHAR (not null, indexed)                       │
│  ├─ brand: VARCHAR (nullable)                                         │
│  ├─ barcode: VARCHAR (nullable, unique per barcode_type)              │
│  ├─ barcode_type: VARCHAR (ean13|upc|nullable)                        │
│  ├─ source: ENUM (usda|crdb|label_ocr|user_custom|ai_estimate)        │
│  ├─ source_id: VARCHAR (nullable, external identifier)                │
│  ├─ source_country: VARCHAR (e.g., "US", "RU", nullable)              │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ is_archived: BOOLEAN (default false)                              │
│                                                                        │
│ food_nutrients (PK: food_id + nutrient_code)                          │
│  ├─ food_id: UUID (FK → foods.id, ON DELETE CASCADE)                  │
│  ├─ nutrient_code: VARCHAR (e.g., "ENERGY", "PROCNT", "WATER")        │
│  ├─ amount_per_100g: DECIMAL (per 100g or 100ml base)                 │
│  ├─ unit: VARCHAR (kcal|g|mg|µg|IU|%, etc.)                           │
│  ├─ data_quality: ENUM (verified_database|label_ocr_confirmed|...     │
│  │                      label_ocr_unconfirmed|ai_estimate|missing)    │
│  ├─ source: ENUM (same as foods.source)                               │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  └─ updated_at: TIMESTAMP UTC                                         │
│                                                                        │
│ food_entries (PK: id)                                                 │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ eaten_at: TIMESTAMP UTC (indexed)                                 │
│  ├─ meal_type: ENUM(breakfast|brunch|lunch|dinner|snack|other)        │
│  ├─ source_type: ENUM (manual|food_vision|text_parser|voice_parser)   │
│  ├─ notes: TEXT (nullable)                                            │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  ├─ deleted_at: TIMESTAMP UTC (nullable, soft-delete)                 │
│  └─ is_deleted: BOOLEAN (soft-delete flag)                            │
│                                                                        │
│ food_entry_items (PK: id)                                             │
│  ├─ id: UUID (PK)                                                     │
│  ├─ food_entry_id: UUID (FK → food_entries.id, ON DELETE CASCADE)     │
│  ├─ food_id: UUID (FK → foods.id, indexed)                            │
│  ├─ portion_value: DECIMAL (not null)                                 │
│  ├─ portion_unit: VARCHAR (g|ml|portion|oz|cup, etc.)                 │
│  ├─ source_type: ENUM (manual|food_vision|text_parser|voice_parser)   │
│  ├─ ai_confidence: VARCHAR (low|medium|high, nullable)                │
│  ├─ ai_assumptions: TEXT (nullable, JSON array)                       │
│  ├─ calculated_nutrients: JSONB (denormalized: {ENERGY: 250, ...})     │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  └─ updated_at: TIMESTAMP UTC                                         │
│                                                                        │
│ recipes (PK: id)                                                      │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ name: VARCHAR (not null)                                          │
│  ├─ serving_count: DECIMAL (1.0 by default)                           │
│  ├─ instructions: TEXT (nullable)                                     │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ is_deleted: BOOLEAN (soft-delete)                                 │
│                                                                        │
│ recipe_ingredients (PK: recipe_id + ingredient_order)                 │
│  ├─ id: UUID (PK)                                                     │
│  ├─ recipe_id: UUID (FK → recipes.id, ON DELETE CASCADE)              │
│  ├─ food_id: UUID (FK → foods.id)                                     │
│  ├─ amount: DECIMAL (per serving)                                     │
│  ├─ unit: VARCHAR (g|ml|portion, etc.)                                │
│  ├─ ingredient_order: INT (sort order)                                │
│  └─ created_at: TIMESTAMP UTC                                         │
└──────────────────────────────────────────────────────────────────────┘

                                    │
                                    ▼

┌──────────────────────────────────────────────────────────────────────┐
│               PROGRESS & HEALTH TRACKING                              │
├──────────────────────────────────────────────────────────────────────┤
│ weight_entries (PK: id)                                               │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ measured_at: TIMESTAMP UTC (indexed)                              │
│  ├─ weight_kg: DECIMAL (always stored in kg internally)               │
│  ├─ source: ENUM(manual|apple_health|google_fit)                      │
│  ├─ notes: TEXT (nullable)                                            │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ is_deleted: BOOLEAN (soft-delete)                                 │
│                                                                        │
│ body_measurements (PK: id)                                            │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ measured_at: TIMESTAMP UTC (indexed)                              │
│  ├─ waist_cm: DECIMAL (nullable)                                      │
│  ├─ neck_cm: DECIMAL (nullable)                                       │
│  ├─ hips_cm: DECIMAL (nullable)                                       │
│  ├─ chest_cm: DECIMAL (nullable)                                      │
│  ├─ thigh_cm: DECIMAL (nullable)                                      │
│  ├─ arm_cm: DECIMAL (nullable)                                        │
│  ├─ notes: TEXT (nullable)                                            │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ is_deleted: BOOLEAN (soft-delete)                                 │
│                                                                        │
│ body_scans (PK: id) [Phase 2 — placeholder]                           │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ created_at: TIMESTAMP UTC (indexed)                               │
│  ├─ mode: ENUM(quick|extended)                                        │
│  ├─ front_photo_id: UUID (FK → media_objects.id, nullable)            │
│  ├─ side_photo_id: UUID (FK → media_objects.id, nullable)             │
│  ├─ back_photo_id: UUID (FK → media_objects.id, nullable)             │
│  ├─ result_json: JSONB (body_fat_range, confidence, limitations)       │
│  ├─ model_id: VARCHAR (e.g., "vision-pro-body-scan-v1")               │
│  ├─ model_version: VARCHAR (e.g., "2026-12-01")                       │
│  ├─ prompt_version: VARCHAR (e.g., "1.0")                             │
│  ├─ confidence: ENUM(low|medium|high)                                 │
│  ├─ status: ENUM(pending|processing|completed|failed)                 │
│  ├─ error_message: TEXT (nullable)                                    │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ is_deleted: BOOLEAN (soft-delete)                                 │
│                                                                        │
│ water_entries (PK: id)                                                │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ logged_at: TIMESTAMP UTC (indexed)                                │
│  ├─ volume_ml: INT (not null)                                         │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  └─ is_deleted: BOOLEAN (soft-delete)                                 │
└──────────────────────────────────────────────────────────────────────┘

                                    │
                                    ▼

┌──────────────────────────────────────────────────────────────────────┐
│               MEDIA & AI PROCESSING                                   │
├──────────────────────────────────────────────────────────────────────┤
│ media_objects (PK: id)                                                │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ created_at: TIMESTAMP UTC (indexed)                               │
│  ├─ mime_type: VARCHAR (e.g., "image/jpeg")                           │
│  ├─ size_encrypted_bytes: INT                                         │
│  ├─ size_original_bytes: INT                                          │
│  ├─ hash_sha256: VARCHAR(64) (unique hash of original file)           │
│  ├─ nonce_hex: VARCHAR(32) (encryption nonce, stored for decryption)  │
│  ├─ retention_until: TIMESTAMP UTC (GDPR retention cutoff)            │
│  ├─ deleted_at: TIMESTAMP UTC (nullable, soft-delete time)            │
│  ├─ soft_deleted: BOOLEAN (soft-delete flag)                          │
│  ├─ thumbnail_id: UUID (FK → media_objects.id, nullable)              │
│  ├─ purpose: VARCHAR (food_photo|body_scan_front|body_scan_side|...)  │
│  ├─ ai_analysis_job_id: UUID (FK → ai_jobs.id, nullable)              │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ INDEX: (user_id, created_at), (soft_deleted, retention_until)     │
│                                                                        │
│ ai_jobs (PK: id)                                                      │
│  ├─ id: UUID (PK)                                                     │
│  ├─ idempotency_key: VARCHAR (UNIQUE, for deduplication)              │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ task_type: ENUM (food_vision|food_text_parser|label_ocr|...)      │
│  ├─ status: ENUM (pending|processing|completed|failed|retryable)      │
│  ├─ model_id: VARCHAR (e.g., "vision-pro-v2")                         │
│  ├─ model_route: VARCHAR (e.g., "auto/best-vision")                   │
│  ├─ attempts: INT (default 0)                                         │
│  ├─ input_hash: VARCHAR(64) (hash of input for idempotency)           │
│  ├─ output_hash: VARCHAR(64) (hash of output result)                  │
│  ├─ error_code: VARCHAR (nullable, e.g., "TIMEOUT", "INVALID_JSON")   │
│  ├─ error_message: TEXT (nullable, sanitized)                         │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  ├─ started_at: TIMESTAMP UTC (nullable)                              │
│  ├─ completed_at: TIMESTAMP UTC (nullable)                            │
│  ├─ updated_at: TIMESTAMP UTC                                         │
│  └─ INDEX: (user_id, task_type, status), (idempotency_key)            │
│                                                                        │
│ ai_interactions (PK: id)                                              │
│  ├─ id: UUID (PK)                                                     │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE, indexed)         │
│  ├─ ai_job_id: UUID (FK → ai_jobs.id, ON DELETE SET NULL, nullable)   │
│  ├─ ai_mode: VARCHAR (food_vision|text_parser|coach|analyst)          │
│  ├─ prompt_version: VARCHAR (e.g., "1.0")                             │
│  ├─ input_metadata_json: JSONB (task details, NO raw image/text)      │
│  ├─ output_metadata_json: JSONB (result summary, NO full output)       │
│  ├─ model_route: VARCHAR (provider identification)                    │
│  ├─ latency_ms: INT (request duration)                                │
│  ├─ tokens_used: INT (nullable, if applicable)                        │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  └─ INDEX: (user_id, created_at)                                      │
└──────────────────────────────────────────────────────────────────────┘

                                    │
                                    ▼

┌──────────────────────────────────────────────────────────────────────┐
│          NOTIFICATIONS & AUDIT                                        │
├──────────────────────────────────────────────────────────────────────┤
│ notification_preferences (PK: user_id + notification_type)            │
│  ├─ user_id: UUID (FK → users.id, ON DELETE CASCADE)                  │
│  ├─ notification_type: VARCHAR (food_reminder|water_reminder|...)     │
│  ├─ enabled: BOOLEAN (default true)                                   │
│  ├─ local_time: TIME (nullable, e.g., 08:00)                          │
│  ├─ weekdays: JSONB (array of 0-6, nullable; null = every day)        │
│  ├─ created_at: TIMESTAMP UTC                                         │
│  └─ updated_at: TIMESTAMP UTC                                         │
│                                                                        │
│ audit_events (PK: id)                                                 │
│  ├─ id: UUID (PK)                                                     │
│  ├─ actor_id: UUID (FK → users.id, ON DELETE SET NULL, nullable)      │
│  ├─ action: VARCHAR (user_created|data_exported|account_deleted)      │
│  ├─ entity_type: VARCHAR (user|food_entry|group|media_object)         │
│  ├─ entity_id: UUID (nullable, if applicable)                         │
│  ├─ metadata_json: JSONB (safe context, NO secrets/images)            │
│  ├─ created_at: TIMESTAMP UTC (indexed)                               │
│  └─ INDEX: (actor_id, created_at), (entity_type, created_at)          │
│                                                                        │
│ health_checks (PK: id) [Diagnostics]                                  │
│  ├─ id: UUID (PK)                                                     │
│  ├─ timestamp: TIMESTAMP UTC (indexed)                                │
│  ├─ endpoint_url: VARCHAR                                             │
│  ├─ status_code: INT (HTTP status or diagnostic code)                 │
│  ├─ latency_ms: INT                                                   │
│  ├─ available_models_count: INT (nullable)                            │
│  ├─ error_msg: TEXT (nullable)                                        │
│  └─ INDEX: (timestamp)                                                │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 3. Table Definitions

### 3.1 Users & Authentication

#### `users`
Core user identity table. Primary key is UUID; Telegram ID is unique index for fast lookup.

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    telegram_id BIGINT NOT NULL UNIQUE,
    username VARCHAR(256) NULL,
    first_name VARCHAR(256) NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted')),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE NULL,
    
    INDEX ix_users_telegram_id (telegram_id),
    INDEX ix_users_created_at (created_at),
    INDEX ix_users_deleted_at (deleted_at)
);
```

#### `profiles`
User profile data: height, age, activity level, unit preferences.

```sql
CREATE TABLE profiles (
    user_id UUID PRIMARY KEY,
    height_cm DECIMAL(5, 2) NULL,
    date_of_birth DATE NULL,
    activity_level VARCHAR(50) NULL CHECK (activity_level IN ('sedentary', 'light', 'moderate', 'very_active', 'extra_active')),
    weight_unit VARCHAR(10) NOT NULL DEFAULT 'kg' CHECK (weight_unit IN ('kg', 'lb')),
    volume_unit VARCHAR(10) NOT NULL DEFAULT 'ml' CHECK (volume_unit IN ('ml', 'fl_oz')),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_profiles_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

#### `goals`
User fitness goals: weight loss, muscle gain, etc. Supports multiple active goals.

```sql
CREATE TABLE goals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    goal_type VARCHAR(50) NOT NULL CHECK (goal_type IN ('weight_loss', 'muscle_gain', 'recomposition', 'maintain')),
    target_weight_kg DECIMAL(6, 2) NULL,
    target_date DATE NULL,
    calorie_target INT NULL,
    macro_targets JSONB NULL,  -- {"protein_g": 150, "fat_g": 60, "carbs_g": 200}
    algorithm_version VARCHAR(50) NOT NULL DEFAULT 'tdee_v1',
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_goals_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_goals_user_active (user_id, is_active)
);
```

#### `user_settings`
User preferences: theme, locale, timezone, quiet hours for notifications.

```sql
CREATE TABLE user_settings (
    user_id UUID PRIMARY KEY,
    theme VARCHAR(20) NOT NULL DEFAULT 'auto' CHECK (theme IN ('light', 'dark', 'auto')),
    locale VARCHAR(10) NOT NULL DEFAULT 'en',
    timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',
    quiet_hours_start TIME NULL,
    quiet_hours_end TIME NULL,
    privacy_flags JSONB NULL,  -- {"show_weight": false, "show_progress": true}
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_settings_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

#### `consents`
Consent tracking for GDPR: data processing, AI image analysis, marketing, etc.

```sql
CREATE TABLE consents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    consent_type VARCHAR(50) NOT NULL CHECK (consent_type IN ('terms', 'data_processing', 'external_ai_processing', 'marketing')),
    version INT NOT NULL DEFAULT 1,
    granted_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMP WITH TIME ZONE NULL,
    provider_disclosure TEXT NULL,
    metadata_json JSONB NULL,  -- {"provider": "OmniRoute", "purpose": "...", "retention_days": 30}
    
    CONSTRAINT fk_consents_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_consents_user_type (user_id, consent_type)
);
```

---

### 3.2 Access & Groups

#### `groups`
Closed groups for sharing data between invited members.

```sql
CREATE TABLE groups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(256) NOT NULL,
    owner_id UUID NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived', 'deleted')),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE NULL,
    
    CONSTRAINT fk_groups_owner FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_groups_owner (owner_id),
    INDEX ix_groups_status (status)
);
```

#### `group_members`
Membership table with roles and visibility settings per member.

```sql
CREATE TABLE group_members (
    group_id UUID NOT NULL,
    user_id UUID NOT NULL,
    role VARCHAR(50) NOT NULL CHECK (role IN ('owner', 'admin', 'member')),
    joined_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    visibility_settings JSONB NULL,  -- {"can_see_weight": true, "can_see_food": false}
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (group_id, user_id),
    CONSTRAINT fk_group_members_group FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    CONSTRAINT fk_group_members_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_group_members_user (user_id)
);
```

#### `invites`
Time-limited invitations with optional use limits.

```sql
CREATE TABLE invites (
    token_hash VARCHAR(64) PRIMARY KEY,  -- SHA256 of token
    group_id UUID NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'member' CHECK (role IN ('admin', 'member')),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    max_uses INT NULL,  -- NULL = unlimited
    uses_count INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    used_at TIMESTAMP WITH TIME ZONE NULL,
    revoked_at TIMESTAMP WITH TIME ZONE NULL,
    
    CONSTRAINT fk_invites_group FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    INDEX ix_invites_group_expires (group_id, expires_at),
    INDEX ix_invites_revoked (revoked_at)
);
```

---

### 3.3 Food & Nutrition

#### `foods`
Master food products database. Source-agnostic: USDA, CRDB, label OCR, user custom.

```sql
CREATE TABLE foods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    canonical_name VARCHAR(512) NOT NULL,
    brand VARCHAR(256) NULL,
    barcode VARCHAR(50) NULL,
    barcode_type VARCHAR(20) NULL CHECK (barcode_type IN ('ean13', 'upc', 'ean8')),
    source VARCHAR(50) NOT NULL CHECK (source IN ('usda', 'crdb', 'label_ocr', 'user_custom', 'ai_estimate')),
    source_id VARCHAR(256) NULL,
    source_country VARCHAR(10) NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_archived BOOLEAN NOT NULL DEFAULT false,
    
    INDEX ix_foods_name (canonical_name),
    INDEX ix_foods_barcode (barcode),
    INDEX ix_foods_source (source),
    UNIQUE (barcode, barcode_type) WHERE barcode IS NOT NULL
);
```

#### `food_nutrients`
Nutrient values per food: energy, macros, micros. Linked to nutrient code reference.

```sql
CREATE TABLE food_nutrients (
    food_id UUID NOT NULL,
    nutrient_code VARCHAR(20) NOT NULL,  -- "ENERGY_KCAL", "PROCNT", "FAT", "WATER", etc.
    amount_per_100g DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(50) NOT NULL,  -- "kcal", "g", "mg", "µg", "IU", "%"
    data_quality VARCHAR(50) NOT NULL CHECK (data_quality IN (
        'verified_database', 'label_ocr_confirmed', 'label_ocr_unconfirmed', 'ai_estimate', 'missing'
    )),
    source VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (food_id, nutrient_code),
    CONSTRAINT fk_nutrients_food FOREIGN KEY (food_id) REFERENCES foods(id) ON DELETE CASCADE,
    INDEX ix_nutrients_code (nutrient_code)
);
```

#### `food_entries`
Daily food diary entries: aggregate of meals.

```sql
CREATE TABLE food_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    eaten_at TIMESTAMP WITH TIME ZONE NOT NULL,
    meal_type VARCHAR(50) NOT NULL CHECK (meal_type IN ('breakfast', 'brunch', 'lunch', 'dinner', 'snack', 'other')),
    source_type VARCHAR(50) NOT NULL DEFAULT 'manual' CHECK (source_type IN ('manual', 'food_vision', 'text_parser', 'voice_parser')),
    notes TEXT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE NULL,
    is_deleted BOOLEAN NOT NULL DEFAULT false,
    
    CONSTRAINT fk_entries_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_entries_user_date (user_id, eaten_at),
    INDEX ix_entries_deleted (is_deleted, deleted_at)
);
```

#### `food_entry_items`
Individual foods within a meal; multiple items per entry. Denormalized nutrient totals.

```sql
CREATE TABLE food_entry_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    food_entry_id UUID NOT NULL,
    food_id UUID NOT NULL,
    portion_value DECIMAL(10, 2) NOT NULL,
    portion_unit VARCHAR(50) NOT NULL,  -- "g", "ml", "portion", "oz", "cup", etc.
    source_type VARCHAR(50) NOT NULL DEFAULT 'manual',
    ai_confidence VARCHAR(20) NULL CHECK (ai_confidence IN ('low', 'medium', 'high')),
    ai_assumptions TEXT NULL,  -- JSON array: ["assumed grilled, not fried", ...]
    calculated_nutrients JSONB NULL,  -- {"ENERGY_KCAL": 250, "PROCNT": 25.5, ...}
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_items_entry FOREIGN KEY (food_entry_id) REFERENCES food_entries(id) ON DELETE CASCADE,
    CONSTRAINT fk_items_food FOREIGN KEY (food_id) REFERENCES foods(id),
    INDEX ix_items_entry_food (food_entry_id, food_id)
);
```

#### `recipes`
User-created recipes: collection of foods with portions.

```sql
CREATE TABLE recipes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    name VARCHAR(256) NOT NULL,
    serving_count DECIMAL(10, 2) NOT NULL DEFAULT 1.0,
    instructions TEXT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT false,
    
    CONSTRAINT fk_recipes_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_recipes_user (user_id)
);
```

#### `recipe_ingredients`
Individual ingredients in a recipe.

```sql
CREATE TABLE recipe_ingredients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recipe_id UUID NOT NULL,
    food_id UUID NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(50) NOT NULL,
    ingredient_order INT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_ingredients_recipe FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    CONSTRAINT fk_ingredients_food FOREIGN KEY (food_id) REFERENCES foods(id),
    INDEX ix_ingredients_recipe (recipe_id)
);
```

---

### 3.4 Progress & Health Tracking

#### `weight_entries`
Historical weight measurements; always stored internally as kg.

```sql
CREATE TABLE weight_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    measured_at TIMESTAMP WITH TIME ZONE NOT NULL,
    weight_kg DECIMAL(6, 2) NOT NULL,
    source VARCHAR(50) NOT NULL DEFAULT 'manual' CHECK (source IN ('manual', 'apple_health', 'google_fit')),
    notes TEXT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT false,
    
    CONSTRAINT fk_weight_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_weight_user_date (user_id, measured_at),
    INDEX ix_weight_deleted (is_deleted)
);
```

#### `body_measurements`
Optional circumference measurements: waist, neck, hips, etc.

```sql
CREATE TABLE body_measurements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    measured_at TIMESTAMP WITH TIME ZONE NOT NULL,
    waist_cm DECIMAL(5, 2) NULL,
    neck_cm DECIMAL(5, 2) NULL,
    hips_cm DECIMAL(5, 2) NULL,
    chest_cm DECIMAL(5, 2) NULL,
    thigh_cm DECIMAL(5, 2) NULL,
    arm_cm DECIMAL(5, 2) NULL,
    notes TEXT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT false,
    
    CONSTRAINT fk_measurements_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_measurements_user_date (user_id, measured_at)
);
```

#### `body_scans` [Phase 2 Placeholder]
AI body composition analysis from photos. Result stored as JSON.

```sql
CREATE TABLE body_scans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    mode VARCHAR(50) NOT NULL DEFAULT 'quick' CHECK (mode IN ('quick', 'extended')),
    front_photo_id UUID NULL,
    side_photo_id UUID NULL,
    back_photo_id UUID NULL,
    result_json JSONB NULL,  -- {body_fat_estimate_range_pct, confidence, limitations, ...}
    model_id VARCHAR(100) NULL,
    model_version VARCHAR(50) NULL,
    prompt_version VARCHAR(50) NULL,
    confidence VARCHAR(20) NULL CHECK (confidence IN ('low', 'medium', 'high')),
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    error_message TEXT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT false,
    
    CONSTRAINT fk_scans_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_scans_front FOREIGN KEY (front_photo_id) REFERENCES media_objects(id) ON DELETE SET NULL,
    CONSTRAINT fk_scans_side FOREIGN KEY (side_photo_id) REFERENCES media_objects(id) ON DELETE SET NULL,
    CONSTRAINT fk_scans_back FOREIGN KEY (back_photo_id) REFERENCES media_objects(id) ON DELETE SET NULL,
    INDEX ix_scans_user_date (user_id, created_at),
    INDEX ix_scans_status (status)
);
```

#### `water_entries`
Daily water intake tracking.

```sql
CREATE TABLE water_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    logged_at TIMESTAMP WITH TIME ZONE NOT NULL,
    volume_ml INT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_deleted BOOLEAN NOT NULL DEFAULT false,
    
    CONSTRAINT fk_water_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_water_user_date (user_id, logged_at),
    INDEX ix_water_deleted (is_deleted)
);
```

---

### 3.5 Media & AI Processing

#### `media_objects`
Encrypted media file metadata. Actual file stored at `/data/media/{user_id}/{media_id}.bin`.

```sql
CREATE TABLE media_objects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    mime_type VARCHAR(50) NOT NULL,  -- "image/jpeg", "image/png", "image/webp"
    size_encrypted_bytes INT NOT NULL,
    size_original_bytes INT NOT NULL,
    hash_sha256 VARCHAR(64) NOT NULL UNIQUE,  -- SHA256 of original file
    nonce_hex VARCHAR(32) NOT NULL,  -- Encryption nonce (96-bit = 24 hex chars)
    retention_until TIMESTAMP WITH TIME ZONE NOT NULL,  -- GDPR retention cutoff
    deleted_at TIMESTAMP WITH TIME ZONE NULL,
    soft_deleted BOOLEAN NOT NULL DEFAULT false,
    thumbnail_id UUID NULL,  -- Self-referential for thumbnail
    purpose VARCHAR(100) NOT NULL,  -- "food_photo", "body_scan_front", "body_scan_side", "thumbnail"
    ai_analysis_job_id UUID NULL,  -- Link to analysis job
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_media_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_media_thumbnail FOREIGN KEY (thumbnail_id) REFERENCES media_objects(id) ON DELETE SET NULL,
    CONSTRAINT fk_media_job FOREIGN KEY (ai_analysis_job_id) REFERENCES ai_jobs(id) ON DELETE SET NULL,
    INDEX ix_media_user_created (user_id, created_at),
    INDEX ix_media_deleted (soft_deleted, retention_until),
    INDEX ix_media_hash (hash_sha256)
);
```

#### `ai_jobs`
Async AI processing tasks: food vision, text parsing, label OCR, etc.

```sql
CREATE TABLE ai_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key VARCHAR(256) NOT NULL UNIQUE,
    user_id UUID NOT NULL,
    task_type VARCHAR(50) NOT NULL CHECK (task_type IN (
        'food_vision', 'food_text_parser', 'label_ocr', 'nutrition_coach', 'progress_analyst', 'body_scan_analyst'
    )),
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'completed', 'failed', 'retryable')),
    model_id VARCHAR(100) NULL,
    model_route VARCHAR(100) NULL,  -- e.g., "auto/best-vision"
    attempts INT NOT NULL DEFAULT 0,
    input_hash VARCHAR(64) NULL,  -- Hash for idempotency
    output_hash VARCHAR(64) NULL,  -- Hash of result
    error_code VARCHAR(50) NULL,  -- e.g., "TIMEOUT", "INVALID_JSON", "429"
    error_message TEXT NULL,  -- Sanitized error details
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP WITH TIME ZONE NULL,
    completed_at TIMESTAMP WITH TIME ZONE NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_jobs_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX ix_jobs_user_type (user_id, task_type, status),
    INDEX ix_jobs_idempotency (idempotency_key),
    INDEX ix_jobs_created (created_at)
);
```

#### `ai_interactions`
Audit log of AI interactions: metadata only, NO raw images or sensitive text.

```sql
CREATE TABLE ai_interactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    ai_job_id UUID NULL,
    ai_mode VARCHAR(50) NOT NULL CHECK (ai_mode IN ('food_vision', 'text_parser', 'coach', 'analyst', 'other')),
    prompt_version VARCHAR(50) NOT NULL,
    input_metadata_json JSONB NULL,  -- Safe context: image_size, task_type, etc.
    output_metadata_json JSONB NULL,  -- Result summary: status, item_count, etc.
    model_route VARCHAR(100) NULL,
    latency_ms INT NOT NULL,
    tokens_used INT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_interactions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_interactions_job FOREIGN KEY (ai_job_id) REFERENCES ai_jobs(id) ON DELETE SET NULL,
    INDEX ix_interactions_user_date (user_id, created_at)
);
```

---

### 3.6 Notifications & Audit

#### `notification_preferences`
Per-user preferences for each notification type.

```sql
CREATE TABLE notification_preferences (
    user_id UUID NOT NULL,
    notification_type VARCHAR(100) NOT NULL,  -- "food_reminder", "water_reminder", "weight_reminder", etc.
    enabled BOOLEAN NOT NULL DEFAULT true,
    local_time TIME NULL,  -- e.g., 08:00
    weekdays JSONB NULL,  -- [0, 1, 2, ...] for Mon-Sun; NULL = every day
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (user_id, notification_type),
    CONSTRAINT fk_notif_prefs_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

#### `audit_events`
Immutable audit trail for sensitive operations: account deletion, data export, etc.

```sql
CREATE TABLE audit_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id UUID NULL,  -- User performing the action; NULL if system
    action VARCHAR(100) NOT NULL,  -- "user_created", "data_exported", "account_deleted", etc.
    entity_type VARCHAR(100) NOT NULL,  -- "user", "food_entry", "group", "media_object"
    entity_id UUID NULL,  -- ID of affected entity
    metadata_json JSONB NULL,  -- Safe context, NO secrets or PII
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_audit_actor FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX ix_audit_actor_date (actor_id, created_at),
    INDEX ix_audit_entity (entity_type, created_at),
    INDEX ix_audit_created (created_at)
);
```

#### `health_checks` [Diagnostics]
Historical health check results for OmniRoute and system diagnostics.

```sql
CREATE TABLE health_checks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    endpoint_url VARCHAR(256) NOT NULL,
    status_code INT NOT NULL,  -- HTTP status or diagnostic code
    latency_ms INT NOT NULL,
    available_models_count INT NULL,
    error_msg TEXT NULL,
    
    INDEX ix_health_timestamp (timestamp)
);
```

---

## 4. Indexes & Constraints

### Key Indexes for Performance

| Table | Columns | Purpose |
|---|---|---|
| `users` | `telegram_id` | Fast Telegram ID → UUID lookup |
| `users` | `created_at` | Pagination, diagnostics |
| `profiles` | — | Single-row lookups only (PK sufficient) |
| `goals` | `(user_id, is_active)` | Query active goals for user |
| `groups` | `owner_id` | List owner's groups |
| `group_members` | `user_id` | List user's memberships |
| `invites` | `(group_id, expires_at)` | Valid invites for group |
| `food_entries` | `(user_id, eaten_at)` | Diary queries |
| `food_entries` | `(is_deleted, deleted_at)` | Soft-delete purge queries |
| `weight_entries` | `(user_id, measured_at)` | Weight history graphs |
| `media_objects` | `(user_id, created_at)` | Media timeline |
| `media_objects` | `(soft_deleted, retention_until)` | Purge job queries |
| `ai_jobs` | `(user_id, task_type, status)` | Job monitoring |
| `ai_jobs` | `idempotency_key` | Idempotency deduplication |
| `ai_interactions` | `(user_id, created_at)` | Audit queries |
| `audit_events` | `(actor_id, created_at)` | User action history |
| `audit_events` | `(entity_type, created_at)` | Entity deletion audit trail |

### Foreign Key Constraints

All foreign keys use:
- `ON DELETE CASCADE` for user data (profiles, goals, entries, media, etc.)
- `ON DELETE SET NULL` only for optional references to audit actor or deleted jobs

### Unique Constraints

| Table.Column | Purpose |
|---|---|
| `users.telegram_id` | One user per Telegram ID |
| `consents.(user_id, consent_type)` | One consent record per type per user |
| `media_objects.hash_sha256` | Prevent duplicate file storage |
| `ai_jobs.idempotency_key` | Prevent duplicate AI job processing |
| `invites.token_hash` | One invite per token |

---

## 5. Enums & Reference Values

### Enum: `ConsentType`
- `terms` — Terms and conditions acceptance
- `data_processing` — General data processing
- `external_ai_processing` — Consent to send data to external AI providers
- `marketing` — Marketing communications

### Enum: `GoalType`
- `weight_loss`
- `muscle_gain`
- `recomposition`
- `maintain`

### Enum: `MealType`
- `breakfast`
- `brunch`
- `lunch`
- `dinner`
- `snack`
- `other`

### Enum: `DataQuality`
Nutrient source quality indicator:
- `verified_database` — From authoritative database (USDA, CRDB)
- `label_ocr_confirmed` — From product label, confirmed by user
- `label_ocr_unconfirmed` — Extracted by OCR, not confirmed
- `ai_estimate` — Model-generated estimate
- `missing` — Data unavailable

### Enum: `TaskType` (AI Jobs)
- `food_vision` — Analyze meal photo
- `food_text_parser` — Parse text input
- `label_ocr` — Read nutrition label
- `nutrition_coach` — Generate coaching advice
- `progress_analyst` — Analyze weight/calorie trends
- `body_scan_analyst` — Body composition analysis

### Enum: `SourceType` (Media & Entries)
- `manual` — User entered manually
- `food_vision` — AI photo analysis
- `text_parser` — Text parsing
- `voice_parser` — Voice message parsing

---

## 6. Data Retention & GDPR Compliance

### Soft Delete Workflow

1. **User deletes media**: Sets `media_objects.deleted_at = NOW()`, `soft_deleted = true`, `retention_until` unchanged
2. **User deletes account**: 
   - All `media_objects` marked soft-deleted with `retention_until = NOW()` (immediate purge window)
   - All food entries, weight entries, etc. marked soft-deleted
   - User record soft-deleted
3. **Daily purge job (3 AM UTC)**:
   - Finds all soft-deleted records where `retention_until < NOW()`
   - Hard-deletes from database
   - Removes files from filesystem (`/data/media/`)

### Retention Policy

| Data Type | Retention After Deletion |
|---|---|
| Food entries, weight | 365 days |
| Media files (photos) | 365 days (or user-specified) |
| Body scan results | 365 days |
| AI logs (ai_interactions) | 90 days |
| Backups | 30 days (encrypted separately) |
| Account data | 48 hours soft-delete before hard purge (user request expedites) |

### GDPR Data Subject Rights

- **Access**: Query all user data, export via `/api/v1/privacy/export`
- **Deletion**: User-initiated via `/api/v1/privacy/delete-account` → cascading soft delete
- **Portability**: Export in JSON/CSV format
- **Withdrawal of consent**: Update `consents.revoked_at`

---

## 7. Encryption & Security

### Media Encryption

- **Algorithm**: AES-256-GCM (Authenticated Encryption)
- **Key**: `MEDIA_ENCRYPTION_KEY` (32 bytes, env variable only)
- **Nonce**: Unique random 96-bit per file, stored in `media_objects.nonce_hex`
- **Associated data**: `{user_id}:{media_id}:{created_at}` for authenticated context
- **Storage**: Ciphertext at `/data/media/{user_id}/{media_id}.bin`, metadata in DB

### Database Security

- No passwords, API keys, or secrets stored in database
- All credentials in environment variables only
- Session tokens NOT stored in DB; JWT or opaque token with signature
- Database connection via SSL/TLS: `sslmode=require` in connection string

---

## 8. Deployment Notes

### Prerequisites

- PostgreSQL 15+ with `uuid-ossp` extension
- Alembic 1.13+ for migrations
- Python asyncpg driver
- Directory structure:
  ```
  /data/
  ├── media/           (chmod 0700, backend:backend)
  ├── thumbnails/      (chmod 0700, backend:backend)
  ├── temp/            (chmod 0700, backend:backend)
  └── backups/         (chmod 0700, backend:backend)
  ```

### Migration Execution

```bash
# Create database
createdb telegram_fitness_ai

# Run initial migration
alembic upgrade head

# Verify schema
psql -d telegram_fitness_ai -c "\dt"
```

### Idempotency

All migrations are idempotent. Running `alembic upgrade head` multiple times is safe:
- `IF NOT EXISTS` on table creation
- Constraint/index creation wrapped in conditional logic
- Downgrades explicitly remove objects

---

## 9. Notes & Gotchas

### Windows MSYS Compatibility

- Use forward-slash paths in Alembic operations: `C:/Users/main/...`
- PostgreSQL native driver accepts both `C:/` and `C:\\` paths
- Alembic config stored in `backend/migrations/alembic.ini`

### UUID Generation

- All `PRIMARY KEY` columns default to `gen_random_uuid()` (PostgreSQL native)
- No application-level UUID generation in migrations; let database handle it

### Cascading Deletes

- User deletion cascades to: profiles, goals, settings, consents, food entries, weight entries, media, groups (if owner), AI jobs, etc.
- Media deletion does NOT cascade to AI jobs; jobs reference deleted media via FK with `ON DELETE SET NULL`

### Soft Delete Queries

Always include soft-delete filter in application queries:
```python
# ✗ WRONG: Returns deleted entries
entries = session.query(FoodEntry).filter(FoodEntry.user_id == user_id).all()

# ✓ CORRECT: Excludes deleted entries
entries = session.query(FoodEntry).filter(
    FoodEntry.user_id == user_id,
    FoodEntry.is_deleted == False
).all()
```

---

## 10. Diagram Legend

| Symbol | Meaning |
|---|---|
| `PK:` | Primary Key |
| `FK:` | Foreign Key |
| `UNIQUE` | Unique Constraint |
| `INDEX` | B-tree Index (unless noted) |
| `NOT NULL` | Column cannot be NULL |
| `NULL` | Column can be NULL |
| `DEFAULT` | Default value |
| `CHECK` | Check constraint |
| `ON DELETE CASCADE` | Delete child when parent deleted |
| `ON DELETE SET NULL` | Set to NULL when parent deleted |

---

**End of DATABASE_SCHEMA.md**
