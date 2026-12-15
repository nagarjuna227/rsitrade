"""
Test script for RSI Trading System
Tests all major endpoints and functionality
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_endpoint(method, url, data=None, expected_status=200):
    """Test an endpoint and return the response."""
    try:
        if method.upper() == "GET":
            response = requests.get(f"{BASE_URL}{url}")
        elif method.upper() == "POST":
            response = requests.post(f"{BASE_URL}{url}", json=data)
        
        print(f"{method} {url}: Status {response.status_code}")
        if response.status_code == expected_status:
            print("  ✅ Success")
            if response.headers.get('content-type', '').startswith('application/json'):
                try:
                    return response.json()
                except:
                    return response.text
            return response.text[:100] + "..." if len(response.text) > 100 else response.text
        else:
            print(f"  ❌ Expected {expected_status}, got {response.status_code}")
            return None
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return None

def main():
    """Run all tests."""
    print("🔍 Testing RSI Trading System Endpoints")
    print("=" * 50)
    
    # Health check
    print("\n1. Health Check:")
    health = test_endpoint("GET", "/health")
    if health:
        print(f"  Health Status: {health}")
    
    # System status
    print("\n2. System Status:")
    status = test_endpoint("GET", "/api/status")
    if status:
        print(f"  Trading Enabled: {status.get('trading_enabled')}")
        print(f"  Authenticated: {status.get('authenticated')}")
        print(f"  Market Connected: {status.get('connected_to_market')}")
    
    # Web pages
    print("\n3. Web Pages:")
    test_endpoint("GET", "/")
    test_endpoint("GET", "/trading")
    test_endpoint("GET", "/backtest")
    test_endpoint("GET", "/portfolio")
    
    # Angel One API status
    print("\n4. Angel One Integration:")
    test_endpoint("GET", "/api/angel-one/status")
    
    # Market data endpoints
    print("\n5. Market Data:")
    test_endpoint("GET", "/api/market/live-price?symbol=RELIANCE")
    
    # Signals
    print("\n6. Signal Generator:")
    test_endpoint("GET", "/api/signals/generator/status")
    
    print("\n🎉 Testing completed!")

if __name__ == "__main__":
    main()