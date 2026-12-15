"""
Logging Module

Provides centralized logging configuration for the trading system
with support for multiple log files and structured logging.
"""

import os
import sys
import logging
import logging.handlers
from typing import Optional, Dict, Any
from pathlib import Path
from datetime import datetime

from .config_manager import ConfigManager


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color support for console output."""
    
    # Color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def format(self, record):
        """Format log record with colors."""
        if hasattr(record, 'levelname'):
            color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            record.levelname = f"{color}{record.levelname}{self.COLORS['RESET']}"
        
        return super().format(record)


class TradingSystemLogger:
    """
    Centralized logging system for the trading application.
    
    Features:
    - Multiple log files (main, trades, errors, performance)
    - Colored console output
    - Rotating file handlers
    - Structured logging with context
    """
    
    def __init__(self, config: Optional[ConfigManager] = None):
        """Initialize logging system."""
        self.config = config or ConfigManager()
        self._loggers: Dict[str, logging.Logger] = {}
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """Set up logging configuration."""
        # Get logging configuration
        log_level = self.config.get('logging.level', 'INFO')
        log_format = self.config.get(
            'logging.format', 
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Create logs directory
        log_dir = Path(self.config.get('logging.files.main', 'logs/trading_system.log')).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, log_level.upper()))
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Setup console handler with colors
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        console_formatter = ColoredFormatter(log_format)
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # Setup file handlers
        self._setup_file_handlers(log_format)
    
    def _setup_file_handlers(self, log_format: str) -> None:
        """Set up rotating file handlers for different log types."""
        log_files = {
            'main': self.config.get('logging.files.main', 'logs/trading_system.log'),
            'trades': self.config.get('logging.files.trades', 'logs/trades.log'),
            'errors': self.config.get('logging.files.errors', 'logs/errors.log'),
            'performance': self.config.get('logging.files.performance', 'logs/performance.log')
        }
        
        max_file_size = self.config.get('logging.max_file_size', '10MB')
        backup_count = self.config.get('logging.backup_count', 5)
        
        # Convert size string to bytes
        size_bytes = self._parse_file_size(max_file_size)
        
        for log_type, log_file in log_files.items():
            # Create directory if it doesn't exist
            Path(log_file).parent.mkdir(parents=True, exist_ok=True)
            
            # Create rotating file handler
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=size_bytes,
                backupCount=backup_count,
                encoding='utf-8'
            )
            
            # Set formatter
            file_formatter = logging.Formatter(log_format)
            file_handler.setFormatter(file_formatter)
            
            # Set log level based on type
            if log_type == 'errors':
                file_handler.setLevel(logging.ERROR)
            else:
                file_handler.setLevel(logging.INFO)
            
            # Add handler to root logger
            logging.getLogger().addHandler(file_handler)
    
    def _parse_file_size(self, size_str: str) -> int:
        """Parse file size string to bytes."""
        size_str = size_str.upper().strip()
        
        if size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        elif size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024 * 1024
        elif size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024 * 1024 * 1024
        else:
            # Assume bytes
            return int(size_str)
    
    def get_logger(self, name: str) -> logging.Logger:
        """
        Get logger instance for specific module.
        
        Args:
            name: Logger name (usually __name__)
            
        Returns:
            Logger instance
        """
        if name not in self._loggers:
            self._loggers[name] = logging.getLogger(name)
        
        return self._loggers[name]
    
    def log_trade(self, trade_data: Dict[str, Any]) -> None:
        """
        Log trade execution details.
        
        Args:
            trade_data: Dictionary containing trade information
        """
        trade_logger = self.get_logger('trades')
        
        # Format trade data
        trade_msg = self._format_trade_data(trade_data)
        trade_logger.info(trade_msg)
    
    def _format_trade_data(self, trade_data: Dict[str, Any]) -> str:
        """Format trade data for logging."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        formatted_data = [
            f"TRADE_EXECUTION",
            f"Time: {timestamp}",
            f"Symbol: {trade_data.get('symbol', 'N/A')}",
            f"Action: {trade_data.get('action', 'N/A')}",
            f"Quantity: {trade_data.get('quantity', 'N/A')}",
            f"Price: {trade_data.get('price', 'N/A')}",
            f"RSI: {trade_data.get('rsi', 'N/A')}",
            f"P&L: {trade_data.get('pnl', 'N/A')}"
        ]
        
        return " | ".join(formatted_data)
    
    def log_performance(self, performance_data: Dict[str, Any]) -> None:
        """
        Log performance metrics.
        
        Args:
            performance_data: Dictionary containing performance metrics
        """
        perf_logger = self.get_logger('performance')
        
        # Format performance data
        perf_msg = self._format_performance_data(performance_data)
        perf_logger.info(perf_msg)
    
    def _format_performance_data(self, performance_data: Dict[str, Any]) -> str:
        """Format performance data for logging."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        formatted_data = [
            f"PERFORMANCE_UPDATE",
            f"Time: {timestamp}",
            f"Total Return: {performance_data.get('total_return', 'N/A')}",
            f"Sharpe Ratio: {performance_data.get('sharpe_ratio', 'N/A')}",
            f"Max Drawdown: {performance_data.get('max_drawdown', 'N/A')}",
            f"Win Rate: {performance_data.get('win_rate', 'N/A')}",
            f"Total Trades: {performance_data.get('total_trades', 'N/A')}"
        ]
        
        return " | ".join(formatted_data)
    
    def log_error_with_context(self, error: Exception, context: Dict[str, Any]) -> None:
        """
        Log error with additional context information.
        
        Args:
            error: Exception that occurred
            context: Additional context information
        """
        error_logger = self.get_logger('errors')
        
        context_str = ", ".join([f"{k}: {v}" for k, v in context.items()])
        error_msg = f"ERROR: {str(error)} | Context: {context_str}"
        
        error_logger.error(error_msg, exc_info=True)
    
    def set_log_level(self, level: str) -> None:
        """
        Change log level at runtime.
        
        Args:
            level: New log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        numeric_level = getattr(logging, level.upper())
        logging.getLogger().setLevel(numeric_level)
        
        # Update all handlers
        for handler in logging.getLogger().handlers:
            handler.setLevel(numeric_level)


# Global logger instance
_logger_instance: Optional[TradingSystemLogger] = None


def setup_logging(config: Optional[ConfigManager] = None) -> TradingSystemLogger:
    """
    Initialize global logging system.
    
    Args:
        config: Configuration manager instance
        
    Returns:
        Logger instance
    """
    global _logger_instance
    
    if _logger_instance is None:
        _logger_instance = TradingSystemLogger(config)
    
    return _logger_instance


def get_logger(name: str) -> logging.Logger:
    """
    Get logger instance for specific module.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Logger instance
    """
    global _logger_instance
    
    if _logger_instance is None:
        setup_logging()
    
    return _logger_instance.get_logger(name)


def log_trade(trade_data: Dict[str, Any]) -> None:
    """Log trade execution details."""
    global _logger_instance
    
    if _logger_instance is None:
        setup_logging()
    
    _logger_instance.log_trade(trade_data)


def log_performance(performance_data: Dict[str, Any]) -> None:
    """Log performance metrics."""
    global _logger_instance
    
    if _logger_instance is None:
        setup_logging()
    
    _logger_instance.log_performance(performance_data)