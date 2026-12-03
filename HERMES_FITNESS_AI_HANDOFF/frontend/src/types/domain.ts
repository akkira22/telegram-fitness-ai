/**
 * Domain types - match backend Pydantic models
 */

export interface User {
  id: string
  telegram_id: number
  username?: string
  status: 'active' | 'inactive' | 'deleted'
  created_at: string
}

export interface Profile {
  user_id: string
  height_cm: number
  dob?: string
  activity_level: 'sedentary' | 'light' | 'moderate' | 'active' | 'very_active'
  weight_unit: 'kg' | 'lb'
  volume_unit: 'ml' | 'oz'
}

export interface Goal {
  user_id: string
  goal_type: 'weight_loss' | 'weight_gain' | 'maintenance'
  target_weight?: number
  calorie_target?: number
  macro_targets?: {
    protein_pct: number
    fat_pct: number
    carbs_pct: number
  }
}

export interface FoodEntry {
  id: string
  user_id: string
  eaten_at: string
  meal_type: 'breakfast' | 'lunch' | 'dinner' | 'snack'
  items: FoodEntryItem[]
  source_type: 'manual' | 'ai_vision' | 'ai_text'
  notes?: string
}

export interface FoodEntryItem {
  food_id: string
  food_name: string
  portion_value: number
  portion_unit: string
  nutrients?: NutrientData
}

export interface NutrientData {
  calories: number
  protein_g: number
  fat_g: number
  carbs_g: number
}

export interface Food {
  id: string
  canonical_name: string
  brand?: string
  barcode?: string
  source: string
  nutrients_count: number
}

export interface WeightEntry {
  id: string
  user_id: string
  measured_at: string
  weight_kg: number
  source: string
  notes?: string
}

export interface DashboardData {
  date: string
  calories: {
    target: number
    logged: number
    remaining: number
  }
  macros: {
    protein: NutrientProgress
    fat: NutrientProgress
    carbs: NutrientProgress
  }
  water_ml: number
  weight_kg?: number
  meals: MealGroup[]
  ai_insight?: {
    text: string
    confidence: number
    sources: string[]
  }
}

export interface NutrientProgress {
  target: number
  logged: number
  remaining: number
  percentage: number
}

export interface MealGroup {
  meal_type: string
  entries: FoodEntry[]
}

export interface Stats {
  period: 'week' | 'month' | 'all'
  avg_calories: number
  avg_macros: {
    protein_g: number
    fat_g: number
    carbs_g: number
  }
  avg_weight?: number
  weight_trend?: {
    start: number
    end: number
    change_kg: number
    samples: { date: string; weight: number }[]
  }
  adherence_pct: number
}

export interface AIJob {
  id: string
  status: 'pending' | 'processing' | 'success' | 'failed'
  task_type: 'food_vision' | 'food_text_parser'
  result?: {
    items: Array<{
      candidate_name: string
      estimated_portion_g: number
      confidence: number
      questions?: string[]
    }>
  }
  error?: {
    code: string
    message: string
  }
}

export interface AuthResponse {
  session_token?: string
  access_token?: string
  token_type?: string
  user_id?: string
  expires_in: number
}
