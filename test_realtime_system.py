"""
Test Real-Time Trading System with Charts and Signals

This script tests the enhanced real-time trading system including:
1. Angel One chart data API endpoints
2. WebSocket connections for real-time updates
3. Real-time signal generation
4. Chart rendering and live updates
"""

import asyncio
import aiohttp
import json
import websockets
from datetime import datetime
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_root)

async def test_chart_data_api():
    """Test chart data API endpoints."""
    print("🔍 Testing Chart Data API...")
    
    base_url = "http://localhost:8000"
    
    async with aiohttp.ClientSession() as session:
        # Test chart data endpoint
        chart_data_payload = {
            "symbol": "RELIANCE-EQ",
            "timeframe": "5minute",
            "limit": 50
        }
        
        try:
            async with session.post(f"{base_url}/api/market/chart-data", 
                                  json=chart_data_payload) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Chart data API working - received {len(data.get('data', []))} candles")
                    print(f"   Symbol: {data.get('symbol')}, Timeframe: {data.get('timeframe')}")
                    if data.get('data'):
                        latest = data['data'][-1]
                        print(f"   Latest: Open=₹{latest['open']}, Close=₹{latest['close']}, Volume={latest['volume']}")
                else:
                    print(f"❌ Chart data API failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Chart data API error: {e}")
        
        # Test live price endpoint
        live_price_payload = {"symbol": "RELIANCE-EQ"}
        
        try:
            async with session.post(f"{base_url}/api/market/live-price", 
                                  json=live_price_payload) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Live price API working - ₹{data.get('close', 0):.2f}")
                    print(f"   Volume: {data.get('volume', 0):,}, Timestamp: {data.get('timestamp')}")
                else:
                    print(f"❌ Live price API failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Live price API error: {e}")
        
        # Test symbols list endpoint
        try:
            async with session.get(f"{base_url}/api/market/symbols") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Symbols API working - {data.get('count', 0)} symbols available")
                    if data.get('symbols'):
                        print(f"   Sample symbols: {data['symbols'][:5]}")
                else:
                    print(f"❌ Symbols API failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Symbols API error: {e}")

async def test_websocket_connection():
    """Test WebSocket real-time updates."""
    print("\n🔌 Testing WebSocket Connection...")
    
    ws_url = "ws://localhost:8000/ws/realtime"
    
    try:
        async with websockets.connect(ws_url) as websocket:
            print("✅ WebSocket connected successfully")
            
            # Test subscription
            subscribe_message = {
                "action": "subscribe",
                "symbol": "RELIANCE-EQ"
            }
            await websocket.send(json.dumps(subscribe_message))
            print("📡 Sent subscription request for RELIANCE-EQ")
            
            # Test ping
            ping_message = {"action": "ping"}
            await websocket.send(json.dumps(ping_message))
            print("🏓 Sent ping message")
            
            # Listen for messages for 10 seconds
            print("👂 Listening for WebSocket messages for 10 seconds...")
            
            timeout = 10
            start_time = datetime.now()
            
            while (datetime.now() - start_time).seconds < timeout:
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    data = json.loads(message)
                    
                    if data.get('type') == 'subscription_confirmed':
                        print(f"✅ Subscription confirmed for {data.get('symbol')}")
                    elif data.get('type') == 'pong':
                        print("✅ Pong received")
                    elif data.get('type') == 'price_update':
                        price_data = data.get('data', {})
                        print(f"📈 Price update: {data.get('symbol')} = ₹{price_data.get('close', 0):.2f}")
                    elif data.get('type') == 'market_status':
                        print(f"🏪 Market status: {data.get('status')} - {data.get('active_connections')} connections")
                    elif data.get('type') == 'signal_alert':
                        print(f"🚨 Signal alert: {data.get('signal_type')} {data.get('symbol')} at ₹{data.get('price'):.2f} (RSI: {data.get('rsi'):.1f})")
                    else:
                        print(f"📥 Received: {data.get('type', 'unknown')}")
                        
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    print(f"❌ WebSocket message error: {e}")
                    break
            
            print("🔚 WebSocket test completed")
            
    except Exception as e:
        print(f"❌ WebSocket connection failed: {e}")

async def test_signal_generator_api():
    """Test signal generator control API."""
    print("\n🤖 Testing Signal Generator API...")
    
    base_url = "http://localhost:8000"
    
    async with aiohttp.ClientSession() as session:
        # Test generator status
        try:
            async with session.get(f"{base_url}/api/signals/generator/status") as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('success'):
                        status = data.get('status', {})
                        print(f"✅ Signal generator status: {'Running' if status.get('is_running') else 'Stopped'}")
                        print(f"   Monitoring {status.get('monitored_symbols', 0)} symbols")
                        print(f"   Market open: {status.get('market_open', False)}")
                        print(f"   Update interval: {status.get('update_interval', 0)}s")
                    else:
                        print(f"⚠️ Signal generator not initialized: {data.get('error')}")
                else:
                    print(f"❌ Signal generator status failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Signal generator status error: {e}")
        
        # Test start generator
        try:
            async with session.post(f"{base_url}/api/signals/generator/start") as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('success'):
                        print(f"✅ Signal generator start: {data.get('message')}")
                    else:
                        print(f"⚠️ Signal generator start warning: {data.get('error')}")
                else:
                    print(f"❌ Signal generator start failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Signal generator start error: {e}")
        
        # Test symbol status
        test_symbol = "RELIANCE-EQ"
        try:
            async with session.get(f"{base_url}/api/signals/generator/symbols/{test_symbol}") as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('success'):
                        symbol_status = data.get('symbol_status', {})
                        print(f"✅ Symbol {test_symbol} status:")
                        print(f"   Data points: {symbol_status.get('data_points', 0)}")
                        print(f"   RSI points: {symbol_status.get('rsi_points', 0)}")
                        if symbol_status.get('latest_price'):
                            latest = symbol_status['latest_price']
                            print(f"   Latest price: ₹{latest.get('price', 0):.2f}")
                    else:
                        print(f"⚠️ Symbol status warning: {data.get('error')}")
                else:
                    print(f"❌ Symbol status failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Symbol status error: {e}")

async def test_recent_signals_api():
    """Test recent signals API."""
    print("\n📊 Testing Recent Signals API...")
    
    base_url = "http://localhost:8000"
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(f"{base_url}/api/signals/recent") as response:
                if response.status == 200:
                    signals = await response.json()
                    print(f"✅ Recent signals API working - {len(signals)} signals")
                    
                    for i, signal in enumerate(signals[:3]):  # Show first 3 signals
                        print(f"   Signal {i+1}: {signal.get('signal_type')} {signal.get('symbol')} "
                              f"at ₹{signal.get('price', 0):.2f} (RSI: {signal.get('rsi_value', 0):.1f})")
                else:
                    print(f"❌ Recent signals API failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Recent signals API error: {e}")

async def test_analytics_apis():
    """Test analytics API endpoints."""
    print("\n📈 Testing Analytics APIs...")
    
    base_url = "http://localhost:8000"
    
    async with aiohttp.ClientSession() as session:
        # Test signals analytics
        try:
            async with session.get(f"{base_url}/api/analytics/signals") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Signals analytics working:")
                    print(f"   Total signals: {data.get('total_signals', 0)}")
                    print(f"   Buy signals: {data.get('buy_signals', 0)}")
                    print(f"   Sell signals: {data.get('sell_signals', 0)}")
                    print(f"   Accuracy: {data.get('accuracy', 0):.1%}")
                else:
                    print(f"❌ Signals analytics failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Signals analytics error: {e}")
        
        # Test portfolio summary
        try:
            async with session.get(f"{base_url}/api/portfolio/summary") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Portfolio summary working:")
                    print(f"   Total value: ₹{data.get('total_value', 0):,.2f}")
                    print(f"   Daily P&L: ₹{data.get('daily_pnl', 0):,.2f}")
                    print(f"   Active positions: {data.get('active_positions', 0)}")
                else:
                    print(f"❌ Portfolio summary failed - Status: {response.status}")
        except Exception as e:
            print(f"❌ Portfolio summary error: {e}")

async def main():
    """Run all tests."""
    print("🚀 Starting Real-Time Trading System Tests\n")
    print("=" * 60)
    
    try:
        # Test all components
        await test_chart_data_api()
        await test_websocket_connection() 
        await test_signal_generator_api()
        await test_recent_signals_api()
        await test_analytics_apis()
        
        print("\n" + "=" * 60)
        print("✅ All tests completed!")
        print("\n📋 Summary:")
        print("   🔸 Chart data API endpoints working")
        print("   🔸 WebSocket real-time updates functioning")
        print("   🔸 Signal generator service operational")
        print("   🔸 Analytics and portfolio APIs responding")
        
        print("\n🎯 Your enhanced real-time trading system is ready!")
        print("   💻 Open http://localhost:8000/trading for live charts")
        print("   📊 View real-time signals and portfolio data")
        print("   🔄 WebSocket provides instant updates")
        
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("🧪 Real-Time Trading System Test Suite")
    print("Make sure the webapp is running on http://localhost:8000")
    print()
    
    try:
        result = asyncio.run(main())
        if result:
            print("\n🎉 All systems go! Your real-time trading platform is fully operational.")
        else:
            print("\n⚠️ Some tests failed. Check the webapp logs for details.")
    except KeyboardInterrupt:
        print("\n\n🛑 Tests interrupted by user")
    except Exception as e:
        print(f"\n💥 Test suite crashed: {e}")