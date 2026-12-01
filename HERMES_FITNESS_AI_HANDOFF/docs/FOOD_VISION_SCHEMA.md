# FOOD_VISION_SCHEMA.md — Food Analysis AI Response Format

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** Design Phase (ARCH-001 Resolution — GAP-3)  
**Audience:** Backend developers, AI integration engineers

---

## 1. Overview

Food Vision is a specialized AI mode that analyzes images of meals and returns structured JSON (never free text). This document defines:

1. **Pydantic schema** for all food vision request/response
2. **Confidence levels** and uncertainty representation
3. **Database candidates** for user confirmation
4. **Assumptions & questions** for clarification
5. **Validation rules** before saving to diary

---

## 2. Food Vision Request Schema

```python
from pydantic import BaseModel, Field
from typing import Optional
import base64

class FoodVisionRequest(BaseModel):
    """
    Request to analyze a food image.
    """
    image_data: str = Field(
        ...,
        description="Base64-encoded image (JPEG, PNG, WebP)",
        min_length=100,
        max_length=10_000_000  # ~7.5 MB max
    )
    
    image_format: str = Field(
        ...,
        description="mime type: image/jpeg, image/png, image/webp"
    )
    
    user_context: Optional[dict] = Field(
        None,
        description="Optional context: user preferences, dietary restrictions (not personal data)"
    )
    
    consent_to_external_processing: bool = Field(
        ...,
        description="Explicit consent to send image to external AI provider (if applicable)"
    )
    
    model_config = {"json_schema_extra": {
        "example": {
            "image_data": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADU...",
            "image_format": "image/jpeg",
            "consent_to_external_processing": True
        }
    }}
```

---

## 3. Food Vision Response Schema

### 3.1 Confidence Level Enum

```python
from enum import Enum

class ConfidenceLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
```

### 3.2 Analysis Status Enum

```python
class AnalysisStatus(str, Enum):
    OK = "ok"  # Analysis successful, user can confirm
    NEEDS_CONFIRMATION = "needs_confirmation"  # Ambiguous items, ask user
    INSUFFICIENT_DATA = "insufficient_data"  # Image too blurry/dark, cannot analyze
```

### 3.3 Food Candidate (from Database)

```python
class DatabaseCandidate(BaseModel):
    """
    A matching food from the database that user can select.
    """
    food_id: str = Field(..., description="UUID from foods table")
    name: str = Field(..., description="Canonical food name")
    brand: Optional[str] = Field(None, description="Brand (if applicable)")
    barcode: Optional[str] = Field(None, description="EAN/UPC (if in DB)")
    nutrients_available: bool = Field(..., description="Has nutrition data?")
    source: str = Field(..., description="USDA, CRDB, label_ocr, ai_estimate")
    confidence_match: ConfidenceLevel = Field(
        ...,
        description="How well this DB entry matches the visual estimate"
    )
```

### 3.4 Detected Food Item

```python
class FoodVisionItem(BaseModel):
    """
    One detected food in the image.
    """
    candidate_name: str = Field(
        ...,
        description="Detected food name (e.g., 'Grilled chicken breast')"
    )
    
    estimated_portion_g: float = Field(
        ...,
        description="Best estimate of weight in grams",
        gt=0, le=5000
    )
    
    portion_range_g: tuple[float, float] = Field(
        ...,
        description="Plausible range (low, high) in grams"
    )
    
    preparation: Optional[str] = Field(
        None,
        description="Preparation method: 'grilled', 'fried', 'boiled', 'raw', etc."
    )
    
    confidence: ConfidenceLevel = Field(
        ...,
        description="Model confidence in this identification"
    )
    
    database_candidates: list[DatabaseCandidate] = Field(
        default_factory=list,
        description="Matching foods from DB; user picks one to confirm"
    )
    
    visual_quality: Optional[str] = Field(
        None,
        description="Quality indicators: 'clear', 'partial_visibility', 'blurred', 'occluded'"
    )
    
    assumptions: list[str] = Field(
        default_factory=list,
        description="Assumptions made during detection (e.g., 'Assumed grilled, not fried')"
    )
```

### 3.5 Full Response

```python
class FoodVisionResult(BaseModel):
    """
    Complete food vision analysis result.
    """
    status: AnalysisStatus = Field(
        ...,
        description="Analysis outcome"
    )
    
    items: list[FoodVisionItem] = Field(
        default_factory=list,
        description="Detected foods in image"
    )
    
    assumptions: list[str] = Field(
        default_factory=list,
        description="Global assumptions about image (lighting, angle, etc.)"
    )
    
    questions_for_user: list[str] = Field(
        default_factory=list,
        description="Ambiguities requiring user input (e.g., 'Is this milk or yogurt?')"
    )
    
    warnings: list[str] = Field(
        default_factory=list,
        description="Quality warnings (e.g., 'Image is blurry, estimate may be inaccurate')"
    )
    
    model_id: str = Field(
        ...,
        description="Model used: 'auto/best-vision', 'auto/pro-vision', etc."
    )
    
    model_version: str = Field(
        ...,
        description="Model version/date for reproducibility"
    )
    
    prompt_version: str = Field(
        ...,
        description="Food Vision prompt version used"
    )
    
    latency_ms: int = Field(
        ...,
        description="Milliseconds to process"
    )
    
    image_hash: str = Field(
        ...,
        description="SHA256 of original image (for deduplication)"
    )
    
    model_config = {"json_schema_extra": {
        "example": {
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
                            "food_id": "food-uuid-1",
                            "name": "Chicken breast (grilled)",
                            "nutrients_available": True,
                            "source": "USDA",
                            "confidence_match": "high"
                        }
                    ],
                    "visual_quality": "clear",
                    "assumptions": ["Assumed 100% chicken, no breading"]
                },
                {
                    "candidate_name": "White rice",
                    "estimated_portion_g": 180,
                    "portion_range_g": [150, 220],
                    "preparation": "boiled",
                    "confidence": "medium",
                    "database_candidates": [
                        {
                            "food_id": "food-uuid-2",
                            "name": "Rice (white, cooked)",
                            "nutrients_available": True,
                            "source": "USDA",
                            "confidence_match": "medium"
                        },
                        {
                            "food_id": "food-uuid-3",
                            "name": "Rice (jasmine, cooked)",
                            "nutrients_available": True,
                            "source": "CRDB",
                            "confidence_match": "low"
                        }
                    ],
                    "visual_quality": "clear",
                    "assumptions": ["Assumed rice, not couscous or quinoa"]
                }
            ],
            "assumptions": [
                "Light source from above (natural lighting)"
            ],
            "questions_for_user": [
                "Is the rice white or jasmine?",
                "Is the chicken grilled or pan-fried?"
            ],
            "warnings": [],
            "model_id": "auto/best-vision",
            "model_version": "2026-12-01",
            "prompt_version": "1.0",
            "latency_ms": 1250,
            "image_hash": "abcdef0123456789..."
        }
    }}
```

---

## 4. Validation Rules

### 4.1 Before Saving to Food Diary

```python
async def validate_and_confirm_food_entry(
    result: FoodVisionResult,
    user_confirmations: dict,  # {item_index: food_id}
    session
) -> "FoodEntry":
    """
    Validate AI analysis and user confirmations, then create food entry.
    
    Args:
        result: FoodVisionResult from AI
        user_confirmations: { 0: "food-uuid-1", 1: "food-uuid-2" }
        session: DB session
    
    Returns:
        FoodEntry ORM object (not yet committed)
    
    Raises:
        ValidationError if any item is unconfirmed or invalid
    """
    
    # 1. Check all items have user confirmation
    if len(user_confirmations) < len(result.items):
        raise ValidationError(
            f"Missing confirmations for {len(result.items) - len(user_confirmations)} items"
        )
    
    # 2. Validate each confirmation
    confirmed_items = []
    for idx, item in enumerate(result.items):
        food_id = user_confirmations.get(idx)
        
        if not food_id:
            raise ValidationError(f"Item {idx} requires user confirmation")
        
        # 3. Verify food exists in DB
        food = await session.get(Food, food_id)
        if not food:
            raise ValidationError(f"Food {food_id} not found in database")
        
        # 4. Verify food has nutrition data
        if not food.nutrients:
            raise ValidationError(
                f"Food {food_id} has no nutrition data; cannot add to diary"
            )
        
        # 5. Validate portion is reasonable
        if not (item.portion_range_g[0] <= item.estimated_portion_g <= item.portion_range_g[1]):
            raise ValidationError(
                f"Portion {item.estimated_portion_g}g outside range {item.portion_range_g}"
            )
        
        confirmed_items.append({
            "food": food,
            "portion_g": item.estimated_portion_g,
            "source_type": "food_vision",
            "ai_confidence": item.confidence.value,
            "ai_assumptions": item.assumptions
        })
    
    # 6. Create FoodEntry
    entry = FoodEntry(
        user_id=user_id,
        eaten_at=datetime.utcnow(),
        meal_type="snack",  # Default; can be updated by user
        source_type="food_vision"
    )
    
    for item_data in confirmed_items:
        entry_item = FoodEntryItem(
            food=item_data["food"],
            portion_value=item_data["portion_g"],
            portion_unit="g",
            source_type=item_data["source_type"],
            ai_confidence=item_data["ai_confidence"],
            ai_assumptions=item_data["ai_assumptions"]
        )
        entry.items.append(entry_item)
    
    return entry
```

---

## 5. Database Schema

```python
# In backend/migrations/versions/XXX_food_vision_tables.py

def upgrade():
    op.create_table(
        'food_entry_items',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('food_entry_id', sa.String(36), sa.ForeignKey('food_entries.id', ondelete='CASCADE')),
        sa.Column('food_id', sa.String(36), sa.ForeignKey('foods.id')),
        sa.Column('portion_value', sa.Float, nullable=False),
        sa.Column('portion_unit', sa.String(20), nullable=False),  # g, ml, portion, etc.
        sa.Column('source_type', sa.String(50), nullable=False),  # manual, food_vision, ocr_parser, etc.
        sa.Column('ai_confidence', sa.String(20), nullable=True),  # low, medium, high
        sa.Column('ai_assumptions', sa.Text, nullable=True),  # JSON array
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Index('ix_entry_food', 'food_entry_id', 'food_id')
    )
    
    # Update food_entries table to include source_type
    op.add_column('food_entries', sa.Column('source_type', sa.String(50), nullable=False, server_default='manual'))
```

---

## 6. API Endpoint

### 6.1 POST /api/v1/food/analyze-image

**Request:**
```json
{
  "image_data": "iVBORw0KGgo...",
  "image_format": "image/jpeg",
  "consent_to_external_processing": true
}
```

**Response** (202 Accepted):
```json
{
  "job_id": "ai-job-uuid",
  "status": "processing",
  "check_at": "/api/v1/food/jobs/ai-job-uuid"
}
```

### 6.2 GET /api/v1/food/jobs/{job_id}

**Response** (200 OK, when processing complete):
```json
{
  "id": "ai-job-uuid",
  "status": "completed",
  "result": {
    ... (FoodVisionResult)
  },
  "created_at": "2026-12-01T12:08:51Z",
  "completed_at": "2026-12-01T12:10:15Z"
}
```

### 6.3 POST /api/v1/food/entries/confirm

**Request:**
```json
{
  "job_id": "ai-job-uuid",
  "confirmations": {
    "0": "food-uuid-1",
    "1": "food-uuid-2"
  },
  "eaten_at": "2026-12-01T12:00:00Z",
  "meal_type": "lunch"
}
```

**Response** (201 Created):
```json
{
  "id": "food-entry-uuid",
  "eaten_at": "2026-12-01T12:00:00Z",
  "meal_type": "lunch",
  "items": [
    {
      "food_id": "food-uuid-1",
      "name": "Chicken breast",
      "portion_value": 150,
      "portion_unit": "g",
      "nutrients": { ... }
    }
  ]
}
```

---

## 7. Error Handling

### 7.1 Validation Errors

| Scenario | Status | Response |
|---|---|---|
| Image too large (>7.5MB) | 413 | `{"error": "Image too large"}` |
| Unsupported format | 400 | `{"error": "Unsupported image format"}` |
| Consent not given | 403 | `{"error": "Consent required for external processing"}` |
| Analysis failed | 500 | `{"error": "Food analysis failed", "job_id": "..."}` |
| Insufficient data | 200 | `{"status": "insufficient_data", "warnings": [...]}` |

---

## 8. Deployment Checklist

- [ ] FoodVisionRequest, FoodVisionResult Pydantic schemas defined
- [ ] API endpoints `/food/analyze-image`, `/food/jobs/{job_id}`, `/food/entries/confirm` implemented
- [ ] Validation rules enforce all items confirmed before creating entry
- [ ] AI job tracking: status, latency_ms, model_id logged
- [ ] Database schema updated with food_entry_items and source_type
- [ ] Error responses are user-friendly, never expose raw AI errors

---

**Next:** Proceed with SCHEMA-001 and SETUP-001 after this schema is finalized.
