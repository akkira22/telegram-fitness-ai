# ============================================================================
# telegram_bot/api_client_food.py — Food Recognition API Methods
# ============================================================================
"""Food recognition endpoints for barcode, OCR, voice, and restaurant search."""

from typing import Optional, Any, Dict
import httpx
import logging

logger = logging.getLogger(__name__)


class FoodAPIClientMixin:
    """Mixin for food recognition API endpoints."""
    
    async def barcode_lookup(
        self,
        access_token: str,
        barcode: str,
        barcode_type: str = "ean13",
        country: str = "US",
    ) -> Dict[str, Any]:
        """Lookup food by barcode.
        
        POST /api/v1/food/barcode
        
        Returns: {found, source, food_id, name, brand, confidence, nutrients}
        """
        payload = {
            "barcode": barcode,
            "barcode_type": barcode_type,
            "country": country,
        }
        return await self._request(
            "POST",
            "/api/v1/food/barcode",
            access_token=access_token,
            json=payload
        )
    
    async def ocr_food_image(
        self,
        access_token: str,
        image_data: bytes,
        image_format: str = "jpeg",
    ) -> Dict[str, Any]:
        """Recognize food from image via OCR.
        
        POST /api/v1/food/ocr
        
        Multipart file upload.
        
        Returns: {success, food_id, name, brand, confidence, detected_items, nutrients, warnings}
        """
        client = self._get_client()
        try:
            files = {"image_file": ("food.jpg", image_data, f"image/{image_format}")}
            response = await client.post(
                "/api/v1/food/ocr",
                files=files,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"OCR failed: {e.response.status_code}")
            raise BackendAPIError(f"OCR failed: {e.response.status_code}") from e
        except Exception as e:
            logger.error(f"OCR request failed: {e}")
            raise BackendAPIError(f"OCR request failed: {str(e)}") from e
    
    async def parse_voice_recipe(
        self,
        access_token: str,
        text: Optional[str] = None,
        transcription: Optional[str] = None,
        meal_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Parse recipe from voice or text.
        
        POST /api/v1/food/voice
        
        Returns: {success, items, raw_text}
        """
        payload = {
            "text": text,
            "transcription": transcription,
            "meal_type": meal_type,
        }
        return await self._request(
            "POST",
            "/api/v1/food/voice",
            access_token=access_token,
            json=payload
        )
    
    async def search_restaurants(
        self,
        access_token: str,
        query: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        radius_km: float = 5.0,
    ) -> Dict[str, Any]:
        """Search restaurants and menu items.
        
        POST /api/v1/food/restaurant
        
        Returns: {restaurants, total_count, query}
        """
        payload = {
            "query": query,
            "latitude": latitude,
            "longitude": longitude,
            "radius_km": radius_km,
        }
        return await self._request(
            "POST",
            "/api/v1/food/restaurant",
            access_token=access_token,
            json=payload
        )


from telegram_bot.api_client import BackendAPIError, BackendAPIClient

# Dynamically add mixin methods to BackendAPIClient
for method_name in dir(FoodAPIClientMixin):
    if not method_name.startswith("_"):
        method = getattr(FoodAPIClientMixin, method_name)
        if callable(method):
            setattr(BackendAPIClient, method_name, method)
