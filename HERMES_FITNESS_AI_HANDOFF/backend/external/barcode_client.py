# ============================================================================
# backend/external/barcode_client.py — Barcode API Integration
# ============================================================================
"""Barcode lookup client (barcode.io, Open Food Facts)."""

import logging
from typing import Optional, Dict, Any, List
from decimal import Decimal

logger = logging.getLogger(__name__)


class BarcodeAPIClient:
    """Mock barcode API client for development (no key required)."""
    
    # Mock database for testing
    MOCK_BARCODES = {
        "5901234123457": {
            "name": "Chicken Breast",
            "brand": "Fresh Choice",
            "confidence": 0.95,
            "source_id": "usda_123456",
            "nutrients": [
                {"code": "ENERC_KCAL", "amount": 165, "unit": "kcal"},
                {"code": "PROCNT", "amount": 31, "unit": "g"},
                {"code": "FAT", "amount": 3.6, "unit": "g"},
                {"code": "CHOCDF", "amount": 0, "unit": "g"},
            ]
        },
        "4006381333931": {
            "name": "Whole Milk",
            "brand": "Local Dairy",
            "confidence": 0.92,
            "source_id": "usda_654321",
            "nutrients": [
                {"code": "ENERC_KCAL", "amount": 61, "unit": "kcal"},
                {"code": "PROCNT", "amount": 3.2, "unit": "g"},
                {"code": "FAT", "amount": 3.3, "unit": "g"},
                {"code": "CHOCDF", "amount": 4.8, "unit": "g"},
            ]
        },
        "5411188004761": {
            "name": "Brown Rice",
            "brand": "Nature's Own",
            "confidence": 0.88,
            "source_id": "usda_111111",
            "nutrients": [
                {"code": "ENERC_KCAL", "amount": 112, "unit": "kcal"},
                {"code": "PROCNT", "amount": 2.6, "unit": "g"},
                {"code": "FAT", "amount": 0.9, "unit": "g"},
                {"code": "CHOCDF", "amount": 24, "unit": "g"},
            ]
        }
    }
    
    async def lookup(
        self,
        barcode: str,
        barcode_type: Optional[str] = "ean13",
    ) -> Dict[str, Any]:
        """Lookup barcode in mock/external database.
        
        Returns: {found, name, brand, confidence, source_id, nutrients}
        """
        logger.info(f"Looking up barcode {barcode} (type: {barcode_type})")
        
        # Check mock database
        if barcode in self.MOCK_BARCODES:
            return {
                "found": True,
                **self.MOCK_BARCODES[barcode],
            }
        
        # In production: call real API here
        # For now, mock failure for unknown barcodes
        logger.warning(f"Barcode {barcode} not found in database")
        return {"found": False}
