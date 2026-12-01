# ============================================================================
# backend/external/voice_parser.py — Voice/Text Recipe Parsing
# ============================================================================
"""Parse recipes from voice transcriptions or text input."""

import logging
import re
from typing import Dict, Any, List, Optional
from decimal import Decimal

logger = logging.getLogger(__name__)


class VoiceRecipeParser:
    """Parse food recipes from voice transcription or text."""
    
    # Common portion patterns
    PORTION_PATTERNS = [
        (r'(\d+(?:\.\d+)?)\s*(?:cups?|cup)', (r'\1', 'cup')),
        (r'(\d+(?:\.\d+)?)\s*(?:tbsp?|tablespoons?)', (r'\1', 'tbsp')),
        (r'(\d+(?:\.\d+)?)\s*(?:tsp|teaspoons?)', (r'\1', 'tsp')),
        (r'(\d+(?:\.\d+)?)\s*(?:oz|ounces?)', (r'\1', 'oz')),
        (r'(\d+(?:\.\d+)?)\s*(?:g|grams?|gr)', (r'\1', 'g')),
        (r'(\d+(?:\.\d+)?)\s*(?:ml|milliliters?)', (r'\1', 'ml')),
        (r'(\d+(?:\.\d+)?)\s*(?:pieces?|pcs?)', (r'\1', 'piece')),
        (r'(?:a\s+)?(?:large|medium|small)\s+([a-z]+)', 
         (lambda m: ('1', 'piece'), m.group(1))),
    ]
    
    # Common food synonyms for matching
    FOOD_ALIASES = {
        'chicken': ['poultry', 'bird', 'fowl'],
        'pasta': ['noodles', 'spaghetti', 'penne'],
        'rice': ['grains', 'white rice', 'brown rice'],
        'milk': ['dairy', 'whole milk', 'skim milk'],
        'bread': ['toast', 'baguette', 'loaf'],
        'eggs': ['egg', 'fried egg'],
        'beef': ['steak', 'meat', 'ground beef'],
    }
    
    async def parse(self, text: str) -> Dict[str, Any]:
        """Parse recipe from voice transcription or text.
        
        Returns: {
            success: bool,
            items: List[{name, portion_value, portion_unit, confidence, assumptions}],
            raw_text: str,
        }
        """
        if not text or not text.strip():
            return {"success": False, "items": [], "raw_text": text}
        
        logger.info(f"Parsing recipe: {text[:100]}...")
        
        try:
            # Clean text
            text = text.lower().strip()
            
            # Extract items with portions
            items = self._extract_items(text)
            
            if not items:
                logger.warning("No items extracted from recipe")
                return {"success": False, "items": [], "raw_text": text}
            
            logger.info(f"Extracted {len(items)} items from recipe")
            
            return {
                "success": True,
                "items": items,
                "raw_text": text,
            }
            
        except Exception as e:
            logger.error(f"Recipe parsing failed: {e}")
            return {"success": False, "items": [], "raw_text": text}
    
    def _extract_items(self, text: str) -> List[Dict[str, Any]]:
        """Extract food items and portions from text."""
        items = []
        
        # Split by common separators
        sentences = re.split(r'[,;\.]\s+', text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence or len(sentence) < 2:
                continue
            
            # Try to extract portion
            portion_value = None
            portion_unit = None
            food_name = sentence
            confidence = 0.6
            assumptions = []
            
            # Match portion patterns
            for pattern, replacement in self.PORTION_PATTERNS:
                match = re.search(pattern, sentence, re.IGNORECASE)
                if match:
                    portion_value = float(match.group(1)) if match.groups() else 1.0
                    if isinstance(replacement, tuple):
                        portion_unit = replacement[1]
                    else:
                        portion_unit = 'portion'
                    
                    # Remove portion from food name
                    food_name = re.sub(pattern, '', sentence, flags=re.IGNORECASE).strip()
                    confidence = 0.8
                    break
            
            # Clean food name
            food_name = re.sub(r'\s+', ' ', food_name).strip()
            food_name = re.sub(r'^(of|and|with)\s+', '', food_name)
            
            if not food_name or len(food_name) < 2:
                continue
            
            # If no portion found, estimate
            if not portion_value:
                portion_value = 1.0
                portion_unit = 'portion'
                assumptions.append('portion_estimated_from_food_type')
                confidence = 0.5
            
            items.append({
                "name": food_name,
                "portion_value": Decimal(str(portion_value)),
                "portion_unit": portion_unit,
                "confidence": confidence,
                "assumptions": "; ".join(assumptions) if assumptions else None,
            })
        
        return items
