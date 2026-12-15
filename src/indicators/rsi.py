"""
RSI (Relative Strength Index) Calculator

Implements the standard RSI calculation as described in the research paper:
RSI = 100 - (100 / (1 + RS))
where RS = Average Gain / Average Loss over the specified period (typically 14).
"""

import numpy as np
import pandas as pd
from typing import Union, Optional
from ..utils.logger import get_logger


class RSI:
    """
    Relative Strength Index (RSI) calculator.
    
    RSI is a momentum oscillator that measures the speed and change of price movements.
    It oscillates between 0 and 100 and is typically used to identify overbought 
    (>70) and oversold (<30) conditions.
    """
    
    def __init__(self, period: int = 14):
        """
        Initialize RSI calculator.
        
        Args:
            period: Number of periods for RSI calculation (default 14)
        """
        self.period = period
        self.logger = get_logger(__name__)
        
        if period < 1:
            raise ValueError("Period must be greater than 0")
    
    def calculate(self, prices: Union[pd.Series, np.ndarray, list]) -> pd.Series:
        """
        Calculate RSI for a price series.
        
        Args:
            prices: Series of closing prices
            
        Returns:
            Series with RSI values
        """
        try:
            # Convert to pandas Series if needed
            if not isinstance(prices, pd.Series):
                prices = pd.Series(prices)
            
            if len(prices) < self.period + 1:
                raise ValueError(f"Need at least {self.period + 1} price points for RSI calculation")
            
            # Calculate price changes
            price_changes = prices.diff()
            
            # Separate gains and losses
            gains = price_changes.where(price_changes > 0, 0)
            losses = -price_changes.where(price_changes < 0, 0)
            
            # Calculate average gains and losses using Wilder's smoothing
            avg_gains = self._wilder_smoothing(gains, self.period)
            avg_losses = self._wilder_smoothing(losses, self.period)
            
            # Calculate Relative Strength (RS)
            rs = avg_gains / avg_losses
            
            # Calculate RSI
            rsi = 100 - (100 / (1 + rs))
            
            # Set name for the series
            rsi.name = f'RSI_{self.period}'
            
            return rsi
            
        except Exception as e:
            self.logger.error(f"Error calculating RSI: {str(e)}")
            raise
    
    def _wilder_smoothing(self, values: pd.Series, period: int) -> pd.Series:
        """
        Apply Wilder's smoothing method for RSI calculation.
        
        Wilder's smoothing gives more weight to recent values while
        maintaining a longer-term perspective.
        
        Args:
            values: Series to smooth
            period: Smoothing period
            
        Returns:
            Smoothed series
        """
        # Initialize result series
        result = pd.Series(index=values.index, dtype=float)
        
        # Calculate first average using simple mean
        first_avg = values.iloc[1:period+1].mean()
        result.iloc[period] = first_avg
        
        # Apply Wilder's smoothing for subsequent values
        alpha = 1.0 / period
        
        for i in range(period + 1, len(values)):
            current_value = values.iloc[i]
            previous_avg = result.iloc[i - 1]
            
            # Wilder's smoothing formula
            result.iloc[i] = alpha * current_value + (1 - alpha) * previous_avg
        
        return result
    
    def get_signals(
        self, 
        rsi_values: pd.Series, 
        oversold_threshold: float = 30, 
        overbought_threshold: float = 70
    ) -> pd.DataFrame:
        """
        Generate trading signals based on RSI values.
        
        Args:
            rsi_values: RSI values series
            oversold_threshold: RSI level considered oversold (buy signal)
            overbought_threshold: RSI level considered overbought (sell signal)
            
        Returns:
            DataFrame with RSI values and signals
        """
        try:
            signals_df = pd.DataFrame(index=rsi_values.index)
            signals_df['rsi'] = rsi_values
            
            # Initialize signal columns
            signals_df['signal'] = 0  # 0: hold, 1: buy, -1: sell
            signals_df['position'] = 0  # Current position
            
            # Generate signals
            signals_df.loc[rsi_values < oversold_threshold, 'signal'] = 1  # Buy signal
            signals_df.loc[rsi_values > overbought_threshold, 'signal'] = -1  # Sell signal
            
            # Calculate positions (cumulative signals with constraints)
            position = 0
            positions = []
            
            for signal in signals_df['signal']:
                if signal == 1 and position <= 0:  # Buy when not already long
                    position = 1
                elif signal == -1 and position >= 0:  # Sell when not already short
                    position = -1
                
                positions.append(position)
            
            signals_df['position'] = positions
            
            # Add additional signal information
            signals_df['oversold'] = rsi_values < oversold_threshold
            signals_df['overbought'] = rsi_values > overbought_threshold
            signals_df['neutral'] = (rsi_values >= oversold_threshold) & (rsi_values <= overbought_threshold)
            
            return signals_df
            
        except Exception as e:
            self.logger.error(f"Error generating RSI signals: {str(e)}")
            raise
    
    def get_divergence_signals(
        self, 
        prices: pd.Series, 
        rsi_values: pd.Series, 
        lookback_period: int = 20
    ) -> pd.Series:
        """
        Detect RSI divergence signals.
        
        Divergence occurs when price and RSI move in opposite directions,
        often signaling potential trend reversals.
        
        Args:
            prices: Price series
            rsi_values: RSI series
            lookback_period: Period to look back for divergence
            
        Returns:
            Series with divergence signals (1: bullish, -1: bearish, 0: none)
        """
        try:
            divergence = pd.Series(index=prices.index, data=0)
            
            for i in range(lookback_period, len(prices)):
                # Get recent periods
                recent_prices = prices.iloc[i-lookback_period:i+1]
                recent_rsi = rsi_values.iloc[i-lookback_period:i+1]
                
                # Find local highs and lows
                price_high_idx = recent_prices.idxmax()
                price_low_idx = recent_prices.idxmin()
                rsi_high_idx = recent_rsi.idxmax()
                rsi_low_idx = recent_rsi.idxmin()
                
                current_idx = prices.index[i]
                
                # Bullish divergence: price makes lower low, RSI makes higher low
                if (price_low_idx == current_idx and 
                    recent_prices.iloc[-1] < recent_prices.iloc[0] and
                    recent_rsi.iloc[-1] > recent_rsi.iloc[0]):
                    divergence.iloc[i] = 1
                
                # Bearish divergence: price makes higher high, RSI makes lower high
                elif (price_high_idx == current_idx and 
                      recent_prices.iloc[-1] > recent_prices.iloc[0] and
                      recent_rsi.iloc[-1] < recent_rsi.iloc[0]):
                    divergence.iloc[i] = -1
            
            return divergence
            
        except Exception as e:
            self.logger.error(f"Error detecting RSI divergence: {str(e)}")
            raise
    
    def calculate_rsi_levels(self, rsi_values: pd.Series) -> dict:
        """
        Calculate various RSI levels and statistics.
        
        Args:
            rsi_values: RSI values series
            
        Returns:
            Dictionary with RSI statistics
        """
        try:
            valid_rsi = rsi_values.dropna()
            
            if len(valid_rsi) == 0:
                return {}
            
            stats = {
                'current_rsi': valid_rsi.iloc[-1] if len(valid_rsi) > 0 else None,
                'average_rsi': valid_rsi.mean(),
                'rsi_std': valid_rsi.std(),
                'max_rsi': valid_rsi.max(),
                'min_rsi': valid_rsi.min(),
                'overbought_periods': (valid_rsi > 70).sum(),
                'oversold_periods': (valid_rsi < 30).sum(),
                'neutral_periods': ((valid_rsi >= 30) & (valid_rsi <= 70)).sum(),
                'total_periods': len(valid_rsi)
            }
            
            # Calculate percentages
            if stats['total_periods'] > 0:
                stats['overbought_pct'] = (stats['overbought_periods'] / stats['total_periods']) * 100
                stats['oversold_pct'] = (stats['oversold_periods'] / stats['total_periods']) * 100
                stats['neutral_pct'] = (stats['neutral_periods'] / stats['total_periods']) * 100
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error calculating RSI levels: {str(e)}")
            raise
    
    def validate_rsi(self, rsi_values: pd.Series) -> bool:
        """
        Validate RSI values are within expected range (0-100).
        
        Args:
            rsi_values: RSI values to validate
            
        Returns:
            True if all values are valid, False otherwise
        """
        try:
            valid_rsi = rsi_values.dropna()
            
            if len(valid_rsi) == 0:
                return False
            
            # Check if all values are between 0 and 100
            within_range = ((valid_rsi >= 0) & (valid_rsi <= 100)).all()
            
            if not within_range:
                self.logger.warning("RSI values found outside 0-100 range")
                invalid_values = valid_rsi[(valid_rsi < 0) | (valid_rsi > 100)]
                self.logger.warning(f"Invalid RSI values: {invalid_values.tolist()}")
            
            return within_range
            
        except Exception as e:
            self.logger.error(f"Error validating RSI: {str(e)}")
            return False
    
    def get_rsi_strength(self, rsi_value: float) -> str:
        """
        Classify RSI strength based on value.
        
        Args:
            rsi_value: Current RSI value
            
        Returns:
            String description of RSI strength
        """
        if pd.isna(rsi_value):
            return "undefined"
        elif rsi_value >= 80:
            return "extremely_overbought"
        elif rsi_value >= 70:
            return "overbought"
        elif rsi_value >= 60:
            return "strong"
        elif rsi_value >= 40:
            return "neutral"
        elif rsi_value >= 30:
            return "weak"
        elif rsi_value >= 20:
            return "oversold"
        else:
            return "extremely_oversold"


class MultiTimeframeRSI:
    """
    Calculate RSI across multiple timeframes for enhanced signal confirmation.
    """
    
    def __init__(self, timeframes: dict = None):
        """
        Initialize multi-timeframe RSI calculator.
        
        Args:
            timeframes: Dictionary of timeframe names to periods
                       e.g., {'short': 9, 'medium': 14, 'long': 21}
        """
        if timeframes is None:
            timeframes = {
                'short': 9,
                'medium': 14,
                'long': 21
            }
        
        self.timeframes = timeframes
        self.rsi_calculators = {name: RSI(period) for name, period in timeframes.items()}
        self.logger = get_logger(__name__)
    
    def calculate_all(self, prices: pd.Series) -> pd.DataFrame:
        """
        Calculate RSI for all timeframes.
        
        Args:
            prices: Price series
            
        Returns:
            DataFrame with RSI values for all timeframes
        """
        try:
            result_df = pd.DataFrame(index=prices.index)
            
            for name, rsi_calc in self.rsi_calculators.items():
                rsi_values = rsi_calc.calculate(prices)
                result_df[f'rsi_{name}'] = rsi_values
            
            return result_df
            
        except Exception as e:
            self.logger.error(f"Error calculating multi-timeframe RSI: {str(e)}")
            raise
    
    def get_consensus_signal(
        self, 
        prices: pd.Series, 
        oversold_threshold: float = 30, 
        overbought_threshold: float = 70
    ) -> pd.Series:
        """
        Get consensus signal across all timeframes.
        
        Args:
            prices: Price series
            oversold_threshold: Oversold threshold
            overbought_threshold: Overbought threshold
            
        Returns:
            Series with consensus signals (1: buy, -1: sell, 0: hold)
        """
        try:
            rsi_df = self.calculate_all(prices)
            consensus = pd.Series(index=prices.index, data=0)
            
            for i in range(len(rsi_df)):
                signals = []
                
                for timeframe in self.timeframes.keys():
                    rsi_col = f'rsi_{timeframe}'
                    if rsi_col in rsi_df.columns:
                        rsi_value = rsi_df.iloc[i][rsi_col]
                        
                        if pd.notna(rsi_value):
                            if rsi_value < oversold_threshold:
                                signals.append(1)  # Buy
                            elif rsi_value > overbought_threshold:
                                signals.append(-1)  # Sell
                            else:
                                signals.append(0)  # Hold
                
                # Determine consensus
                if len(signals) > 0:
                    avg_signal = np.mean(signals)
                    
                    if avg_signal > 0.5:
                        consensus.iloc[i] = 1  # Buy consensus
                    elif avg_signal < -0.5:
                        consensus.iloc[i] = -1  # Sell consensus
                    else:
                        consensus.iloc[i] = 0  # No consensus
            
            return consensus
            
        except Exception as e:
            self.logger.error(f"Error calculating consensus signal: {str(e)}")
            raise