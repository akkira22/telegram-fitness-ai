# ============================================================================
# backend/external/omniroute_client.py — OmniRoute Vision Integration
# ============================================================================
"""OmniRoute vision model for food recognition from images."""

import logging
from typing import Dict, Any, Optional, List
from decimal import Decimal

logger = logging.getLogger(__name__)


class OmniRouteVisionClient:
    """OmniRoute vision client for food image recognition.
    
    Integrates with OmniRoute at localhost:20128 (or configured endpoint).
    Uses vision models for food detection and OCR on labels.
    """
    
    def __init__(self, endpoint: str = "http://localhost:20128"):
        self.endpoint = endpoint
    
    async def recognize_food(self, image_data: bytes) -> Dict[str, Any]:
        """Recognize food from image data.
        
        Returns: {
            success: bool,
            food_name: str,
            brand: Optional[str],
            confidence: float (0-1),
            items: List[str],  # detected items
            nutrients: Dict[str, {amount, unit}],
            warnings: List[str],
        }
        """
        logger.info("Recognizing food from image via OmniRoute")
        
        try:
            # Mock vision model response for development
            # In production: send image_data to OmniRoute vision endpoint
            
            # Simulate food detection
            mock_response = {
                "success": True,
                "food_name": "Pasta with Tomato Sauce",
                "brand": None,
                "confidence": 0.87,
                "items": ["pasta", "tomato sauce", "olive oil"],
                "nutrients": {
                    "ENERC_KCAL": {"amount": 150, "unit": "kcal"},
                    "PROCNT": {"amount": 5, "unit": "g"},
                    "FAT": {"amount": 2, "unit": "g"},
                    "CHOCDF": {"amount": 28, "unit": "g"},
                },
                "warnings": ["Portion size estimated from image"],
            }
            
            logger.info(f"Food recognized: {mock_response['food_name']} "
                       f"(confidence: {mock_response['confidence']})")
            return mock_response
            
        except Exception as e:
            logger.error(f"Food recognition failed: {e}")
            return {
                "success": False,
                "confidence": 0.0,
            }
    
    async def extract_nutrition_label(self, image_data: bytes) -> Dict[str, Any]:
        """Extract nutrition information from food label (OCR).
        
        Returns: {
            success: bool,
            nutrients: Dict[str, value],
            brand: Optional[str],
            product_name: Optional[str],
        }
        """
        logger.info("Extracting nutrition label via OCR")
        
        try:
            # Mock OCR response
            mock_response = {
                "success": True,
                "product_name": "Whole Grain Bread",
                "brand": "Nature's Best",
                "nutrients": {
                    "ENERC_KCAL": 265,
                    "PROCNT": 9,
                    "FAT": 3,
                    "CHOCDF": 51,
                    "FIBTG": 7,
                },
            }
            return mock_response
            
        except Exception as e:
            logger.error(f"Label extraction failed: {e}")
            return {"success": False}
