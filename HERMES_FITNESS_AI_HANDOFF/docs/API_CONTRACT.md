# API_CONTRACT.md — Telegram Fitness AI Backend

**Version:** 1.0  
**Date:** 2026-12-01  
**Base URL:** `/api/v1`  
**Status:** Design Phase (ARCH-001)

---

## Overview

All endpoints are prefixed with `/api/v1`. Responses use HTTP status codes per REST conventions. Authentication via Telegram `initData` (Mini App) or session token. Errors return structured JSON with correlation ID for debugging.

---

## 1. Authentication

### POST /auth/telegram

Verify Telegram Mini App `initData` and establish backend session.

**Request**
```json
{
  "initData": "query_id=...&user=%7B%22id%22%3A123...&auth_date=...&hash=...",
  "platform": "web_app"
}
```

**Response** (200 OK)
```json
{
  "session_token": "eyJ...",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "telegram_id": 123456789,
  "username": "alice_fitness",
  "is_new_user": false,
  "expires_in": 900,
  "created_at": "2026-12-01T12:05:09Z"
}
```

**Errors**
- `400 Bad Request`: Missing/invalid `initData`
- `401 Unauthorized`: Signature mismatch or `auth_date` > TTL (default 15 min)
- `403 Forbidden`: User not in allowlist (MVP mode) or invite not accepted

**Notes**
- Backend verifies HMAC-SHA256 per [Telegram official](https://core.telegram.org/bots/webapps#validating-data-received-from-the-web-app)
- Session token is JWT or opaque; refresh strategy per backend config
- Idempotent for same client within grace period (5 minutes)

---

## 2. User & Profile

### GET /me

Retrieve current authenticated user profile and goals.

**Headers**
```
Authorization: Bearer {session_token}
```

**Response** (200 OK)
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "telegram_id": 123456789,
  "username": "alice_fitness",
  "created_at": "2026-11-15T10:00:00Z",
  "profile": {
    "height_cm": 165,
    "date_of_birth": "1990-05-20",
    "age_years": 36,
    "activity_level": "moderate",
    "weight_unit": "kg",
    "volume_unit": "ml",
    "timezone": "Europe/Moscow"
  },
  "current_goal": {
    "goal_type": "weight_loss",
    "target_weight_kg": 65,
    "target_date": "2027-03-01",
    "calorie_target": 1800,
    "macro_targets": {
      "protein_g": 120,
      "fat_g": 60,
      "carbs_g": 200
    },
    "algorithm_version": "v1.0"
  },
  "consent_status": {
    "terms_accepted": true,
    "terms_version": "1.0",
    "ai_photo_processing": true,
    "ai_photo_processing_provider": "external",
    "last_update": "2026-11-15T10:00:00Z"
  }
}
```

**Errors**
- `401 Unauthorized`: Invalid/expired token
- `404 Not Found`: User deleted

---

### PATCH /me/profile

Update user profile and settings.

**Request**
```json
{
  "height_cm": 165,
  "date_of_birth": "1990-05-20",
  "activity_level": "moderate",
  "weight_unit": "kg",
  "volume_unit": "ml",
  "timezone": "Europe/Moscow"
}
```

**Response** (200 OK)
```json
{
  "profile": { /* updated profile */ },
  "updated_at": "2026-12-01T12:05:09Z"
}
```

**Errors**
- `400 Bad Request`: Invalid field (e.g., height < 100 cm or > 250 cm)
- `401 Unauthorized`: Invalid token

---

### GET /settings/notifications

Get notification preferences for all types.

**Response** (200 OK)
```json
[
  {
    "notification_type": "meals",
    "enabled": true,
    "local_time": "09:00",
    "weekdays": [1, 2, 3, 4, 5, 6, 0],
    "quiet_hours": { "start": "22:00", "end": "08:00" }
  },
  {
    "notification_type": "water",
    "enabled": true,
    "local_time": "14:00",
    "weekdays": [1, 2, 3, 4, 5, 6, 0],
    "quiet_hours": { "start": "22:00", "end": "08:00" }
  },
  {
    "notification_type": "weight",
    "enabled": false,
    "local_time": null,
    "weekdays": null,
    "quiet_hours": null
  },
  {
    "notification_type": "daily_summary",
    "enabled": true,
    "local_time": "21:00",
    "weekdays": [1, 2, 3, 4, 5, 6, 0],
    "quiet_hours": { "start": "22:00", "end": "08:00" }
  }
]
```

**Supported types**: meals, water, weight, body_measurements, workouts, recovery, daily_summary, weekly_summary

---

### PATCH /settings/notifications

Update notification preferences.

**Request**
```json
[
  {
    "notification_type": "meals",
    "enabled": true,
    "local_time": "09:30",
    "weekdays": [1, 2, 3, 4, 5]
  },
  {
    "notification_type": "water",
    "enabled": false
  }
]
```

**Response** (200 OK)
```json
[ /* updated preferences */ ]
```

---

## 3. Food & Nutrition

### GET /food/entries?from=YYYY-MM-DD&to=YYYY-MM-DD

Retrieve food diary entries within date range.

**Query Parameters**
- `from`: Start date (default: today)
- `to`: End date (default: today)
- `meal_type`: Filter by meal (breakfast, lunch, dinner, snack) — optional

**Response** (200 OK)
```json
{
  "entries": [
    {
      "id": "food-entry-uuid",
      "eaten_at": "2026-12-01T12:30:00Z",
      "meal_type": "lunch",
      "items": [
        {
          "food_id": "food-uuid",
          "name": "Chicken breast",
          "brand": null,
          "portion_value": 150,
          "portion_unit": "g",
          "source_type": "manual",
          "nutrients": {
            "energy_kcal": 245,
            "protein_g": 52,
            "fat_g": 3.7,
            "carbs_g": 0,
            "fiber_g": 0,
            "sodium_mg": 73
          }
        }
      ],
      "total_nutrients": {
        "energy_kcal": 245,
        "protein_g": 52,
        "fat_g": 3.7,
        "carbs_g": 0,
        "fiber_g": 0,
        "sodium_mg": 73,
        "extended_profile": { /* additional vitamins/minerals if available */ }
      },
      "photos": [
        {
          "photo_id": "media-uuid",
          "uploaded_at": "2026-12-01T12:25:00Z",
          "analysis_job_id": "ai-job-uuid"
        }
      ]
    }
  ],
  "date_range": { "from": "2026-12-01", "to": "2026-12-01" },
  "summary": {
    "total_entries": 3,
    "total_nutrients": { /* day totals */ }
  }
}
```

---

### POST /food/entries

Create a confirmed food entry (after user confirms AI analysis or manual entry).

**Request**
```json
{
  "eaten_at": "2026-12-01T12:30:00Z",
  "meal_type": "lunch",
  "items": [
    {
      "food_id": "food-uuid-or-custom-id",
      "portion_value": 150,
      "portion_unit": "g"
    },
    {
      "food_id": "food-uuid-2",
      "portion_value": 1,
      "portion_unit": "portion"
    }
  ],
  "source_type": "manual",
  "ai_analysis_job_id": "ai-job-uuid"
}
```

**Response** (201 Created)
```json
{
  "id": "food-entry-uuid",
  "eaten_at": "2026-12-01T12:30:00Z",
  "meal_type": "lunch",
  "items": [ /* full items with calculated nutrients */ ],
  "total_nutrients": { /* aggregated */ },
  "created_at": "2026-12-01T12:05:09Z"
}
```

**Errors**
- `400 Bad Request`: Invalid food_id, portion, meal_type
- `404 Not Found`: Food not found in database
- `409 Conflict`: AI job already processed or not found

---

### POST /food/analyze-image

Submit food photo for AI analysis (async).

**Request** (multipart/form-data or JSON)
```json
{
  "image": "base64_encoded_image_data",
  "image_format": "jpeg",
  "consent_to_external_processing": true,
  "meal_type_hint": "lunch"
}
```

or multipart:
```
POST /food/analyze-image
Content-Type: multipart/form-data

image=<binary> (max 50 MB)
consent_to_external_processing=true
meal_type_hint=lunch
```

**Response** (202 Accepted)
```json
{
  "job_id": "ai-job-uuid",
  "status": "pending",
  "created_at": "2026-12-01T12:05:09Z",
  "estimated_wait_seconds": 30,
  "poll_url": "/api/v1/food/jobs/ai-job-uuid"
}
```

**Errors**
- `400 Bad Request`: Missing image, invalid format, >50 MB
- `413 Payload Too Large`: Image exceeds size limit
- `422 Unprocessable Entity`: consent_to_external_processing not set

**Notes**
- Image stored encrypted, EXIF removed immediately
- Minimal-resolution copy sent to OmniRoute
- Backend does NOT return raw image in any response
- User must poll `/food/jobs/{job_id}` for result

---

### GET /food/jobs/{job_id}

Poll status of an AI analysis job.

**Response** (200 OK, job pending)
```json
{
  "job_id": "ai-job-uuid",
  "status": "processing",
  "task_type": "food_vision",
  "created_at": "2026-12-01T12:05:09Z",
  "started_at": "2026-12-01T12:05:15Z",
  "progress_percent": 50,
  "estimated_completion_seconds": 15
}
```

**Response** (200 OK, job complete)
```json
{
  "job_id": "ai-job-uuid",
  "status": "success",
  "task_type": "food_vision",
  "created_at": "2026-12-01T12:05:09Z",
  "completed_at": "2026-12-01T12:05:40Z",
  "result": {
    "status": "needs_confirmation",
    "items": [
      {
        "candidate_name": "Grilled chicken breast",
        "estimated_portion_g": 150,
        "portion_range_g": [120, 180],
        "preparation": "grilled",
        "confidence": "high",
        "database_candidates": [
          {
            "food_id": "food-uuid",
            "name": "Chicken breast",
            "brand": null,
            "source": "USDA",
            "match_score": 0.95
          }
        ],
        "questions_for_user": [
          "Is the chicken seasoned? This may affect sodium content."
        ]
      }
    ],
    "assumptions": [
      "Assumed room-temperature lighting; may affect portion estimate"
    ],
    "warnings": []
  }
}
```

**Response** (200 OK, job failed)
```json
{
  "job_id": "ai-job-uuid",
  "status": "failed",
  "task_type": "food_vision",
  "error": {
    "code": "MODEL_TIMEOUT",
    "message": "OmniRoute took >90 seconds to respond. Please try again.",
    "user_action": "retry"
  }
}
```

**Status values**: pending, processing, success, failed

**Error codes**: 
- `MODEL_TIMEOUT`: OmniRoute slow or unavailable
- `MALFORMED_OUTPUT`: Model returned invalid JSON
- `IMAGE_TOO_SMALL`: < 480p
- `NO_FOOD_DETECTED`: Model could not identify food
- `UNSUPPORTED_FORMAT`: Image format not supported

---

### POST /food/parse-text

Parse textual food input into structured items.

**Request**
```json
{
  "text": "овсянка 70г, молоко 200мл, банан половина",
  "meal_type_hint": "breakfast"
}
```

**Response** (200 OK)
```json
{
  "status": "success",
  "items": [
    {
      "name": "Oatmeal",
      "portion_value": 70,
      "portion_unit": "g",
      "source": "text_parser",
      "confidence": "high",
      "database_candidates": [
        {
          "food_id": "food-uuid",
          "name": "Oatmeal, dry",
          "source": "USDA",
          "match_score": 0.98
        }
      ]
    },
    {
      "name": "Milk",
      "portion_value": 200,
      "portion_unit": "ml",
      "confidence": "high",
      "database_candidates": [...]
    },
    {
      "name": "Banana",
      "portion_value": 0.5,
      "portion_unit": "piece",
      "confidence": "medium",
      "database_candidates": [...]
    }
  ],
  "ambiguities": [
    "Portion unit for 'половина' inferred as 'piece'. Confirm?"
  ]
}
```

**Errors**
- `400 Bad Request`: Empty text
- `422 Unprocessable Entity`: Cannot parse text (too ambiguous)

---

### GET /foods/search?q=...&limit=20

Search food database by name/brand.

**Query Parameters**
- `q`: Search string (required)
- `limit`: Max results (default: 20, max: 100)
- `source`: Filter by source (USDA, USDA_legacy, user_custom, etc.) — optional

**Response** (200 OK)
```json
{
  "query": "chicken",
  "results": [
    {
      "food_id": "food-uuid",
      "name": "Chicken breast",
      "brand": null,
      "barcode": null,
      "source": "USDA",
      "nutrients_count": 24,
      "preview_nutrients": {
        "energy_kcal_per_100g": 165,
        "protein_g_per_100g": 31,
        "fat_g_per_100g": 3.6,
        "carbs_g_per_100g": 0
      }
    }
  ],
  "total_count": 42,
  "has_more": true
}
```

---

### POST /foods/custom

Create a custom food entry for user (not in database).

**Request**
```json
{
  "name": "Mom's special pasta sauce",
  "brand": null,
  "nutrients": [
    { "nutrient_code": "ENERGY", "amount_per_100g": 150, "unit": "kcal" },
    { "nutrient_code": "PROTEIN", "amount_per_100g": 5, "unit": "g" },
    { "nutrient_code": "FAT", "amount_per_100g": 8, "unit": "g" },
    { "nutrient_code": "CARBS", "amount_per_100g": 15, "unit": "g" }
  ]
}
```

**Response** (201 Created)
```json
{
  "food_id": "food-custom-uuid",
  "name": "Mom's special pasta sauce",
  "source": "user_custom",
  "owner_id": "user-uuid",
  "nutrients": [ /* as provided */ ],
  "created_at": "2026-12-01T12:05:09Z"
}
```

---

## 4. Progress & Statistics

### GET /dashboard?date=YYYY-MM-DD

Retrieve daily dashboard (aggregated nutrition, quick stats, AI insight).

**Query Parameters**
- `date`: Target date (default: today, UTC then converted to user's timezone)

**Response** (200 OK)
```json
{
  "date": "2026-12-01",
  "user_timezone": "Europe/Moscow",
  "goals": {
    "calories": 1800,
    "protein_g": 120,
    "fat_g": 60,
    "carbs_g": 200
  },
  "logged": {
    "calories": 1620,
    "protein_g": 95,
    "fat_g": 52,
    "carbs_g": 190,
    "fiber_g": 18
  },
  "remaining": {
    "calories": 180,
    "protein_g": 25,
    "fat_g": 8,
    "carbs_g": 10
  },
  "water_ml": 2200,
  "water_goal_ml": 2000,
  "weight_kg": 72.5,
  "weight_change_vs_last": -0.3,
  "meals": [
    {
      "meal_type": "breakfast",
      "entries": [
        {
          "id": "food-entry-uuid",
          "name": "Oatmeal with milk",
          "portions": "1 bowl",
          "calories": 280,
          "macros": { "protein": 10, "fat": 8, "carbs": 42 }
        }
      ]
    }
  ],
  "quick_actions": [
    { "action": "log_food", "label": "Add Meal", "icon": "camera" },
    { "action": "log_water", "label": "Water +250ml", "icon": "water" },
    { "action": "log_weight", "label": "Weigh In", "icon": "scale" }
  ],
  "ai_insight": {
    "mode": "daily_summary",
    "text": "You're on track! 90% adherence today. Protein slightly below target — consider a snack.",
    "confidence": "high",
    "data_points": ["calories", "protein", "adherence"],
    "generated_at": "2026-12-01T12:05:09Z"
  },
  "notifications": {
    "pending": [],
    "skipped_reason": "quiet_hours"
  }
}
```

---

### POST /water

Log water intake.

**Request**
```json
{
  "volume_ml": 250,
  "logged_at": "2026-12-01T12:30:00Z"
}
```

**Response** (201 Created)
```json
{
  "logged_at": "2026-12-01T12:30:00Z",
  "volume_ml": 250,
  "daily_total_ml": 1500,
  "daily_goal_ml": 2000
}
```

---

### POST /weight

Log weight entry.

**Request**
```json
{
  "weight_kg": 72.5,
  "measured_at": "2026-12-01T08:00:00Z"
}
```

**Response** (201 Created)
```json
{
  "id": "weight-entry-uuid",
  "weight_kg": 72.5,
  "measured_at": "2026-12-01T08:00:00Z",
  "change_vs_previous_kg": -0.3,
  "trend_direction": "down",
  "created_at": "2026-12-01T12:05:09Z"
}
```

---

### GET /stats/summary?period=week

Retrieve aggregated statistics over a period.

**Query Parameters**
- `period`: week | month | all (default: week)
- `date_to`: End date (default: today)

**Response** (200 OK)
```json
{
  "period": "week",
  "date_from": "2026-11-25",
  "date_to": "2026-12-01",
  "statistics": {
    "avg_calories": 1750,
    "avg_protein_g": 100,
    "avg_fat_g": 55,
    "avg_carbs_g": 190,
    "avg_weight_kg": 72.6,
    "adherence_percent": 85
  },
  "trends": {
    "weight": {
      "start_kg": 72.8,
      "end_kg": 72.5,
      "change_kg": -0.3,
      "trend": "down",
      "sample_points": [
        { "date": "2026-11-25", "weight_kg": 72.8 },
        { "date": "2026-11-28", "weight_kg": 72.6 },
        { "date": "2026-12-01", "weight_kg": 72.5 }
      ]
    },
    "calories": {
      "avg": 1750,
      "max": 1950,
      "min": 1550,
      "consistency": "good"
    }
  },
  "achievements": [
    "Exceeded protein goal 5 times this week",
    "Logged 6 out of 7 days"
  ]
}
```

---

## 5. Groups & Invites

### POST /groups/invites

Create an invite link (admin only).

**Request**
```json
{
  "group_id": "group-uuid",
  "role": "Member",
  "expires_in_days": 7,
  "max_uses": 10
}
```

**Response** (201 Created)
```json
{
  "invite_token": "abc123def456",
  "invite_url": "https://t.me/fitness_bot/app?invite=abc123def456",
  "group_id": "group-uuid",
  "role": "Member",
  "expires_at": "2026-12-08T12:05:09Z",
  "max_uses": 10,
  "current_uses": 0
}
```

---

### POST /groups/join

Accept an invite to join a group.

**Request**
```json
{
  "invite_token": "abc123def456"
}
```

**Response** (200 OK)
```json
{
  "group_id": "group-uuid",
  "group_name": "Fitness Friends",
  "role": "Member",
  "member_count": 8,
  "joined_at": "2026-12-01T12:05:09Z"
}
```

**Errors**
- `404 Not Found`: Invalid invite token
- `410 Gone`: Invite expired or max uses reached
- `409 Conflict`: User already member

---

### GET /groups

List groups user is member of.

**Response** (200 OK)
```json
[
  {
    "group_id": "group-uuid",
    "name": "Fitness Friends",
    "owner_id": "user-uuid",
    "member_count": 8,
    "your_role": "Member",
    "joined_at": "2026-11-15T10:00:00Z",
    "shared_data": {
      "weight": false,
      "photos": false,
      "ai_insights": false
    }
  }
]
```

---

## 6. Privacy & Export

### POST /privacy/export

Request data export (async).

**Request**
```json
{
  "include_photos": true,
  "include_ai_logs": false,
  "format": "json"
}
```

**Response** (202 Accepted)
```json
{
  "job_id": "export-job-uuid",
  "status": "pending",
  "created_at": "2026-12-01T12:05:09Z",
  "estimated_completion_minutes": 5,
  "expires_in_hours": 72
}
```

---

### GET /privacy/export/{job_id}

Check export job status.

**Response** (200 OK, complete)
```json
{
  "job_id": "export-job-uuid",
  "status": "ready",
  "download_url": "https://..../export-abc123.zip",
  "size_mb": 25.5,
  "created_at": "2026-12-01T12:05:09Z",
  "expires_at": "2026-12-04T12:05:09Z",
  "checksum_sha256": "abc123..."
}
```

---

### POST /privacy/delete-account

Request account deletion.

**Request**
```json
{
  "confirm_code": "DELETE_MY_DATA",
  "reason": "No longer using the app"
}
```

**Response** (202 Accepted)
```json
{
  "status": "deletion_scheduled",
  "scheduled_for": "2026-12-03T12:05:09Z",
  "deletion_in_hours": 48,
  "can_cancel_until": "2026-12-02T12:05:09Z",
  "details": {
    "data_deleted": ["profile", "diary", "photos", "ai_logs"],
    "data_retained": ["audit_log (anonymized)", "backup (90 days)"],
    "legal_basis": "user_request"
  }
}
```

---

## 7. Health & Admin

### GET /health/live

Liveness probe (is backend running?).

**Response** (200 OK)
```json
{
  "status": "ok",
  "timestamp": "2026-12-01T12:05:09Z"
}
```

**Response** (503 Service Unavailable)
```json
{
  "status": "critical_failure"
}
```

---

### GET /health/ready

Readiness probe (all dependencies OK?).

**Response** (200 OK)
```json
{
  "status": "ready",
  "timestamp": "2026-12-01T12:05:09Z",
  "checks": {
    "database": {
      "ok": true,
      "latency_ms": 12,
      "last_checked": "2026-12-01T12:05:08Z"
    },
    "redis": {
      "ok": true,
      "latency_ms": 3,
      "queue_depth": 2
    },
    "omniroute": {
      "ok": true,
      "available_models_count": 5,
      "latency_ms": 45,
      "last_checked": "2026-12-01T12:04:50Z"
    },
    "telegram_bot": {
      "ok": true,
      "polling_active": true,
      "last_update_seconds_ago": 2
    }
  }
}
```

**Response** (503 Service Unavailable, degraded)
```json
{
  "status": "degraded",
  "timestamp": "2026-12-01T12:05:09Z",
  "checks": {
    "database": {
      "ok": true,
      "latency_ms": 12
    },
    "redis": {
      "ok": false,
      "error": "Connection refused",
      "severity": "high"
    },
    "omniroute": {
      "ok": false,
      "error": "HTTP 503 from OmniRoute",
      "severity": "medium"
    }
  }
}
```

---

## 8. Error Handling

All errors return JSON with standard structure:

```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Food with id abc123 not found",
    "details": {
      "field": "food_id",
      "attempted_value": "abc123"
    },
    "request_id": "req-12345-abcde",
    "timestamp": "2026-12-01T12:05:09Z"
  }
}
```

**Common error codes**:
- `BAD_REQUEST` (400)
- `UNAUTHORIZED` (401)
- `FORBIDDEN` (403)
- `RESOURCE_NOT_FOUND` (404)
- `CONFLICT` (409)
- `UNPROCESSABLE_ENTITY` (422)
- `RATE_LIMIT_EXCEEDED` (429)
- `INTERNAL_SERVER_ERROR` (500)
- `SERVICE_UNAVAILABLE` (503)

---

## 9. Data Types & Enums

### Enums

**MealType**: breakfast, lunch, dinner, snack

**GoalType**: weight_loss, weight_gain, muscle_building, maintenance, general_health, athletic_performance

**Role**: Owner, Admin, Moderator, Member

**NotificationType**: meals, water, weight, body_measurements, workouts, recovery, daily_summary, weekly_summary

**NutrientSource**: verified_database, label_ocr_confirmed, label_ocr_unconfirmed, ai_estimate, missing

**ActivityLevel**: sedentary, lightly_active, moderately_active, very_active, extremely_active

---

## 10. Pydantic Schema Examples

Backend uses Pydantic v2 for all request/response validation.

```python
# Request schema
class FoodAnalysisRequest(BaseModel):
    image: bytes
    consent_to_external_processing: bool
    meal_type_hint: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "image": "base64_encoded...",
                "consent_to_external_processing": True,
                "meal_type_hint": "lunch"
            }
        }

# Response schema
class FoodEntryResponse(BaseModel):
    id: UUID
    eaten_at: datetime
    meal_type: str
    items: List[FoodItemResponse]
    total_nutrients: NutrientProfile
    created_at: datetime

class NutrientProfile(BaseModel):
    energy_kcal: float
    protein_g: float
    fat_g: float
    carbs_g: float
    fiber_g: Optional[float] = None
    extended_profile: Optional[Dict[str, float]] = None
```

---

## 11. Rate Limiting

- **Anonymous**: 10 requests/minute per IP
- **Authenticated**: 100 requests/minute per session
- **AI endpoints** (`/food/analyze-image`): 20 jobs/hour per user

Returns `429 Too Many Requests` with `Retry-After` header.

---

## 12. Pagination

All list endpoints support pagination:

```json
{
  "items": [ /* data */ ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_count": 150,
    "has_next": true,
    "has_previous": false
  }
}
```

Query parameters: `?page=1&page_size=20`

---

**End of API_CONTRACT.md**
