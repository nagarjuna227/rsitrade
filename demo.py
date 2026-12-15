"""
Test script to demonstrate RSI Trading System functionality.
"""

import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent / 'src'))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

from src.indicators.rsi import RSI
from src.utils.config_manager import ConfigManager
from src.utils.logger import setup_logging, get_logger


def generate_sample_data(days: int = 252) -> pd.DataFrame:
    """Generate sample OHLCV data for testing."""
    np.random.seed(42)
    
    # Generate dates
    dates = pd.date_range(start='2023-01-01', periods=days, freq='D')
    
    # Generate realistic price movements
    base_price = 100
    volatility = 0.02
    trend = 0.0001
    
    returns = np.random.normal(trend, volatility, days)
    prices = [base_price]
    
    for ret in returns:
        prices.append(prices[-1] * (1 + ret))
    
    prices = prices[1:]  # Remove initial price
    
    # Generate OHLC from prices
    ohlc_data = []
    for i, price in enumerate(prices):
        # Add some intraday volatility
        daily_vol = np.random.uniform(0.005, 0.02)
        
        open_price = price * (1 + np.random.uniform(-daily_vol/2, daily_vol/2))
        close_price = price
        
        high_price = max(open_price, close_price) * (1 + np.random.uniform(0, daily_vol))
        low_price = min(open_price, close_price) * (1 - np.random.uniform(0, daily_vol))
        
        volume = np.random.randint(100000, 1000000)
        
        ohlc_data.append({
            'timestamp': dates[i],
            'open': round(open_price, 2),
            'high': round(high_price, 2),
            'low': round(low_price, 2),
            'close': round(close_price, 2),
            'volume': volume
        })
    
    df = pd.DataFrame(ohlc_data)
    df.set_index('timestamp', inplace=True)
    
    return df


def demonstrate_rsi_calculation():
    """Demonstrate RSI calculation and analysis."""
    print("=" * 60)
    print("RSI TRADING SYSTEM DEMONSTRATION")
    print("=" * 60)
    
    # Generate sample data
    print("\n1. Generating Sample Market Data...")
    df = generate_sample_data(100)
    print(f"Generated {len(df)} days of OHLCV data")
    print(f"Price range: ${df['low'].min():.2f} - ${df['high'].max():.2f}")
    
    # Calculate RSI
    print("\n2. Calculating RSI...")
    rsi_calculator = RSI(period=14)
    rsi_values = rsi_calculator.calculate(df['close'])
    
    print(f"RSI calculated for {len(rsi_values.dropna())} periods")
    print(f"Current RSI: {rsi_values.iloc[-1]:.2f}")
    
    # Validate RSI
    is_valid = rsi_calculator.validate_rsi(rsi_values)
    print(f"RSI validation: {'✓ PASSED' if is_valid else '✗ FAILED'}")
    
    # Generate trading signals
    print("\n3. Generating Trading Signals...")
    signals = rsi_calculator.get_signals(rsi_values, oversold_threshold=30, overbought_threshold=70)
    
    buy_signals = (signals['signal'] == 1).sum()
    sell_signals = (signals['signal'] == -1).sum()
    
    print(f"Buy signals generated: {buy_signals}")
    print(f"Sell signals generated: {sell_signals}")
    
    # Calculate RSI statistics
    print("\n4. RSI Analysis...")
    stats = rsi_calculator.calculate_rsi_levels(rsi_values)
    
    print(f"Average RSI: {stats.get('average_rsi', 0):.2f}")
    print(f"RSI Standard Deviation: {stats.get('rsi_std', 0):.2f}")
    print(f"Overbought periods: {stats.get('overbought_pct', 0):.1f}%")
    print(f"Oversold periods: {stats.get('oversold_pct', 0):.1f}%")
    print(f"Neutral periods: {stats.get('neutral_pct', 0):.1f}%")
    
    # Show recent signals
    print("\n5. Recent Trading Signals...")
    recent_signals = signals.tail(10)
    
    for date, row in recent_signals.iterrows():
        price = df.loc[date, 'close']
        rsi_val = row['rsi']
        signal = row['signal']
        
        signal_text = "BUY" if signal == 1 else "SELL" if signal == -1 else "HOLD"
        print(f"{date.strftime('%Y-%m-%d')}: ${price:6.2f} | RSI: {rsi_val:5.1f} | {signal_text}")
    
    # Create visualization (if matplotlib is available)
    try:
        create_rsi_chart(df, rsi_values, signals)
        print("\n6. Chart saved as 'rsi_analysis.png'")
    except ImportError:
        print("\n6. Chart creation skipped (matplotlib not available)")
    
    print("\n" + "=" * 60)
    print("DEMONSTRATION COMPLETED SUCCESSFULLY")
    print("=" * 60)


def create_rsi_chart(df: pd.DataFrame, rsi_values: pd.Series, signals: pd.DataFrame):
    """Create RSI analysis chart."""
    try:
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), sharex=True)
        
        # Price chart
        ax1.plot(df.index, df['close'], label='Close Price', linewidth=1)
        
        # Mark buy/sell signals
        buy_dates = signals[signals['signal'] == 1].index
        sell_dates = signals[signals['signal'] == -1].index
        
        if len(buy_dates) > 0:
            buy_prices = df.loc[buy_dates, 'close']
            ax1.scatter(buy_dates, buy_prices, color='green', marker='^', s=60, label='Buy Signal', zorder=5)
        
        if len(sell_dates) > 0:
            sell_prices = df.loc[sell_dates, 'close']
            ax1.scatter(sell_dates, sell_prices, color='red', marker='v', s=60, label='Sell Signal', zorder=5)
        
        ax1.set_title('RSI Trading System - Price and Signals', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Price ($)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # RSI chart
        ax2.plot(rsi_values.index, rsi_values, label='RSI (14)', color='purple', linewidth=1)
        
        # RSI thresholds
        ax2.axhline(y=70, color='red', linestyle='--', alpha=0.7, label='Overbought (70)')
        ax2.axhline(y=30, color='green', linestyle='--', alpha=0.7, label='Oversold (30)')
        ax2.axhline(y=50, color='gray', linestyle='-', alpha=0.5, label='Neutral (50)')
        
        # Shade overbought/oversold regions
        ax2.fill_between(rsi_values.index, 70, 100, alpha=0.1, color='red')
        ax2.fill_between(rsi_values.index, 0, 30, alpha=0.1, color='green')
        
        ax2.set_title('RSI Indicator', fontsize=12)
        ax2.set_ylabel('RSI')
        ax2.set_xlabel('Date')
        ax2.set_ylim(0, 100)
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('rsi_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
    except Exception as e:
        print(f"Error creating chart: {e}")


def test_configuration():
    """Test configuration management."""
    print("\n" + "=" * 50)
    print("TESTING CONFIGURATION MANAGEMENT")
    print("=" * 50)
    
    try:
        config = ConfigManager()
        
        print("Configuration loaded successfully")
        print(f"RSI Period: {config.get('trading.rsi_period', 'Not configured')}")
        print(f"Oversold Threshold: {config.get('trading.oversold_threshold', 'Not configured')}")
        print(f"Overbought Threshold: {config.get('trading.overbought_threshold', 'Not configured')}")
        print(f"Risk per Trade: {config.get('trading.risk_per_trade', 'Not configured')}")
        
        print("✓ Configuration test passed")
        
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")


def test_logging():
    """Test logging system."""
    print("\n" + "=" * 50)
    print("TESTING LOGGING SYSTEM")
    print("=" * 50)
    
    try:
        setup_logging()
        logger = get_logger(__name__)
        
        logger.info("This is an info message")
        logger.warning("This is a warning message")
        logger.debug("This is a debug message")
        
        print("✓ Logging test passed")
        
    except Exception as e:
        print(f"✗ Logging test failed: {e}")


if __name__ == "__main__":
    # Run demonstrations
    test_configuration()
    test_logging()
    demonstrate_rsi_calculation()
    
    print("\nFor live trading, you'll need to:")
    print("1. Copy config/config.example.yaml to config/config.yaml")
    print("2. Add your Angel One API credentials")
    print("3. Run: python main.py --mode data --symbol RELIANCE-EQ")