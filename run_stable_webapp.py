#!/usr/bin/env python3
"""
Keep webapp running and test portfolio.
"""
import subprocess
import time
import requests
import webbrowser
import sys

def run_webapp_stable():
    print("Starting stable webapp instance...")
    
    # Start webapp
    proc = subprocess.Popen([
        sys.executable, "-c", 
        """
import uvicorn
import asyncio
from webapp import app

if __name__ == "__main__":
    try:
        uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
    except KeyboardInterrupt:
        print("Server stopped by user")
    except Exception as e:
        print(f"Server error: {e}")
        """
    ], cwd="D:\\Nagarjuna\\rsi-trade-automate")
    
    # Wait for startup
    print("Waiting for server startup...")
    for i in range(30):
        try:
            response = requests.get("http://localhost:8000/health", timeout=2)
            if response.status_code == 200:
                print("✅ Server is running!")
                
                # Test portfolio endpoints
                print("\n📊 Testing portfolio endpoints...")
                
                endpoints = ["/api/portfolio/holdings", "/api/portfolio/positions"]
                for endpoint in endpoints:
                    try:
                        resp = requests.get(f"http://localhost:8000{endpoint}", timeout=5)
                        print(f"   {endpoint}: {resp.status_code}")
                        if resp.status_code == 200:
                            data = resp.json()
                            print(f"      Data keys: {list(data.keys())}")
                    except Exception as e:
                        print(f"   {endpoint}: ERROR - {e}")
                
                # Open portfolio page
                print("\n🌐 Opening portfolio page...")
                webbrowser.open("http://localhost:8000/portfolio")
                
                print("\n✅ Portfolio page opened in browser!")
                print("   Check your browser for the portfolio page with real Angel One data.")
                print("   Press Ctrl+C to stop the server when done.")
                
                # Keep running
                try:
                    proc.wait()
                except KeyboardInterrupt:
                    print("\nStopping server...")
                    proc.terminate()
                    proc.wait(timeout=5)
                    
                return True
                
        except:
            time.sleep(1)
            print(f"   Attempt {i+1}/30...")
    
    print("❌ Server failed to start")
    proc.terminate()
    return False

if __name__ == "__main__":
    run_webapp_stable()