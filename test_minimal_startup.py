"""
Minimal test to isolate webapp startup issues
"""
import asyncio
import uvicorn
from fastapi import FastAPI

# Create minimal app
app = FastAPI(title="Minimal Test")

@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.on_event("startup")
async def startup_event():
    print("✓ Startup event completed")

if __name__ == "__main__":
    print("Starting minimal webapp...")
    uvicorn.run(
        "test_minimal_startup:app",
        host="0.0.0.0",
        port=8001,  # Use different port
        reload=False
    )