"""
Test script to verify Azure SQL Database connection
Run this to ensure your database connection is working
"""

import os
import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.data.database_manager import DatabaseManager
from src.utils.config_manager import ConfigManager
from src.utils.logger import get_logger

async def test_database_connection():
    """Test the database connection and basic operations."""
    logger = get_logger(__name__)
    
    # Set your connection string
    connection_string = "Server=tcp:dealhuntsqlserver.database.windows.net,1433;Initial Catalog=dealhuntsql;Persist Security Info=False;User ID=dealhuntdb;Password=<your-password>;MultipleActiveResultSets=False;Encrypt=True;TrustServerCertificate=False;Connection Timeout=30"
    
    os.environ['DATABASE_URL'] = connection_string
    os.environ['DATABASE_TYPE'] = 'sqlserver'
    
    logger.info("🧪 Testing Azure SQL Database connection...")
    
    try:
        # Initialize database manager
        config = ConfigManager()
        db_manager = DatabaseManager(config)
        
        # Initialize connection
        await db_manager.initialize()
        logger.info("✅ Database connection established successfully!")
        
        # Test saving a sample trade
        sample_trade = {
            'symbol': 'RELIANCE',
            'signal_type': 'BUY',
            'quantity': 100,
            'entry_price': 2450.50,
            'entry_time': '2025-10-18 10:30:00',
            'entry_rsi': 28.5,
            'stop_loss': 2400.00,
            'take_profit': 2500.00,
            'sector': 'Energy'
        }
        
        trade_id = await db_manager.save_trade(sample_trade)
        logger.info(f"✅ Sample trade saved with ID: {trade_id}")
        
        # Test getting positions
        positions = await db_manager.get_open_positions()
        logger.info(f"✅ Retrieved {len(positions)} open positions")
        
        # Test getting performance metrics
        performance = await db_manager.get_trading_performance(30)
        logger.info(f"✅ Performance metrics: {performance}")
        
        # Clean up
        await db_manager.close()
        logger.info("✅ Database connection test completed successfully!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database connection test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_database_connection())
    if success:
        print("\n🎉 Your Azure SQL Database is ready for the RSI Trading System!")
    else:
        print("\n❌ Please check your database configuration and try again.")