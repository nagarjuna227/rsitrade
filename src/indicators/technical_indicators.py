"""
Technical Indicators Module

Provides various technical indicators for trading analysis.
Currently focused on RSI as per the research paper requirements.
"""

import numpy as np
import pandas as pd
from typing import Union, Optional, Tuple
from ..utils.logger import get_logger


class TechnicalIndicators:
    """
    Collection of technical indicators for trading analysis.
    
    This class provides methods to calculate various technical indicators
    that complement RSI analysis as mentioned in the research paper.
    """
    
    def __init__(self):
        """Initialize technical indicators calculator."""
        self.logger = get_logger(__name__)
    
    def sma(self, prices: pd.Series, period: int) -> pd.Series:
        """
        Simple Moving Average.
        
        Args:
            prices: Price series
            period: Number of periods
            
        Returns:
            SMA values
        """
        return prices.rolling(window=period).mean()
    
    def ema(self, prices: pd.Series, period: int) -> pd.Series:
        """
        Exponential Moving Average.
        
        Args:
            prices: Price series
            period: Number of periods
            
        Returns:
            EMA values
        """
        return prices.ewm(span=period).mean()
    
    def bollinger_bands(
        self, 
        prices: pd.Series, 
        period: int = 20, 
        std_dev: float = 2
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Bollinger Bands.
        
        Args:
            prices: Price series
            period: Moving average period
            std_dev: Standard deviation multiplier
            
        Returns:
            Tuple of (upper_band, middle_band, lower_band)
        """
        middle_band = self.sma(prices, period)
        std = prices.rolling(window=period).std()
        
        upper_band = middle_band + (std * std_dev)
        lower_band = middle_band - (std * std_dev)
        
        return upper_band, middle_band, lower_band
    
    def macd(
        self, 
        prices: pd.Series, 
        fast_period: int = 12, 
        slow_period: int = 26, 
        signal_period: int = 9
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        MACD (Moving Average Convergence Divergence).
        
        Args:
            prices: Price series
            fast_period: Fast EMA period
            slow_period: Slow EMA period
            signal_period: Signal line EMA period
            
        Returns:
            Tuple of (macd_line, signal_line, histogram)
        """
        fast_ema = self.ema(prices, fast_period)
        slow_ema = self.ema(prices, slow_period)
        
        macd_line = fast_ema - slow_ema
        signal_line = self.ema(macd_line, signal_period)
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    def stochastic(
        self, 
        high: pd.Series, 
        low: pd.Series, 
        close: pd.Series, 
        k_period: int = 14, 
        d_period: int = 3
    ) -> Tuple[pd.Series, pd.Series]:
        """
        Stochastic Oscillator.
        
        Args:
            high: High prices
            low: Low prices
            close: Close prices
            k_period: %K period
            d_period: %D period
            
        Returns:
            Tuple of (%K, %D)
        """
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_period).mean()
        
        return k_percent, d_percent
    
    def atr(
        self, 
        high: pd.Series, 
        low: pd.Series, 
        close: pd.Series, 
        period: int = 14
    ) -> pd.Series:
        """
        Average True Range.
        
        Args:
            high: High prices
            low: Low prices
            close: Close prices
            period: ATR period
            
        Returns:
            ATR values
        """
        # Calculate True Range
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Calculate ATR as EMA of True Range
        atr = true_range.ewm(span=period).mean()
        
        return atr
    
    def volatility(self, prices: pd.Series, period: int = 20) -> pd.Series:
        """
        Price volatility (rolling standard deviation).
        
        Args:
            prices: Price series
            period: Rolling period
            
        Returns:
            Volatility values
        """
        returns = prices.pct_change()
        return returns.rolling(window=period).std() * np.sqrt(252)  # Annualized
    
    def support_resistance_levels(
        self, 
        prices: pd.Series, 
        window: int = 20, 
        min_touches: int = 2
    ) -> dict:
        """
        Identify potential support and resistance levels.
        
        Args:
            prices: Price series
            window: Rolling window for peak/trough detection
            min_touches: Minimum touches required for level confirmation
            
        Returns:
            Dictionary with support and resistance levels
        """
        try:
            # Find local maxima and minima
            rolling_max = prices.rolling(window=window, center=True).max()
            rolling_min = prices.rolling(window=window, center=True).min()
            
            peaks = prices[prices == rolling_max]
            troughs = prices[prices == rolling_min]
            
            # Group similar levels
            resistance_levels = self._group_price_levels(peaks, tolerance=0.02)
            support_levels = self._group_price_levels(troughs, tolerance=0.02)
            
            # Filter by minimum touches
            resistance_levels = {level: count for level, count in resistance_levels.items() 
                               if count >= min_touches}
            support_levels = {level: count for level, count in support_levels.items() 
                            if count >= min_touches}
            
            return {
                'resistance': resistance_levels,
                'support': support_levels
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating support/resistance levels: {str(e)}")
            return {'resistance': {}, 'support': {}}
    
    def _group_price_levels(self, prices: pd.Series, tolerance: float = 0.02) -> dict:
        """Group similar price levels together."""
        levels = {}
        
        for price in prices:
            # Find if price is close to existing level
            found_level = None
            for level in levels.keys():
                if abs(price - level) / level <= tolerance:
                    found_level = level
                    break
            
            if found_level:
                levels[found_level] += 1
            else:
                levels[price] = 1
        
        return levels
    
    def momentum(self, prices: pd.Series, period: int = 10) -> pd.Series:
        """
        Price momentum.
        
        Args:
            prices: Price series
            period: Momentum period
            
        Returns:
            Momentum values
        """
        return prices / prices.shift(period) - 1
    
    def price_channel(
        self, 
        high: pd.Series, 
        low: pd.Series, 
        period: int = 20
    ) -> Tuple[pd.Series, pd.Series]:
        """
        Price channel (highest high and lowest low over period).
        
        Args:
            high: High prices
            low: Low prices
            period: Channel period
            
        Returns:
            Tuple of (upper_channel, lower_channel)
        """
        upper_channel = high.rolling(window=period).max()
        lower_channel = low.rolling(window=period).min()
        
        return upper_channel, lower_channel
    
    def williams_r(
        self, 
        high: pd.Series, 
        low: pd.Series, 
        close: pd.Series, 
        period: int = 14
    ) -> pd.Series:
        """
        Williams %R oscillator.
        
        Args:
            high: High prices
            low: Low prices
            close: Close prices
            period: Period
            
        Returns:
            Williams %R values
        """
        highest_high = high.rolling(window=period).max()
        lowest_low = low.rolling(window=period).min()
        
        williams_r = -100 * ((highest_high - close) / (highest_high - lowest_low))
        
        return williams_r
    
    def calculate_all_indicators(self, ohlc_data: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all available indicators for OHLC data.
        
        Args:
            ohlc_data: DataFrame with OHLC data
            
        Returns:
            DataFrame with all indicators
        """
        try:
            result = ohlc_data.copy()
            
            # Price-based indicators
            result['sma_20'] = self.sma(ohlc_data['close'], 20)
            result['ema_12'] = self.ema(ohlc_data['close'], 12)
            result['ema_26'] = self.ema(ohlc_data['close'], 26)
            
            # Bollinger Bands
            bb_upper, bb_middle, bb_lower = self.bollinger_bands(ohlc_data['close'])
            result['bb_upper'] = bb_upper
            result['bb_middle'] = bb_middle
            result['bb_lower'] = bb_lower
            
            # MACD
            macd_line, signal_line, histogram = self.macd(ohlc_data['close'])
            result['macd'] = macd_line
            result['macd_signal'] = signal_line
            result['macd_histogram'] = histogram
            
            # Stochastic
            if all(col in ohlc_data.columns for col in ['high', 'low']):
                stoch_k, stoch_d = self.stochastic(
                    ohlc_data['high'], 
                    ohlc_data['low'], 
                    ohlc_data['close']
                )
                result['stoch_k'] = stoch_k
                result['stoch_d'] = stoch_d
                
                # Williams %R
                result['williams_r'] = self.williams_r(
                    ohlc_data['high'], 
                    ohlc_data['low'], 
                    ohlc_data['close']
                )
                
                # ATR
                result['atr'] = self.atr(
                    ohlc_data['high'], 
                    ohlc_data['low'], 
                    ohlc_data['close']
                )
                
                # Price Channel
                upper_channel, lower_channel = self.price_channel(
                    ohlc_data['high'], 
                    ohlc_data['low']
                )
                result['upper_channel'] = upper_channel
                result['lower_channel'] = lower_channel
            
            # Volatility and Momentum
            result['volatility'] = self.volatility(ohlc_data['close'])
            result['momentum'] = self.momentum(ohlc_data['close'])
            
            self.logger.info(f"Calculated {len(result.columns) - len(ohlc_data.columns)} technical indicators")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error calculating indicators: {str(e)}")
            raise