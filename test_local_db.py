#!/usr/bin/env python3
"""
Test script for local SQLite database connectivity.
This allows development and testing without Azure SQL Database.
"""

import os
import asyncio
import sqlite3
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Test SQLite database setup
DATABASE_PATH = "rsi_trading.db"

async def test_sqlite_connection():
    """Test SQLite database connection with async SQLAlchemy."""
    print("🧪 Testing SQLite database connection...")
    
    try:
        # Create async SQLite engine
        database_url = f"sqlite+aiosqlite:///{DATABASE_PATH}"
        print(f"📁 Database path: {os.path.abspath(DATABASE_PATH)}")
        
        engine = create_async_engine(
            database_url,
            echo=True,  # Show SQL queries
            future=True
        )
        
        # Create session factory
        async_session_factory = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        
        # Test connection
        async with async_session_factory() as session:
            result = await session.execute(text("SELECT 1 as test_value"))
            row = result.fetchone()
            print(f"✅ Connection successful! Test query result: {row[0]}")
        
        # Create basic schema for testing
        await create_basic_schema(engine)
        
        print("✅ SQLite database is ready for development!")
        return True
        
    except Exception as e:
        print(f"❌ SQLite connection test failed: {e}")
        return False
    finally:
        if 'engine' in locals():
            await engine.dispose()

async def create_basic_schema(engine):
    """Create basic tables for testing."""
    table_definitions = [
        """CREATE TABLE IF NOT EXISTS trades (
            id TEXT PRIMARY KEY,
            symbol TEXT NOT NULL,
            signal_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            entry_price DECIMAL(12, 4) NOT NULL,
            exit_price DECIMAL(12, 4),
            entry_time DATETIME NOT NULL,
            exit_time DATETIME,
            entry_rsi DECIMAL(6, 2) NOT NULL,
            exit_rsi DECIMAL(6, 2),
            pnl DECIMAL(15, 4),
            pnl_pct DECIMAL(8, 4),
            stop_loss DECIMAL(12, 4),
            take_profit DECIMAL(12, 4),
            exit_reason TEXT,
            sector TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS positions (
            id TEXT PRIMARY KEY,
            symbol TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            avg_price DECIMAL(12, 4) NOT NULL,
            current_price DECIMAL(12, 4),
            unrealized_pnl DECIMAL(15, 4),
            position_type TEXT NOT NULL,
            entry_time DATETIME NOT NULL,
            sector TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS signals (
            id TEXT PRIMARY KEY,
            symbol TEXT NOT NULL,
            signal_type TEXT NOT NULL,
            rsi_value DECIMAL(6, 2) NOT NULL,
            price DECIMAL(12, 4) NOT NULL,
            timestamp DATETIME NOT NULL,
            is_executed BOOLEAN DEFAULT FALSE,
            execution_time DATETIME,
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )"""
    ]
    
    async with engine.begin() as conn:
        for table_sql in table_definitions:
            await conn.execute(text(table_sql))
    
    print("📊 Basic database schema created")

def test_sync_sqlite():
    """Test synchronous SQLite connection."""
    print("🔄 Testing synchronous SQLite connection...")
    
    try:
        # Create database file if it doesn't exist
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        print(f"✅ Sync connection successful! Test result: {result[0]}")
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Sync SQLite test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 RSI Trading System - Local Database Test")
    print("=" * 60)
    
    # Test sync first
    sync_success = test_sync_sqlite()
    
    if sync_success:
        # Test async
        asyncio.run(test_sqlite_connection())
    
    print("\n💡 To use SQLite for development:")
    print("   Set DATABASE_TYPE=sqlite in your environment")
    print("   Set DATABASE_URL=sqlite+aiosqlite:///rsi_trading.db")