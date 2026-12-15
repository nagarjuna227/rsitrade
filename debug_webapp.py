"""
Debug webapp to understand shutdown behavior
"""
import signal
import sys
import time
from fastapi import FastAPI
import uvicorn
import asyncio

print("Starting debug webapp...")

app = FastAPI(title="Debug App")

@app.get("/")
async def root():
    print("Root endpoint called")
    return {"message": "Hello World"}

@app.get("/health")
async def health():
    print("Health endpoint called")
    return {"status": "healthy"}

@app.on_event("startup")
async def startup_event():
    print("Startup event triggered")

@app.on_event("shutdown")
async def shutdown_event():
    print("Shutdown event triggered")

def signal_handler(signum, frame):
    print(f"Signal {signum} received")
    sys.exit(0)

# Register signal handlers
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

if __name__ == "__main__":
    print("Starting uvicorn server...")
    try:
        uvicorn.run(
            "debug_webapp:app",
            host="127.0.0.1",
            port=8002,
            reload=False,
            log_level="debug"
        )
    except Exception as e:
        print(f"Exception during uvicorn run: {e}")
        import traceback
        traceback.print_exc()
    
    print("Script ended")