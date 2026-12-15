#!/usr/bin/env python3
"""
Start RSI Trading webapp and keep it running.
"""
import subprocess
import time
import sys
import requests
from pathlib import Path

def start_webapp():
    print("🚀 Starting RSI Trading Webapp...")
    
    # Change to the correct directory
    webapp_dir = Path("D:/Nagarjuna/rsi-trade-automate")
    
    # Start the webapp
    proc = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "webapp:app", 
        "--host", "0.0.0.0", "--port", "8000", "--reload"
    ], cwd=webapp_dir)
    
    print("⏳ Waiting for server to start...")
    time.sleep(10)  # Wait for startup
    
    # Test if server is responding
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ Server is running successfully!")
            print("\n🌐 Access your RSI Trading System at:")
            print("   📊 Dashboard:  http://localhost:8000/")
            print("   💼 Portfolio:  http://localhost:8000/portfolio") 
            print("   🔍 Backtest:   http://localhost:8000/backtest")
            print("   🏥 Health:     http://localhost:8000/health")
            print("\n⚠️  Note: Angel One authentication may fail due to network issues")
            print("   but the webapp will still work with sample data.")
            print("\n🛑 Press Ctrl+C to stop the server")
            
            # Keep running
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n🛑 Stopping server...")
                proc.terminate()
                proc.wait()
                print("✅ Server stopped")
        else:
            print(f"❌ Server responded with status {response.status_code}")
    except Exception as e:
        print(f"❌ Error connecting to server: {e}")
        proc.terminate()

if __name__ == "__main__":
    start_webapp()