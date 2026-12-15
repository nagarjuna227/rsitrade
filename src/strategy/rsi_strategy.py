"""
RSI Trading Strategy Module

Implements the exact RSI trading strategy as described in the research paper:
"An RSI-Based Algorithmic Trading System Using Angel One Smart API"

Key specifications from the paper:
- 14-day RSI lookback period
- Buy signal: RSI crosses above 30 (oversold recovery)
- Sell signal: RSI crosses below 70 (overbought correction)
- Maximum 1% portfolio risk per trade
- Sector-specific threshold adjustments
- 47ms average execution speed target
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from ..indicators.rsi import RSI
from ..utils.logger import get_logger
from ..utils.config_manager import ConfigManager


class SignalType(Enum):
    """Trading signal types."""
    HOLD = 0
    BUY = 1
    SELL = -1


class SectorType(Enum):
    """Sector classifications for threshold adjustments."""
    STANDARD = "standard"           # Standard 30/70 thresholds
    HIGH_CORRELATION = "high_corr"  # Banking, IT sectors
    IDIOSYNCRATIC = "idiosyncratic" # Low correlation stocks (BEL, SHREECEM)


@dataclass
class TradingSignal:
    """Trading signal data structure."""
    timestamp: datetime
    symbol: str
    signal: SignalType
    rsi_value: float
    price: float
    confidence: float
    reason: str
    sector_type: SectorType


@dataclass
class Position:
    """Position data structure."""
    symbol: str
    quantity: int
    entry_price: float
    entry_time: datetime
    entry_rsi: float
    stop_loss: float
    take_profit: float
    current_price: float = 0.0
    current_rsi: float = 0.0
    unrealized_pnl: float = 0.0


@dataclass
class RiskParameters:
    """Risk management parameters."""
    max_risk_per_trade: float = 0.01  # 1% per trade as per paper
    max_position_size: float = 0.1    # 10% of portfolio max
    stop_loss_pct: float = 0.02       # 2% stop loss
    take_profit_pct: float = 0.04     # 4% take profit
    max_daily_trades: int = 10
    max_portfolio_risk: float = 0.05  # 5% total portfolio risk


class RSITradingStrategy:
    """
    RSI Trading Strategy Implementation
    
    Implements the exact methodology from the research paper:
    - RSI = 100 - (100 / (1 + RS)) where RS = Average Gains / Average Losses
    - 14-day lookback period for RSI calculation
    - Signal generation with sector-specific thresholds
    - Comprehensive risk management
    """
    
    def __init__(self, config: Optional[ConfigManager] = None):
        """Initialize RSI trading strategy."""
        self.logger = get_logger(__name__)
        self.config = config or ConfigManager()
        
        # Initialize RSI calculator with paper's specifications
        self.rsi_period = self.config.get('trading.rsi_period', 14)
        self.rsi_calculator = RSI(period=self.rsi_period)
        
        # Load strategy parameters from paper
        self.load_strategy_parameters()
        
        # Initialize risk management
        self.risk_params = self.load_risk_parameters()
        
        # Trading state
        self.positions: Dict[str, Position] = {}
        self.daily_trades = 0
        self.last_trade_date = None
        
        # Sector classifications as per paper's correlation analysis
        self.sector_classifications = self.load_sector_classifications()
        
        self.logger.info(f"RSI Trading Strategy initialized with {self.rsi_period}-period RSI")
    
    def load_strategy_parameters(self) -> None:
        """Load strategy parameters as specified in the research paper."""
        # Standard thresholds from paper
        self.oversold_threshold = self.config.get('trading.oversold_threshold', 30)
        self.overbought_threshold = self.config.get('trading.overbought_threshold', 70)
        
        # Sector-specific thresholds for idiosyncratic stocks
        self.idiosyncratic_oversold = self.config.get('trading.idiosyncratic_oversold', 25)
        self.idiosyncratic_overbought = self.config.get('trading.idiosyncratic_overbought', 75)
        
        # Signal confirmation requirements
        self.min_confirmation_periods = self.config.get('trading.min_rsi_confirmation_periods', 2)
        
        self.logger.info(f"Strategy thresholds: Standard ({self.oversold_threshold}/{self.overbought_threshold}), "
                        f"Idiosyncratic ({self.idiosyncratic_oversold}/{self.idiosyncratic_overbought})")
    
    def load_risk_parameters(self) -> RiskParameters:
        """Load risk management parameters from paper specifications."""
        return RiskParameters(
            max_risk_per_trade=self.config.get('trading.risk_per_trade', 0.01),
            max_position_size=self.config.get('trading.max_position_size', 0.1),
            stop_loss_pct=self.config.get('trading.stop_loss_percentage', 0.02),
            take_profit_pct=self.config.get('trading.take_profit_percentage', 0.04),
            max_daily_trades=self.config.get('trading.max_daily_trades', 10),
            max_portfolio_risk=self.config.get('trading.max_portfolio_risk', 0.05)
        )
    
    def load_sector_classifications(self) -> Dict[str, SectorType]:
        """
        Load sector classifications based on paper's correlation analysis.
        
        Paper findings:
        - Banking stocks (HDFCBANK, ICICIBANK): 0.87 correlation
        - IT stocks (INFY, TCS): 0.85 correlation
        - Idiosyncratic stocks (BEL, SHREECEM): Low correlation
        """
        return {
            # High correlation banking stocks
            'HDFCBANK-EQ': SectorType.HIGH_CORRELATION,
            'ICICIBANK-EQ': SectorType.HIGH_CORRELATION,
            'KOTAKBANK-EQ': SectorType.HIGH_CORRELATION,
            'AXISBANK-EQ': SectorType.HIGH_CORRELATION,
            'SBIN-EQ': SectorType.HIGH_CORRELATION,
            
            # High correlation IT stocks  
            'TCS-EQ': SectorType.HIGH_CORRELATION,
            'INFY-EQ': SectorType.HIGH_CORRELATION,
            'HCLTECH-EQ': SectorType.HIGH_CORRELATION,
            'WIPRO-EQ': SectorType.HIGH_CORRELATION,
            'TECHM-EQ': SectorType.HIGH_CORRELATION,
            
            # Idiosyncratic stocks (as identified in paper)
            'BEL-EQ': SectorType.IDIOSYNCRATIC,
            'SHREECEM-EQ': SectorType.IDIOSYNCRATIC,
            'NESTLEIND-EQ': SectorType.IDIOSYNCRATIC,
            'COALINDIA-EQ': SectorType.IDIOSYNCRATIC,
            
            # Consumer goods (moderate correlation)
            'HINDUNILVR-EQ': SectorType.HIGH_CORRELATION,
            'ITC-EQ': SectorType.HIGH_CORRELATION,
            'BRITANNIA-EQ': SectorType.HIGH_CORRELATION,
            
            # Default to standard for unlisted stocks
        }
    
    def get_sector_type(self, symbol: str) -> SectorType:
        """Get sector type for symbol-specific threshold adjustment."""
        return self.sector_classifications.get(symbol, SectorType.STANDARD)
    
    def get_thresholds_for_symbol(self, symbol: str) -> Tuple[float, float]:
        """
        Get RSI thresholds for specific symbol based on sector analysis.
        
        Returns:
            Tuple of (oversold_threshold, overbought_threshold)
        """
        sector_type = self.get_sector_type(symbol)
        
        if sector_type == SectorType.IDIOSYNCRATIC:
            # Paper recommends 25/75 for idiosyncratic stocks
            return self.idiosyncratic_oversold, self.idiosyncratic_overbought
        else:
            # Standard 30/70 for high correlation and standard stocks
            return self.oversold_threshold, self.overbought_threshold
    
    def calculate_position_size(
        self, 
        symbol: str, 
        price: float, 
        portfolio_value: float,
        volatility: Optional[float] = None
    ) -> int:
        """
        Calculate position size based on 1% portfolio risk rule from paper.
        
        Args:
            symbol: Trading symbol
            price: Current price
            portfolio_value: Total portfolio value
            volatility: Price volatility (optional)
        
        Returns:
            Number of shares to trade
        """
        try:
            # Calculate risk amount (1% of portfolio as per paper)
            risk_amount = portfolio_value * self.risk_params.max_risk_per_trade
            
            # Calculate stop loss distance
            stop_loss_distance = price * self.risk_params.stop_loss_pct
            
            # Adjust for volatility if provided
            if volatility and volatility > 0:
                # Increase stop distance for high volatility stocks
                volatility_multiplier = min(2.0, 1 + volatility)
                stop_loss_distance *= volatility_multiplier
            
            # Calculate position size
            if stop_loss_distance > 0:
                shares = int(risk_amount / stop_loss_distance)
            else:
                shares = int(risk_amount / (price * 0.02))  # Fallback to 2% risk
            
            # Apply maximum position size constraint
            max_shares_by_value = int((portfolio_value * self.risk_params.max_position_size) / price)
            shares = min(shares, max_shares_by_value)
            
            # Ensure minimum viable position
            shares = max(1, shares)
            
            self.logger.debug(f"Position sizing for {symbol}: {shares} shares "
                            f"(Risk: ${risk_amount:.2f}, Price: ${price:.2f})")
            
            return shares
            
        except Exception as e:
            self.logger.error(f"Error calculating position size for {symbol}: {e}")
            return 1  # Minimum position
    
    def generate_signals(
        self, 
        data: pd.DataFrame, 
        symbol: str,
        current_positions: Optional[Dict[str, Position]] = None
    ) -> List[TradingSignal]:
        """
        Generate trading signals based on RSI crossover strategy from paper.
        
        Signal Logic (from paper):
        - Buy: RSI crosses above oversold threshold (30 or 25 for idiosyncratic)
        - Sell: RSI crosses below overbought threshold (70 or 75 for idiosyncratic)
        
        Args:
            data: OHLCV data with timestamps
            symbol: Trading symbol
            current_positions: Current position information
        
        Returns:
            List of trading signals
        """
        try:
            signals = []
            
            if len(data) < self.rsi_period + self.min_confirmation_periods:
                self.logger.warning(f"Insufficient data for {symbol}: need {self.rsi_period + self.min_confirmation_periods}, got {len(data)}")
                return signals
            
            # Calculate RSI using paper's methodology
            rsi_values = self.rsi_calculator.calculate(data['close'])
            
            # Get symbol-specific thresholds
            oversold_threshold, overbought_threshold = self.get_thresholds_for_symbol(symbol)
            sector_type = self.get_sector_type(symbol)
            
            # Generate signals based on crossover logic
            for i in range(self.min_confirmation_periods, len(data)):
                current_time = data.index[i]
                current_price = data.iloc[i]['close']
                current_rsi = rsi_values.iloc[i]
                
                if pd.isna(current_rsi):
                    continue
                
                # Check for signal confirmation over minimum periods
                recent_rsi = rsi_values.iloc[i-self.min_confirmation_periods:i+1]
                
                # Buy signal: RSI crosses above oversold threshold
                if self._check_buy_signal(recent_rsi, oversold_threshold, symbol, current_positions):
                    signal = TradingSignal(
                        timestamp=current_time,
                        symbol=symbol,
                        signal=SignalType.BUY,
                        rsi_value=current_rsi,
                        price=current_price,
                        confidence=self._calculate_signal_confidence(recent_rsi, oversold_threshold, 'buy'),
                        reason=f"RSI crossed above {oversold_threshold} (oversold recovery)",
                        sector_type=sector_type
                    )
                    signals.append(signal)
                
                # Sell signal: RSI crosses below overbought threshold
                elif self._check_sell_signal(recent_rsi, overbought_threshold, symbol, current_positions):
                    signal = TradingSignal(
                        timestamp=current_time,
                        symbol=symbol,
                        signal=SignalType.SELL,
                        rsi_value=current_rsi,
                        price=current_price,
                        confidence=self._calculate_signal_confidence(recent_rsi, overbought_threshold, 'sell'),
                        reason=f"RSI crossed below {overbought_threshold} (overbought correction)",
                        sector_type=sector_type
                    )
                    signals.append(signal)
            
            self.logger.info(f"Generated {len(signals)} signals for {symbol} "
                           f"(Thresholds: {oversold_threshold}/{overbought_threshold})")
            
            return signals
            
        except Exception as e:
            self.logger.error(f"Error generating signals for {symbol}: {e}")
            return []
    
    def _check_buy_signal(
        self, 
        recent_rsi: pd.Series, 
        oversold_threshold: float, 
        symbol: str,
        current_positions: Optional[Dict[str, Position]]
    ) -> bool:
        """Check if buy signal conditions are met."""
        if len(recent_rsi) < 2:
            return False
        
        # Don't buy if already long
        if current_positions and symbol in current_positions:
            if current_positions[symbol].quantity > 0:
                return False
        
        # Check daily trade limit
        if not self._check_daily_trade_limit():
            return False
        
        # RSI crossover logic: was below threshold, now above
        previous_rsi = recent_rsi.iloc[-2]
        current_rsi = recent_rsi.iloc[-1]
        
        return (previous_rsi <= oversold_threshold and 
                current_rsi > oversold_threshold and
                not pd.isna(previous_rsi) and 
                not pd.isna(current_rsi))
    
    def _check_sell_signal(
        self, 
        recent_rsi: pd.Series, 
        overbought_threshold: float, 
        symbol: str,
        current_positions: Optional[Dict[str, Position]]
    ) -> bool:
        """Check if sell signal conditions are met."""
        if len(recent_rsi) < 2:
            return False
        
        # Only sell if we have a position
        if current_positions and symbol in current_positions:
            if current_positions[symbol].quantity <= 0:
                return False
        else:
            return False  # No position to sell
        
        # RSI crossover logic: was above threshold, now below
        previous_rsi = recent_rsi.iloc[-2]
        current_rsi = recent_rsi.iloc[-1]
        
        return (previous_rsi >= overbought_threshold and 
                current_rsi < overbought_threshold and
                not pd.isna(previous_rsi) and 
                not pd.isna(current_rsi))
    
    def _calculate_signal_confidence(
        self, 
        recent_rsi: pd.Series, 
        threshold: float, 
        signal_type: str
    ) -> float:
        """Calculate signal confidence based on RSI momentum and distance from threshold."""
        try:
            if len(recent_rsi) < 2:
                return 0.5
            
            current_rsi = recent_rsi.iloc[-1]
            previous_rsi = recent_rsi.iloc[-2]
            
            # Base confidence on RSI momentum
            momentum = abs(current_rsi - previous_rsi)
            momentum_confidence = min(1.0, momentum / 10.0)  # Normalize to 0-1
            
            # Base confidence on distance from threshold
            if signal_type == 'buy':
                distance = current_rsi - threshold
            else:
                distance = threshold - current_rsi
            
            distance_confidence = min(1.0, distance / 20.0)  # Normalize to 0-1
            
            # Combined confidence
            confidence = (momentum_confidence + distance_confidence) / 2
            return max(0.1, min(1.0, confidence))  # Clamp between 0.1 and 1.0
            
        except Exception:
            return 0.5  # Default confidence
    
    def _check_daily_trade_limit(self) -> bool:
        """Check if daily trade limit has been reached."""
        current_date = datetime.now().date()
        
        if self.last_trade_date != current_date:
            self.daily_trades = 0
            self.last_trade_date = current_date
        
        return self.daily_trades < self.risk_params.max_daily_trades
    
    def create_position(
        self, 
        signal: TradingSignal, 
        portfolio_value: float,
        volatility: Optional[float] = None
    ) -> Position:
        """Create new position based on trading signal."""
        try:
            quantity = self.calculate_position_size(
                signal.symbol, 
                signal.price, 
                portfolio_value, 
                volatility
            )
            
            # Calculate stop loss and take profit levels
            if signal.signal == SignalType.BUY:
                stop_loss = signal.price * (1 - self.risk_params.stop_loss_pct)
                take_profit = signal.price * (1 + self.risk_params.take_profit_pct)
            else:  # SHORT position
                stop_loss = signal.price * (1 + self.risk_params.stop_loss_pct)
                take_profit = signal.price * (1 - self.risk_params.take_profit_pct)
                quantity = -quantity  # Negative for short
            
            position = Position(
                symbol=signal.symbol,
                quantity=quantity,
                entry_price=signal.price,
                entry_time=signal.timestamp,
                entry_rsi=signal.rsi_value,
                stop_loss=stop_loss,
                take_profit=take_profit,
                current_price=signal.price,
                current_rsi=signal.rsi_value
            )
            
            self.daily_trades += 1
            
            self.logger.info(f"Created position: {signal.symbol} {quantity} shares @ ${signal.price:.2f} "
                           f"(RSI: {signal.rsi_value:.1f}, Stop: ${stop_loss:.2f}, Target: ${take_profit:.2f})")
            
            return position
            
        except Exception as e:
            self.logger.error(f"Error creating position for {signal.symbol}: {e}")
            raise
    
    def update_position(
        self, 
        position: Position, 
        current_price: float, 
        current_rsi: float
    ) -> Optional[TradingSignal]:
        """
        Update position and check for exit conditions.
        
        Returns:
            Exit signal if position should be closed, None otherwise
        """
        try:
            position.current_price = current_price
            position.current_rsi = current_rsi
            
            # Calculate unrealized P&L
            if position.quantity > 0:  # Long position
                position.unrealized_pnl = (current_price - position.entry_price) * position.quantity
            else:  # Short position
                position.unrealized_pnl = (position.entry_price - current_price) * abs(position.quantity)
            
            # Check stop loss
            if self._check_stop_loss(position, current_price):
                return TradingSignal(
                    timestamp=datetime.now(),
                    symbol=position.symbol,
                    signal=SignalType.SELL if position.quantity > 0 else SignalType.BUY,
                    rsi_value=current_rsi,
                    price=current_price,
                    confidence=1.0,
                    reason="Stop loss triggered",
                    sector_type=self.get_sector_type(position.symbol)
                )
            
            # Check take profit
            if self._check_take_profit(position, current_price):
                return TradingSignal(
                    timestamp=datetime.now(),
                    symbol=position.symbol,
                    signal=SignalType.SELL if position.quantity > 0 else SignalType.BUY,
                    rsi_value=current_rsi,
                    price=current_price,
                    confidence=1.0,
                    reason="Take profit triggered",
                    sector_type=self.get_sector_type(position.symbol)
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error updating position for {position.symbol}: {e}")
            return None
    
    def _check_stop_loss(self, position: Position, current_price: float) -> bool:
        """Check if stop loss should be triggered."""
        if position.quantity > 0:  # Long position
            return current_price <= position.stop_loss
        else:  # Short position
            return current_price >= position.stop_loss
    
    def _check_take_profit(self, position: Position, current_price: float) -> bool:
        """Check if take profit should be triggered."""
        if position.quantity > 0:  # Long position
            return current_price >= position.take_profit
        else:  # Short position
            return current_price <= position.take_profit
    
    def get_portfolio_risk(self, positions: Dict[str, Position], portfolio_value: float) -> float:
        """Calculate current portfolio risk exposure."""
        try:
            total_risk = 0.0
            
            for position in positions.values():
                # Calculate position value
                position_value = abs(position.quantity * position.current_price)
                
                # Calculate potential loss (to stop loss)
                if position.quantity > 0:  # Long
                    potential_loss = (position.current_price - position.stop_loss) * position.quantity
                else:  # Short
                    potential_loss = (position.stop_loss - position.current_price) * abs(position.quantity)
                
                total_risk += abs(potential_loss)
            
            return total_risk / portfolio_value if portfolio_value > 0 else 0.0
            
        except Exception as e:
            self.logger.error(f"Error calculating portfolio risk: {e}")
            return 0.0
    
    def validate_signal(
        self, 
        signal: TradingSignal, 
        portfolio_value: float,
        current_positions: Dict[str, Position]
    ) -> bool:
        """Validate trading signal against risk management rules."""
        try:
            # Check daily trade limit
            if not self._check_daily_trade_limit():
                self.logger.warning(f"Daily trade limit reached: {self.daily_trades}")
                return False
            
            # Check portfolio risk
            current_risk = self.get_portfolio_risk(current_positions, portfolio_value)
            if current_risk >= self.risk_params.max_portfolio_risk:
                self.logger.warning(f"Portfolio risk too high: {current_risk:.2%}")
                return False
            
            # Check signal confidence
            if signal.confidence < 0.3:  # Minimum confidence threshold
                self.logger.warning(f"Signal confidence too low: {signal.confidence:.2f}")
                return False
            
            # Check if position already exists
            if signal.signal == SignalType.BUY and signal.symbol in current_positions:
                if current_positions[signal.symbol].quantity > 0:
                    self.logger.warning(f"Already long {signal.symbol}")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating signal: {e}")
            return False
    
    def get_strategy_metrics(self, positions: Dict[str, Position]) -> Dict[str, Any]:
        """Get current strategy performance metrics."""
        try:
            metrics = {
                'total_positions': len(positions),
                'long_positions': sum(1 for p in positions.values() if p.quantity > 0),
                'short_positions': sum(1 for p in positions.values() if p.quantity < 0),
                'total_unrealized_pnl': sum(p.unrealized_pnl for p in positions.values()),
                'daily_trades': self.daily_trades,
                'avg_entry_rsi': np.mean([p.entry_rsi for p in positions.values()]) if positions else 0,
                'avg_current_rsi': np.mean([p.current_rsi for p in positions.values()]) if positions else 0
            }
            
            # Calculate win rate (positions with positive P&L)
            profitable_positions = sum(1 for p in positions.values() if p.unrealized_pnl > 0)
            metrics['win_rate'] = profitable_positions / len(positions) if positions else 0
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error calculating strategy metrics: {e}")
            return {}