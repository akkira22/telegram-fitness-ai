# ============================================================================
# backend/services_ai.py — AI Services Layer
# ============================================================================
"""AI-powered services using OmniRoute integration.

Services:
- Food image analysis (vision)
- AI nutrition assistant (chat)
- Workout generation (text AI)
"""

import logging
import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime

from external.omniroute_client import (
    OmniRouteVisionClient,
    OmniRouteTextClient,
    OmniRouteStatus,
)

logger = logging.getLogger(__name__)


class AIService:
    """AI service layer for fitness app."""
    
    @staticmethod
    async def analyze_food_image(image_bytes: bytes) -> Dict[str, Any]:
        """Analyze food image and extract nutrition data.
        
        Args:
            image_bytes: Raw image data (JPEG/PNG)
        
        Returns:
            {
                "status": "success" | "blocked" | "service_unavailable" | "timeout",
                "detected_items": [...],
                "total_calories": int,
                "total_protein": float,
                "total_carbs": float,
                "total_fats": float,
                "confidence_level": "high" | "medium" | "low",
                "warnings": [...],
                "error": "..." (if not success)
            }
        """
        logger.info("Analyzing food image via AI service")
        
        client = OmniRouteVisionClient()
        try:
            result = await client.analyze_food_image(image_bytes)
            return result
        finally:
            await client.close()
    
    @staticmethod
    async def chat_assistant(
        user_message: str,
        user_profile: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        """Chat with AI nutrition assistant.
        
        Args:
            user_message: User's question
            user_profile: Optional user context (weight, goals, etc.)
            conversation_history: Previous messages [{"role": "user/assistant", "content": "..."}]
        
        Returns:
            {
                "status": "success" | error status,
                "response": "AI response text",
                "error": "..." (if not success)
            }
        """
        logger.info(f"AI assistant chat: {user_message[:50]}...")
        
        # Build system prompt with user context
        system_prompt = """You are a professional nutrition and fitness assistant. 
You help users with:
- Nutrition advice and meal planning
- Calorie and macro tracking
- Healthy eating habits
- Exercise and fitness guidance

Be supportive, evidence-based, and practical. Keep responses concise."""
        
        if user_profile:
            profile_text = "\n\nUser Profile:"
            if user_profile.get("weight_kg"):
                profile_text += f"\n- Weight: {user_profile['weight_kg']}kg"
            if user_profile.get("height_cm"):
                profile_text += f"\n- Height: {user_profile['height_cm']}cm"
            if user_profile.get("age"):
                profile_text += f"\n- Age: {user_profile['age']}"
            if user_profile.get("fitness_goal"):
                profile_text += f"\n- Goal: {user_profile['fitness_goal']}"
            if user_profile.get("daily_calorie_target"):
                profile_text += f"\n- Daily target: {user_profile['daily_calorie_target']} kcal"
            
            system_prompt += profile_text
        
        # Build messages
        messages = []
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_message})
        
        client = OmniRouteTextClient()
        try:
            result = await client.chat(
                messages=messages,
                system_prompt=system_prompt,
                temperature=0.7,
                max_tokens=1000,
            )
            return result
        finally:
            await client.close()
    
    @staticmethod
    async def generate_workout_plan(
        user_profile: Dict[str, Any],
        workout_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate personalized workout plan.
        
        Args:
            user_profile: User data (weight, height, age, fitness_level, goals, equipment)
            workout_type: Optional specific type (e.g., "upper_body", "cardio", "full_body")
        
        Returns:
            {
                "status": "success" | error status,
                "workout_plan": {
                    "name": "...",
                    "duration_minutes": int,
                    "exercises": [...],
                    "warm_up": "...",
                    "cool_down": "..."
                },
                "error": "..." (if not success)
            }
        """
        logger.info(f"Generating AI workout plan (type: {workout_type})")
        
        # Enhance profile with workout type
        enhanced_profile = dict(user_profile)
        if workout_type:
            enhanced_profile["workout_type"] = workout_type
        
        client = OmniRouteTextClient()
        try:
            result = await client.generate_workout(enhanced_profile)
            return result
        finally:
            await client.close()
    
    @staticmethod
    async def suggest_meal_plan(
        user_profile: Dict[str, Any],
        meal_preferences: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Generate personalized meal suggestions.
        
        Args:
            user_profile: User data with calorie targets and dietary preferences
            meal_preferences: Optional list of cuisines or restrictions
        
        Returns:
            {
                "status": "success" | error status,
                "meal_plan": {
                    "daily_meals": [
                        {
                            "meal_type": "breakfast",
                            "name": "...",
                            "calories": int,
                            "protein": float,
                            "carbs": float,
                            "fats": float,
                            "ingredients": [...],
                            "instructions": "..."
                        }
                    ]
                },
                "error": "..." (if not success)
            }
        """
        logger.info("Generating AI meal plan")
        
        # Build meal plan prompt
        system_prompt = """You are a professional nutritionist. Create balanced daily meal plans.
Return a JSON object with this structure:

{
  "daily_meals": [
    {
      "meal_type": "breakfast/lunch/dinner/snack",
      "name": "meal name",
      "calories": estimated calories,
      "protein": grams,
      "carbs": grams,
      "fats": grams,
      "ingredients": ["ingredient 1", "ingredient 2"],
      "instructions": "simple cooking instructions"
    }
  ],
  "total_calories": sum of all meals,
  "nutrition_notes": "any important notes"
}"""
        
        preferences_text = ""
        if meal_preferences:
            preferences_text = f"\nPreferences: {', '.join(meal_preferences)}"
        
        user_prompt = f"""Create a meal plan for:
- Daily target: {user_profile.get('daily_calorie_target', 2000)} kcal
- Goal: {user_profile.get('fitness_goal', 'maintenance')}
- Dietary restrictions: {user_profile.get('dietary_restrictions', 'none')}{preferences_text}

Include 3 main meals and 2 snacks."""
        
        client = OmniRouteTextClient()
        try:
            result = await client.chat(
                messages=[{"role": "user", "content": user_prompt}],
                system_prompt=system_prompt,
                temperature=0.5,
                max_tokens=2000,
            )
            
            # Parse JSON response if successful
            if result.get("status") == OmniRouteStatus.SUCCESS:
                try:
                    import json
                    import re
                    
                    response_text = result["response"]
                    
                    # Extract JSON
                    json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
                    if json_match:
                        meal_data = json.loads(json_match.group(1))
                    else:
                        meal_data = json.loads(response_text)
                    
                    return {
                        "status": OmniRouteStatus.SUCCESS,
                        "meal_plan": meal_data,
                    }
                except (json.JSONDecodeError, KeyError) as e:
                    logger.error(f"Failed to parse meal plan: {e}")
                    return {
                        "status": OmniRouteStatus.INVALID_INPUT,
                        "error": f"Failed to parse meal plan: {str(e)}",
                    }
            
            return result
        finally:
            await client.close()
