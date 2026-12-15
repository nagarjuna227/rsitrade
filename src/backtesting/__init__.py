"""
Backtesting Module

Provides comprehensive backtesting capabilities for the RSI Trading System.
"""

from .backtest_engine import BacktestEngine, BacktestResults, BacktestTrade

__all__ = [
    'BacktestEngine',
    'BacktestResults', 
    'BacktestTrade'
]