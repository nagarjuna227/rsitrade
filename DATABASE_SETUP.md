# RSI Trading System - Database Configuration Guide

## Database Options

The RSI Trading System supports multiple database backends:

### 1. SQLite (Default - Local Development)
```bash
# Environment variables
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite+aiosqlite:///rsi_trading.db
```

**Pros:**
- ✅ No setup required
- ✅ Perfect for development
- ✅ Zero dependencies
- ✅ File-based, portable

**Cons:**
- ❌ Not suitable for production scale
- ❌ No concurrent write support

### 2. Azure SQL Database (Production)
```bash
# Environment variables
DATABASE_TYPE=sqlserver
DATABASE_URL="Server=tcp:dealhuntsqlserver.database.windows.net,1433;Initial Catalog=dealhuntsql;User ID=dealhuntdb;Password=<your_password>;Encrypt=true;TrustServerCertificate=false;Connection Timeout=30;"
```

**Pros:**
- ✅ Enterprise-grade
- ✅ High availability
- ✅ Azure integration
- ✅ Automatic backups

**Cons:**
- ❌ Requires Azure subscription
- ❌ Network dependency
- ❌ Additional cost

### 3. PostgreSQL (Alternative)
```bash
# Environment variables
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql+asyncpg://username:password@localhost/rsi_trading
```

## Docker Configuration

The current Dockerfile is optimized for Azure SQL Database using pymssql driver.

### For SQLite (Docker):
No additional dependencies needed - SQLite support is built into Python.

### For Azure SQL Database (Docker):
Current configuration with pymssql driver (already implemented):
```dockerfile
# Install SQL Server dependencies
RUN apt-get update && apt-get install -y \
    freetds-dev \
    && rm -rf /var/lib/apt/lists/*
```

### For PostgreSQL (Docker):
Add to Dockerfile:
```dockerfile
# Install PostgreSQL dependencies
RUN apt-get update && apt-get install -y \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*
```

## Database Schema

The database automatically creates these tables:
- `trades` - Completed trades with P&L
- `positions` - Current open positions
- `signals` - RSI signals generated
- `backtest_results` - Historical backtest results

## Azure SQL Database Setup

If you want to use Azure SQL Database:

1. **Check Firewall Rules:**
   ```bash
   az sql server firewall-rule list --resource-group <your-rg> --server dealhuntsqlserver
   ```

2. **Add Your IP:**
   ```bash
   az sql server firewall-rule create \
     --resource-group <your-rg> \
     --server dealhuntsqlserver \
     --name AllowMyIP \
     --start-ip-address <your-ip> \
     --end-ip-address <your-ip>
   ```

3. **Test Connection:**
   ```bash
   python test_sql_simple.py
   ```

## Current Status

- ✅ SQLite: Fully working
- ⚠️ Azure SQL Database: Needs firewall configuration
- ✅ Database Manager: Supports all backends
- ✅ Docker: Ready for deployment

## Recommendation

**For Development:** Use SQLite (default)
**For Production:** Use Azure SQL Database with proper firewall setup