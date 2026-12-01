# ============================================================================
# bot/client.py — Backend API Client for Bot
# ============================================================================
"""HTTP client for backend API communication."""

import logging
from typing import Optional, Dict, Any
import httpx
from datetime import datetime

from bot.config import config

logger = logging.getLogger(__name__)


class BackendClient:
    """Backend API client for bot."""
    
    def __init__(self):
        self.base_url = config.BACKEND_URL
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
        )
        self._token: Optional[str] = None
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
    
    def set_token(self, token: str):
        """Set JWT token for authenticated requests."""
        self._token = token
        self.client.headers.update({"Authorization": f"Bearer {token}"})
    
    async def authenticate_telegram(self, telegram_id: int, username: Optional[str] = None) -> Dict[str, Any]:
        """
        Authenticate user via telegram_id.
        For bot, we generate a simple initData or use direct auth endpoint.
        """
        try:
            # Try login first
            response = await self.client.post(
                "/auth/login",
                json={"telegram_id": telegram_id}
            )
            if response.status_code == 200:
                data = response.json()
                token = data.get("access_token") or data.get("session_token")
                if token:
                    self.set_token(token)
                return data
            
            # If not found, register
            if response.status_code == 404:
                response = await self.client.post(
                    "/auth/register",
                    json={
                        "telegram_id": telegram_id,
                        "username": username or f"user_{telegram_id}"
                    }
                )
                if response.status_code == 200 or response.status_code == 201:
                    data = response.json()
                    token = data.get("access_token") or data.get("session_token")
                    if token:
                        self.set_token(token)
                    return data
            
            raise Exception(f"Auth failed: {response.status_code} {response.text}")
        
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            raise
    
    async def get_dashboard(self, date: Optional[str] = None) -> Dict[str, Any]:
        """Get dashboard data."""
        params = {"date": date} if date else {}
        response = await self.client.get("/dashboard", params=params)
        response.raise_for_status()
        return response.json()
    
    async def add_water(self, amount_ml: int) -> Dict[str, Any]:
        """Add water intake."""
        response = await self.client.post(
            "/water",
            json={"amount_ml": amount_ml, "consumed_at": datetime.utcnow().isoformat()}
        )
        response.raise_for_status()
        return response.json()
    
    async def add_weight(self, weight_kg: float) -> Dict[str, Any]:
        """Log weight entry."""
        response = await self.client.post(
            "/weight",
            json={"weight_kg": weight_kg, "measured_at": datetime.utcnow().isoformat()}
        )
        response.raise_for_status()
        return response.json()
    
    async def analyze_food_image(self, image_data: bytes) -> Dict[str, Any]:
        """Send food image for analysis."""
        import base64
        image_base64 = base64.b64encode(image_data).decode()
        
        response = await self.client.post(
            "/food/analyze-image",
            json={
                "image_data": image_base64,
                "consent_to_external_processing": True
            }
        )
        response.raise_for_status()
        return response.json()
    
    async def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get AI job status."""
        response = await self.client.get(f"/food/jobs/{job_id}")
        response.raise_for_status()
        return response.json()
    
    async def parse_text_food(self, text: str) -> Dict[str, Any]:
        """Parse food from text."""
        response = await self.client.post(
            "/food/parse-text",
            json={"text": text, "confirm_portion": True}
        )
        response.raise_for_status()
        return response.json()
    
    async def get_stats(self, period: str = "week") -> Dict[str, Any]:
        """Get statistics summary."""
        response = await self.client.get(
            "/stats/summary",
            params={"period": period}
        )
        response.raise_for_status()
        return response.json()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check backend health."""
        response = await self.client.get("/health/live")
        response.raise_for_status()
        return response.json()


# Global client instance
backend_client = BackendClient()
