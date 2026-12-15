#!/usr/bin/env python3
"""
Test API responses to see what data is being returned
"""
import requests
import json

def test_api_endpoint(url):
    """Test an API endpoint and print the response"""
    try:
        response = requests.get(url, timeout=10)
        print(f"URL: {url}")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        print("-" * 50)
    except Exception as e:
        print(f"Error testing {url}: {e}")
        print("-" * 50)

if __name__ == "__main__":
    base_url = "http://localhost:8000"
    
    # Test the endpoints
    endpoints = [
        "/api/status",
        "/api/data/RELIANCE-EQ/latest",
        "/api/signals/recent",
        "/api/positions"
    ]
    
    for endpoint in endpoints:
        test_api_endpoint(f"{base_url}{endpoint}")