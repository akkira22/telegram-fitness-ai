# ============================================================================
# backend/external/omniroute_client.py — OmniRoute AI Integration
# ============================================================================
"""Real OmniRoute integration for vision and text AI models.

Handles:
- Food image recognition (vision models)
- AI chat assistant (text models)
- Workout generation (text models)
- Proper error handling (BLOCKED, SERVICE_UNAVAILABLE, TIMEOUT)
- Retry logic with exponential backoff
"""

import logging
import time
from typing import Dict, Any, Optional, List
from enum import Enum
import httpx

from config import get_settings

logger = logging.getLogger(__name__)


class OmniRouteError(Exception):
    """Base exception for OmniRoute errors."""
    pass


class OmniRouteStatus(str, Enum):
    """Status codes for OmniRoute responses."""
    SUCCESS = "success"
    BLOCKED = "blocked"  # API key missing or invalid
    SERVICE_UNAVAILABLE = "service_unavailable"  # OmniRoute down
    TIMEOUT = "timeout"  # Request timeout
    RATE_LIMIT = "rate_limit"  # Rate limit exceeded
    INVALID_INPUT = "invalid_input"  # Bad request


class OmniRouteClient:
    """OmniRoute client with retry logic and error handling.
    
    Configuration from config.py:
    - OMNIROUTE_BASE_URL: http://host.docker.internal:20128/v1
    - OMNIROUTE_API_KEY: required for real calls
    - OMNIROUTE_MODEL_TEXT: auto/best-fast
    - OMNIROUTE_MODEL_VISION: auto/best-vision
    - OMNIROUTE_TIMEOUT_SECONDS: 90
    - OMNIROUTE_MAX_RETRIES: 2
    """
    
    def __init__(self):
        settings = get_settings()
        self.base_url = settings.OMNIROUTE_BASE_URL.rstrip('/')
        self.api_key = settings.OMNIROUTE_API_KEY
        self.timeout = getattr(settings, 'OMNIROUTE_TIMEOUT_SECONDS', 90)
        self.max_retries = getattr(settings, 'OMNIROUTE_MAX_RETRIES', 2)
        
        # Model selection
        self.text_model = getattr(settings, 'OMNIROUTE_MODEL_TEXT', 'auto/best-fast')
        self.vision_model = getattr(settings, 'OMNIROUTE_MODEL_VISION', 'auto/best-vision')
        
        # HTTP client setup
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            headers=self._get_headers(),
        )
    
    def _get_headers(self) -> Dict[str, str]:
        """Build request headers."""
        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers
    
    def _is_blocked(self) -> bool:
        """Check if API key is missing (BLOCKED state)."""
        return not self.api_key or self.api_key == ""
    
    async def _retry_request(
        self,
        method: str,
        endpoint: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute request with exponential backoff retry.
        
        Returns:
            Response dict or error dict with status field.
        """
        if self._is_blocked():
            logger.warning("OMNIROUTE_API_KEY not configured")
            return {
                "status": OmniRouteStatus.BLOCKED,
                "error": "OMNIROUTE_API_KEY not configured. Set in .env file.",
            }
        
        url = f"{self.base_url}{endpoint}"
        last_error = None
        
        for attempt in range(self.max_retries + 1):
            try:
                if attempt > 0:
                    # Exponential backoff: 1s, 2s, 4s...
                    delay = 2 ** (attempt - 1)
                    logger.info(f"Retry {attempt}/{self.max_retries} after {delay}s")
                    await self._async_sleep(delay)
                
                logger.debug(f"POST {url} (attempt {attempt + 1})")
                
                response = await self.client.post(url, json=payload)
                
                # Handle rate limiting
                if response.status_code == 429:
                    logger.warning("Rate limit exceeded")
                    if attempt < self.max_retries:
                        continue
                    return {
                        "status": OmniRouteStatus.RATE_LIMIT,
                        "error": "Rate limit exceeded. Try again later.",
                    }
                
                # Handle auth errors
                if response.status_code == 401 or response.status_code == 403:
                    logger.error("Invalid API key")
                    return {
                        "status": OmniRouteStatus.BLOCKED,
                        "error": "Invalid OMNIROUTE_API_KEY",
                    }
                
                # Handle service errors
                if response.status_code >= 500:
                    logger.error(f"OmniRoute server error: {response.status_code}")
                    if attempt < self.max_retries:
                        continue
                    return {
                        "status": OmniRouteStatus.SERVICE_UNAVAILABLE,
                        "error": f"OmniRoute server error: {response.status_code}",
                    }
                
                # Handle client errors
                if response.status_code >= 400:
                    error_data = response.json() if response.text else {}
                    logger.error(f"Client error {response.status_code}: {error_data}")
                    return {
                        "status": OmniRouteStatus.INVALID_INPUT,
                        "error": error_data.get("error", "Bad request"),
                    }
                
                # Success
                return response.json()
            
            except httpx.TimeoutException as e:
                logger.warning(f"Request timeout (attempt {attempt + 1}): {e}")
                last_error = e
                if attempt < self.max_retries:
                    continue
            
            except httpx.ConnectError as e:
                logger.error(f"Connection failed: {e}")
                last_error = e
                if attempt < self.max_retries:
                    continue
            
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                last_error = e
                if attempt < self.max_retries:
                    continue
        
        # All retries failed
        if isinstance(last_error, httpx.TimeoutException):
            return {
                "status": OmniRouteStatus.TIMEOUT,
                "error": f"Request timeout after {self.timeout}s. Try reducing image size.",
            }
        else:
            return {
                "status": OmniRouteStatus.SERVICE_UNAVAILABLE,
                "error": f"OmniRoute unavailable: {str(last_error)}",
            }
    
    async def _async_sleep(self, seconds: float):
        """Async sleep for retry backoff."""
        import asyncio
        await asyncio.sleep(seconds)
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()


class OmniRouteVisionClient(OmniRouteClient):
    """OmniRoute vision client for food image recognition."""
    
    async def analyze_food_image(self, image_bytes: bytes) -> Dict[str, Any]:
        """Analyze food image and return structured nutrition data.
        
        Args:
            image_bytes: Raw image data (JPEG/PNG)
        
        Returns:
            {
                "status": "success" | "blocked" | "service_unavailable" | "timeout",
                "detected_items": [
                    {
                        "name": "Pasta",
                        "calories": 200,
                        "protein": 7,
                        "carbs": 40,
                        "fats": 1,
                        "confidence": 0.85
                    }
                ],
                "total_calories": 200,
                "total_protein": 7,
                "total_carbs": 40,
                "total_fats": 1,
                "confidence_level": "high" | "medium" | "low",
                "warnings": ["Portion size estimated"],
                "error": "..." (if status != success)
            }
        """
        logger.info("Analyzing food image via OmniRoute vision model")
        
        # Build vision prompt
        prompt = """Analyze this food image and return a JSON object with the following structure:

{
  "detected_items": [
    {
      "name": "food item name",
      "calories": estimated calories (number),
      "protein": grams of protein (number),
      "carbs": grams of carbs (number),
      "fats": grams of fat (number),
      "confidence": 0.0-1.0 confidence score (number)
    }
  ],
  "warnings": ["any assumptions or warnings"],
  "portion_notes": "portion size estimation notes"
}

Be as accurate as possible. If you cannot see the food clearly, set confidence low."""
        
        # Encode image to base64
        import base64
        image_b64 = base64.b64encode(image_bytes).decode('utf-8')
        
        payload = {
            "model": self.vision_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            }
                        }
                    ]
                }
            ],
            "temperature": 0.1,  # Low temperature for consistent output
            "max_tokens": 1000,
        }
        
        result = await self._retry_request("POST", "/chat/completions", payload)
        
        # Handle error statuses
        if "status" in result and result["status"] != OmniRouteStatus.SUCCESS:
            return result
        
        # Parse AI response
        try:
            ai_response = result["choices"][0]["message"]["content"]
            
            # Extract JSON from response (AI may wrap in markdown)
            import json
            import re
            
            # Try to find JSON block
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', ai_response, re.DOTALL)
            if json_match:
                ai_data = json.loads(json_match.group(1))
            else:
                # Try direct parse
                ai_data = json.loads(ai_response)
            
            # Calculate totals
            detected_items = ai_data.get("detected_items", [])
            total_calories = sum(item.get("calories", 0) for item in detected_items)
            total_protein = sum(item.get("protein", 0) for item in detected_items)
            total_carbs = sum(item.get("carbs", 0) for item in detected_items)
            total_fats = sum(item.get("fats", 0) for item in detected_items)
            
            # Determine overall confidence
            if detected_items:
                avg_confidence = sum(item.get("confidence", 0) for item in detected_items) / len(detected_items)
                if avg_confidence >= 0.8:
                    confidence_level = "high"
                elif avg_confidence >= 0.5:
                    confidence_level = "medium"
                else:
                    confidence_level = "low"
            else:
                confidence_level = "low"
            
            return {
                "status": OmniRouteStatus.SUCCESS,
                "detected_items": detected_items,
                "total_calories": total_calories,
                "total_protein": total_protein,
                "total_carbs": total_carbs,
                "total_fats": total_fats,
                "confidence_level": confidence_level,
                "warnings": ai_data.get("warnings", []),
            }
        
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.error(f"Failed to parse AI response: {e}")
            return {
                "status": OmniRouteStatus.INVALID_INPUT,
                "error": f"Failed to parse AI response: {str(e)}",
            }
    
    async def recognize_food(self, image_data: bytes) -> Dict[str, Any]:
        """Legacy method - redirects to analyze_food_image."""
        return await self.analyze_food_image(image_data)


class OmniRouteTextClient(OmniRouteClient):
    """OmniRoute text client for AI assistant and workout generation."""
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> Dict[str, Any]:
        """Chat with AI assistant.
        
        Args:
            messages: List of {"role": "user/assistant", "content": "..."}
            system_prompt: Optional system context
            temperature: 0.0-1.0 creativity
            max_tokens: Max response length
        
        Returns:
            {
                "status": "success" | error status,
                "response": "AI response text",
                "error": "..." (if status != success)
            }
        """
        logger.info(f"AI chat request ({len(messages)} messages)")
        
        # Build messages array
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)
        
        payload = {
            "model": self.text_model,
            "messages": full_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        result = await self._retry_request("POST", "/chat/completions", payload)
        
        # Handle error statuses
        if "status" in result and result["status"] != OmniRouteStatus.SUCCESS:
            return result
        
        # Extract response
        try:
            response_text = result["choices"][0]["message"]["content"]
            return {
                "status": OmniRouteStatus.SUCCESS,
                "response": response_text,
            }
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse chat response: {e}")
            return {
                "status": OmniRouteStatus.INVALID_INPUT,
                "error": f"Failed to parse chat response: {str(e)}",
            }
    
    async def generate_workout(
        self,
        user_profile: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate personalized workout plan.
        
        Args:
            user_profile: {
                "weight_kg": 70,
                "height_cm": 175,
                "age": 25,
                "gender": "male",
                "fitness_goal": "muscle_gain",
                "fitness_level": "intermediate",
                "available_equipment": ["dumbbells", "bench"],
            }
        
        Returns:
            {
                "status": "success" | error status,
                "workout_plan": {
                    "name": "Upper Body Strength",
                    "duration_minutes": 45,
                    "exercises": [
                        {
                            "name": "Bench Press",
                            "sets": 4,
                            "reps": 8,
                            "rest_seconds": 90,
                            "notes": "Focus on form"
                        }
                    ]
                },
                "error": "..." (if status != success)
            }
        """
        logger.info("Generating AI workout plan")
        
        # Build workout generation prompt
        system_prompt = """You are a professional fitness trainer. Generate personalized workout plans based on user profile.
Return a JSON object with this structure:

{
  "name": "workout name",
  "duration_minutes": estimated duration,
  "exercises": [
    {
      "name": "exercise name",
      "sets": number of sets,
      "reps": number of reps (or duration_seconds for time-based),
      "rest_seconds": rest between sets,
      "notes": "form cues or tips"
    }
  ],
  "warm_up": "warm-up instructions",
  "cool_down": "cool-down instructions"
}"""
        
        user_prompt = f"""Create a workout for:
- Weight: {user_profile.get('weight_kg', 70)}kg
- Height: {user_profile.get('height_cm', 175)}cm
- Age: {user_profile.get('age', 25)}
- Gender: {user_profile.get('gender', 'unknown')}
- Goal: {user_profile.get('fitness_goal', 'general_fitness')}
- Level: {user_profile.get('fitness_level', 'beginner')}
- Equipment: {', '.join(user_profile.get('available_equipment', ['bodyweight']))}"""
        
        payload = {
            "model": self.text_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,  # Low for consistent workouts
            "max_tokens": 2000,
        }
        
        result = await self._retry_request("POST", "/chat/completions", payload)
        
        # Handle error statuses
        if "status" in result and result["status"] != OmniRouteStatus.SUCCESS:
            return result
        
        # Parse AI response
        try:
            import json
            import re
            
            ai_response = result["choices"][0]["message"]["content"]
            
            # Extract JSON
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', ai_response, re.DOTALL)
            if json_match:
                workout_data = json.loads(json_match.group(1))
            else:
                workout_data = json.loads(ai_response)
            
            return {
                "status": OmniRouteStatus.SUCCESS,
                "workout_plan": workout_data,
            }
        
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.error(f"Failed to parse workout response: {e}")
            return {
                "status": OmniRouteStatus.INVALID_INPUT,
                "error": f"Failed to parse workout response: {str(e)}",
            }
