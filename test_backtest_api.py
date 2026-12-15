#!/usr/bin/env python3
"""
Test backtest API endpoint
"""

import requests
import json
from datetime import datetime, timedelta

def test_backtest_api():
    """Test the backtest API endpoint."""
    print("🔍 Testing Backtest API")
    print("=" * 40)
    
    # Prepare test data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)  # 3 months back
    
    test_data = {
        "symbols": ["RELIANCE-EQ", "TCS-EQ"],
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
        "initial_capital": 100000
    }
    
    print(f"📊 Test Parameters:")
    print(f"  Symbols: {test_data['symbols']}")
    print(f"  Period: {test_data['start_date']} to {test_data['end_date']}")
    print(f"  Capital: ₹{test_data['initial_capital']:,}")
    
    try:
        print(f"\n🚀 Sending POST request to /api/backtest...")
        
        response = requests.post(
            "http://localhost:8000/api/backtest",
            json=test_data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Backtest successful!")
            print(f"\n📈 Results Summary:")
            
            # Check if we got the expected structure
            if isinstance(result, dict):
                print(f"  Data type: {type(result)}")
                print(f"  Keys: {list(result.keys())}")
                
                # Show some key metrics if available
                if 'total_return_pct' in result:
                    print(f"  Total Return: {result['total_return_pct']:.2f}%")
                if 'final_portfolio_value' in result:
                    print(f"  Final Value: ₹{result['final_portfolio_value']:,.2f}")
                if 'total_trades' in result:
                    print(f"  Total Trades: {result['total_trades']}")
                    
            else:
                print(f"  Response: {result}")
                
        else:
            print(f"❌ Request failed: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_backtest_api()