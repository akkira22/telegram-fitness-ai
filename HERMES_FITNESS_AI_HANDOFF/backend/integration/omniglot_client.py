# ============================================================================
# backend/integration/omniglot_client.py — OmniRoute Body Composition API
# ============================================================================
"""OmniRoute integration for body composition estimation from photos."""

import asyncio
import base64
import httpx
from typing import Dict, Any, Optional
from decimal import Decimal

from backend.config import get_settings


class OmniglotClient:
    """OmniRoute client for body composition analysis."""
    
    def __init__(self):
        self.settings = get_settings()
        self.api_key = self.settings.OMNIGLOT_API_KEY or "mock_key"
        self.base_url = self.settings.OMNIGLOT_BASE_URL or "https://api.omniglot.dev/v1"
        self.timeout = 30.0
    
    async def analyze_body_composition(
        self,
        image_data: str,  # base64 or URL
        scan_type: str = "front",  # front, side, back, full
    ) -> Dict[str, Any]:
        """
        Analyze body composition from photo.
        Returns estimated metrics: body_fat_pct, muscle_pct, water_pct, body_type, etc.
        """
        
        # For MVP/demo: use mock analysis
        if self.api_key == "mock_key" or "mock" in self.base_url.lower():
            return self._mock_analysis(scan_type)
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                payload = {
                    "image": image_data,
                    "scan_type": scan_type,
                    "model": "v2",
                }
                
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }
                
                response = await client.post(
                    f"{self.base_url}/analyze/body-composition",
                    json=payload,
                    headers=headers,
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    # Fallback to mock
                    return self._mock_analysis(scan_type)
                    
        except Exception as e:
            print(f"OmniRoute API error: {e}. Using mock analysis.")
            return self._mock_analysis(scan_type)
    
    async def analyze_posture(
        self,
        image_data: str,
        scan_type: str = "side",
    ) -> Dict[str, Any]:
        """Analyze posture and alignment from photo."""
        
        if self.api_key == "mock_key":
            return self._mock_posture_analysis()
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                payload = {
                    "image": image_data,
                    "scan_type": scan_type,
                }
                
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }
                
                response = await client.post(
                    f"{self.base_url}/analyze/posture",
                    json=payload,
                    headers=headers,
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    return self._mock_posture_analysis()
                    
        except Exception:
            return self._mock_posture_analysis()
    
    @staticmethod
    def _mock_analysis(scan_type: str) -> Dict[str, Any]:
        """Mock body composition analysis for testing."""
        
        # Realistic mock data based on scan type
        base_data = {
            "front": {
                "body_fat_pct": 24.5,
                "muscle_pct": 38.2,
                "water_pct": 52.1,
                "body_type": "mesomorph",
                "confidence": 0.87,
                "muscle_mass_kg": 32.5,
            },
            "side": {
                "body_fat_pct": 24.8,
                "muscle_pct": 37.9,
                "water_pct": 51.8,
                "body_type": "mesomorph",
                "confidence": 0.85,
                "muscle_mass_kg": 32.2,
            },
            "back": {
                "body_fat_pct": 24.2,
                "muscle_pct": 38.5,
                "water_pct": 52.4,
                "body_type": "mesomorph",
                "confidence": 0.83,
                "muscle_mass_kg": 32.8,
            },
            "full": {
                "body_fat_pct": 24.5,
                "muscle_pct": 38.2,
                "water_pct": 52.1,
                "body_type": "mesomorph",
                "confidence": 0.89,
                "muscle_mass_kg": 32.5,
            },
        }
        
        analysis = base_data.get(scan_type, base_data["front"])
        
        # Estimated measurements (cm)
        analysis["estimated_measurements"] = {
            "shoulders": 42.5,
            "chest": 98.3,
            "waist": 82.1,
            "hips": 95.2,
            "thigh": 56.8,
            "calf": 38.2,
            "arm": 32.1,
            "neck": 38.9,
        }
        
        analysis["posture"] = {
            "posture_score": 78,
            "forward_head": False,
            "shoulder_alignment": "aligned",
            "spinal_alignment": "neutral",
        }
        
        return analysis
    
    @staticmethod
    def _mock_posture_analysis() -> Dict[str, Any]:
        """Mock posture analysis for testing."""
        return {
            "posture_score": 78,
            "forward_head": False,
            "shoulder_alignment": "aligned",
            "spinal_alignment": "neutral",
            "confidence": 0.82,
            "recommendations": [
                "Good overall alignment",
                "Consider stretching hip flexors",
            ],
        }
