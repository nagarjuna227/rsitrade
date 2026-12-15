"""
Simple Database Connection Test for Azure SQL Database
Tests basic connectivity without async operations
"""

import os
import sys
from pathlib import Path
import urllib.parse

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_sql_connection():
    """Test SQL Server connection using pymssql."""
    print("🧪 Testing Azure SQL Database connection...")
    
    try:
        import pymssql
        
        # Connection parameters from your connection string
        server = "dealhuntsqlserver.database.windows.net"
        database = "dealhuntsql"
        username = "dealhuntdb"
        password = "<your-password>"
        
        print(f"📡 Connecting to: {server}")
        print(f"📊 Database: {database}")
        print(f"👤 User: {username}")
        
        # Test connection
        conn = pymssql.connect(
            server=server,
            user=username,
            password=password,
            database=database,
            timeout=30,
            login_timeout=30,
            charset='UTF-8'
        )
        
        print("✅ Connection established successfully!")
        
        # Test a simple query
        cursor = conn.cursor()
        cursor.execute("SELECT @@VERSION as version")
        version = cursor.fetchone()
        print(f"✅ SQL Server Version: {version[0][:100]}...")
        
        # Test table creation
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='test_connection' AND xtype='U')
            CREATE TABLE test_connection (
                id INT IDENTITY(1,1) PRIMARY KEY,
                test_message NVARCHAR(100),
                created_at DATETIME2 DEFAULT GETUTCDATE()
            )
        """)
        
        # Insert test data
        cursor.execute("""
            INSERT INTO test_connection (test_message) 
            VALUES ('RSI Trading System Test Connection')
        """)
        
        # Read test data
        cursor.execute("SELECT COUNT(*) FROM test_connection")
        count = cursor.fetchone()
        print(f"✅ Test table operations successful. Records: {count[0]}")
        
        # Clean up test table
        cursor.execute("DROP TABLE test_connection")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("✅ Database connection test completed successfully!")
        print("\n🎉 Your Azure SQL Database is ready for the RSI Trading System!")
        return True
        
    except ImportError:
        print("❌ pymssql not installed. Install with: pip install pymssql")
        return False
    except Exception as e:
        print(f"❌ Database connection test failed: {e}")
        print("\nTroubleshooting tips:")
        print("1. Check if your Azure SQL Database allows connections")
        print("2. Verify firewall rules allow your IP")
        print("3. Confirm username and password are correct")
        print("4. Ensure database name is correct")
        return False

if __name__ == "__main__":
    success = test_sql_connection()
    sys.exit(0 if success else 1)