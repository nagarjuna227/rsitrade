"""
Debug webapp to see what's causing the immediate shutdown
"""
import asyncio
import signal
import sys
from fastapi import FastAPI
import uvicorn
import logging

# Setup logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = FastAPI(title="Debug Test")

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.on_event("startup")
async def startup_event():
    logger.info("Starting up application...")
    
@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down application...")

def signal_handler(signum, frame):
    logger.info(f"Received signal {signum}")
    sys.exit(0)

# Register signal handlers
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

if __name__ == "__main__":
    logger.info("Starting debug webapp...")
    try:
        uvicorn.run(
            "test_debug_webapp:app",
            host="0.0.0.0",
            port=8003,
            reload=False,
            log_level="debug"
        )
    except Exception as e:
        logger.error(f"Error starting webapp: {e}")
    finally:
        logger.info("Webapp process ended")
