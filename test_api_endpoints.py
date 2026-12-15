#!/usr/bin/env python3
"""
Test API endpoints to verify real data vs sample data
"""

import requests
import json
from datetime import datetime

def test_api_endpoint(url, description):
    """Test an API endpoint and show the response."""
    print(f"\n{'='*60}")
    print(f"Testing: {description}")
    print(f"URL: {url}")
    print(f"{'='*60}")
    
    try:
        response = requests.get(url, timeout=10)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("Response Data:")
            print(json.dumps(data, indent=2, default=str))
            
            # Check if this looks like sample data
            if isinstance(data, dict):
                if data.get('price') == 2500.75:
                    print("⚠️  WARNING: This appears to be SAMPLE DATA (price=2500.75)")
                elif 'price' in data and data['price'] != 2500.75:
                    print("✅ SUCCESS: This appears to be REAL DATA")
                else:
                    print("ℹ️  INFO: Unable to determine if this is real or sample data")
            elif isinstance(data, list) and len(data) > 0:
                if any(item.get('symbol') == 'RELIANCE-EQ' and item.get('signal_type') == 'BUY' for item in data):
                    print("⚠️  WARNING: This might be SAMPLE DATA (contains typical sample signal)")
                else:
                    print("✅ SUCCESS: This appears to be REAL DATA")
        else:
            print(f"❌ ERROR: Request failed with status {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    base_url = "http://localhost:8000"
    
    # Test various endpoints
    endpoints = [
        ("/api/data/RELIANCE-EQ/latest", "Latest data for RELIANCE-EQ"),
        ("/api/data/TCS-EQ/latest", "Latest data for TCS-EQ"),
        ("/api/signals/recent", "Recent trading signals"),
        ("/api/positions", "Current positions"),
        ("/api/data/RELIANCE-EQ", "Historical data for RELIANCE-EQ"),
    ]
    
    print("🔍 Testing API Endpoints for Real vs Sample Data")
    print(f"Timestamp: {datetime.now()}")
    
    for endpoint, description in endpoints:
        test_api_endpoint(f"{base_url}{endpoint}", description)
    
    print(f"\n{'='*60}")
    print("🏁 Testing Complete")
    print(f"{'='*60}")