# Phase 3: Training & Recovery Module

## Overview
Phase 3 implements a complete workout tracking, recovery metrics, and training plan management system with AI-powered recommendations.

## Files Created (12+)

### Backend Models & Schema
1. **backend/models_training.py** (200 lines)
   - Exercise, Workout, WorkoutExercise, RecoveryLog, TrainingPlan, PlanDay, PlanExercise models
   - Full SQLAlchemy ORM with relationships and constraints

2. **backend/schemas_training.py** (250 lines)
   - Pydantic request/response models for all Phase 3 endpoints
   - Workout, Recovery, TrainingPlan, Recommendation schemas

3. **backend/repositories_training.py** (280 lines)
   - Data access layer for Exercise, Workout, Recovery, TrainingPlan
   - Async queries with filtering and pagination

4. **backend/services_training.py** (300 lines)
   - WorkoutService: create, list, delete, weekly stats
   - RecoveryService: log, list, recovery score calculation
   - TrainingPlanService: create, activate, list plans (custom + prebuilt)

### Backend Routes & Handlers
5. **backend/app/routes_training.py** (280 lines)
   - POST /api/v1/training/workout - Log workout
   - GET /api/v1/training/workouts - List workouts
   - DELETE /api/v1/training/workout/{id} - Delete workout
   - GET /api/v1/training/workouts/stats/weekly - Weekly stats
   - POST /api/v1/training/recovery - Log recovery
   - GET /api/v1/training/recovery - List recovery logs
   - GET /api/v1/training/recovery/score - Recovery score
   - POST /api/v1/training/plan - Create plan
   - POST /api/v1/training/plan/{id}/activate - Activate plan
   - GET /api/v1/training/plans - List user plans
   - GET /api/v1/training/plans/prebuilt - List prebuilt plans
   - POST /api/v1/training/recommendations/* - AI recommendations

6. **backend/bot/handlers_training.py** (280 lines)
   - /workout, /workout_log, /workout_stats, /workout_plan commands
   - /recovery, /sleep, /recovery_score, /soreness commands
   - /plan, /plans_browse, /plan_recommend commands
   - /recommend, /workout_recommend, /recovery_recommend commands
   - /dashboard command

7. **backend/ai_recommendations.py** (220 lines)
   - AIRecommendationService for workout, recovery, plan recommendations
   - Logic based on user history, recovery score, fitness level
   - Confidence scoring and personalized rationale

### Frontend Components
8. **frontend/src/components/WorkoutTracker.tsx** (170 lines)
   - Form to log workouts with exercises, sets, reps, weight
   - Add multiple exercises dynamically
   - Submit to /api/v1/training/workout

9. **frontend/src/components/RecoveryDashboard.tsx** (210 lines)
   - Recovery score display (0-100 with color coding)
   - Log recovery metrics (sleep, mood, stress, hydration, soreness)
   - Recent logs history
   - Sliders for quick metric input

10. **frontend/src/components/TrainingPlanSelector.tsx** (140 lines)
    - Browse pre-built training plans
    - View active plan details
    - Activate plans with one click
    - Custom plan management

### Database Migrations
11. **backend/migrations/versions/002_phase3_training.py** (280 lines)
    - Creates exercises, workouts, workout_exercises tables
    - Creates recovery_logs table
    - Creates training_plans, plan_days, plan_exercises tables
    - Idempotent upgrade/downgrade functions

### Tests
12. **backend/tests/test_training_phase3.py** (430 lines)
    - TestWorkoutTracking (create, list, stats, delete)
    - TestRecoveryTracking (log, list, score calculation)
    - TestTrainingPlans (create, activate, list)
    - TestAPIEndpoints (integration tests for all routes)
    - TestErrorHandling (validation, auth errors)
    - 20+ test cases covering happy paths and edge cases

### Integration
13. **backend/main.py** (updated)
    - Added training_router to FastAPI app
    - Integrated Phase 3 routes

## Key Features

### 1. Workout Tracking
- Log workouts with multiple exercises
- Track sets, reps, weight, duration
- Record intensity (low/moderate/high/very_high)
- Calculate calories burned
- Weekly statistics (workouts, duration, calories)
- Soft delete with recovery

### 2. Recovery Metrics
- Log sleep hours, quality (1-10), mood
- Stress level (1-10), hydration (ml), soreness (1-10)
- Recovery score calculation (0-100)
- Score based on: sleep (20%), sleep_quality (15%), stress (-15%), soreness (-10%)
- Recent logs history

### 3. Training Plans
- Pre-built plans: Strength, Cardio, Hypertrophy, Endurance
- Custom plan creation with days and exercises
- Plan days with rest days support
- Exercise assignment with sets, reps, weight, duration
- Activate/deactivate plans per user
- Plan metadata for future expansion

### 4. AI Recommendations (OmniRoute)
- **Workout Recommendation**: Based on workout frequency, recovery score
- **Recovery Recommendation**: Focus areas (sleep, stress, hydration, soreness) with actions
- **Plan Recommendation**: Suggests plan type based on fitness level and history
- Confidence scoring for recommendations
- Personalized rationale for each recommendation

### 5. Bot Commands
- /workout - Workout tracking commands
- /recovery - Recovery logging commands
- /plan - Training plan management
- /recommend - AI recommendations
- /dashboard - Full fitness dashboard

### 6. Frontend UI
- Responsive workout entry form
- Recovery metrics dashboard with visual score
- Training plan browser and selector
- Real-time form submission with feedback

## API Endpoints Summary

```
POST   /api/v1/training/workout                    - Log workout
GET    /api/v1/training/workouts                   - List workouts
DELETE /api/v1/training/workout/{id}               - Delete workout
GET    /api/v1/training/workouts/stats/weekly      - Weekly stats

POST   /api/v1/training/recovery                   - Log recovery
GET    /api/v1/training/recovery                   - List recovery logs
GET    /api/v1/training/recovery/score             - Get recovery score

POST   /api/v1/training/plan                       - Create plan
POST   /api/v1/training/plan/{id}/activate         - Activate plan
GET    /api/v1/training/plans                      - List user plans
GET    /api/v1/training/plans/prebuilt             - List prebuilt plans

POST   /api/v1/training/recommendations/workout    - Workout recommendation
POST   /api/v1/training/recommendations/recovery   - Recovery recommendation
POST   /api/v1/training/recommendations/plan       - Plan recommendation
```

## Database Schema

### New Tables
- **exercises** - Exercise library (name, category, difficulty, equipment, muscles)
- **workouts** - User workout sessions (duration, intensity, calories)
- **workout_exercises** - Exercise instances (sets, reps, weight, duration)
- **recovery_logs** - Recovery metrics (sleep, stress, mood, hydration, soreness)
- **training_plans** - Training programs (pre-built & custom)
- **plan_days** - Days in a plan (day_number, focus, rest_day)
- **plan_exercises** - Exercises in plan days (sets, reps, weight, order)

## Testing Coverage

### Test Classes
1. TestWorkoutTracking (4 tests)
2. TestRecoveryTracking (4 tests)
3. TestTrainingPlans (4 tests)
4. TestAPIEndpoints (8 tests)
5. TestErrorHandling (3 tests)

### Test Types
- Unit tests (service layer)
- Integration tests (API endpoints)
- Error handling tests (validation, auth)
- Data integrity tests (soft delete, relationships)

## Performance Optimizations

- Indexed queries on user_id, started_at, logged_at
- Eager loading of relationships (selectinload)
- Pagination for list endpoints (limit/offset)
- Soft deletes with is_deleted flag
- Composite indexes for common filters

## Security

- JWT authentication required for all endpoints except /plans/prebuilt
- User isolation (users can only access their own data)
- SQL injection prevention (parameterized queries)
- Input validation via Pydantic schemas
- Soft delete for data retention

## Next Steps (Phase 4+)

- Social features (share plans, group challenges)
- Advanced analytics (strength gains, body composition)
- Wearable integration (Apple Health, Google Fit)
- Meal plan integration with workouts
- Leaderboards and achievements
- Push notifications for workout reminders
