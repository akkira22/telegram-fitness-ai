# ============================================================================
# backend/app/food_routes.py — Advanced Food Input Routes
# ============================================================================
"""Food input routes: barcode, OCR, voice, restaurant search."""

import logging
import base64
from io import BytesIO
from typing import Optional, Dict, Any
from decimal import Decimal
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.database import get_db
from backend.models import User, Food, FoodEntry, FoodEntryItem, FoodNutrient
from backend.services import FoodService
from backend.repositories import UserRepository
from backend.schemas import (
    BarcodeSearchRequest, BarcodeSearchResponse,
    OCRImageRequest, OCRFoodResponse,
    VoiceRecipeRequest, VoiceRecipeResponse,
    RestaurantSearchRequest, RestaurantSearchResponse,
    FoodEntryCreate
)
from backend.external.barcode_client import BarcodeAPIClient
from backend.external.omniroute_client import OmniRouteVisionClient
from backend.external.voice_parser import VoiceRecipeParser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/food", tags=["food"])


# ============================================================================
# Dependencies
# ============================================================================

async def get_current_user(request: Request, session: AsyncSession = Depends(get_db)) -> User:
    """Get authenticated user from request state."""
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    
    user = await session.get(User, UUID(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


# ============================================================================
# Barcode Lookup Routes
# ============================================================================

@router.post("/barcode", response_model=BarcodeSearchResponse)
async def barcode_lookup(
    request: BarcodeSearchRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Lookup food by barcode (EAN/UPC).
    
    Supports:
    - EAN-13, EAN-8 (European)
    - UPC-A, UPC-E (US/Canada)
    
    Uses external APIs with fallback to database cache.
    """
    try:
        logger.info(f"Barcode lookup: {request.barcode} (type: {request.barcode_type})")
        
        # First check if barcode exists in our database
        stmt = select(Food).where(Food.barcode == request.barcode)
        result = await session.execute(stmt)
        cached_food = result.scalars().first()
        
        if cached_food:
            logger.info(f"Found cached food for barcode {request.barcode}")
            return BarcodeSearchResponse(
                found=True,
                source="cache",
                food_id=str(cached_food.id),
                name=cached_food.canonical_name,
                brand=cached_food.brand,
                barcode=cached_food.barcode,
                barcode_type=cached_food.barcode_type,
                confidence=0.95,
                nutrients=await FoodService.get_food_nutrients(session, cached_food.id),
            )
        
        # Query external API (mocked by default)
        barcode_client = BarcodeAPIClient()
        api_result = await barcode_client.lookup(
            barcode=request.barcode,
            barcode_type=request.barcode_type,
        )
        
        if not api_result["found"]:
            return BarcodeSearchResponse(
                found=False,
                source="api",
                confidence=0.0,
            )
        
        # Store in database for future lookups
        new_food = Food(
            canonical_name=api_result["name"],
            brand=api_result.get("brand"),
            barcode=request.barcode,
            barcode_type=request.barcode_type,
            source="barcode_api",
            source_id=api_result.get("source_id"),
            source_country=request.country or "US",
        )
        session.add(new_food)
        await session.flush()
        
        # Store nutrients if provided
        if api_result.get("nutrients"):
            for nutrient_data in api_result["nutrients"]:
                nutrient = FoodNutrient(
                    food_id=new_food.id,
                    nutrient_code=nutrient_data["code"],
                    amount_per_100g=Decimal(str(nutrient_data["amount"])),
                    unit=nutrient_data["unit"],
                    data_quality="label_ocr_confirmed",
                    source="barcode_api",
                )
                session.add(nutrient)
        
        await session.commit()
        
        return BarcodeSearchResponse(
            found=True,
            source="api",
            food_id=str(new_food.id),
            name=new_food.canonical_name,
            brand=new_food.brand,
            barcode=new_food.barcode,
            barcode_type=new_food.barcode_type,
            confidence=api_result.get("confidence", 0.85),
            nutrients=await FoodService.get_food_nutrients(session, new_food.id),
        )
    
    except Exception as e:
        logger.error(f"Barcode lookup failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Barcode lookup failed"
        )


# ============================================================================
# OCR Image Recognition Routes
# ============================================================================

@router.post("/ocr", response_model=OCRFoodResponse)
async def ocr_food_image(
    image_file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Recognize food from image using OmniRoute vision model.
    
    Supports:
    - Plated meals (e.g., pasta, salad, steak)
    - Packaged food labels
    - Food in containers
    
    Returns nutrition estimates + confidence.
    """
    try:
        logger.info(f"OCR image recognition for user {user.id}")
        
        # Read image data
        image_data = await image_file.read()
        
        # Initialize OmniRoute vision client
        vision_client = OmniRouteVisionClient()
        
        # Call vision model
        ocr_result = await vision_client.recognize_food(image_data)
        
        if not ocr_result["success"]:
            return OCRFoodResponse(
                success=False,
                confidence=0.0,
            )
        
        # Find or create food entry
        food_name = ocr_result["food_name"]
        logger.info(f"OCR recognized: {food_name} (confidence: {ocr_result['confidence']})")
        
        # Try to find existing food
        stmt = select(Food).where(
            Food.canonical_name.ilike(f"%{food_name}%")
        ).limit(1)
        result = await session.execute(stmt)
        food = result.scalars().first()
        
        # If not found, create AI-estimated entry
        if not food:
            food = Food(
                canonical_name=food_name,
                brand=ocr_result.get("brand"),
                source="label_ocr",
                source_id=None,
            )
            session.add(food)
            await session.flush()
            
            # Store AI-estimated nutrients
            if ocr_result.get("nutrients"):
                for nutrient_code, nutrient_data in ocr_result["nutrients"].items():
                    nutrient = FoodNutrient(
                        food_id=food.id,
                        nutrient_code=nutrient_code,
                        amount_per_100g=Decimal(str(nutrient_data["amount"])),
                        unit=nutrient_data["unit"],
                        data_quality="label_ocr_unconfirmed",
                        source="ai_estimate",
                    )
                    session.add(nutrient)
        
        await session.commit()
        
        return OCRFoodResponse(
            success=True,
            food_id=str(food.id),
            name=food.canonical_name,
            brand=food.brand,
            confidence=ocr_result["confidence"],
            detected_items=ocr_result.get("items", []),
            nutrients=await FoodService.get_food_nutrients(session, food.id),
            warnings=ocr_result.get("warnings", []),
        )
    
    except Exception as e:
        logger.error(f"OCR recognition failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image recognition failed"
        )


# ============================================================================
# Voice Recipe Parsing Routes
# ============================================================================

@router.post("/voice", response_model=VoiceRecipeResponse)
async def parse_voice_recipe(
    request: VoiceRecipeRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Parse food recipe from voice/text input.
    
    Supports:
    - Recipe names with quantities ("2 cups of pasta")
    - Natural descriptions ("grilled chicken with rice")
    - Ingredient lists
    
    Returns parsed items with portion estimates.
    """
    try:
        logger.info(f"Voice recipe parsing for user {user.id}")
        
        # Initialize parser
        parser = VoiceRecipeParser()
        
        # Parse voice/text
        parsed = await parser.parse(request.text or request.transcription)
        
        if not parsed["success"]:
            return VoiceRecipeResponse(
                success=False,
                items=[],
            )
        
        # Match parsed items to foods in database
        matched_items = []
        for item in parsed["items"]:
            stmt = select(Food).where(
                Food.canonical_name.ilike(f"%{item['name']}%")
            ).limit(1)
            result = await session.execute(stmt)
            food = result.scalars().first()
            
            if food:
                matched_items.append({
                    "food_id": str(food.id),
                    "food_name": food.canonical_name,
                    "portion_value": item["portion_value"],
                    "portion_unit": item["portion_unit"],
                    "confidence": item.get("confidence", 0.7),
                    "ai_assumptions": item.get("assumptions"),
                })
        
        return VoiceRecipeResponse(
            success=len(matched_items) > 0,
            items=matched_items,
            raw_text=parsed.get("raw_text"),
        )
    
    except Exception as e:
        logger.error(f"Voice recipe parsing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Recipe parsing failed"
        )


# ============================================================================
# Restaurant Search Routes
# ============================================================================

@router.post("/restaurant", response_model=RestaurantSearchResponse)
async def search_restaurants(
    request: RestaurantSearchRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Search restaurants and their menu items.
    
    Supports:
    - Location-based search (geo-indexed)
    - Restaurant name search
    - Menu item lookup
    
    Returns matched restaurants with nutrition data.
    """
    try:
        logger.info(f"Restaurant search for user {user.id}: {request.query}")
        
        # Mock restaurant search (in production: integrate with restaurant API)
        restaurants = await FoodService.search_restaurants(
            query=request.query,
            latitude=request.latitude,
            longitude=request.longitude,
            radius_km=request.radius_km or 5.0,
        )
        
        return RestaurantSearchResponse(
            restaurants=restaurants,
            total_count=len(restaurants),
            query=request.query,
        )
    
    except Exception as e:
        logger.error(f"Restaurant search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Restaurant search failed"
        )


# ============================================================================
# Food Entry Creation (Post-Recognition)
# ============================================================================

@router.post("/entries", response_model=dict)
async def create_food_entry_from_recognition(
    request: FoodEntryCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Create food entry after recognition (barcode/OCR/voice).
    
    Stores recognized items with portion info.
    """
    try:
        logger.info(f"Creating food entry for user {user.id}")
        
        # Create food entry
        food_entry = FoodEntry(
            user_id=user.id,
            eaten_at=request.eaten_at or datetime.utcnow(),
            meal_type=request.meal_type,
            source_type=request.source_type,
            notes=request.notes,
        )
        session.add(food_entry)
        await session.flush()
        
        # Add items
        for item_data in request.items:
            food = await session.get(Food, UUID(item_data["food_id"]))
            if not food:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Food {item_data['food_id']} not found"
                )
            
            entry_item = FoodEntryItem(
                food_entry_id=food_entry.id,
                food_id=food.id,
                portion_value=Decimal(str(item_data["portion_value"])),
                portion_unit=item_data["portion_unit"],
                source_type=request.source_type,
                ai_confidence=item_data.get("ai_confidence"),
                ai_assumptions=item_data.get("ai_assumptions"),
            )
            session.add(entry_item)
        
        await session.commit()
        
        logger.info(f"Created food entry {food_entry.id} with {len(request.items)} items")
        
        return {
            "entry_id": str(food_entry.id),
            "created_at": food_entry.created_at.isoformat(),
            "items_count": len(request.items),
        }
    
    except Exception as e:
        logger.error(f"Food entry creation failed: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Food entry creation failed"
        )
