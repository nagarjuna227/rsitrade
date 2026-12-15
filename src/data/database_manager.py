"""
Database Manager for RSI Trading System

Handles database connections and operations for the RSI Trading System.
Supports Azure SQL Database, PostgreSQL, and SQLite for flexibility.
"""

import os
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import pandas as pd
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, String, Integer, DateTime, Boolean, Text, UniqueConstraint
from sqlalchemy.sql.sqltypes import Numeric

from ..utils.config_manager import ConfigManager
from ..utils.logger import get_logger

Base = declarative_base()

class Trade(Base):
    """Trade model for SQL Server."""
    __tablename__ = 'trades'
    
    id = Column(String(36), primary_key=True)
    symbol = Column(String(20), nullable=False)
    signal_type = Column(String(10), nullable=False)
    quantity = Column(Integer, nullable=False)
    entry_price = Column(Numeric(12, 4), nullable=False)
    exit_price = Column(Numeric(12, 4))
    entry_time = Column(DateTime, nullable=False)
    exit_time = Column(DateTime)
    entry_rsi = Column(Numeric(6, 2), nullable=False)
    exit_rsi = Column(Numeric(6, 2))
    pnl = Column(Numeric(15, 4))
    pnl_pct = Column(Numeric(8, 4))
    stop_loss = Column(Numeric(12, 4))
    take_profit = Column(Numeric(12, 4))
    exit_reason = Column(String(50))
    sector = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Position(Base):
    """Position model for SQL Server."""
    __tablename__ = 'positions'
    
    id = Column(String(36), primary_key=True)
    symbol = Column(String(20), nullable=False, unique=True)
    quantity = Column(Integer, nullable=False)
    entry_price = Column(Numeric(12, 4), nullable=False)
    current_price = Column(Numeric(12, 4), nullable=False)
    entry_time = Column(DateTime, nullable=False)
    entry_rsi = Column(Numeric(6, 2), nullable=False)
    stop_loss = Column(Numeric(12, 4), nullable=False)
    take_profit = Column(Numeric(12, 4), nullable=False)
    unrealized_pnl = Column(Numeric(15, 4), default=0)
    unrealized_pnl_pct = Column(Numeric(8, 4), default=0)
    sector = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Signal(Base):
    """Signal model for SQL Server."""
    __tablename__ = 'signals'
    
    id = Column(String(36), primary_key=True)
    symbol = Column(String(20), nullable=False)
    signal_type = Column(String(10), nullable=False)
    signal_time = Column(DateTime, nullable=False)
    price = Column(Numeric(12, 4), nullable=False)
    rsi_value = Column(Numeric(6, 2), nullable=False)
    executed = Column(Boolean, default=False)
    execution_time = Column(DateTime)
    execution_price = Column(Numeric(12, 4))
    rejection_reason = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

class BacktestResult(Base):
    """Backtest result model for SQL Server."""
    __tablename__ = 'backtest_results'
    
    id = Column(String(36), primary_key=True)
    test_name = Column(String(100), nullable=False)
    symbols = Column(String(500), nullable=False)  # JSON array
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    initial_capital = Column(Numeric(15, 4), nullable=False)
    final_value = Column(Numeric(15, 4), nullable=False)
    total_return = Column(Numeric(8, 4), nullable=False)
    annualized_return = Column(Numeric(8, 4), nullable=False)
    sharpe_ratio = Column(Numeric(6, 3), nullable=False)
    max_drawdown = Column(Numeric(8, 4), nullable=False)
    total_trades = Column(Integer, nullable=False)
    win_rate = Column(Numeric(6, 3), nullable=False)
    profit_factor = Column(Numeric(6, 3), nullable=False)
    rsi_period = Column(Integer, nullable=False)
    oversold_level = Column(Integer, nullable=False)
    overbought_level = Column(Integer, nullable=False)
    test_config = Column(Text)  # JSON configuration
    created_at = Column(DateTime, default=datetime.utcnow)

class DatabaseManager:
    """
    Database manager supporting both Azure SQL Database and PostgreSQL.
    """
    
    def __init__(self, config: Optional[ConfigManager] = None):
        """Initialize database manager."""
        self.logger = get_logger(__name__)
        self.config = config or ConfigManager()
        
        # Get database configuration
        self.database_url = os.getenv('DATABASE_URL') or self.config.get('database.url')
        self.database_type = os.getenv('DATABASE_TYPE') or self.config.get('database.type', 'sqlite').lower()
        
        self.engine = None
        self.async_session_factory = None
        
        self.logger.info(f"Database manager initialized for {self.database_type}")
    
    async def initialize(self):
        """Initialize database connection."""
        try:
            if not self.database_url:
                self.logger.warning("No database URL configured, using SQLite")
                self.database_url = "sqlite+aiosqlite:///rsi_trading.db"
                self.database_type = "sqlite"
            
            # Create appropriate connection string
            if self.database_type == 'sqlserver':
                # Azure SQL Database connection using pymssql
                connection_string = self._build_sqlserver_url()
                self.engine = create_async_engine(
                    connection_string,
                    echo=False,
                    pool_pre_ping=True,
                    pool_recycle=3600,
                    # Add connection arguments for Azure SQL
                    connect_args={
                        "server_settings": {
                            "application_name": "RSI Trading System"
                        }
                    }
                )
            elif self.database_type == 'sqlite':
                # SQLite connection for local development
                self.engine = create_async_engine(
                    self.database_url,
                    echo=False,
                    future=True
                )
            else:
                # PostgreSQL connection
                self.engine = create_async_engine(
                    self.database_url,
                    echo=False,
                    pool_pre_ping=True,
                    pool_recycle=3600
                )
            
            # Create session factory
            self.async_session_factory = sessionmaker(
                self.engine, class_=AsyncSession, expire_on_commit=False
            )
            
            # Test connection
            async with self.async_session_factory() as session:
                await session.execute(sa.text("SELECT 1"))
            
            # Create tables if needed (for SQLite)
            if self.database_type == 'sqlite':
                await self._create_tables()
            
            self.logger.info("Database connection established successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise
    
    def _build_sqlserver_url(self) -> str:
        """Build SQL Server connection URL using pymssql driver."""
        # Handle different connection string formats
        if "Server=tcp:" in self.database_url:
            # Parse ADO.NET connection string format
            # Example: Server=tcp:dealhuntsqlserver.database.windows.net,1433;Initial Catalog=dealhuntsql;...
            parts = {}
            for part in self.database_url.split(';'):
                if '=' in part:
                    key, value = part.split('=', 1)
                    parts[key.strip()] = value.strip()
            
            server = parts.get('Server', '').replace('tcp:', '').replace(',1433', '')
            database = parts.get('Initial Catalog', '')
            user = parts.get('User ID', '')
            password = parts.get('Password', '')
            
            # Build SQLAlchemy URL for Azure SQL Database using pymssql
            # pymssql is much more reliable and doesn't require ODBC drivers
            return f"mssql+pymssql://{user}:{password}@{server}/{database}?charset=utf8"
        
        elif "mssql+" in self.database_url:
            # Already in SQLAlchemy format
            return self.database_url
        else:
            # Default format handling
            return self.database_url
    
    async def _create_tables(self):
        """Create tables for SQLite database."""
        try:
            async with self.engine.begin() as conn:
                # Create all tables defined in Base
                await conn.run_sync(Base.metadata.create_all)
            self.logger.info("Database tables created successfully")
        except Exception as e:
            self.logger.error(f"Failed to create database tables: {e}")
            raise
    
    async def save_trade(self, trade_data: Dict[str, Any]) -> str:
        """Save a trade to the database."""
        try:
            async with self.async_session_factory() as session:
                trade = Trade(
                    id=trade_data.get('id') or self._generate_uuid(),
                    symbol=trade_data['symbol'],
                    signal_type=trade_data['signal_type'],
                    quantity=trade_data['quantity'],
                    entry_price=trade_data['entry_price'],
                    exit_price=trade_data.get('exit_price'),
                    entry_time=trade_data['entry_time'],
                    exit_time=trade_data.get('exit_time'),
                    entry_rsi=trade_data['entry_rsi'],
                    exit_rsi=trade_data.get('exit_rsi'),
                    pnl=trade_data.get('pnl'),
                    pnl_pct=trade_data.get('pnl_pct'),
                    stop_loss=trade_data.get('stop_loss'),
                    take_profit=trade_data.get('take_profit'),
                    exit_reason=trade_data.get('exit_reason'),
                    sector=trade_data.get('sector')
                )
                
                session.add(trade)
                await session.commit()
                
                self.logger.info(f"Trade saved: {trade.symbol} {trade.signal_type}")
                return trade.id
                
        except Exception as e:
            self.logger.error(f"Failed to save trade: {e}")
            raise
    
    async def get_recent_trades(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent trades."""
        try:
            async with self.async_session_factory() as session:
                result = await session.execute(
                    sa.select(Trade)
                    .order_by(Trade.created_at.desc())
                    .limit(limit)
                )
                trades = result.scalars().all()
                
                return [
                    {
                        'id': trade.id,
                        'symbol': trade.symbol,
                        'signal_type': trade.signal_type,
                        'quantity': trade.quantity,
                        'entry_price': float(trade.entry_price),
                        'exit_price': float(trade.exit_price) if trade.exit_price else None,
                        'entry_time': trade.entry_time,
                        'exit_time': trade.exit_time,
                        'entry_rsi': float(trade.entry_rsi),
                        'exit_rsi': float(trade.exit_rsi) if trade.exit_rsi else None,
                        'pnl': float(trade.pnl) if trade.pnl else None,
                        'pnl_pct': float(trade.pnl_pct) if trade.pnl_pct else None,
                        'exit_reason': trade.exit_reason,
                        'sector': trade.sector
                    }
                    for trade in trades
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get recent trades: {e}")
            raise
    
    async def save_signal(self, signal_data: Dict[str, Any]) -> str:
        """Save a signal to the database."""
        try:
            async with self.async_session_factory() as session:
                signal = Signal(
                    id=signal_data.get('id') or self._generate_uuid(),
                    symbol=signal_data['symbol'],
                    signal_type=signal_data['signal_type'],
                    signal_time=signal_data.get('timestamp', datetime.now()),
                    price=signal_data['price'],
                    rsi_value=signal_data['rsi_value'],
                    executed=signal_data.get('is_executed', False),
                    execution_time=signal_data.get('execution_time'),
                    execution_price=signal_data.get('execution_price'),
                    rejection_reason=signal_data.get('notes')
                )
                
                session.add(signal)
                await session.commit()
                
                self.logger.info(f"Signal saved: {signal.symbol} {signal.signal_type}")
                return signal.id
                
        except Exception as e:
            self.logger.error(f"Failed to save signal: {e}")
            raise
    
    async def get_recent_signals(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent trading signals."""
        try:
            async with self.async_session_factory() as session:
                result = await session.execute(
                    sa.select(Signal)
                    .order_by(Signal.created_at.desc())
                    .limit(limit)
                )
                signals = result.scalars().all()
                
                return [
                    {
                        'id': signal.id,
                        'symbol': signal.symbol,
                        'signal_type': signal.signal_type,
                        'rsi_value': float(signal.rsi_value),
                        'price': float(signal.price),
                        'timestamp': signal.signal_time.isoformat(),
                        'executed': signal.executed,
                        'execution_time': signal.execution_time.isoformat() if signal.execution_time else None,
                        'execution_price': float(signal.execution_price) if signal.execution_price else None,
                        'notes': signal.rejection_reason
                    }
                    for signal in signals
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get recent signals: {e}")
            return []
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get basic performance metrics."""
        try:
            async with self.async_session_factory() as session:
                # Get total trades
                total_trades_result = await session.execute(
                    sa.select(sa.func.count(Trade.id))
                )
                total_trades = total_trades_result.scalar() or 0
                
                # Get profitable trades
                profitable_trades_result = await session.execute(
                    sa.select(sa.func.count(Trade.id))
                    .where(Trade.pnl > 0)
                )
                profitable_trades = profitable_trades_result.scalar() or 0
                
                # Get total PnL
                total_pnl_result = await session.execute(
                    sa.select(sa.func.sum(Trade.pnl))
                )
                total_pnl = total_pnl_result.scalar() or 0
                
                win_rate = (profitable_trades / total_trades * 100) if total_trades > 0 else 0
                
                return {
                    'total_trades': total_trades,
                    'profitable_trades': profitable_trades,
                    'win_rate': round(win_rate, 2),
                    'total_pnl': float(total_pnl)
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get performance metrics: {e}")
            return {
                'total_trades': 0,
                'profitable_trades': 0,
                'win_rate': 0,
                'total_pnl': 0
            }
    
    async def get_open_positions(self) -> List[Dict[str, Any]]:
        """Get all open positions."""
        try:
            async with self.async_session_factory() as session:
                result = await session.execute(sa.select(Position))
                positions = result.scalars().all()
                
                return [
                    {
                        'id': pos.id,
                        'symbol': pos.symbol,
                        'quantity': pos.quantity,
                        'entry_price': float(pos.entry_price),
                        'current_price': float(pos.current_price),
                        'entry_time': pos.entry_time,
                        'entry_rsi': float(pos.entry_rsi),
                        'stop_loss': float(pos.stop_loss),
                        'take_profit': float(pos.take_profit),
                        'unrealized_pnl': float(pos.unrealized_pnl),
                        'unrealized_pnl_pct': float(pos.unrealized_pnl_pct),
                        'sector': pos.sector
                    }
                    for pos in positions
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get positions: {e}")
            return []
    
    async def get_trading_performance(self, days: int = 30) -> Dict[str, Any]:
        """Get trading performance metrics."""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            async with self.async_session_factory() as session:
                # Get completed trades
                result = await session.execute(
                    sa.select(Trade).where(
                        Trade.entry_time >= start_date,
                        Trade.pnl.isnot(None)
                    )
                )
                trades = result.scalars().all()
                
                if not trades:
                    return {
                        'total_trades': 0,
                        'total_pnl': 0,
                        'win_rate': 0,
                        'avg_pnl': 0,
                        'best_trade': 0,
                        'worst_trade': 0
                    }
                
                total_trades = len(trades)
                total_pnl = sum(float(trade.pnl) for trade in trades)
                winning_trades = sum(1 for trade in trades if trade.pnl > 0)
                win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
                
                pnl_values = [float(trade.pnl) for trade in trades]
                avg_pnl = total_pnl / total_trades if total_trades > 0 else 0
                best_trade = max(pnl_values) if pnl_values else 0
                worst_trade = min(pnl_values) if pnl_values else 0
                
                return {
                    'total_trades': total_trades,
                    'total_pnl': total_pnl,
                    'win_rate': win_rate,
                    'avg_pnl': avg_pnl,
                    'best_trade': best_trade,
                    'worst_trade': worst_trade,
                    'winning_trades': winning_trades,
                    'losing_trades': total_trades - winning_trades
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get trading performance: {e}")
            return {}
    
    async def save_backtest_result(self, result_data: Dict[str, Any]) -> str:
        """Save backtest results to database."""
        try:
            async with self.async_session_factory() as session:
                result = BacktestResult(
                    id=self._generate_uuid(),
                    test_name=result_data['test_name'],
                    symbols=result_data['symbols'],  # JSON string
                    start_date=result_data['start_date'],
                    end_date=result_data['end_date'],
                    initial_capital=result_data['initial_capital'],
                    final_value=result_data['final_value'],
                    total_return=result_data['total_return'],
                    annualized_return=result_data['annualized_return'],
                    sharpe_ratio=result_data['sharpe_ratio'],
                    max_drawdown=result_data['max_drawdown'],
                    total_trades=result_data['total_trades'],
                    win_rate=result_data['win_rate'],
                    profit_factor=result_data['profit_factor'],
                    rsi_period=result_data['rsi_period'],
                    oversold_level=result_data['oversold_level'],
                    overbought_level=result_data['overbought_level'],
                    test_config=result_data.get('test_config')
                )
                
                session.add(result)
                await session.commit()
                
                self.logger.info(f"Backtest result saved: {result.test_name}")
                return result.id
                
        except Exception as e:
            self.logger.error(f"Failed to save backtest result: {e}")
            raise
    
    def _generate_uuid(self) -> str:
        """Generate a UUID string."""
        import uuid
        return str(uuid.uuid4())
    
    async def close(self):
        """Close database connections."""
        if self.engine:
            await self.engine.dispose()
            self.logger.info("Database connections closed")