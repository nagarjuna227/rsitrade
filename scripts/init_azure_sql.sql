-- RSI Trading System - Azure SQL Database Schema
-- Optimized for financial trading data with proper indexing

-- Enable row-level security and auditing
-- These features are excellent for trading systems

-- Create tables for trading system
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

-- Market data cache table (for historical data)
CREATE TABLE market_data (
    id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    symbol NVARCHAR(20) NOT NULL,
    trading_date DATE NOT NULL,
    open_price DECIMAL(12,4) NOT NULL,
    high_price DECIMAL(12,4) NOT NULL,
    low_price DECIMAL(12,4) NOT NULL,
    close_price DECIMAL(12,4) NOT NULL,
    volume BIGINT NOT NULL,
    rsi_value DECIMAL(6,2) NULL,
    created_at DATETIME2 DEFAULT GETUTCDATE(),
    CONSTRAINT UK_market_data_symbol_date UNIQUE (symbol, trading_date)
);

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

-- Performance indexes for trading queries
CREATE NONCLUSTERED INDEX IX_trades_symbol_entry_time ON trades (symbol, entry_time DESC);
CREATE NONCLUSTERED INDEX IX_trades_entry_time ON trades (entry_time DESC);
CREATE NONCLUSTERED INDEX IX_trades_pnl ON trades (pnl DESC) WHERE pnl IS NOT NULL;
CREATE NONCLUSTERED INDEX IX_positions_symbol ON positions (symbol);
CREATE NONCLUSTERED INDEX IX_market_data_symbol_date ON market_data (symbol, trading_date DESC);
CREATE NONCLUSTERED INDEX IX_signals_symbol_time ON signals (symbol, signal_time DESC);
CREATE NONCLUSTERED INDEX IX_signals_executed ON signals (executed, signal_time DESC);

-- Triggers for updated_at timestamps
CREATE TRIGGER trg_trades_updated_at ON trades
AFTER UPDATE AS
BEGIN
    UPDATE trades 
    SET updated_at = GETUTCDATE()
    FROM trades t
    INNER JOIN inserted i ON t.id = i.id;
END;

CREATE TRIGGER trg_positions_updated_at ON positions
AFTER UPDATE AS
BEGIN
    UPDATE positions 
    SET updated_at = GETUTCDATE()
    FROM positions p
    INNER JOIN inserted i ON p.id = i.id;
END;

-- Views for common trading queries
CREATE VIEW vw_open_positions AS
SELECT 
    p.*,
    (p.current_price - p.entry_price) * p.quantity AS unrealized_pnl_calculated,
    ((p.current_price - p.entry_price) / p.entry_price) * 100 AS unrealized_pnl_pct_calculated
FROM positions p;

CREATE VIEW vw_daily_pnl AS
SELECT 
    CAST(entry_time AS DATE) as trading_date,
    COUNT(*) as total_trades,
    SUM(pnl) as daily_pnl,
    AVG(pnl) as avg_trade_pnl,
    COUNT(CASE WHEN pnl > 0 THEN 1 END) as winning_trades,
    COUNT(CASE WHEN pnl <= 0 THEN 1 END) as losing_trades
FROM trades 
WHERE pnl IS NOT NULL
GROUP BY CAST(entry_time AS DATE);

CREATE VIEW vw_symbol_performance AS
SELECT 
    symbol,
    COUNT(*) as total_trades,
    SUM(pnl) as total_pnl,
    AVG(pnl) as avg_pnl,
    COUNT(CASE WHEN pnl > 0 THEN 1 END) as winning_trades,
    (COUNT(CASE WHEN pnl > 0 THEN 1 END) * 100.0) / COUNT(*) as win_rate,
    MAX(pnl) as best_trade,
    MIN(pnl) as worst_trade
FROM trades 
WHERE pnl IS NOT NULL
GROUP BY symbol;

-- Stored procedures for common operations
CREATE PROCEDURE sp_get_portfolio_summary
AS
BEGIN
    SELECT 
        COUNT(*) as total_positions,
        SUM(quantity * current_price) as total_value,
        SUM(unrealized_pnl) as total_unrealized_pnl,
        AVG(unrealized_pnl_pct) as avg_unrealized_pnl_pct,
        MIN(entry_time) as oldest_position,
        MAX(entry_time) as newest_position
    FROM positions;
END;

CREATE PROCEDURE sp_get_trading_performance
    @start_date DATE = NULL,
    @end_date DATE = NULL
AS
BEGIN
    IF @start_date IS NULL SET @start_date = DATEADD(YEAR, -1, GETDATE());
    IF @end_date IS NULL SET @end_date = GETDATE();
    
    SELECT 
        COUNT(*) as total_trades,
        SUM(pnl) as total_pnl,
        AVG(pnl) as avg_pnl,
        STDEV(pnl) as pnl_std_dev,
        COUNT(CASE WHEN pnl > 0 THEN 1 END) as winning_trades,
        COUNT(CASE WHEN pnl <= 0 THEN 1 END) as losing_trades,
        (COUNT(CASE WHEN pnl > 0 THEN 1 END) * 100.0) / COUNT(*) as win_rate,
        MAX(pnl) as best_trade,
        MIN(pnl) as worst_trade,
        AVG(CASE WHEN pnl > 0 THEN pnl END) as avg_win,
        AVG(CASE WHEN pnl <= 0 THEN pnl END) as avg_loss
    FROM trades 
    WHERE pnl IS NOT NULL 
    AND entry_time BETWEEN @start_date AND @end_date;
END;