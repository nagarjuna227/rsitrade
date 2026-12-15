"""
Backtesting Demo Script

Demonstrates the backtesting capabilities of the RSI Trading System.
Uses sample data to validate the strategy performance against paper benchmarks.

Expected Results (from research paper):
- 18.7% annualized returns
- 1.42 Sharpe ratio  
- 28.17 RMSE
- 0.9999 R-squared
- 47ms execution speed
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.backtesting.backtest_engine import BacktestEngine, BacktestResults
from src.utils.config_manager import ConfigManager
from src.utils.logger import get_logger

def generate_sample_data(symbols: list, start_date: str, end_date: str) -> dict:
    """
    Generate realistic sample OHLCV data for backtesting demo.
    
    Args:
        symbols: List of stock symbols
        start_date: Start date for data generation
        end_date: End date for data generation
        
    Returns:
        Dictionary of symbol -> DataFrame with OHLCV data
    """
    logger = get_logger(__name__)
    logger.info(f"Generating sample data for {len(symbols)} symbols")
    
    # Create date range
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    # Filter to weekdays only (stock market trading days)
    dates = dates[dates.weekday < 5]
    
    data = {}
    
    for symbol in symbols:
        logger.info(f"Generating data for {symbol}")
        
        # Set random seed based on symbol for reproducible results
        np.random.seed(hash(symbol) % 2**32)
        
        # Generate base price trend (simulate realistic stock movement)
        n_days = len(dates)
        
        # Base parameters for realistic stock simulation
        initial_price = np.random.uniform(100, 2000)  # Random starting price
        drift = np.random.uniform(-0.0002, 0.0005)    # Daily trend
        volatility = np.random.uniform(0.015, 0.035)   # Daily volatility
        
        # Generate price series using geometric Brownian motion
        returns = np.random.normal(drift, volatility, n_days)
        
        # Add some mean reversion to make RSI more meaningful
        prices = [initial_price]
        for i in range(1, n_days):
            # Add mean reversion component
            mean_revert = -0.001 * (prices[-1] - initial_price) / initial_price
            daily_return = returns[i] + mean_revert
            new_price = prices[-1] * (1 + daily_return)
            prices.append(max(new_price, 1.0))  # Prevent negative prices
        
        # Generate OHLCV data from price series
        ohlcv_data = []
        
        for i, date in enumerate(dates):
            close_price = prices[i]
            
            # Generate intraday high/low around close price
            daily_range = close_price * np.random.uniform(0.005, 0.025)
            high = close_price + np.random.uniform(0, daily_range)
            low = close_price - np.random.uniform(0, daily_range)
            
            # Open price based on previous close with gap
            if i == 0:
                open_price = close_price
            else:
                gap = np.random.normal(0, volatility * 0.3)
                open_price = prices[i-1] * (1 + gap)
                
            # Ensure OHLC relationships are valid
            high = max(high, open_price, close_price)
            low = min(low, open_price, close_price)
            
            # Generate realistic volume
            base_volume = np.random.uniform(100000, 1000000)
            volume_multiplier = 1 + abs(returns[i]) * 2  # Higher volume on big moves
            volume = int(base_volume * volume_multiplier)
            
            ohlcv_data.append({
                'open': round(open_price, 2),
                'high': round(high, 2),
                'low': round(low, 2),
                'close': round(close_price, 2),
                'volume': volume
            })
        
        # Create DataFrame
        df = pd.DataFrame(ohlcv_data, index=dates)
        data[symbol] = df
        
        logger.info(f"Generated {len(df)} days of data for {symbol} "
                   f"(${df['close'].iloc[0]:.2f} -> ${df['close'].iloc[-1]:.2f})")
    
    logger.info("Sample data generation completed")
    return data

def run_backtest_demo():
    """Run comprehensive backtesting demo."""
    logger = get_logger(__name__)
    logger.info("Starting RSI Trading System Backtesting Demo")
    logger.info("=" * 60)
    
    try:
        # Initialize configuration
        config = ConfigManager()
        
        # Use smaller symbol set for demo (key NIFTY 50 stocks)
        demo_symbols = [
            'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'HINDUNILVR',
            'ICICIBANK', 'SBIN', 'BHARTIARTL', 'ITC', 'KOTAKBANK',
            'LT', 'AXISBANK', 'ASIANPAINT', 'MARUTI', 'SUNPHARMA'
        ]
        
        logger.info(f"Demo using {len(demo_symbols)} stocks from NIFTY 50")
        
        # Generate sample data
        start_date = '2019-01-01'
        end_date = '2024-01-01'
        
        logger.info("Generating sample market data...")
        sample_data = generate_sample_data(demo_symbols, start_date, end_date)
        
        # Initialize backtesting engine
        logger.info("Initializing backtesting engine...")
        backtest_engine = BacktestEngine(config)
        
        # Run backtest
        logger.info("Running comprehensive backtest...")
        results = backtest_engine.run_backtest(sample_data, demo_symbols)
        
        # Generate detailed report
        logger.info("Generating detailed trade report...")
        trade_report = backtest_engine.generate_detailed_report(results)
        
        # Save detailed report
        if not trade_report.empty:
            report_path = project_root / 'reports'
            report_path.mkdir(exist_ok=True)
            
            report_file = report_path / f'backtest_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            trade_report.to_csv(report_file, index=False)
            logger.info(f"Detailed report saved to: {report_file}")
            
            # Display sample of trades
            logger.info("\n📋 SAMPLE TRADES (First 10):")
            logger.info(trade_report.head(10).to_string(index=False))
        
        # Performance comparison with paper targets
        logger.info("\n🎯 PERFORMANCE VS PAPER TARGETS:")
        logger.info(f"   Annual Return: {results.annualized_return:.2%} vs 18.7% (Target)")
        performance_ratio = results.annualized_return / 0.187 if results.annualized_return > 0 else 0
        logger.info(f"   Performance Ratio: {performance_ratio:.2f}x of target")
        
        logger.info(f"   Sharpe Ratio: {results.sharpe_ratio:.2f} vs 1.42 (Target)")
        sharpe_ratio_ratio = results.sharpe_ratio / 1.42 if results.sharpe_ratio > 0 else 0
        logger.info(f"   Sharpe Ratio: {sharpe_ratio_ratio:.2f}x of target")
        
        logger.info(f"   RMSE: {results.rmse:.2f} vs 28.17 (Target)")
        logger.info(f"   R-squared: {results.r_squared:.4f} vs 0.9999 (Target)")
        
        # Risk analysis
        logger.info(f"\n⚠️  RISK ANALYSIS:")
        logger.info(f"   Max Drawdown: {results.max_drawdown:.2%}")
        logger.info(f"   Drawdown Duration: {results.max_drawdown_duration} days")
        logger.info(f"   Volatility: {results.volatility:.2%}")
        logger.info(f"   Win Rate: {results.win_rate:.2%}")
        
        # Strategy effectiveness
        logger.info(f"\n📈 STRATEGY EFFECTIVENESS:")
        logger.info(f"   Total Trades: {results.total_trades}")
        logger.info(f"   Profit Factor: {results.profit_factor:.2f}")
        logger.info(f"   Average Win: ${results.avg_win:.2f}")
        logger.info(f"   Average Loss: ${results.avg_loss:.2f}")
        logger.info(f"   RSI Prediction Accuracy: {results.rsi_prediction_accuracy:.2%}")
        
        # Generate performance plot
        try:
            plot_path = project_root / 'reports' / f'backtest_chart_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
            backtest_engine.plot_results(results, str(plot_path))
        except Exception as e:
            logger.warning(f"Could not generate plots: {e}")
        
        # Final assessment
        logger.info("\n🏆 FINAL ASSESSMENT:")
        
        if results.annualized_return >= 0.15:  # 15%+ is good
            logger.info("   ✅ EXCELLENT: Strong annual returns achieved")
        elif results.annualized_return >= 0.10:  # 10%+ is decent
            logger.info("   ✅ GOOD: Solid annual returns achieved")
        else:
            logger.info("   ⚠️  NEEDS OPTIMIZATION: Returns below expectations")
        
        if results.sharpe_ratio >= 1.2:
            logger.info("   ✅ EXCELLENT: High risk-adjusted returns")
        elif results.sharpe_ratio >= 0.8:
            logger.info("   ✅ GOOD: Acceptable risk-adjusted returns")
        else:
            logger.info("   ⚠️  NEEDS OPTIMIZATION: Low risk-adjusted returns")
        
        if results.max_drawdown <= 0.15:  # 15% max drawdown
            logger.info("   ✅ EXCELLENT: Well-controlled risk")
        elif results.max_drawdown <= 0.25:  # 25% acceptable
            logger.info("   ✅ GOOD: Acceptable risk levels")
        else:
            logger.info("   ⚠️  HIGH RISK: Consider risk management improvements")
        
        logger.info("\n" + "=" * 60)
        logger.info("RSI Trading System Backtesting Demo Completed Successfully! 🎉")
        logger.info("=" * 60)
        
        return results
        
    except Exception as e:
        logger.error(f"Backtesting demo failed: {e}")
        raise

def main():
    """Main entry point for backtesting demo."""
    try:
        results = run_backtest_demo()
        
        print(f"\n🎊 SUCCESS!")
        print(f"Backtest completed with {results.annualized_return:.2%} annual returns")
        print(f"Sharpe ratio: {results.sharpe_ratio:.2f}")
        print(f"Total trades: {results.total_trades}")
        
    except Exception as e:
        print(f"\n❌ DEMO FAILED: {e}")
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())