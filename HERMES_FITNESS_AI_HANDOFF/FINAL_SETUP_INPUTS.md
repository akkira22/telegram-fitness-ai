# 📋 Telegram Fitness AI — Setup Inputs Reference

This document lists all parameters you'll need during setup.

---

## 🔒 Required Secrets (Auto-Generated)

These are **automatically generated** by `configure.bat` — you don't need to provide them.

### 1. JWT_SECRET
- **What:** Secret key for signing JWT authentication tokens
- **Generated:** 64-character random string
- **Security:** Must be kept secret; rotating it invalidates all user sessions
- **Used for:** User authentication, session management

### 2. MEDIA_ENCRYPTION_KEY
- **What:** AES-256 encryption key for user photos
- **Generated:** 32 bytes (64 hex characters)
- **Security:** Must be kept secret; losing it means losing all encrypted media
- **Used for:** Encrypting body scan photos at rest

### 3. DB_PASSWORD
- **What:** PostgreSQL database password
- **Generated:** 32-character random string
- **Security:** Only accessible inside Docker network
- **Used for:** Backend database authentication

---

## 🤖 Telegram Bot Configuration

### 1. TELEGRAM_BOT_TOKEN
- **What:** Authentication token for your Telegram Bot
- **Where to get:**
  1. Open https://t.me/BotFather
  2. Send command: `/newbot`
  3. Follow instructions to create a new bot
  4. BotFather will give you a token (format: `1234567890:ABCdef...`)
- **Required:** YES (for Telegram Bot functionality)
- **Unlocks:** Telegram Bot, Mini App, all Telegram features

**Example:** `1234567890:ABCdef_1234567890ABCdef1234567890AB`

---

### 2. TELEGRAM_BOT_USERNAME
- **What:** Your bot's username (without @)
- **Where to get:** You choose this when creating the bot with @BotFather
- **Required:** Optional (but recommended)
- **Used for:** Generating t.me/YourBot links in startup messages

**Example:** `MyFitnessAIBot`

---

### 3. TELEGRAM_OWNER_IDS
- **What:** Comma-separated list of Telegram User IDs with admin access
- **Where to get:**
  1. Open https://t.me/userinfobot
  2. Send any message to the bot
  3. It will reply with "Your ID: 123456789"
  4. Copy your ID
  5. For multiple admins, separate with commas: `123456789,987654321`
- **Required:** YES (for admin access)
- **Used for:** Admin commands, privileged operations

**Example:** `123456789` or `123456789,987654321,555555555`

---

## 🤖 AI Provider (OmniRoute)

### 1. OMNIROUTE_API_KEY
- **What:** API key for OmniRoute AI Gateway
- **Where to get:**
  - If using **Hermes Agent** (local): Check your Hermes config
  - If using **cloud OmniRoute**: Provided by OmniRoute admin
  - If using **custom provider**: Your provider's API key
- **Required:** Optional (but required for AI features)
- **Unlocks:** 
  - 🤖 AI Meal Analysis
  - 🤖 Workout Recommendations
  - 🤖 Personal Coaching
  - 🤖 Body Scan Analysis (when `ENABLE_BODY_SCAN=true`)

**Default:** Empty (AI features disabled)

**Note:** If you have Hermes Agent running on `localhost:20128`, the connection will work automatically even without an API key (depending on your Hermes config).

---

## ℹ️ Optional Parameters (Pre-configured)

These have sensible defaults and are set automatically by `configure.bat`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `APP_ENV` | `development` | Environment: `development` \| `production` \| `test` |
| `LOG_LEVEL` | `INFO` | Logging: `DEBUG` \| `INFO` \| `WARNING` \| `ERROR` |
| `DB_NAME` | `fitness_ai` | PostgreSQL database name |
| `DB_USER` | `app` | PostgreSQL username |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Allowed frontend origins (JSON array) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Allowed Host headers |
| `MEDIA_ROOT` | `/app/data/media` | Media storage path (inside container) |
| `MEDIA_RETENTION_DAYS` | `365` | Data retention period (1 year) |
| `ENABLE_BODY_SCAN` | `false` | Body scan feature (Phase 2) |
| `ENABLE_WORKOUT_TRACKING` | `false` | Workout tracking feature (Phase 3) |

---

## 📝 Summary Checklist

Before running `configure.bat`, have ready:

- [ ] **Telegram Bot Token** — from @BotFather
- [ ] **Telegram Bot Username** — your bot's name
- [ ] **Your Telegram User ID** — from @userinfobot
- [ ] **OmniRoute API Key** — if using AI features (optional)

**All cryptographic secrets** (JWT, encryption keys, database password) are **auto-generated** — you don't need to provide them.

---

## 🔄 What Happens During Setup?

```
configure.bat runs:
├─ [1/8] Check Python installed
├─ [2/8] Check Docker installed
├─ [3/8] Generate secrets
│         ├─ JWT_SECRET (64 chars)
│         ├─ MEDIA_ENCRYPTION_KEY (32 bytes hex)
│         └─ DB_PASSWORD (32 chars)
├─ [4/8] Ask for TELEGRAM_BOT_TOKEN ← YOU PROVIDE
├─ [4/8] Ask for TELEGRAM_BOT_USERNAME ← YOU PROVIDE
├─ [4/8] Ask for TELEGRAM_OWNER_IDS ← YOU PROVIDE
├─ [5/8] Ask for OMNIROUTE_API_KEY (optional) ← YOU PROVIDE
├─ [6/8] Set defaults (app env, database, features)
├─ [7/8] Write .env file
└─ [8/8] Validate docker-compose.yml
```

**Time:** ~2-3 minutes

---

## 🔐 Security Notes

1. **Never commit `.env` to Git** — it's already in `.gitignore`
2. **Backup your `.env` file** — losing `MEDIA_ENCRYPTION_KEY` means losing all encrypted photos
3. **Store `.env` backup securely** — it contains all your secrets
4. **Rotate secrets regularly** in production (every 90 days recommended)
5. **Use strong Telegram Bot Token** — never share it publicly

---

## 🆘 Need Help?

**Problem:** "I don't have a Telegram Bot yet"
- **Solution:** Follow the guide above to create one with @BotFather (takes 1 minute)

**Problem:** "I don't know my Telegram ID"
- **Solution:** Message @userinfobot and it will tell you

**Problem:** "I don't have OmniRoute API Key"
- **Solution:** You can skip it (press Enter) — AI features will be disabled
- **Later:** Add it to `.env` manually and restart: `restart.bat`

**Problem:** "I lost my `.env` file"
- **Solution:** Run `configure.bat` again (it will backup existing `.env` if present)

---

**Generated:** 2026-12-01
**Version:** Phase 3 Handoff
