-- RSI Trading System Database Initialization Script
-- Creates necessary tables and indexes for the trading system

-- Enable UUID extension for unique identifiers
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create schema for trading system
CREATE SCHEMA IF NOT EXISTS trading;

-- Trades table to store all executed trades
CREATE TABLE IF NOT EXISTS trading.trades (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,
    signal_type VARCHAR(10) NOT NULL CHECK (signal_type IN ('BUY', 'SELL')),
    quantity INTEGER NOT NULL,
    entry_price DECIMAL(12,4) NOT NULL,
    exit_price DECIMAL(12,4),
    entry_time TIMESTAMP WITH TIME ZONE NOT NULL,
    exit_time TIMESTAMP WITH TIME ZONE,
    entry_rsi DECIMAL(6,2) NOT NULL,
    exit_rsi DECIMAL(6,2),
    pnl DECIMAL(15,4),
    pnl_pct DECIMAL(8,4),
    stop_loss DECIMAL(12,4),
    take_profit DECIMAL(12,4),
    exit_reason VARCHAR(50),
    sector VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Positions table to track current open positions
CREATE TABLE IF NOT EXISTS trading.positions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL UNIQUE,
    quantity INTEGER NOT NULL,
    entry_price DECIMAL(12,4) NOT NULL,
    current_price DECIMAL(12,4) NOT NULL,
    entry_time TIMESTAMP WITH TIME ZONE NOT NULL,
    entry_rsi DECIMAL(6,2) NOT NULL,
    stop_loss DECIMAL(12,4) NOT NULL,
    take_profit DECIMAL(12,4) NOT NULL,
    unrealized_pnl DECIMAL(15,4) DEFAULT 0,
    unrealized_pnl_pct DECIMAL(8,4) DEFAULT 0,
    sector VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Market data table for historical price data
CREATE TABLE IF NOT EXISTS trading.market_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,
    date DATE NOT NULL,
    open_price DECIMAL(12,4) NOT NULL,
    high_price DECIMAL(12,4) NOT NULL,
    low_price DECIMAL(12,4) NOT NULL,
    close_price DECIMAL(12,4) NOT NULL,
    volume BIGINT NOT NULL,
    rsi_14 DECIMAL(6,2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, date)
);

-- Portfolio performance tracking
CREATE TABLE IF NOT EXISTS trading.portfolio_performance (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    date DATE NOT NULL UNIQUE,
    portfolio_value DECIMAL(15,4) NOT NULL,
    cash_balance DECIMAL(15,4) NOT NULL,
    positions_value DECIMAL(15,4) NOT NULL,
    daily_return DECIMAL(8,4) DEFAULT 0,
    cumulative_return DECIMAL(8,4) DEFAULT 0,
    drawdown DECIMAL(8,4) DEFAULT 0,
    number_of_trades INTEGER DEFAULT 0,
    winning_trades INTEGER DEFAULT 0,
    losing_trades INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- RSI signals table for backtesting analysis
CREATE TABLE IF NOT EXISTS trading.rsi_signals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,
    date DATE NOT NULL,
    signal_type VARCHAR(10) CHECK (signal_type IN ('BUY', 'SELL', 'HOLD')),
    rsi_value DECIMAL(6,2) NOT NULL,
    price DECIMAL(12,4) NOT NULL,
    volume BIGINT,
    sector VARCHAR(50),
    confidence_score DECIMAL(5,4) DEFAULT 0.5,
    executed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- System configuration table
CREATE TABLE IF NOT EXISTS trading.system_config (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    config_key VARCHAR(100) NOT NULL UNIQUE,
    config_value TEXT NOT NULL,
    description TEXT,
    updated_by VARCHAR(100) DEFAULT 'system',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Audit log for tracking system events
CREATE TABLE IF NOT EXISTS trading.audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_type VARCHAR(50) NOT NULL,
    event_description TEXT NOT NULL,
    user_id VARCHAR(100) DEFAULT 'system',
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance optimization
CREATE INDEX IF NOT EXISTS idx_trades_symbol_date ON trading.trades(symbol, entry_time);
CREATE INDEX IF NOT EXISTS idx_trades_signal_type ON trading.trades(signal_type);
CREATE INDEX IF NOT EXISTS idx_trades_pnl ON trading.trades(pnl);
CREATE INDEX IF NOT EXISTS idx_trades_entry_time ON trading.trades(entry_time);

CREATE INDEX IF NOT EXISTS idx_positions_symbol ON trading.positions(symbol);
CREATE INDEX IF NOT EXISTS idx_positions_entry_time ON trading.positions(entry_time);

CREATE INDEX IF NOT EXISTS idx_market_data_symbol_date ON trading.market_data(symbol, date);
CREATE INDEX IF NOT EXISTS idx_market_data_date ON trading.market_data(date);
CREATE INDEX IF NOT EXISTS idx_market_data_rsi ON trading.market_data(rsi_14);

CREATE INDEX IF NOT EXISTS idx_portfolio_performance_date ON trading.portfolio_performance(date);

CREATE INDEX IF NOT EXISTS idx_rsi_signals_symbol_date ON trading.rsi_signals(symbol, date);
CREATE INDEX IF NOT EXISTS idx_rsi_signals_type ON trading.rsi_signals(signal_type);
CREATE INDEX IF NOT EXISTS idx_rsi_signals_executed ON trading.rsi_signals(executed);

CREATE INDEX IF NOT EXISTS idx_audit_log_event_type ON trading.audit_log(event_type);
CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON trading.audit_log(created_at);

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION trading.update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply updated_at triggers to relevant tables
DROP TRIGGER IF EXISTS update_trades_updated_at ON trading.trades;
CREATE TRIGGER update_trades_updated_at
    BEFORE UPDATE ON trading.trades
    FOR EACH ROW
    EXECUTE FUNCTION trading.update_updated_at_column();

DROP TRIGGER IF EXISTS update_positions_updated_at ON trading.positions;
CREATE TRIGGER update_positions_updated_at
    BEFORE UPDATE ON trading.positions
    FOR EACH ROW
    EXECUTE FUNCTION trading.update_updated_at_column();

DROP TRIGGER IF EXISTS update_system_config_updated_at ON trading.system_config;
CREATE TRIGGER update_system_config_updated_at
    BEFORE UPDATE ON trading.system_config
    FOR EACH ROW
    EXECUTE FUNCTION trading.update_updated_at_column();

-- Insert initial system configuration
INSERT INTO trading.system_config (config_key, config_value, description) VALUES
('trading_enabled', 'false', 'Enable/disable automated trading'),
('rsi_period', '14', 'RSI calculation period'),
('rsi_buy_threshold', '30', 'RSI threshold for buy signals'),
('rsi_sell_threshold', '70', 'RSI threshold for sell signals'),
('risk_per_trade', '0.01', 'Maximum risk per trade as percentage of portfolio'),
('max_positions', '10', 'Maximum number of concurrent positions'),
('stop_loss_pct', '0.02', 'Stop loss percentage'),
('take_profit_pct', '0.04', 'Take profit percentage'),
('initial_capital', '100000', 'Initial trading capital in rupees')
ON CONFLICT (config_key) DO NOTHING;

-- Create view for trade performance analysis
CREATE OR REPLACE VIEW trading.trade_performance_summary AS
SELECT 
    DATE_TRUNC('month', entry_time) as month,
    COUNT(*) as total_trades,
    COUNT(*) FILTER (WHERE pnl > 0) as winning_trades,
    COUNT(*) FILTER (WHERE pnl < 0) as losing_trades,
    ROUND(AVG(CASE WHEN pnl > 0 THEN pnl END), 2) as avg_win,
    ROUND(AVG(CASE WHEN pnl < 0 THEN pnl END), 2) as avg_loss,
    ROUND(SUM(pnl), 2) as total_pnl,
    ROUND(AVG(pnl_pct) * 100, 2) as avg_return_pct,
    ROUND((COUNT(*) FILTER (WHERE pnl > 0)::float / COUNT(*)) * 100, 2) as win_rate
FROM trading.trades 
WHERE exit_time IS NOT NULL
GROUP BY DATE_TRUNC('month', entry_time)
ORDER BY month DESC;

-- Create view for RSI signal analysis
CREATE OR REPLACE VIEW trading.rsi_signal_analysis AS
SELECT 
    symbol,
    sector,
    COUNT(*) as total_signals,
    COUNT(*) FILTER (WHERE signal_type = 'BUY') as buy_signals,
    COUNT(*) FILTER (WHERE signal_type = 'SELL') as sell_signals,
    AVG(rsi_value) as avg_rsi,
    AVG(CASE WHEN signal_type = 'BUY' THEN rsi_value END) as avg_buy_rsi,
    AVG(CASE WHEN signal_type = 'SELL' THEN rsi_value END) as avg_sell_rsi,
    COUNT(*) FILTER (WHERE executed = true) as executed_signals,
    ROUND((COUNT(*) FILTER (WHERE executed = true)::float / COUNT(*)) * 100, 2) as execution_rate
FROM trading.rsi_signals
GROUP BY symbol, sector
ORDER BY total_signals DESC;

-- Grant permissions (adjust as needed for your security requirements)
GRANT USAGE ON SCHEMA trading TO PUBLIC;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA trading TO PUBLIC;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA trading TO PUBLIC;

-- Log initialization completion
INSERT INTO trading.audit_log (event_type, event_description, metadata) 
VALUES ('DATABASE_INIT', 'RSI Trading System database initialized successfully', 
        '{"tables_created": ["trades", "positions", "market_data", "portfolio_performance", "rsi_signals", "system_config", "audit_log"], "version": "1.0.0"}'::jsonb);

-- Display initialization summary
DO $$
BEGIN
    RAISE NOTICE 'RSI Trading System Database Initialization Complete!';
    RAISE NOTICE 'Schema: trading';
    RAISE NOTICE 'Tables: 7 tables created with indexes and triggers';
    RAISE NOTICE 'Views: 2 analysis views created';
    RAISE NOTICE 'Ready for production deployment';
END $$;