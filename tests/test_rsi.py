"""
Test RSI calculation functionality.
"""

# import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.indicators.rsi import RSI


class TestRSI:
    """Test cases for RSI calculator."""
    
    def test_rsi_calculation_basic(self):
        """Test basic RSI calculation."""
        # Create simple price series
        prices = pd.Series([44, 44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.85, 46.08, 45.89,
                           46.03, 46.83, 47.69, 46.49, 46.26, 47.09, 46.66, 46.80, 46.23, 46.38])
        
        rsi_calc = RSI(period=14)
        rsi_values = rsi_calc.calculate(prices)
        
        # RSI should be calculated
        assert not rsi_values.empty
        assert len(rsi_values.dropna()) > 0
        
        # RSI values should be between 0 and 100
        valid_rsi = rsi_values.dropna()
        assert (valid_rsi >= 0).all()
        assert (valid_rsi <= 100).all()
    
    def test_rsi_period_validation(self):
        """Test RSI period validation."""
        # Valid period
        rsi_calc = RSI(period=14)
        assert rsi_calc.period == 14
        
        # Invalid period
        try:
            RSI(period=0)
            assert False, "Should have raised ValueError for period=0"
        except ValueError:
            pass  # Expected
        
        try:
            RSI(period=-1)
            assert False, "Should have raised ValueError for period=-1"
        except ValueError:
            pass  # Expected
    
    def test_rsi_insufficient_data(self):
        """Test RSI with insufficient data."""
        prices = pd.Series([100, 101, 102])  # Only 3 points
        
        rsi_calc = RSI(period=14)
        
        try:
            rsi_calc.calculate(prices)
            assert False, "Should have raised ValueError for insufficient data"
        except ValueError:
            pass  # Expected
    
    def test_rsi_signal_generation(self):
        """Test RSI signal generation."""
        # Create price series with known RSI behavior
        np.random.seed(42)
        prices = pd.Series(100 + np.cumsum(np.random.randn(50) * 0.02))
        
        rsi_calc = RSI(period=14)
        rsi_values = rsi_calc.calculate(prices)
        
        signals = rsi_calc.get_signals(rsi_values, oversold_threshold=30, overbought_threshold=70)
        
        # Check signal DataFrame structure
        expected_columns = ['rsi', 'signal', 'position', 'oversold', 'overbought', 'neutral']
        assert all(col in signals.columns for col in expected_columns)
        
        # Check signal values
        assert signals['signal'].isin([-1, 0, 1]).all()
        assert signals['position'].isin([-1, 0, 1]).all()
    
    def test_rsi_validation(self):
        """Test RSI validation functionality."""
        rsi_calc = RSI(period=14)
        
        # Valid RSI values
        valid_rsi = pd.Series([30, 50, 70, 25, 80])
        assert rsi_calc.validate_rsi(valid_rsi)
        
        # Invalid RSI values
        invalid_rsi = pd.Series([30, 50, 150, 25, -10])  # 150 and -10 are invalid
        assert not rsi_calc.validate_rsi(invalid_rsi)
    
    def test_rsi_statistics(self):
        """Test RSI statistics calculation."""
        np.random.seed(42)
        prices = pd.Series(100 + np.cumsum(np.random.randn(100) * 0.02))
        
        rsi_calc = RSI(period=14)
        rsi_values = rsi_calc.calculate(prices)
        
        stats = rsi_calc.calculate_rsi_levels(rsi_values)
        
        # Check required statistics
        required_stats = ['current_rsi', 'average_rsi', 'rsi_std', 'max_rsi', 'min_rsi',
                         'overbought_periods', 'oversold_periods', 'total_periods']
        
        assert all(stat in stats for stat in required_stats)
        assert stats['total_periods'] > 0
        assert 0 <= stats['average_rsi'] <= 100
    
    def test_rsi_strength_classification(self):
        """Test RSI strength classification."""
        rsi_calc = RSI(period=14)
        
        # Test different RSI levels
        assert rsi_calc.get_rsi_strength(85) == "extremely_overbought"
        assert rsi_calc.get_rsi_strength(75) == "overbought"
        assert rsi_calc.get_rsi_strength(65) == "strong"
        assert rsi_calc.get_rsi_strength(50) == "neutral"
        assert rsi_calc.get_rsi_strength(35) == "weak"
        assert rsi_calc.get_rsi_strength(25) == "oversold"
        assert rsi_calc.get_rsi_strength(15) == "extremely_oversold"
        assert rsi_calc.get_rsi_strength(np.nan) == "undefined"


if __name__ == "__main__":
    # Run tests manually if pytest is not available
    test_rsi = TestRSI()
    
    print("Running RSI tests...")
    
    try:
        test_rsi.test_rsi_calculation_basic()
        print("✓ Basic RSI calculation test passed")
    except Exception as e:
        print(f"✗ Basic RSI calculation test failed: {e}")
    
    try:
        test_rsi.test_rsi_period_validation()
        print("✓ RSI period validation test passed")
    except Exception as e:
        print(f"✗ RSI period validation test failed: {e}")
    
    try:
        test_rsi.test_rsi_signal_generation()
        print("✓ RSI signal generation test passed")
    except Exception as e:
        print(f"✗ RSI signal generation test failed: {e}")
    
    try:
        test_rsi.test_rsi_validation()
        print("✓ RSI validation test passed")
    except Exception as e:
        print(f"✗ RSI validation test failed: {e}")
    
    try:
        test_rsi.test_rsi_statistics()
        print("✓ RSI statistics test passed")
    except Exception as e:
        print(f"✗ RSI statistics test failed: {e}")
    
    try:
        test_rsi.test_rsi_strength_classification()
        print("✓ RSI strength classification test passed")
    except Exception as e:
        print(f"✗ RSI strength classification test failed: {e}")
    
    print("\nAll RSI tests completed!")