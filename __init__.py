"""RSI Trading System Package."""

__version__ = "1.0.0"
__author__ = "RSI Trading System"
__description__ = "An RSI-Based Algorithmic Trading System Using Angel One Smart API"

# Import main components
from src.auth import AngelOneAuth
from src.data import DataManager
from src.indicators import RSI, TechnicalIndicators
from src.utils import ConfigManager, setup_logging, get_logger

__all__ = [
    'AngelOneAuth',
    'DataManager', 
    'RSI',
    'TechnicalIndicators',
    'ConfigManager',
    'setup_logging',
    'get_logger'
]