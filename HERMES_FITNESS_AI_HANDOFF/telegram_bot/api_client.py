# ============================================================================
# telegram_bot/api_client.py — Backend API Integration (httpx)
# ============================================================================
"""HTTP client for backend API communication with idempotent processing."""

import logging
from typing import Optional, Any, Dict
from decimal import Decimal
from datetime import datetime
from uuid import UUID

import httpx

from telegram_bot.config import get_bot_settings

logger = logging.getLogger(__name__)
settings = get_bot_settings()


class BackendAPIError(Exception):
    """Backend API error."""
    pass


class BackendAPIClient:
    """HTTP client for backend API using httpx."""

    def __init__(self, base_url: str = settings.BACKEND_API_URL, timeout: int = settings.BACKEND_API_TIMEOUT):
        """Initialize API client."""
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        """Async context manager enter."""
        self._client = httpx.AsyncClient(
            timeout=self.timeout,
            base_url=self.base_url
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self._client:
            await self._client.aclose()

    def _get_client(self) -> httpx.AsyncClient:
        """Get or create async client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                base_url=self.base_url
            )
        return self._client

    def _build_headers(self, access_token: str) -> Dict[str, str]:
        """Build request headers with JWT."""
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _request(
        self,
        method: str,
        endpoint: str,
        access_token: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Make HTTP request to backend."""
        client = self._get_client()
        url = f"{endpoint}"
        headers = self._build_headers(access_token) if access_token else {}

        try:
            response = await client.request(method, url, headers=headers, **kwargs)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"API error: {e.response.status_code} - {e.response.text}")
            raise BackendAPIError(f"API error: {e.response.status_code}") from e
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise BackendAPIError(f"Request failed: {str(e)}") from e

    # ========================================
    # Auth Endpoints
    # ========================================

    async def authenticate_telegram(self, telegram_id: int, username: Optional[str] = None, first_name: Optional[str] = None) -> Dict[str, Any]:
        """Authenticate user with Telegram data.
        
        Returns: {access_token, token_type, expires_in, user_id}
        """
        payload = {
            "telegram_id": telegram_id,
            "username": username,
            "first_name": first_name,
        }
        return await self._request("POST", "/api/v1/auth/telegram", json=payload)

    # ========================================
    # User Endpoints (GET /me)
    # ========================================

    async def get_user_profile(self, access_token: str) -> Dict[str, Any]:
        """Get authenticated user profile.
        
        GET /api/v1/me
        
        Returns: UserProfileResponse with id, telegram_id, username, profile, goals, settings
        """
        return await self._request("GET", "/api/v1/me", access_token=access_token)

    # ========================================
    # Food Entry Endpoints (POST /food/entries)
    # ========================================

    async def create_food_entry(
        self,
        access_token: str,
        eaten_at: datetime,
        meal_type: str,
        items: list[Dict[str, Any]],
        notes: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create food entry with items.
        
        POST /api/v1/food/entries
        
        Idempotent: Include idempotency_key to prevent duplicate entries.
        
        Args:
            access_token: JWT token
            eaten_at: When food was eaten (ISO datetime)
            meal_type: "breakfast", "lunch", "dinner", or "snack"
            items: List of {food_id, portion_value, portion_unit, ai_confidence}
            notes: Optional notes
            idempotency_key: Optional key for idempotent processing
        
        Returns: FoodEntryResponse
        """
        payload = {
            "eaten_at": eaten_at.isoformat() if isinstance(eaten_at, datetime) else eaten_at,
            "meal_type": meal_type,
            "items": items,
            "notes": notes,
        }
        headers = {}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        client = self._get_client()
        try:
            response = await client.post(
                "/api/v1/food/entries",
                json=payload,
                headers={**self._build_headers(access_token), **headers}
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Food entry creation failed: {e.response.status_code}")
            raise BackendAPIError(f"Failed to create food entry: {e.response.status_code}") from e
        except Exception as e:
            logger.error(f"Food entry request failed: {e}")
            raise BackendAPIError(f"Food entry request failed: {str(e)}") from e

    async def list_food_entries(
        self,
        access_token: str,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """List food entries for user.
        
        GET /api/v1/food/entries?date_from=...&date_to=...&limit=...&offset=...
        
        Returns: {entries: [...], total, limit, offset}
        """
        params = {
            "limit": limit,
            "offset": offset,
        }
        if date_from:
            params["date_from"] = date_from.isoformat()
        if date_to:
            params["date_to"] = date_to.isoformat()

        return await self._request(
            "GET",
            "/api/v1/food/entries",
            access_token=access_token,
            params=params
        )

    # ========================================
    # Weight Entry Endpoints
    # ========================================

    async def create_weight_entry(
        self,
        access_token: str,
        measured_at: datetime,
        weight_kg: Decimal,
        source: str = "manual",
        notes: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create weight entry.
        
        POST /api/v1/weight/entries
        
        Idempotent: Include idempotency_key to prevent duplicate entries.
        """
        payload = {
            "measured_at": measured_at.isoformat() if isinstance(measured_at, datetime) else measured_at,
            "weight_kg": float(weight_kg) if isinstance(weight_kg, Decimal) else weight_kg,
            "source": source,
            "notes": notes,
        }
        headers = {}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        client = self._get_client()
        try:
            response = await client.post(
                "/api/v1/weight/entries",
                json=payload,
                headers={**self._build_headers(access_token), **headers}
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Weight entry creation failed: {e.response.status_code}")
            raise BackendAPIError(f"Failed to create weight entry: {e.response.status_code}") from e
        except Exception as e:
            logger.error(f"Weight entry request failed: {e}")
            raise BackendAPIError(f"Weight entry request failed: {str(e)}") from e

    # ========================================
    # Dashboard Endpoints (GET /dashboard)
    # ========================================

    async def get_dashboard(self, access_token: str, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Get dashboard stats for user.
        
        GET /api/v1/dashboard?target_date=YYYY-MM-DD
        
        Returns: DashboardResponse with today stats, week average, weight trend, latest weight
        """
        params = {}
        if target_date:
            params["target_date"] = target_date

        return await self._request(
            "GET",
            "/api/v1/dashboard",
            access_token=access_token,
            params=params
        )


# Global client instance
_api_client: Optional[BackendAPIClient] = None


def get_api_client() -> BackendAPIClient:
    """Get or create global API client."""
    global _api_client
    if _api_client is None:
        _api_client = BackendAPIClient()
    return _api_client


async def close_api_client():
    """Close global API client."""
    global _api_client
    if _api_client:
        await _api_client.close()
        _api_client = None
