# SECURITY_DESIGN.md — Telegram Fitness AI Platform

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** Design Phase (ARCH-001)  
**Classification:** Internal Design Document

---

## Overview

This document outlines security architecture, threat model, mitigations, and compliance considerations for the Telegram Fitness AI platform. Focus: authentication, authorization, data protection, privacy-by-design, and operational security.

**Principle:** Privacy-first. Data is sensitive. No shortcuts on security or encryption.

---

## 1. Threat Model

### High-Risk Assets

| Asset | Value | Threat | Impact |
|-------|-------|--------|--------|
| User profile data | Personal, identifiable | Unauthorized access, disclosure | Privacy violation, trust loss |
| Food diary | Sensitive health info | Breach, inference attacks | Health privacy, targeted ads |
| Body photos | Highly sensitive | Unauthorized storage/processing, revenge porn | Severe privacy harm |
| Weight history | Health indicator | Trend analysis by bad actor | Discrimination |
| AI processing logs | Operational / debug | Leaking user queries via model outputs | Prompt injection, model poisoning |
| Telegram Bot Token | Operational critical | Compromise, bot hijacking | Phishing, impersonation |
| OmniRoute API key | Operational critical | Exposure, quota theft | Service disruption |
| Session tokens | Authentication | Theft, session hijacking | Account takeover |
| Database credentials | Operational critical | SQL injection, default creds | Full data breach |

### Attack Vectors

1. **Network**
   - MITM on Mini App ↔ backend (mitigated: HTTPS)
   - OmniRoute exposed to internet (mitigated: localhost-only)
   - Bot token leaked in logs/Git (mitigated: env-based, .gitignore)

2. **Application**
   - SQL injection via food search (mitigated: SQLAlchemy ORM, parameterized queries)
   - Broken authorization (user A sees user B's data) (mitigated: row-level filtering, AccessService)
   - Telegram initData forgery (mitigated: HMAC-SHA256 verification)
   - File path traversal in media upload (mitigated: UUID-based storage, no user input in paths)
   - Prompt injection via user text (mitigated: structured inputs, schema validation)

3. **Data Storage**
   - Unencrypted media on disk (mitigated: AES-256-GCM encryption)
   - Plaintext secrets in DB (mitigated: secrets in env, no DB storage)
   - Media accessible via direct URL (mitigated: signed URLs, backend proxy)
   - Database dump contains PII (mitigated: backup encryption, access control)

4. **Privacy / GDPR**
   - Illegal data retention (mitigated: retention policy, cascade delete)
   - Consent not obtained for external AI processing (mitigated: explicit opt-in, disclosure)
   - DPIA not conducted (blocker: legal review required before launch)
   - Data subject rights not implemented (mitigated: export, deletion endpoints)

5. **Supply Chain**
   - Compromised dependencies (mitigated: lock files, Dependabot, audit)
   - Malicious OmniRoute provider (mitigated: vetting, isolation, monitoring)

---

## 2. Telegram Authentication & Verification

### Mini App initData Validation

**Official procedure** ([Telegram docs](https://core.telegram.org/bots/webapps#validating-data-received-from-the-web-app)):

1. Client sends raw `Telegram.WebApp.initData` string.
2. Backend parses query string: `query_id=...&user=%7B...&auth_date=...&hash=...`
3. Extract all params except `hash`.
4. Sort params lexicographically.
5. Create data_check_string: `param1=value1\nparam2=value2\n...`
6. Secret_key = HMAC-SHA256(bot_token, "WebAppData")
7. Computed_hash = HMAC-SHA256(data_check_string, secret_key) → hex
8. Compare computed_hash with received hash (constant-time comparison).
9. Check `auth_date` is recent (default: within 15 minutes).

**Implementation** (Python pseudocode):
```python
import hmac
import hashlib
from urllib.parse import parse_qs
from datetime import datetime, timedelta

def validate_telegram_init_data(init_data_string: str, bot_token: str, ttl_seconds=900):
    """
    Validate Telegram Mini App initData signature.
    
    Args:
        init_data_string: Raw query string from Telegram.WebApp.initData
        bot_token: Telegram Bot API token
        ttl_seconds: Maximum age of auth_date (default 15 min)
    
    Returns:
        dict: Parsed user data if valid; raises ValueError if invalid
    """
    # Parse query string
    params = parse_qs(init_data_string)
    # Flatten single-item lists
    params = {k: v[0] if len(v) == 1 else v for k, v in params.items()}
    
    # Extract hash
    received_hash = params.pop('hash', None)
    if not received_hash:
        raise ValueError("Missing hash in initData")
    
    # Check auth_date freshness
    auth_date = int(params.get('auth_date', 0))
    now = int(datetime.utcnow().timestamp())
    if now - auth_date > ttl_seconds:
        raise ValueError("initData expired")
    
    # Sort and build data_check_string
    sorted_params = sorted(params.items())
    data_check_string = '\n'.join(f"{k}={v}" for k, v in sorted_params)
    
    # Compute HMAC
    secret_key = hmac.new(
        bot_token.encode(),
        "WebAppData".encode(),
        hashlib.sha256
    ).digest()
    
    computed_hash = hmac.new(
        secret_key,
        data_check_string.encode(),
        hashlib.sha256
    ).hexdigest()
    
    # Constant-time comparison
    if not hmac.compare_digest(computed_hash, received_hash):
        raise ValueError("Invalid hash signature")
    
    # Parse user object
    import json
    user_data = json.loads(params.get('user', '{}'))
    
    return {
        'user_id': user_data.get('id'),
        'username': user_data.get('username'),
        'first_name': user_data.get('first_name'),
        'auth_date': auth_date,
        'is_premium': user_data.get('is_premium', False),
    }
```

### Session Management

- **Session token**: JWT or opaque token, issued after validation
- **Token TTL**: 15 minutes (refresh for long sessions)
- **Refresh token**: Stored in httpOnly, Secure, SameSite=Strict cookie
- **Revocation**: Sessions invalidated on logout; bot /logout command sends revoke
- **Storage**: Tokens NOT stored in DB; signature-verified JWT stateless or Redis for refresh tokens

### Bot Long Polling

- **Mode**: Long polling (not webhook) for MVP to avoid exposing port
- **Token protection**: Env variable only, never logged
- **Update handling**: Idempotent via update_id deduplication
- **Telegram connectivity**: Outbound only; no inbound port needed

---

## 3. Authorization & Access Control

### Role-Based Access Control (RBAC)

**Roles & Permissions:**

```
Role: Owner
  - Full system access
  - User/group management
  - Settings, model discovery
  - Admin endpoints

Role: Admin (group-level)
  - Manage group members & invites
  - View aggregated group stats
  - Cannot see personal data of members (by design)

Role: Moderator (optional, group-level)
  - Manage group messages/challenges
  - Cannot modify roles or delete accounts

Role: Member (default)
  - Access own profile, diary, goals
  - Participate in groups
  - View only shared/aggregated data from groups
```

### Row-Level Security

**Pattern**: Every query in `services/` layer includes user_id filter:

```python
# ✗ WRONG
entries = session.query(FoodEntry).all()

# ✓ CORRECT
entries = session.query(FoodEntry).filter(FoodEntry.user_id == current_user_id).all()
```

**Enforcement**:
- `AccessService` validates permissions before each operation
- User ID extracted from verified session token
- No trust in client-provided user_id
- Group membership validated before accessing shared data

### Media Access

- **Direct file serving**: DISABLED (no static serving of `/data/media/`)
- **Signed URLs**: Backend generates time-limited signed URLs with MAC verification
- **Proxy access**: `/api/v1/media/{media_id}` endpoint validates ownership + expiration
- **No CORS**: Media URLs not accessible cross-origin from other domains

---

## 4. Data Protection & Encryption

### At Rest (Media Files)

**Encryption scheme**: AES-256-GCM (AEAD - Authenticated Encryption with Associated Data)

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
import os

class MediaEncryption:
    """
    Encrypt/decrypt media objects.
    
    Key derivation: Never use plaintext key directly.
    Every file has unique nonce (IV).
    """
    
    def __init__(self, master_key: bytes):
        """
        Args:
            master_key: 32 bytes from env variable
        """
        assert len(master_key) == 32
        self.master_key = master_key
    
    def encrypt(self, plaintext: bytes, associated_data: str) -> tuple[bytes, bytes]:
        """
        Encrypt plaintext.
        
        Args:
            plaintext: Image data
            associated_data: "user_id:media_id" for authenticated context
        
        Returns:
            (ciphertext, nonce)
        """
        nonce = os.urandom(12)  # 96-bit nonce for GCM
        cipher = AESGCM(self.master_key)
        ciphertext = cipher.encrypt(nonce, plaintext, associated_data.encode())
        return ciphertext, nonce
    
    def decrypt(self, ciphertext: bytes, nonce: bytes, associated_data: str) -> bytes:
        """
        Decrypt ciphertext.
        
        Returns:
            Plaintext
        
        Raises:
            cryptography.exceptions.InvalidTag if authentication fails
        """
        cipher = AESGCM(self.master_key)
        plaintext = cipher.decrypt(nonce, ciphertext, associated_data.encode())
        return plaintext

# Example usage
media_key = bytes.fromhex(os.environ['MEDIA_ENCRYPTION_KEY'])
encryptor = MediaEncryption(media_key)

# Upload
ciphertext, nonce = encryptor.encrypt(photo_bytes, f"{user_id}:{media_id}")
# Store: ciphertext to file, nonce to DB

# Download
plaintext = encryptor.decrypt(ciphertext, nonce, f"{user_id}:{media_id}")
```

**Key management**:
- Key stored in env variable `MEDIA_ENCRYPTION_KEY` (32 bytes, random)
- No key rotation in MVP (TODO: Phase 1.1)
- Backups encrypted with separate key
- Key never logged or transmitted

### In Transit (Network)

- **Mini App ↔ Backend**: HTTPS (TLS 1.3 minimum recommended)
  - Enforced via reverse proxy (Caddy, nginx)
  - HSTS header: `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- **Backend ↔ OmniRoute**: HTTP (localhost-only, trusted network)
- **Backend ↔ PostgreSQL**: SSL connection string recommended (`sslmode=require`)
- **Backend ↔ Redis**: TCP (localhost-only in MVP)

### In Database

- **Sensitive fields NOT encrypted** (encryption at field level adds complexity):
  - User ID, Telegram ID (identifier, not sensitive)
  - Profile height, age, weight (quasi-identifiers, encrypted via media + isolation)
- **Sensitive fields encrypted** (future, if needed):
  - Custom food names (user-generated, low sensitivity)
- **Approach**: Row-level security + access control over encryption

---

## 5. File Upload & Media Handling

### Upload Validation

```python
class MediaUploadValidator:
    MAX_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
    ALLOWED_MIME_TYPES = {
        'image/jpeg', 'image/png', 'image/webp'
    }
    ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
    MIN_WIDTH, MIN_HEIGHT = 480, 480
    
    def validate(self, file: UploadFile) -> bool:
        """
        Validate uploaded file.
        
        Raises:
            ValueError: If validation fails
        """
        # 1. Check size
        if file.size > self.MAX_SIZE_BYTES:
            raise ValueError(f"File too large: {file.size} bytes")
        
        # 2. Check MIME type (not extension)
        if file.content_type not in self.ALLOWED_MIME_TYPES:
            raise ValueError(f"Unsupported MIME type: {file.content_type}")
        
        # 3. Read and validate magic bytes
        file_content = file.file.read()
        file.file.seek(0)
        
        if not self._is_valid_image(file_content):
            raise ValueError("File is not a valid image")
        
        # 4. Check dimensions
        from PIL import Image
        from io import BytesIO
        try:
            image = Image.open(BytesIO(file_content))
            if image.width < self.MIN_WIDTH or image.height < self.MIN_HEIGHT:
                raise ValueError(f"Image too small: {image.width}x{image.height}")
        except Exception as e:
            raise ValueError(f"Cannot read image: {e}")
        
        return True
    
    def _is_valid_image(self, data: bytes) -> bool:
        """Validate by magic bytes, not extension."""
        # JPEG: FFD8FF
        if data[:3] == b'\xff\xd8\xff':
            return True
        # PNG: 89504E47
        if data[:4] == b'\x89PNG':
            return True
        # WebP: RIFF...WEBP
        if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
            return True
        return False
```

### EXIF Removal

```python
from PIL import Image
from PIL.ExifTags import TAGS
from io import BytesIO

def remove_exif(image_bytes: bytes) -> bytes:
    """
    Remove EXIF metadata (including GPS, timestamps, camera info).
    
    Args:
        image_bytes: Original image data
    
    Returns:
        Image bytes without EXIF
    """
    image = Image.open(BytesIO(image_bytes))
    
    # Remove all EXIF data
    if hasattr(image, 'info'):
        exif = image.getexif()
        if exif:
            # Create new image without EXIF
            data = list(image.getdata())
            image_without_exif = Image.new(image.mode, image.size)
            image_without_exif.putdata(data)
            image = image_without_exif
    
    # Optionally strip other metadata
    image.info.clear()
    
    # Save and return
    output = BytesIO()
    image.save(output, format=image.format or 'JPEG', quality=95)
    return output.getvalue()
```

### Storage Path

- **Location**: `/data/media/` (outside web root, not served by HTTP)
- **Structure**: `{year}/{month}/{day}/{media_id}.bin` (versioned path, never user input)
- **Permissions**: 600 (read/write owner only), directory 700
- **Rotation**: Daily cleanup of soft-deleted files after retention period

---

## 6. Session & Token Security

### JWT Payload (if stateless)

```json
{
  "sub": "user-uuid",
  "telegram_id": 123456789,
  "iss": "fitness-ai-backend",
  "aud": ["mini-app"],
  "iat": 1701425109,
  "exp": 1701425109 + 900,
  "jti": "token-uuid"
}
```

**Signature**: HS256 with SESSION_SECRET from env

**Verification**: Signature + expiration + JTI blacklist (optional, for revocation)

### Cookie Security

```
Set-Cookie: session_token=...;
  HttpOnly;              # Not accessible to JavaScript
  Secure;                # Only HTTPS
  SameSite=Strict;       # CSRF protection
  Path=/api;
  Max-Age=900;           # 15 minutes
  Domain=.example.com    # (if multi-subdomain)
```

---

## 7. OmniRoute Security

### Isolation

- **Network**: Localhost-only, never exposed to internet
- **API key**: Stored in env, only backend has access
- **Request validation**: Backend never forwards user input directly to OmniRoute
- **Response validation**: All responses validated against Pydantic schema before use
- **Logging**: Model ID and latency logged; no images, no raw inputs, no API key

### Request Sanitization

```python
def call_omniroute_food_vision(image_bytes: bytes, user_id: str) -> dict:
    """
    Call OmniRoute vision model for food analysis.
    
    Security:
    - Image normalized to minimal size
    - No user metadata in request
    - Request/response validated
    - Errors caught and sanitized
    """
    # 1. Normalize image (reduce resolution, compress)
    normalized_image = normalize_image(image_bytes, max_size=(640, 480))
    
    # 2. Encode to base64 (wire format)
    import base64
    image_b64 = base64.b64encode(normalized_image).decode()
    
    # 3. Build request (no user ID, no metadata)
    request = {
        "model": OMNIROUTE_MODEL_VISION,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_b64}"
                        }
                    },
                    {
                        "type": "text",
                        "text": "Identify foods in image. Return JSON with structure..."
                    }
                ]
            }
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.3,
        "max_tokens": 500
    }
    
    # 4. Call OmniRoute
    try:
        response = omniroute_client.chat_completions(**request)
    except Exception as e:
        # Log error code/message, NOT full request or image
        logger.error("OmniRoute error", extra={"error_code": str(e), "user_id": user_id})
        raise
    
    # 5. Validate response
    result_json = response.choices[0].message.content
    validated = FoodVisionResultSchema.model_validate_json(result_json)
    
    # 6. Return validated structure (not raw response)
    return validated.model_dump()
```

### Error Handling

- **429 (Too Many Requests)**: Exponential backoff, max 1 retry
- **502/503 (Temporary failure)**: Queue for retry, return "processing" to user
- **400 (Bad request)**: Log and fail (don't retry); check model compatibility
- **401/403 (Auth)**: Stop AI features, alert admin
- **Timeout (>90s)**: Fail fast, don't block user

---

## 8. Logging & Audit

### What to Log

✅ **DO log**:
- Request path, method, status code
- User ID (not email, not Telegram ID directly)
- Model ID, route name, latency
- Error codes and stack traces (backend only)
- Authorization decisions (allow/deny)
- Data deletion requests (audit trail)

❌ **DO NOT log**:
- Telegram Bot Token, API keys, secrets
- initData or full JWT tokens
- User photos, images, base64 data
- Full food diary entries or sensitive health data
- Raw AI prompts or model outputs
- Passwords or hashes
- Personal identifiable information (unless anonymized)

### Log Format

```json
{
  "timestamp": "2026-12-01T12:05:09.235Z",
  "level": "INFO",
  "logger": "app.api.food",
  "request_id": "req-12345-abcde",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "action": "food_analysis_requested",
  "model_route": "vision",
  "latency_ms": 1250,
  "status": "success",
  "metadata": {
    "job_id": "ai-job-uuid",
    "image_size_bytes": 245000
  }
}
```

### Rotation & Retention

- **Format**: JSON to stdout (Docker/systemd captures)
- **Rotation**: Daily, 30-day retention (compliance: check GDPR jurisdiction)
- **Storage**: Local filesystem or centralized syslog (not cloud unless encrypted)
- **Access**: Only backend operators; audit all log access

---

## 9. GDPR & Privacy Compliance

### Legal Basis

The platform collects:
1. **Health data** (Article 9 GDPR) — special category, requires explicit consent
2. **Biometric data** (photos, body scan) — special category
3. **Location** (via timezone/IP) — optional, not mandatory

**Lawful basis** (pre-launch, requires legal review):
- Consent (explicit opt-in for each data type)
- Performance of contract (if SaaS)
- Legitimate interests (fitness goals, health)
- Subject to conditions: privacy notice, data subject rights

### Privacy Notice

Frontend must display:
- Data collected (profile, diary, photos, weight)
- Purpose (fitness tracking, AI recommendations)
- Legal basis (consent, contract, legitimate interest)
- Recipients (Backend, OmniRoute provider, storage)
- Retention (365 days default, user-deletable)
- Rights (access, correction, deletion, portability, withdrawal)
- Contact (data protection officer, if any)

### Data Subject Rights

**Implemented**:
- ✅ **Right to access**: `/api/v1/privacy/export`
- ✅ **Right to deletion**: `/api/v1/privacy/delete-account` (soft delete, then hard delete after 48h)
- ✅ **Right to data portability**: Export in machine-readable format (JSON/CSV)
- ✅ **Right to withdraw consent**: Settings → revoke consent types

**Not implemented (future)**:
- ❌ Right to rectification (edit/correct your data) — partial via /me/profile
- ❌ Right to restrict processing (paused tracking)
- ❌ Right to object to processing (opt-out)

### Consent & Withdrawal

**Consent tracking**:
```python
class ConsentType(str, Enum):
    TERMS_AND_CONDITIONS = "terms"
    DATA_PROCESSING = "data_processing"
    EXTERNAL_AI_PROCESSING = "external_ai_processing"
    MARKETING = "marketing"

# DB table
consents(
    user_id,
    consent_type,
    version,
    granted_at,
    revoked_at,
    metadata_json  # provider, purpose, etc.
)
```

**AI photo processing consent**:
```json
{
  "consent_type": "external_ai_processing",
  "scope": "body_scan_photos",
  "provider": "OmniRoute → Claude Vision",
  "purpose": "Estimate body composition",
  "retention_days": 30,
  "allow_model_improvement": false,
  "revokable": true
}
```

### Data Retention

Default policy:
- **Active data**: Kept during account active
- **Food entries, weight**: 365 days after last modification
- **Photos**: 365 days after upload (or user-specified shorter)
- **AI logs**: 90 days (compliance + debugging)
- **Backups**: Encrypted, 30-day retention, separate key
- **Deleted data**: Soft delete first, hard delete after 48 hours or on request

---

## 10. Operational Security

### Environment & Secrets

```bash
# .env (NEVER in Git)
APP_ENV=production
APP_DEBUG=false

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
SQLALCHEMY_ECHO=false

# Cache & queue
REDIS_URL=redis://localhost:6379/0

# Telegram
TELEGRAM_BOT_TOKEN=...
TELEGRAM_OWNER_IDS=123456789,987654321

# OmniRoute
OMNIROUTE_BASE_URL=http://localhost:20128/v1
OMNIROUTE_API_KEY=...

# Encryption
SESSION_SECRET=...
MEDIA_ENCRYPTION_KEY=...

# Security
CORS_ORIGINS=["https://example.com"]
ALLOWED_HOSTS=["example.com"]
LOG_LEVEL=WARNING

# File storage
MEDIA_ROOT=/data/media
MEDIA_RETENTION_DAYS=365
```

**Management**:
- Stored in OS secret vault (Windows Credential Manager, AWS Secrets Manager, etc.)
- Never hardcoded, never in .env.example, never in logs
- Rotated quarterly (generate new, keep old for grace period)
- Monitored: Alert if secrets accessed unexpectedly

### Dependency Management

```bash
# Lock file (committed)
requirements.txt (pinned versions)
package-lock.json (Node)

# Audit
pip audit
npm audit

# Update cycle
- Weekly: Check for security patches
- Monthly: Dependency updates (if patch-only)
- Quarterly: Major version review
```

**Avoid**:
- Installing from non-official PyPI (typosquatting)
- Using wildcard versions (`==1.2.*`)
- Skipping security warnings

### Database Security

```
# Connection
- Use SSL connection: sslmode=require
- Change default password immediately
- Create restricted user (not superuser)

# Backup
- Encrypted: pg_dump + GPG
- Separate location (not same server)
- Tested restore monthly

# Access
- VPN/SSH tunnel only
- No root DB login from app
- Audit all DDL changes
```

### Regular Security Reviews

- **Monthly**: Log review for anomalies
- **Quarterly**: Dependency audit + update
- **Semi-annually**: Penetration test (if public)
- **Annually**: GDPR/privacy audit with legal

---

## 11. Threat Response Plan

### Incident Classification

| Severity | Example | Response Time | Escalation |
|----------|---------|---|---|
| Critical | DB breach, token leaked | Immediate | CEO, legal, customers |
| High | Unauthorized access, 429 attack | 1 hour | Backend team, ops |
| Medium | Bug in RBAC, logging issue | 1 day | Backend team |
| Low | Typo in error message | 1 week | Backlog |

### Response Checklist

1. **Detect**: Monitor logs, error rates, security alerts
2. **Assess**: Severity, scope, affected users
3. **Contain**: Kill compromised sessions, block attacker IPs, disable feature
4. **Notify**: Affected users (if privacy breach), legal, regulators (if required)
5. **Fix**: Patch code, rotate secrets, review access logs
6. **Verify**: Canary test, full deploy, run security tests
7. **Document**: Post-mortem, timeline, root cause, prevention

---

## 12. Pre-Launch Security Checklist

- [ ] Telegram initData validation implemented and tested
- [ ] Session tokens secure (HTTPS, HttpOnly, SameSite)
- [ ] All endpoints require authentication (except /health/live)
- [ ] User isolation verified in queries (row-level filtering)
- [ ] Media files encrypted at rest (AES-256-GCM)
- [ ] EXIF metadata removed from uploads
- [ ] Signed URLs for media access
- [ ] Secrets not in Git, .env.example has only placeholders
- [ ] Database backups encrypted, tested restore
- [ ] OmniRoute isolated to localhost, API key protected
- [ ] Rate limiting configured
- [ ] CORS policy set correctly
- [ ] SQL injection tests pass (ORM used, no raw queries)
- [ ] Logging sanitized (no secrets, images, PII)
- [ ] Privacy notice displayed and versioned
- [ ] Export and deletion endpoints working
- [ ] Consent tracking in database
- [ ] Audit logs for data access
- [ ] Penetration test scheduled
- [ ] Legal/GDPR review completed
- [ ] Security documentation up-to-date

---

## 13. References

- **Telegram Bot API Security**: https://core.telegram.org/bots/api-security
- **Telegram Mini Apps Auth**: https://core.telegram.org/bots/webapps#validating-data-received-from-the-web-app
- **OWASP Top 10**: https://owasp.org/www-project-top-ten/
- **OWASP API Security**: https://owasp.org/www-project-api-security/
- **GDPR Article 9 (Special Categories)**: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng#Article9
- **GDPR Article 32 (Security)**: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng#Article32
- **Cryptography.io**: https://cryptography.io/
- **NIST Cybersecurity Framework**: https://www.nist.gov/cyberframework

---

**End of SECURITY_DESIGN.md**

**Status**: ✅ Ready for review and legal assessment before implementation.
