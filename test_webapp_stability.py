#!/usr/bin/env python3
"""
Simple test to see if webapp stays running.
"""
import time
import subprocess
import requests
import sys

def test_webapp():
    print("Testing RSI Trading Webapp...")
    
    # Start webapp in background
    print("1. Starting webapp process...")
    proc = subprocess.Popen([
        sys.executable, "webapp.py"
    ], cwd="D:\\Nagarjuna\\rsi-trade-automate")
    
    # Wait for startup
    print("2. Waiting 15 seconds for startup...")
    time.sleep(15)
    
    # Test if process is still running
    poll_result = proc.poll()
    if poll_result is not None:
        print(f"❌ Process exited with code: {poll_result}")
        return False
    
    print("✅ Process still running after 15 seconds")
    
    # Test HTTP connection
    try:
        print("3. Testing HTTP connection...")
        response = requests.get("http://localhost:8000/health", timeout=10)
        print(f"✅ HTTP response: {response.status_code}")
        print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"❌ HTTP test failed: {e}")
    
    # Cleanup
    print("4. Stopping process...")
    proc.terminate()
    proc.wait(timeout=5)
    
    return True

if __name__ == "__main__":
    test_webapp()