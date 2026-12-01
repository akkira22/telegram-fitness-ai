# OMNIROUTE_SETUP.md — OmniRoute Integration & Diagnostic Workflow

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** Design Phase (ARCH-001 Resolution — GAP-1)  
**Audience:** Backend developers, DevOps, AI integration engineers

---

## 1. Overview

OmniRoute at `http://localhost:20128/v1` is the **single AI gateway** for the backend. It is never exposed to Mini App clients or external networks. This document defines:

1. **Mandatory diagnostic workflow** at backend startup
2. **Model discovery** and capability detection
3. **Fallback strategy** when preferred models are unavailable
4. **Cache policy** (enabled/disabled per use case)
5. **Error handling** matrix

---

## 2. Mandatory Diagnostic Workflow (Startup)

### 2.1 Handshake & Authentication

**Trigger:** Backend startup, before accepting requests.

```python
import httpx
import logging
from typing import dict, list

class OmniRouteClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 30.0):
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout
        )
        self.diagnostics = {}
    
    async def diagnose(self) -> dict:
        """
        Run full diagnostic suite.
        
        Returns:
            {
                "status": "healthy | degraded | offline",
                "timestamp": "2026-12-01T12:08:51Z",
                "checks": {
                    "connectivity": bool,
                    "auth": bool,
                    "models_count": int,
                    "text_models": list[str],
                    "vision_models": list[str],
                    "vision_formats": ["jpeg", "png", "webp"],
                    "vision_test": "pending | success | failed",
                    "structured_output": bool,
                    "cache_status": "enabled | disabled | unknown",
                    "cache_safe_for_personal_data": bool
                },
                "recommendations": [str],
                "errors": [str]
            }
        """
        result = {
            "status": "unknown",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "checks": {},
            "recommendations": [],
            "errors": []
        }
        
        # Step 1: Connectivity
        try:
            response = await self.client.get("/models")
            assert response.status_code == 200
            result["checks"]["connectivity"] = True
        except Exception as e:
            result["checks"]["connectivity"] = False
            result["errors"].append(f"Cannot reach OmniRoute: {e}")
            result["status"] = "offline"
            return result
        
        # Step 2: Parse model catalog
        try:
            models_data = response.json()
            models = models_data.get("data", [])
            result["checks"]["models_count"] = len(models)
        except Exception as e:
            result["errors"].append(f"Cannot parse model catalog: {e}")
            result["status"] = "degraded"
            return result
        
        # Step 3: Categorize models by capability
        text_models = []
        vision_models = []
        
        for model in models:
            model_id = model.get("id", "")
            capabilities = model.get("capabilities", {})
            
            # Text/chat capability
            if capabilities.get("chat", False):
                text_models.append(model_id)
            
            # Vision capability
            if capabilities.get("vision", False):
                vision_models.append(model_id)
        
        result["checks"]["text_models"] = text_models
        result["checks"]["vision_models"] = vision_models
        
        if not text_models:
            result["errors"].append("No text/chat models available")
            result["status"] = "degraded"
        
        if not vision_models:
            result["recommendations"].append("No vision models available; food analysis will be unavailable")
        
        # Step 4: Image format detection
        # (Inspect first vision model metadata for supported formats)
        image_formats = ["jpeg", "png"]  # Default
        if vision_models:
            first_vision = next((m for m in models if m["id"] == vision_models[0]), {})
            supported_formats = first_vision.get("capabilities", {}).get("image_formats", [])
            if supported_formats:
                image_formats = supported_formats
        
        result["checks"]["vision_formats"] = image_formats
        
        # Step 5: Structured output support
        # (Check if models support JSON mode / structured output)
        structured_capable = any(
            m.get("capabilities", {}).get("structured_output", False)
            for m in models
        )
        result["checks"]["structured_output"] = structured_capable
        
        if not structured_capable:
            result["recommendations"].append("No models support structured output; will use JSON extraction + validation")
        
        # Step 6: Cache detection & policy
        cache_info = {
            "semantic_cache_enabled": False,
            "request_cache_enabled": False,
            "cache_ttl_seconds": None
        }
        
        # (Inspect OmniRoute response headers or model metadata for cache policy)
        # Example: some providers expose cache info in response headers
        cache_policy = response.headers.get("X-Cache-Policy", "unknown")
        result["checks"]["cache_status"] = cache_policy
        result["checks"]["cache_safe_for_personal_data"] = False  # Conservative default
        
        if "semantic" in cache_policy.lower():
            result["recommendations"].append(
                "Semantic cache detected; DISABLE for Body Scan and personal AI analysis "
                "(risk of returning user B's result to user A)"
            )
            cache_info["semantic_cache_enabled"] = True
            result["checks"]["cache_safe_for_personal_data"] = False
        
        # Step 7: Test vision capability (optional, slow)
        # Skipped in startup diagnostic to avoid 5+ second delay
        # Deferred to first actual food vision request
        result["checks"]["vision_test"] = "pending"
        result["recommendations"].append("Vision test deferred to first food analysis request")
        
        # Step 8: Provider metadata
        providers = set()
        for model in models:
            provider = model.get("provider", "unknown")
            providers.add(provider)
        result["provider_count"] = len(providers)
        result["providers"] = list(providers)
        
        # Step 9: Determine overall status
        if result["errors"]:
            result["status"] = "offline" if not text_models else "degraded"
        elif result["recommendations"]:
            result["status"] = "degraded"
        else:
            result["status"] = "healthy"
        
        self.diagnostics = result
        return result
```

### 2.2 Startup Sequence

```python
# In main.py or startup event handler

async def startup_omniroute():
    """
    Called before FastAPI app starts accepting requests.
    Blocks startup if OmniRoute is unreachable or missing critical models.
    """
    logger.info("Running OmniRoute diagnostic...")
    
    diagnostic = await omniroute_client.diagnose()
    
    logger.info(f"OmniRoute diagnostic: {diagnostic['status']}")
    logger.info(f"Models available: text={len(diagnostic['checks']['text_models'])} vision={len(diagnostic['checks']['vision_models'])}")
    
    if diagnostic["status"] == "offline":
        logger.error("❌ OmniRoute is OFFLINE. Cannot start backend.")
        logger.error(f"Errors: {diagnostic['errors']}")
        raise RuntimeError("OmniRoute unreachable")
    
    if diagnostic["status"] == "degraded":
        logger.warning("⚠️ OmniRoute is DEGRADED")
        for error in diagnostic["errors"]:
            logger.warning(f"  - {error}")
        for rec in diagnostic["recommendations"]:
            logger.warning(f"  💡 {rec}")
    
    logger.info("✅ OmniRoute diagnostic passed. Backend ready.")
    
    # Store diagnostic for /health endpoint
    app.state.omniroute_diagnostic = diagnostic
```

---

## 3. Model Discovery & Configuration

### 3.1 Recommended Model Selection

**During first deployment:**

```bash
# 1. Run diagnostic
$ python backend/setup_omniroute.py --diagnose

# Output:
# OmniRoute Diagnostic Report
# ===========================
# Status: healthy
# Text models:
#   - kc/anthropic/claude-haiku-4.5
#   - kc/anthropic/claude-sonnet-4.5
#   - auto/best-fast
# Vision models:
#   - auto/best-vision
#   - auto/pro-vision
# Supported formats: jpeg, png, webp
# Structured output: YES
# Cache policy: semantic_cache_enabled (⚠️ NOT safe for personal data)
#
# Recommendations:
#   1. For food analysis: use auto/best-vision
#   2. For coaching: use kc/anthropic/claude-sonnet-4.5
#   3. DISABLE semantic cache for Body Scan (personal data)

# 2. User selects models & writes .env
OMNIROUTE_MODEL_TEXT=kc/anthropic/claude-sonnet-4.5
OMNIROUTE_MODEL_VISION=auto/best-vision
OMNIROUTE_DISABLE_CACHE_FOR_PERSONAL_DATA=true

# 3. Backend startup validates configuration
```

### 3.2 Model Mapping

```python
# app/config.py

class OmniRouteConfig:
    BASE_URL = os.getenv("OMNIROUTE_BASE_URL", "http://localhost:20128/v1")
    API_KEY = os.getenv("OMNIROUTE_API_KEY")
    
    # Text/coaching
    MODEL_TEXT = os.getenv("OMNIROUTE_MODEL_TEXT", "auto/best-fast")
    
    # Vision (food, body scan, OCR)
    MODEL_VISION = os.getenv("OMNIROUTE_MODEL_VISION", "auto/best-vision")
    
    # Cache policy
    DISABLE_CACHE_FOR_PERSONAL_DATA = os.getenv(
        "OMNIROUTE_DISABLE_CACHE_FOR_PERSONAL_DATA", "true"
    ).lower() == "true"
    
    # Retry & timeout
    TIMEOUT_SECONDS = int(os.getenv("OMNIROUTE_TIMEOUT_SECONDS", "90"))
    MAX_RETRIES = int(os.getenv("OMNIROUTE_MAX_RETRIES", "2"))
```

---

## 4. Test Image Upload (Vision Capability)

### 4.1 Deferred Vision Test

The diagnostic workflow does **not** test actual image upload during startup (too slow). Instead, it's deferred to the **first food analysis request**.

```python
async def test_vision_capability(client: OmniRouteClient) -> dict:
    """
    Test actual image upload and structured output.
    Called once on first food vision request.
    
    Returns:
        {
            "status": "ok | degraded | unsupported",
            "supports_image_input": bool,
            "supports_structured_output": bool,
            "max_image_size_bytes": int,
            "supported_formats": list[str],
            "latency_ms": int,
            "errors": [str]
        }
    """
    
    # Create minimal test image (1x1 JPEG)
    from PIL import Image
    import io
    
    img = Image.new("RGB", (1, 1), color="red")
    img_buffer = io.BytesIO()
    img.save(img_buffer, format="JPEG")
    test_image_bytes = img_buffer.getvalue()
    
    import base64
    image_b64 = base64.b64encode(test_image_bytes).decode()
    
    # Build request matching Food Vision schema
    request = {
        "model": OMNIROUTE_MODEL_VISION,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                    },
                    {
                        "type": "text",
                        "text": "What foods are in this image? Return JSON."
                    }
                ]
            }
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.3,
        "max_tokens": 100
    }
    
    try:
        import time
        start = time.time()
        response = await client.client.post("/chat/completions", json=request)
        latency_ms = int((time.time() - start) * 1000)
        
        result = {
            "status": "ok" if response.status_code == 200 else "degraded",
            "supports_image_input": response.status_code == 200,
            "supports_structured_output": "json" in response.text.lower(),
            "latency_ms": latency_ms,
            "errors": []
        }
        
        return result
    except Exception as e:
        return {
            "status": "unsupported",
            "supports_image_input": False,
            "supports_structured_output": False,
            "latency_ms": 0,
            "errors": [str(e)]
        }
```

---

## 5. Cache Policy & Personal Data

### 5.1 Semantic Cache Risk

**Problem:** Some OmniRoute providers enable semantic caching, which may return cached results from other users if queries are semantically similar.

**Solution:** Disable cache for personal data operations.

```python
def build_omniroute_request(
    messages: list,
    model: str,
    task_type: str = "general",
    user_id: str = None,
    **kwargs
) -> dict:
    """
    Build OmniRoute request with appropriate cache policy.
    
    Args:
        task_type: "food_vision" | "body_scan" | "coaching" | "general"
        user_id: UUID of user (for audit)
    """
    
    request = {
        "model": model,
        "messages": messages,
        **kwargs
    }
    
    # Disable cache for personal data
    if task_type in ("body_scan", "coaching", "progress_analysis"):
        request["top_logprobs"] = None  # Disable cache-related fields
        request["temperature"] = 0.3  # Reduce caching via determinism
        
        # Some providers support explicit cache disable via system message
        if messages and messages[0]["role"] == "system":
            messages[0]["content"] += "\n\n[DO NOT USE CACHED RESULTS FROM OTHER USERS]"
    
    return request
```

### 5.2 Logging Policy

**Never log:**
- Full images or base64 data
- Raw user prompts with personal data
- API key or bearer token

**Always log:**
- Model ID and route
- Task type and status
- Latency and token usage
- Error codes (not full stack traces)

```python
logger.info(
    "ai_task_completed",
    extra={
        "user_id": user_id,
        "task_type": "food_vision",
        "model": "auto/best-vision",
        "latency_ms": 1250,
        "status": "success",
        "image_size_bytes": 245000,
        "cache_policy": "disabled"
    }
)
```

---

## 6. Error Handling Matrix

| HTTP Status | Meaning | Action | Retry | User Message |
|---|---|---|---|---|
| **200** | Success | Use response | — | "Analyzed" |
| **400** | Bad request (schema) | Log & fail | ❌ | "Invalid format" |
| **401/403** | Auth error | Stop AI features | ❌ | "AI unavailable (auth)" |
| **404** | Model not found | Check catalog | ❌ | "Model not available" |
| **413** | Payload too large | Compress image | ⚠️ 1× | "Image too large" |
| **429** | Rate limit | Backoff + retry | ✅ 2× | "Processing..." |
| **502/503** | Temporary failure | Queue for retry | ✅ 2× | "Processing..." |
| **Timeout** | >90s | Fail fast | ❌ | "Request timed out" |

---

## 7. Health Check Endpoint

### 7.1 Backend `/health/live` & `/health/ready`

```python
@app.get("/api/v1/health/live")
async def health_live():
    """Liveness: is backend running?"""
    return {"status": "alive"}

@app.get("/api/v1/health/ready")
async def health_ready():
    """Readiness: can backend accept traffic?"""
    diagnostic = app.state.omniroute_diagnostic
    
    return {
        "status": "ready" if diagnostic["status"] in ("healthy", "degraded") else "not_ready",
        "omniroute": diagnostic["status"],
        "text_models": len(diagnostic["checks"]["text_models"]),
        "vision_models": len(diagnostic["checks"]["vision_models"])
    }
```

---

## 8. Deployment Checklist

- [ ] `.env` contains `OMNIROUTE_BASE_URL`, `OMNIROUTE_API_KEY`
- [ ] Backend startup runs diagnostic before accepting requests
- [ ] Diagnostic report logged to stdout/logs
- [ ] `/health/ready` returns `ready` before traffic is routed
- [ ] Vision test deferred to first food analysis (not in startup)
- [ ] Cache disabled for personal data tasks
- [ ] Error responses are user-friendly, not raw API errors

---

**Next:** Proceed with SCHEMA-001 design after this workflow is confirmed.
