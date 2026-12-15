"""
Minimal webapp test to identify the startup issue
"""
import os
import sys
from pathlib import Path
import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from datetime import datetime

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

app = FastAPI(title="RSI Trading System Test")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "message": "Minimal test server running"
    }

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "RSI Trading System - Test Version"}

if __name__ == "__main__":
    uvicorn.run(
        "webapp_minimal:app",
        host="0.0.0.0",
        port=8001,
        reload=False
    )