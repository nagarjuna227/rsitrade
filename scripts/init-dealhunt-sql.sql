-- Initialize RSI Trading System tables in your existing Azure SQL Database
-- Database: dealhuntsql
-- Server: dealhuntsqlserver.database.windows.net

-- Use your database
USE dealhuntsql;
GO

-- Check if tables exist, create if they don't
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='trades' AND xtype='U')
BEGIN
    -- Trades table to store all executed trades
    CREATE TABLE trades (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        symbol NVARCHAR(20) NOT NULL,
        signal_type NVARCHAR(10) NOT NULL CHECK (signal_type IN ('BUY', 'SELL')),
        quantity INT NOT NULL,
        entry_price DECIMAL(12,4) NOT NULL,
        exit_price DECIMAL(12,4) NULL,
        entry_time DATETIME2 NOT NULL,
        exit_time DATETIME2 NULL,
        entry_rsi DECIMAL(6,2) NOT NULL,
        exit_rsi DECIMAL(6,2) NULL,
        pnl DECIMAL(15,4) NULL,
        pnl_pct DECIMAL(8,4) NULL,
        stop_loss DECIMAL(12,4) NULL,
        take_profit DECIMAL(12,4) NULL,
        exit_reason NVARCHAR(50) NULL,
        sector NVARCHAR(50) NULL,
        created_at DATETIME2 DEFAULT GETUTCDATE(),
        updated_at DATETIME2 DEFAULT GETUTCDATE()
    );
    
    PRINT 'Created trades table';
END
ELSE
BEGIN
    PRINT 'trades table already exists';
END
GO

IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='positions' AND xtype='U')
BEGIN
    -- Positions table to track current open positions
    CREATE TABLE positions (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        symbol NVARCHAR(20) NOT NULL UNIQUE,
        quantity INT NOT NULL,
        entry_price DECIMAL(12,4) NOT NULL,
        current_price DECIMAL(12,4) NOT NULL,
        entry_time DATETIME2 NOT NULL,
        entry_rsi DECIMAL(6,2) NOT NULL,
        stop_loss DECIMAL(12,4) NOT NULL,
        take_profit DECIMAL(12,4) NOT NULL,
        unrealized_pnl DECIMAL(15,4) DEFAULT 0,
        unrealized_pnl_pct DECIMAL(8,4) DEFAULT 0,
        sector NVARCHAR(50) NULL,
        created_at DATETIME2 DEFAULT GETUTCDATE(),
        updated_at DATETIME2 DEFAULT GETUTCDATE()
    );
    
    PRINT 'Created positions table';
END
ELSE
BEGIN
    PRINT 'positions table already exists';
END
GO

IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='signals' AND xtype='U')
BEGIN
    -- Signals table to log all generated signals
    CREATE TABLE signals (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        symbol NVARCHAR(20) NOT NULL,
        signal_type NVARCHAR(10) NOT NULL CHECK (signal_type IN ('BUY', 'SELL')),
        signal_time DATETIME2 NOT NULL,
        price DECIMAL(12,4) NOT NULL,
        rsi_value DECIMAL(6,2) NOT NULL,
        executed BIT DEFAULT 0,
        execution_time DATETIME2 NULL,
        execution_price DECIMAL(12,4) NULL,
        rejection_reason NVARCHAR(100) NULL,
        created_at DATETIME2 DEFAULT GETUTCDATE()
    );
    
    PRINT 'Created signals table';
END
ELSE
BEGIN
    PRINT 'signals table already exists';
END
GO

IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='backtest_results' AND xtype='U')
BEGIN
    -- Backtest results table
    CREATE TABLE backtest_results (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        test_name NVARCHAR(100) NOT NULL,
        symbols NVARCHAR(500) NOT NULL, -- JSON array of symbols
        start_date DATE NOT NULL,
        end_date DATE NOT NULL,
        initial_capital DECIMAL(15,4) NOT NULL,
        final_value DECIMAL(15,4) NOT NULL,
        total_return DECIMAL(8,4) NOT NULL,
        annualized_return DECIMAL(8,4) NOT NULL,
        sharpe_ratio DECIMAL(6,3) NOT NULL,
        max_drawdown DECIMAL(8,4) NOT NULL,
        total_trades INT NOT NULL,
        win_rate DECIMAL(6,3) NOT NULL,
        profit_factor DECIMAL(6,3) NOT NULL,
        rsi_period INT NOT NULL,
        oversold_level INT NOT NULL,
        overbought_level INT NOT NULL,
        test_config NVARCHAR(MAX) NULL, -- JSON configuration
        created_at DATETIME2 DEFAULT GETUTCDATE()
    );
    
    PRINT 'Created backtest_results table';
END
ELSE
BEGIN
    PRINT 'backtest_results table already exists';
END
GO

-- Create performance indexes
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_trades_symbol_entry_time')
BEGIN
    CREATE NONCLUSTERED INDEX IX_trades_symbol_entry_time ON trades (symbol, entry_time DESC);
    PRINT 'Created index IX_trades_symbol_entry_time';
END

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_trades_entry_time')
BEGIN
    CREATE NONCLUSTERED INDEX IX_trades_entry_time ON trades (entry_time DESC);
    PRINT 'Created index IX_trades_entry_time';
END

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_signals_symbol_time')
BEGIN
    CREATE NONCLUSTERED INDEX IX_signals_symbol_time ON signals (symbol, signal_time DESC);
    PRINT 'Created index IX_signals_symbol_time';
END

-- Create triggers for updated_at timestamps
IF NOT EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_trades_updated_at')
BEGIN
    EXEC('
    CREATE TRIGGER trg_trades_updated_at ON trades
    AFTER UPDATE AS
    BEGIN
        UPDATE trades 
        SET updated_at = GETUTCDATE()
        FROM trades t
        INNER JOIN inserted i ON t.id = i.id;
    END');
    
    PRINT 'Created trigger trg_trades_updated_at';
END

IF NOT EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_positions_updated_at')
BEGIN
    EXEC('
    CREATE TRIGGER trg_positions_updated_at ON positions
    AFTER UPDATE AS
    BEGIN
        UPDATE positions 
        SET updated_at = GETUTCDATE()
        FROM positions p
        INNER JOIN inserted i ON p.id = i.id;
    END');
    
    PRINT 'Created trigger trg_positions_updated_at';
END

-- Create useful views
IF NOT EXISTS (SELECT * FROM sys.views WHERE name = 'vw_trading_summary')
BEGIN
    EXEC('
    CREATE VIEW vw_trading_summary AS
    SELECT 
        COUNT(*) as total_trades,
        SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winning_trades,
        SUM(CASE WHEN pnl <= 0 THEN 1 ELSE 0 END) as losing_trades,
        CASE WHEN COUNT(*) > 0 THEN 
            (SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) * 100.0) / COUNT(*) 
        ELSE 0 END as win_rate,
        SUM(pnl) as total_pnl,
        AVG(pnl) as avg_pnl,
        MAX(pnl) as best_trade,
        MIN(pnl) as worst_trade
    FROM trades 
    WHERE pnl IS NOT NULL;
    ');
    
    PRINT 'Created view vw_trading_summary';
END

-- Insert some sample data for testing (optional)
IF NOT EXISTS (SELECT * FROM trades)
BEGIN
    INSERT INTO trades (symbol, signal_type, quantity, entry_price, entry_time, entry_rsi, stop_loss, take_profit, sector)
    VALUES 
        ('RELIANCE', 'BUY', 100, 2450.50, GETUTCDATE(), 28.5, 2400.00, 2500.00, 'Energy'),
        ('TCS', 'BUY', 50, 3200.75, GETUTCDATE(), 31.2, 3150.00, 3300.00, 'IT');
    
    PRINT 'Inserted sample trading data';
END

PRINT '';
PRINT '🎉 RSI Trading System database schema initialized successfully!';
PRINT '';
PRINT '📊 Database: dealhuntsql';
PRINT '🖥️  Server: dealhuntsqlserver.database.windows.net';
PRINT '📋 Tables created: trades, positions, signals, backtest_results';
PRINT '⚡ Indexes and triggers configured for optimal performance';
PRINT '';
PRINT 'Your RSI trading system is now ready to use Azure SQL Database!';

-- Show table information
SELECT 
    TABLE_NAME,
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = t.TABLE_NAME) as COLUMN_COUNT
FROM INFORMATION_SCHEMA.TABLES t
WHERE TABLE_NAME IN ('trades', 'positions', 'signals', 'backtest_results')
ORDER BY TABLE_NAME;