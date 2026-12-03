# ============================================================================
# backend/main.py — FastAPI Application Factory
# ============================================================================
"""Main application entry point with middleware and routes."""

from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from uuid import UUID

from config import get_settings
from database import get_db
from app.routes import router as api_router
from app.routes_training import router as training_router
# Temporarily disabled: arq dependency missing
# from app.routes_queue import router as queue_router
from repositories import UserRepository
from security import verify_access_token
from models import User
# from worker import queue_client

settings = get_settings()

# ========================================
# Production Security Validation
# ========================================

# CRITICAL: Refuse to start if production mode uses default JWT secret
if not settings.DEBUG:
    if settings.JWT_SECRET_KEY == "dev-secret-key-change-in-production":
        raise RuntimeError(
            "🚨 SECURITY ERROR: Cannot start in production mode (DEBUG=False) "
            "with default JWT_SECRET_KEY. Generate a secure secret:\n"
            "  python -c \"import secrets; print(secrets.token_urlsafe(32))\"\n"
            "and set JWT_SECRET_KEY in .env"
        )
    print("✓ Production security validation passed")

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)


# ========================================
# Middleware for Authentication
# ========================================

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """Extract and validate JWT from Authorization header."""
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info(f"=== Auth Middleware: {request.method} {request.url.path} ===")
    
    # Health endpoints don't need auth
    if request.url.path.startswith("/api/v1/health"):
        logger.info("Health endpoint - skipping auth")
        return await call_next(request)
    
    # Auth endpoints don't need auth
    if request.url.path.startswith("/api/v1/auth/") and request.method == "POST":
        logger.info("Auth endpoint - skipping auth")
        return await call_next(request)

    # Other endpoints require auth
    if request.url.path.startswith("/api/v1"):
        auth_header = request.headers.get("Authorization", "")
        logger.info(f"Authorization header present: {bool(auth_header)}")
        
        if not auth_header.startswith("Bearer "):
            logger.error(f"Invalid Authorization header format: {auth_header[:20]}...")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Missing or invalid Authorization header"}
            )
        
        token = auth_header[7:]
        logger.info(f"Extracted token (first 20 chars): {token[:20]}...")
        
        payload = verify_access_token(token)
        logger.info(f"Token verification result: {payload}")
        
        if not payload:
            logger.error("Token verification failed")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid or expired token"}
            )
        
        # Attach user to request state
        user_id = payload.get("sub")
        telegram_id = payload.get("telegram_id")
        logger.info(f"Setting request.state.user_id = {user_id!r} (type: {type(user_id)})")
        logger.info(f"Setting request.state.telegram_id = {telegram_id}")
        
        request.state.user_id = user_id
        request.state.telegram_id = telegram_id

    return await call_next(request)


# ========================================
# Dependency: Get Current User from Request State
# ========================================

async def get_current_user(request: Request, session: AsyncSession = Depends(get_db)) -> User:
    """Get authenticated user from request state."""
    user_id = getattr(request.state, "user_id", None)
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not authenticated"
        )
    
    try:
        user = await UserRepository.get_by_id(session, UUID(user_id))
        if not user or user.status != "active":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        return user
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user"
        )


# ========================================
# Root Endpoint
# ========================================

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "status": "online",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timestamp": datetime.utcnow().isoformat()
    }


# ========================================
# Include Routers
# ========================================

app.include_router(api_router)
app.include_router(training_router)
# app.include_router(queue_router)  # Temporarily disabled: arq dependency missing

# DEV-ONLY: Include insecure dev auth endpoints
if settings.DEBUG:
    from app.routes_dev import router as dev_router
    app.include_router(dev_router)
    print("⚠️  DEV MODE: Insecure /auth/register and /auth/login endpoints enabled")


# ========================================
# Startup/Shutdown Events
# ========================================

@app.on_event("startup")
async def startup_event():
    """Startup event."""
    print(f"✓ {settings.APP_NAME} v{settings.APP_VERSION} started")
    # Connect queue client - Temporarily disabled: arq dependency missing
    # await queue_client.connect()
    # print("✓ Queue client connected")


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event."""
    # Close queue client - Temporarily disabled: arq dependency missing
    # await queue_client.close()
    print(f"✓ {settings.APP_NAME} shutdown")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
