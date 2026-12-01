from fastapi import FastAPI
from fastapi.responses import JSONResponse
import os
from datetime import datetime

app = FastAPI(title="Telegram Fitness AI", version="0.1.0")

@app.get("/")
async def root():
    return {"status": "online", "version": "0.1.0"}

@app.get("/api/v1/health/live")
async def health_live():
    """Liveness probe."""
    return {"status": "alive", "timestamp": datetime.utcnow().isoformat()}

@app.get("/api/v1/health/ready")
async def health_ready():
    """Readiness probe."""
    return {
        "status": "ready",
        "database": "pending",  # Would check DB connection
        "omniroute": "pending",  # Would check OmniRoute
        "timestamp": datetime.utcnow().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
