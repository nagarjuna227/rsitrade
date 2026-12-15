#!/usr/bin/env python3
"""
Test script to debug Angel One API and database issues
"""
import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath('.'))

from src.auth.angel_one_auth import AngelOneAuth
from src.data.data_manager import DataManager  
from src.data.database_manager import DatabaseManager
from src.utils.logger import get_logger

logger = get_logger(__name__)

async def test_angel_one_api():
    """Test Angel One API connection and data fetching"""
    try:
        logger.info("Testing Angel One API...")
        auth = AngelOneAuth()
        auth.authenticate()
        logger.info("✅ Angel One authentication successful")
        
        # Test data manager with authenticated instance
        data_manager = DataManager(auth=auth)
        logger.info("✅ Data manager initialized")
        
        # Test getting latest quote
        try:
            quote = await data_manager.get_latest_quote('RELIANCE-EQ')
            logger.info(f"✅ Got quote for RELIANCE-EQ: {quote}")
        except Exception as e:
            logger.error(f"❌ Failed to get quote: {e}")
            
        return True
    except Exception as e:
        logger.error(f"❌ Angel One API test failed: {e}")
        return False

async def test_database():
    """Test database connection and table creation"""
    try:
        logger.info("Testing database...")
        db = DatabaseManager()
        await db.initialize()
        logger.info("✅ Database initialized")
        
        # Test saving a signal
        try:
            signal_id = await db.save_signal({
                'symbol': 'TEST-EQ',
                'signal_type': 'BUY',
                'signal_time': '2025-10-18T20:53:00',
                'price': 100.0,
                'rsi_value': 25.0
            })
            logger.info(f"✅ Saved test signal: {signal_id}")
            
            # Test getting recent signals
            signals = await db.get_recent_signals(5)
            logger.info(f"✅ Got {len(signals)} recent signals")
            
        except Exception as e:
            logger.error(f"❌ Database operations failed: {e}")
            
        return True
    except Exception as e:
        logger.error(f"❌ Database test failed: {e}")
        return False

async def main():
    """Run all tests"""
    logger.info("🔧 Starting diagnostic tests...")
    
    # Test Angel One API
    api_success = await test_angel_one_api()
    
    # Test Database
    db_success = await test_database()
    
    if api_success and db_success:
        logger.info("🎉 All tests passed!")
    else:
        logger.error("❌ Some tests failed")

if __name__ == "__main__":
    asyncio.run(main())