#!/usr/bin/env python3
"""
Test portfolio API endpoints to verify real data.
"""
import requests
import json

def test_portfolio_endpoints():
    print("Testing Portfolio API endpoints...")
    
    base_url = "http://localhost:8000"
    
    endpoints = [
        "/api/portfolio/summary",
        "/api/portfolio/holdings", 
        "/api/portfolio/positions",
        "/api/status"
    ]
    
    for endpoint in endpoints:
        try:
            print(f"\n🔍 Testing: {endpoint}")
            response = requests.get(f"{base_url}{endpoint}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Status: {response.status_code}")
                print(f"📊 Response: {json.dumps(data, indent=2)}")
            else:
                print(f"❌ Status: {response.status_code}")
                print(f"   Error: {response.text}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n" + "="*50)

if __name__ == "__main__":
    test_portfolio_endpoints()