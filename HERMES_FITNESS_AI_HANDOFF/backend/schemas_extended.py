# ============================================================================
# backend/schemas.py — Extended with Food Recognition Schemas
# ============================================================================
"""Add these to existing backend/schemas.py"""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field


# ========================================
# Barcode Search Schemas
# ========================================

class BarcodeSearchRequest(BaseModel):
    """Barcode lookup request."""
    barcode: str = Field(..., description="EAN/UPC barcode string")
    barcode_type: Optional[str] = Field(
        default="ean13", 
        description="ean13, ean8, upc"
    )
    country: Optional[str] = Field(default="US")


class BarcodeFoodItem(BaseModel):
    """Food item from barcode."""
    nutrient_code: str
    amount_per_100g: Decimal
    unit: str


class BarcodeSearchResponse(BaseModel):
    """Barcode lookup response."""
    found: bool
    source: str = Field(description="cache or api")
    food_id: Optional[str] = None
    name: Optional[str] = None
    brand: Optional[str] = None
    barcode: Optional[str] = None
    barcode_type: Optional[str] = None
    confidence: float = 0.0
    nutrients: Optional[List[BarcodeFoodItem]] = []


# ========================================
# OCR Image Schemas
# ========================================

class OCRImageRequest(BaseModel):
    """OCR image recognition request."""
    image_base64: str = Field(..., description="Base64 encoded image")
    image_format: str = Field(default="jpeg", description="jpeg, png, webp")


class OCRDetectedItem(BaseModel):
    """Detected item in OCR image."""
    name: str
    portion: Optional[str] = None
    confidence: float


class OCRFoodResponse(BaseModel):
    """OCR recognition response."""
    success: bool
    food_id: Optional[str] = None
    name: Optional[str] = None
    brand: Optional[str] = None
    confidence: float = 0.0
    detected_items: List[OCRDetectedItem] = []
    nutrients: Optional[List[BarcodeFoodItem]] = []
    warnings: List[str] = []


# ========================================
# Voice Recipe Schemas
# ========================================

class VoiceRecipeRequest(BaseModel):
    """Voice/text recipe parsing request."""
    text: Optional[str] = None
    transcription: Optional[str] = None
    meal_type: Optional[str] = None


class VoiceRecipeItem(BaseModel):
    """Parsed recipe item."""
    food_id: str
    food_name: str
    portion_value: Decimal
    portion_unit: str
    confidence: float
    ai_assumptions: Optional[str] = None


class VoiceRecipeResponse(BaseModel):
    """Recipe parsing response."""
    success: bool
    items: List[VoiceRecipeItem] = []
    raw_text: Optional[str] = None


# ========================================
# Restaurant Search Schemas
# ========================================

class RestaurantSearchRequest(BaseModel):
    """Restaurant search request."""
    query: str = Field(..., description="Restaurant name or food query")
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    radius_km: Optional[float] = Field(default=5.0)


class RestaurantMenuItem(BaseModel):
    """Restaurant menu item."""
    name: str
    description: Optional[str] = None
    calories: Optional[int] = None
    nutrients: Optional[Dict[str, Decimal]] = None


class RestaurantInfo(BaseModel):
    """Restaurant information."""
    name: str
    cuisine: str
    distance_km: Optional[float] = None
    menu_items: List[RestaurantMenuItem] = []


class RestaurantSearchResponse(BaseModel):
    """Restaurant search response."""
    restaurants: List[RestaurantInfo] = []
    total_count: int = 0
    query: str


# ========================================
# Food Entry Extended Schemas
# ========================================

class FoodEntryItemCreate(BaseModel):
    """Food entry item creation."""
    food_id: str
    portion_value: Decimal
    portion_unit: str
    ai_confidence: Optional[str] = None
    ai_assumptions: Optional[str] = None


class FoodEntryCreate(BaseModel):
    """Create food entry after recognition."""
    meal_type: str = Field(..., description="breakfast, lunch, dinner, snack")
    source_type: str = Field(
        ..., 
        description="manual, food_vision, text_parser, voice_parser"
    )
    items: List[FoodEntryItemCreate]
    eaten_at: Optional[datetime] = None
    notes: Optional[str] = None
