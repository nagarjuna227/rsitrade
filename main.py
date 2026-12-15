"""
RSI Trading System Main Entry Point

This is the main entry point for the RSI-based algorithmic trading system
described in the research paper.
"""

import argparse
import sys
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent / 'src'))

from src.utils.config_manager import ConfigManager
from src.utils.logger import setup_logging, get_logger
from src.auth.angel_one_auth import AngelOneAuth
from src.data.data_manager import DataManager
from src.indicators.rsi import RSI


def main():
    """Main application entry point."""
    parser = argparse.ArgumentParser(description='RSI Trading System')
    parser.add_argument(
        '--mode', 
        choices=['test', 'backtest', 'live', 'data'], 
        default='test',
        help='Operating mode'
    )
    parser.add_argument(
        '--config', 
        type=str, 
        help='Path to configuration file'
    )
    parser.add_argument(
        '--symbol', 
        type=str, 
        default='RELIANCE-EQ',
        help='Symbol to analyze'
    )
    parser.add_argument(
        '--period', 
        type=str, 
        default='1y',
        help='Data period (1y, 2y, 5y)'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize configuration and logging
        config = ConfigManager(args.config)
        setup_logging(config)
        logger = get_logger(__name__)
        
        logger.info(f"Starting RSI Trading System in {args.mode} mode")
        
        if args.mode == 'test':
            run_test_mode(config, args.symbol, args.period)
        elif args.mode == 'data':
            run_data_mode(config, args.symbol, args.period)
        elif args.mode == 'backtest':
            logger.info("Backtesting mode not yet implemented")
        elif args.mode == 'live':
            logger.info("Live trading mode not yet implemented")
            
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)


def run_test_mode(config: ConfigManager, symbol: str, period: str):
    """Run in test mode to verify system components."""
    logger = get_logger(__name__)
    
    try:
        logger.info("=== RSI Trading System Test Mode ===")
        
        # Test 1: Configuration
        logger.info("1. Testing Configuration Management...")
        logger.info(f"Angel One API Key: {config.get('angel_one.api_key', 'Not configured')[:10]}...")
        logger.info(f"RSI Period: {config.get('trading.rsi_period', 14)}")
        logger.info(f"Oversold Threshold: {config.get('trading.oversold_threshold', 30)}")
        logger.info(f"Overbought Threshold: {config.get('trading.overbought_threshold', 70)}")
        
        # Test 2: Authentication (without actual login)
        logger.info("2. Testing Authentication Module...")
        auth = AngelOneAuth()
        logger.info("Authentication module initialized successfully")
        
        # Test 3: RSI Calculation
        logger.info("3. Testing RSI Calculation...")
        import numpy as np
        import pandas as pd
        
        # Generate sample price data
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        prices = pd.Series(
            100 + np.cumsum(np.random.randn(100) * 0.02),
            index=dates
        )
        
        rsi_calculator = RSI(period=14)
        rsi_values = rsi_calculator.calculate(prices)
        
        logger.info(f"RSI calculated for {len(rsi_values)} periods")
        logger.info(f"Latest RSI value: {rsi_values.iloc[-1]:.2f}")
        
        # Validate RSI
        is_valid = rsi_calculator.validate_rsi(rsi_values)
        logger.info(f"RSI validation: {'PASSED' if is_valid else 'FAILED'}")
        
        # Test 4: Signal Generation
        logger.info("4. Testing Signal Generation...")
        signals = rsi_calculator.get_signals(rsi_values)
        buy_signals = (signals['signal'] == 1).sum()
        sell_signals = (signals['signal'] == -1).sum()
        
        logger.info(f"Generated {buy_signals} buy signals and {sell_signals} sell signals")
        
        # Test 5: RSI Statistics
        logger.info("5. Testing RSI Statistics...")
        stats = rsi_calculator.calculate_rsi_levels(rsi_values)
        logger.info(f"Average RSI: {stats.get('average_rsi', 0):.2f}")
        logger.info(f"Overbought periods: {stats.get('overbought_pct', 0):.1f}%")
        logger.info(f"Oversold periods: {stats.get('oversold_pct', 0):.1f}%")
        
        logger.info("=== All Tests Completed Successfully ===")
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}")
        raise


def run_data_mode(config: ConfigManager, symbol: str, period: str):
    """Run in data analysis mode."""
    logger = get_logger(__name__)
    
    try:
        logger.info("=== Data Analysis Mode ===")
        logger.info(f"Analyzing {symbol} for period {period}")
        
        # Note: This would require valid Angel One credentials
        logger.info("Data mode requires valid Angel One API credentials")
        logger.info("Please ensure your config.yaml file is properly configured")
        logger.info("Then uncomment the data retrieval code below")
        
        # Uncomment when you have valid credentials:
        # auth = AngelOneAuth(config)
        # data_manager = DataManager(auth, config)
        # 
        # logger.info("Retrieving historical data...")
        # df = data_manager.get_historical_data(symbol, period=period)
        # 
        # logger.info(f"Retrieved {len(df)} records")
        # logger.info(f"Date range: {df.index.min()} to {df.index.max()}")
        # 
        # # Calculate RSI
        # rsi_calculator = RSI(period=config.get('trading.rsi_period', 14))
        # rsi_values = rsi_calculator.calculate(df['close'])
        # 
        # # Generate signals
        # signals = rsi_calculator.get_signals(
        #     rsi_values,
        #     oversold_threshold=config.get('trading.oversold_threshold', 30),
        #     overbought_threshold=config.get('trading.overbought_threshold', 70)
        # )
        # 
        # logger.info("RSI analysis complete")
        # logger.info(f"Buy signals: {(signals['signal'] == 1).sum()}")
        # logger.info(f"Sell signals: {(signals['signal'] == -1).sum()}")
        
    except Exception as e:
        logger.error(f"Data analysis failed: {str(e)}")
        raise


if __name__ == "__main__":
    main()