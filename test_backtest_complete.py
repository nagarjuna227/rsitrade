#!/usr/bin/env python3
"""
Test backtest API with server running.
"""
import time
import subprocess
import requests
import json
import sys

def test_backtest_api():
    print("Testing Backtest API...")
    
    # Start webapp in background
    print("1. Starting webapp...")
    proc = subprocess.Popen([
        sys.executable, "webapp.py"
    ], cwd="D:\\Nagarjuna\\rsi-trade-automate")
    
    try:
        # Wait for startup
        print("2. Waiting for startup...")
        time.sleep(15)
        
        # Test if process is still running
        poll_result = proc.poll()
        if poll_result is not None:
            print(f"❌ Process exited with code: {poll_result}")
            return False
        
        print("✅ Server running")
        
        # Test backtest API
        print("3. Testing backtest API...")
        backtest_data = {
            "symbols": ["RELIANCE-EQ", "TCS-EQ"],
            "start_date": "2024-01-01",
            "end_date": "2024-06-30",
            "initial_capital": 100000,
            "rsi_period": 14,
            "oversold_threshold": 30,
            "overbought_threshold": 70
        }
        
        response = requests.post(
            "http://localhost:8000/api/backtest",
            json=backtest_data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Backtest API Success!")
            print(f"   Total Return: {result.get('total_return_pct', 'N/A')}%")
            print(f"   Final Portfolio: ₹{result.get('final_portfolio_value', 'N/A'):,.2f}")
            print(f"   Number of Trades: {len(result.get('trades', []))}")
            return True
        else:
            print(f"❌ Backtest API failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    finally:
        # Cleanup
        print("4. Stopping server...")
        proc.terminate()
        proc.wait(timeout=5)

if __name__ == "__main__":
    success = test_backtest_api()
    print("=" * 50)
    print("✅ BACKTEST API TEST PASSED!" if success else "❌ BACKTEST API TEST FAILED!")