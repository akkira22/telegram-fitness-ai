# ============================================================================
# backend/services.py — Extended with Food Recognition Methods
# ============================================================================
"""Add these methods to existing backend/services.py"""

from typing import List, Dict, Any, Optional
from decimal import Decimal
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.models import Food, FoodNutrient


class FoodServiceExtended:
    """Extended food service methods for recognition."""
    
    @staticmethod
    async def get_food_nutrients(
        session: AsyncSession, 
        food_id: UUID
    ) -> List[Dict[str, Any]]:
        """Get all nutrients for a food."""
        stmt = select(FoodNutrient).where(FoodNutrient.food_id == food_id)
        result = await session.execute(stmt)
        nutrients = result.scalars().all()
        
        return [
            {
                "nutrient_code": n.nutrient_code,
                "amount_per_100g": float(n.amount_per_100g),
                "unit": n.unit,
                "data_quality": n.data_quality,
                "source": n.source,
            }
            for n in nutrients
        ]
    
    @staticmethod
    async def search_restaurants(
        query: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        radius_km: float = 5.0,
    ) -> List[Dict[str, Any]]:
        """Search restaurants (mock implementation).
        
        In production: integrate with Google Maps API, Yelp, etc.
        """
        # Mock restaurant database
        mock_restaurants = {
            "pizzeria": [
                {
                    "name": "Mario's Pizzeria",
                    "cuisine": "Italian",
                    "distance_km": 0.8,
                    "menu_items": [
                        {"name": "Margherita Pizza", "calories": 285},
                        {"name": "Pepperoni Pizza", "calories": 310},
                    ]
                }
            ],
            "sushi": [
                {
                    "name": "Sakura Sushi",
                    "cuisine": "Japanese",
                    "distance_km": 1.2,
                    "menu_items": [
                        {"name": "California Roll", "calories": 155},
                        {"name": "Spicy Tuna Roll", "calories": 190},
                    ]
                }
            ],
            "burger": [
                {
                    "name": "Gourmet Burgers",
                    "cuisine": "American",
                    "distance_km": 0.5,
                    "menu_items": [
                        {"name": "Cheeseburger", "calories": 540},
                        {"name": "Bacon Burger", "calories": 620},
                    ]
                }
            ],
        }
        
        # Find matching restaurants
        query_lower = query.lower()
        restaurants = []
        
        for cuisine, rest_list in mock_restaurants.items():
            if cuisine in query_lower or query_lower in cuisine:
                restaurants.extend(rest_list)
        
        return restaurants[:5]  # Return top 5
