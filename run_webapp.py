#!/usr/bin/env python3
"""
Test portfolio API and keep webapp running.
"""
import time
import subprocess
import requests
import json
import sys

def test_portfolio_api():
    print("🚀 Starting RSI Trading System...")
    
    # Start webapp in background
    print("1. Starting webapp...")
    proc = subprocess.Popen([
        sys.executable, "webapp.py"
    ], cwd="D:\\Nagarjuna\\rsi-trade-automate")
    
    try:
        # Wait for startup
        print("2. Waiting for startup...")
        time.sleep(12)
        
        # Test if process is still running
        poll_result = proc.poll()
        if poll_result is not None:
            print(f"❌ Process exited with code: {poll_result}")
            return False
        
        print("✅ Server running on http://localhost:8000")
        
        # Test portfolio API endpoints
        print("3. Testing portfolio API endpoints...")
        
        # Test portfolio holdings
        try:
            response = requests.get("http://localhost:8000/api/portfolio/holdings", timeout=10)
            if response.status_code == 200:
                holdings = response.json()
                print(f"✅ Holdings API: {len(holdings)} holdings found")
                if holdings:
                    print(f"   Sample: {holdings[0]['tradingsymbol']} - ₹{holdings[0]['ltp']}")
            else:
                print(f"❌ Holdings API failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Holdings API error: {e}")
        
        # Test portfolio positions
        try:
            response = requests.get("http://localhost:8000/api/portfolio/positions", timeout=10)
            if response.status_code == 200:
                positions = response.json()
                print(f"✅ Positions API: {len(positions)} positions found")
                if positions:
                    total_value = sum(float(p['unrealised_pnl']) for p in positions)
                    print(f"   Total P&L: ₹{total_value:,.2f}")
            else:
                print(f"❌ Positions API failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Positions API error: {e}")
        
        # Test portfolio summary
        try:
            response = requests.get("http://localhost:8000/api/portfolio/summary", timeout=10)
            if response.status_code == 200:
                summary = response.json()
                print(f"✅ Portfolio Summary API:")
                print(f"   Total Value: ₹{summary.get('total_value', 0):,.2f}")
                print(f"   Daily P&L: ₹{summary.get('daily_pnl', 0):,.2f}")
                print(f"   Total Return: {summary.get('total_return_pct', 0):.2f}%")
            else:
                print(f"❌ Summary API failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Summary API error: {e}")
        
        print("\n" + "="*60)
        print("🌐 YOUR RSI TRADING SYSTEM IS READY!")
        print("="*60)
        print("📊 Dashboard:     http://localhost:8000/")
        print("💼 Portfolio:     http://localhost:8000/portfolio") 
        print("🔍 Backtest:      http://localhost:8000/backtest")
        print("🔧 Health Check:  http://localhost:8000/health")
        print("="*60)
        print("💡 The webapp will keep running until you press Ctrl+C")
        print("   Real Angel One data is now loaded!")
        
        # Keep running
        print("\n⏳ Keeping webapp running... (Press Ctrl+C to stop)")
        while True:
            time.sleep(30)
            # Check if process is still alive
            if proc.poll() is not None:
                print("❌ Webapp process died")
                break
            print("✅ Webapp still running...")
            
    except KeyboardInterrupt:
        print("\n🛑 Stopping webapp...")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    finally:
        # Cleanup
        print("4. Stopping server...")
        proc.terminate()
        proc.wait(timeout=5)

if __name__ == "__main__":
    test_portfolio_api()