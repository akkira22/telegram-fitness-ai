# Fitness AI Frontend - Telegram Mini App MVP

React + TypeScript Telegram Mini App for fitness tracking with nutrition diary, progress monitoring, and AI coaching.

## Features

- **5 Main Sections:**
  - 🏠 Home: Daily dashboard with nutrition summary
  - 🍽️ Nutrition: Food diary with meal tracking
  - 📈 Progress: Weight tracking and statistics
  - 🤖 AI: AI nutrition coach chatbot
  - 👤 Profile: User settings and account management

- **Core Functionality:**
  - Telegram WebApp authentication
  - Real-time API client for backend communication
  - Food entry management (manual & AI-powered image analysis)
  - Weight tracking
  - Nutrition statistics and trends
  - AI-powered insights

## Setup

```bash
cd frontend
npm install
npm start
```

The app will start on `http://localhost:3000` and proxy API calls to `http://localhost:8000/api/v1`

## Project Structure

```
src/
├── api/
│   └── client.ts          # API client with axios
├── components/
│   ├── ErrorState.tsx     # Error UI component
│   ├── FoodEntry.tsx      # Food entry card
│   ├── LoadingState.tsx   # Loading UI component
│   └── NutritionBar.tsx   # Nutrition display
├── hooks/
│   ├── useAuth.ts         # Telegram authentication hook
│   ├── useDashboard.ts    # Dashboard data fetching
│   └── useFoodAnalysis.ts # AI food analysis hook
├── pages/
│   ├── Home.tsx
│   ├── Nutrition.tsx
│   ├── Progress.tsx
│   ├── AI.tsx
│   └── Profile.tsx
├── types/
│   └── domain.ts          # TypeScript domain models
├── styles/
│   └── globals.css
├── App.tsx                # Main app component with routing
└── main.tsx               # Entry point
```

## API Integration

The frontend communicates with the backend at `http://localhost:8000`:

- **Auth:** `POST /api/v1/auth/telegram` - Telegram WebApp authentication
- **User:** `GET /api/v1/me` - Get current user
- **Food:** `GET/POST /api/v1/food/entries` - Manage food entries
- **Dashboard:** `GET /api/v1/dashboard` - Get daily summary
- **Stats:** `GET /api/v1/stats/summary` - Get statistics
- **Weight:** `POST /api/v1/weight` - Log weight

## Development

```bash
# Start dev server
npm start

# Build for production
npm build

# Preview production build
npm preview
```

## Telegram WebApp

The app supports both real Telegram Mini App context and mock mode for development:

- Real Telegram: Automatically authenticates using `window.Telegram.WebApp.initData`
- Development/Mock: Falls back to default session if Telegram WebApp unavailable

## Styling

Uses inline React styles for maximum compatibility and no build dependencies. Components are responsive and touch-friendly for mobile.

## Notes

- Session tokens are stored in localStorage
- API client automatically includes auth headers
- All timestamps are in UTC (backend), displayed in user's timezone
- 10+ React component files created with TypeScript
