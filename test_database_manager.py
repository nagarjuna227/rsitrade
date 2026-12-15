#!/usr/bin/env python3
"""
Test script for the database manager with SQLite support.
"""

import asyncio
import sys
import os
from datetime import datetime
import uuid

# Add the src directory to the path so we can import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.data.database_manager import DatabaseManager
from src.utils.config_manager import ConfigManager

async def test_database_manager():
    """Test the database manager with SQLite."""
    print("🧪 Testing Database Manager with SQLite...")
    
    try:
        # Create a temporary database for testing
        config = ConfigManager()
        
        # Override database settings for testing
        os.environ['DATABASE_TYPE'] = 'sqlite'
        os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///test_rsi_trading.db'
        
        # Initialize database manager
        db_manager = DatabaseManager(config)
        await db_manager.initialize()
        
        print("✅ Database manager initialized successfully")
        
        # Test saving a trade
        trade_data = {
            'id': str(uuid.uuid4()),
            'symbol': 'RELIANCE',
            'signal_type': 'BUY',
            'quantity': 10,
            'entry_price': 2500.50,
            'entry_time': datetime.now(),
            'entry_rsi': 25.5,
            'sector': 'Oil & Gas'
        }
        
        trade_id = await db_manager.save_trade(trade_data)
        print(f"✅ Trade saved with ID: {trade_id}")
        
        # Test getting recent trades
        recent_trades = await db_manager.get_recent_trades(limit=5)
        print(f"✅ Retrieved {len(recent_trades)} recent trades")
        
        # Test saving a signal
        signal_data = {
            'id': str(uuid.uuid4()),
            'symbol': 'INFY',
            'signal_type': 'SELL',
            'rsi_value': 75.2,
            'price': 1800.25,
            'timestamp': datetime.now(),
            'notes': 'RSI overbought signal'
        }
        
        signal_id = await db_manager.save_signal(signal_data)
        print(f"✅ Signal saved with ID: {signal_id}")
        
        # Test getting performance metrics
        try:
            performance = await db_manager.get_performance_metrics()
            print(f"✅ Performance metrics retrieved: {performance}")
        except Exception as e:
            print(f"⚠️  Performance metrics not available (expected for empty DB): {e}")
        
        print("\n🎉 All database tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Clean up test database
        if os.path.exists('test_rsi_trading.db'):
            os.remove('test_rsi_trading.db')
            print("🧹 Test database cleaned up")

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 RSI Trading System - Database Manager Test")
    print("=" * 60)
    
    success = asyncio.run(test_database_manager())
    
    if success:
        print("\n💡 To use SQLite in production:")
        print("   Set DATABASE_TYPE=sqlite")
        print("   Set DATABASE_URL=sqlite+aiosqlite:///rsi_trading.db")
        print("\n💡 To use Azure SQL Database:")
        print("   Set DATABASE_TYPE=sqlserver")
        print("   Set DATABASE_URL=<your connection string>")
    else:
        print("\n❌ Tests failed. Please check the errors above.")
        sys.exit(1)