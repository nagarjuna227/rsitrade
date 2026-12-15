"""
Real-Time Signal Generator Service

Continuous market monitoring service that:
1. Fetches live market data from Angel One Smart API
2. Calculates RSI indicators in real-time
3. Generates buy/sell signals based on RSI thresholds
4. Stores signals in database
5. Broadcasts signals via WebSocket
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

from src.auth.angel_one_auth import AngelOneAuth
from src.data.data_manager import DataManager
from src.data.database_manager import DatabaseManager
from src.indicators.rsi import RSI
from src.strategy.rsi_strategy import RSITradingStrategy, SignalType
from src.utils.logger import get_logger

logger = get_logger(__name__)

class RealTimeSignalGenerator:
    """
    Real-time signal generator that monitors market data and generates trading signals.
    """
    
    def __init__(self, angel_auth: AngelOneAuth, data_manager: DataManager, 
                 database_manager: DatabaseManager, websocket_manager=None):
        self.angel_auth = angel_auth
        self.data_manager = data_manager
        self.database_manager = database_manager
        self.websocket_manager = websocket_manager
        
        # Initialize RSI calculator and strategy
        self.rsi_calculator = RSI(period=14)
        self.rsi_strategy = RSITradingStrategy()
        
        # Configuration
        self.monitoring_symbols = [
            "HDFCBANK-EQ", "ICICIBANK-EQ", "SBIN-EQ", "KOTAKBANK-EQ", "AXISBANK-EQ",
            "TCS-EQ", "INFY-EQ", "WIPRO-EQ", "HCLTECH-EQ", "TECHM-EQ",
            "RELIANCE-EQ", "ONGC-EQ", "IOC-EQ", "BPCL-EQ", "HINDPETRO-EQ",
            "HINDUNILVR-EQ", "ITC-EQ", "NESTLEIND-EQ", "BRITANNIA-EQ", "DABUR-EQ",
            "MARUTI-EQ", "TATAMOTORS-EQ", "M&M-EQ", "BAJAJ-AUTO-EQ", "HEROMOTOCO-EQ"
        ]
        
        self.update_interval = 30  # seconds
        self.rsi_oversold_threshold = 30
        self.rsi_overbought_threshold = 70
        self.min_signal_gap = 300  # 5 minutes between signals for same symbol
        
        # State tracking
        self.is_running = False
        self.last_signals = {}  # symbol -> last signal timestamp
        self.price_history = {}  # symbol -> list of price data
        self.rsi_history = {}  # symbol -> list of RSI values
        
        logger.info("Real-time signal generator initialized")
    
    async def start_monitoring(self):
        """Start the real-time monitoring service."""
        if self.is_running:
            logger.warning("Signal generator is already running")
            return
        
        self.is_running = True
        logger.info(f"Starting real-time signal monitoring for {len(self.monitoring_symbols)} symbols")
        
        try:
            while self.is_running:
                await self.monitor_cycle()
                await asyncio.sleep(self.update_interval)
                
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}")
            self.is_running = False
        
        logger.info("Real-time signal monitoring stopped")
    
    def stop_monitoring(self):
        """Stop the real-time monitoring service."""
        self.is_running = False
        logger.info("Stopping real-time signal monitoring")
    
    async def monitor_cycle(self):
        """Single monitoring cycle - check all symbols for signals."""
        try:
            # Check if market is open
            if not self.is_market_open():
                logger.debug("Market is closed, skipping monitoring cycle")
                return
            
            logger.debug(f"Running monitoring cycle for {len(self.monitoring_symbols)} symbols")
            
            # Process symbols in batches to avoid overwhelming the API
            batch_size = 5
            for i in range(0, len(self.monitoring_symbols), batch_size):
                batch = self.monitoring_symbols[i:i + batch_size]
                await self.process_symbol_batch(batch)
                
                # Small delay between batches
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
    
    async def process_symbol_batch(self, symbols: List[str]):
        """Process a batch of symbols for signal generation."""
        tasks = []
        for symbol in symbols:
            task = asyncio.create_task(self.process_symbol(symbol))
            tasks.append(task)
        
        # Execute all symbol processing in parallel
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def process_symbol(self, symbol: str):
        """Process a single symbol for signal generation."""
        try:
            # Get live price data
            price_data = await self.get_live_price_data(symbol)
            if not price_data:
                return
            
            # Update price history
            self.update_price_history(symbol, price_data)
            
            # Calculate RSI if we have enough data
            rsi_value = self.calculate_current_rsi(symbol)
            if rsi_value is None:
                return
            
            # Update RSI history
            self.update_rsi_history(symbol, rsi_value)
            
            # Check for signal generation
            signal = self.check_for_signal(symbol, price_data, rsi_value)
            if signal:
                await self.handle_new_signal(signal)
                
        except Exception as e:
            logger.error(f"Error processing symbol {symbol}: {e}")
    
    async def get_live_price_data(self, symbol: str) -> Optional[Dict]:
        """Get live price data for a symbol."""
        try:
            if not self.angel_auth or not self.angel_auth.session_token:
                # Return sample data for development
                return self.generate_sample_price_data(symbol)
            
            # Get live data from Angel One API
            live_data = await self.data_manager.get_live_price(symbol)
            
            if live_data:
                return {
                    'symbol': symbol,
                    'price': float(live_data.get('ltp', 0)),
                    'open': float(live_data.get('open', 0)),
                    'high': float(live_data.get('high', 0)),
                    'low': float(live_data.get('low', 0)),
                    'volume': int(live_data.get('volume', 0)),
                    'timestamp': datetime.now()
                }
            else:
                return self.generate_sample_price_data(symbol)
                
        except Exception as e:
            logger.error(f"Error getting live price for {symbol}: {e}")
            return self.generate_sample_price_data(symbol)
    
    def generate_sample_price_data(self, symbol: str) -> Dict:
        """Generate sample price data for development."""
        base_price = 1000 + hash(symbol) % 1000
        
        # Add some realistic price movement
        if symbol in self.price_history and self.price_history[symbol]:
            last_price = self.price_history[symbol][-1]['price']
            # Small random movement
            change = (hash(f"{symbol}{datetime.now().second}") % 200 - 100) / 100
            price = last_price + change
        else:
            price = base_price
        
        return {
            'symbol': symbol,
            'price': max(1.0, price),  # Ensure price is positive
            'open': price * 0.995,
            'high': price * 1.005,
            'low': price * 0.995,
            'volume': 10000 + hash(f"{symbol}volume") % 50000,
            'timestamp': datetime.now()
        }
    
    def update_price_history(self, symbol: str, price_data: Dict):
        """Update price history for a symbol."""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append(price_data)
        
        # Keep only last 50 data points for RSI calculation
        if len(self.price_history[symbol]) > 50:
            self.price_history[symbol] = self.price_history[symbol][-50:]
    
    def calculate_current_rsi(self, symbol: str) -> Optional[float]:
        """Calculate current RSI for a symbol."""
        if symbol not in self.price_history or len(self.price_history[symbol]) < 15:
            return None
        
        try:
            # Extract closing prices
            prices = [data['price'] for data in self.price_history[symbol]]
            
            # Calculate RSI
            rsi_value = self.rsi_calculator.calculate_rsi(prices)
            return rsi_value
            
        except Exception as e:
            logger.error(f"Error calculating RSI for {symbol}: {e}")
            return None
    
    def update_rsi_history(self, symbol: str, rsi_value: float):
        """Update RSI history for a symbol."""
        if symbol not in self.rsi_history:
            self.rsi_history[symbol] = []
        
        self.rsi_history[symbol].append({
            'rsi': rsi_value,
            'timestamp': datetime.now()
        })
        
        # Keep only last 20 RSI values
        if len(self.rsi_history[symbol]) > 20:
            self.rsi_history[symbol] = self.rsi_history[symbol][-20:]
    
    def check_for_signal(self, symbol: str, price_data: Dict, rsi_value: float) -> Optional[Dict]:
        """Check if current conditions generate a trading signal."""
        current_time = datetime.now()
        
        # Check if enough time has passed since last signal
        if symbol in self.last_signals:
            time_since_last = (current_time - self.last_signals[symbol]).total_seconds()
            if time_since_last < self.min_signal_gap:
                return None
        
        signal_type = None
        
        # RSI-based signal logic
        if rsi_value <= self.rsi_oversold_threshold:
            signal_type = 'BUY'
        elif rsi_value >= self.rsi_overbought_threshold:
            signal_type = 'SELL'
        
        if signal_type:
            signal = {
                'id': f"signal_{symbol}_{int(current_time.timestamp())}",
                'symbol': symbol,
                'signal_type': signal_type,
                'rsi_value': rsi_value,
                'price': price_data['price'],
                'timestamp': current_time,
                'executed': False,
                'confidence': self.calculate_signal_confidence(symbol, rsi_value),
                'metadata': {
                    'volume': price_data['volume'],
                    'high': price_data['high'],
                    'low': price_data['low'],
                    'open': price_data['open']
                }
            }
            
            # Update last signal time
            self.last_signals[symbol] = current_time
            
            logger.info(f"Generated {signal_type} signal for {symbol} at ₹{price_data['price']:.2f} (RSI: {rsi_value:.1f})")
            return signal
        
        return None
    
    def calculate_signal_confidence(self, symbol: str, rsi_value: float) -> float:
        """Calculate confidence score for a signal."""
        # Base confidence on how extreme the RSI value is
        if rsi_value <= 20 or rsi_value >= 80:
            confidence = 0.9  # High confidence for extreme RSI
        elif rsi_value <= 25 or rsi_value >= 75:
            confidence = 0.8  # Good confidence
        elif rsi_value <= 30 or rsi_value >= 70:
            confidence = 0.7  # Medium confidence
        else:
            confidence = 0.5  # Low confidence
        
        # Adjust based on RSI trend
        if symbol in self.rsi_history and len(self.rsi_history[symbol]) >= 3:
            recent_rsi = [r['rsi'] for r in self.rsi_history[symbol][-3:]]
            
            # If RSI is trending in signal direction, increase confidence
            if rsi_value <= 30 and all(recent_rsi[i] >= recent_rsi[i+1] for i in range(len(recent_rsi)-1)):
                confidence += 0.1  # RSI trending down for buy signal
            elif rsi_value >= 70 and all(recent_rsi[i] <= recent_rsi[i+1] for i in range(len(recent_rsi)-1)):
                confidence += 0.1  # RSI trending up for sell signal
        
        return min(1.0, confidence)
    
    async def handle_new_signal(self, signal: Dict):
        """Handle a newly generated signal."""
        try:
            # Store signal in database
            await self.store_signal_in_database(signal)
            
            # Broadcast signal via WebSocket
            await self.broadcast_signal(signal)
            
            logger.info(f"Processed new signal: {signal['signal_type']} {signal['symbol']} "
                       f"at ₹{signal['price']:.2f} (RSI: {signal['rsi_value']:.1f}, "
                       f"Confidence: {signal['confidence']:.1%})")
            
        except Exception as e:
            logger.error(f"Error handling new signal: {e}")
    
    async def store_signal_in_database(self, signal: Dict):
        """Store signal in database."""
        try:
            if self.database_manager:
                await self.database_manager.store_signal(
                    symbol=signal['symbol'],
                    signal_type=signal['signal_type'],
                    price=signal['price'],
                    rsi_value=signal['rsi_value'],
                    timestamp=signal['timestamp'],
                    confidence=signal['confidence'],
                    metadata=signal['metadata']
                )
        except Exception as e:
            logger.error(f"Error storing signal in database: {e}")
    
    async def broadcast_signal(self, signal: Dict):
        """Broadcast signal via WebSocket."""
        try:
            if self.websocket_manager:
                message = {
                    'type': 'signal_alert',
                    'symbol': signal['symbol'],
                    'signal_type': signal['signal_type'],
                    'price': signal['price'],
                    'rsi': signal['rsi_value'],
                    'confidence': signal['confidence'],
                    'timestamp': signal['timestamp'].isoformat()
                }
                
                # Broadcast to all connected clients
                await self.websocket_manager.broadcast_to_all(json.dumps(message))
                
                # Broadcast to symbol-specific subscribers
                await self.websocket_manager.broadcast_to_symbol(
                    signal['symbol'], 
                    json.dumps(message)
                )
                
        except Exception as e:
            logger.error(f"Error broadcasting signal: {e}")
    
    def is_market_open(self) -> bool:
        """Check if the market is currently open."""
        now = datetime.now()
        
        # Check if it's a weekday (Monday=0, Sunday=6)
        if now.weekday() >= 5:  # Saturday or Sunday
            return False
        
        # Check market hours (9:15 AM to 3:30 PM IST)
        market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
        market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
        
        return market_open <= now <= market_close
    
    def get_monitoring_status(self) -> Dict:
        """Get current monitoring status."""
        return {
            'is_running': self.is_running,
            'monitored_symbols': len(self.monitoring_symbols),
            'symbols_with_data': len(self.price_history),
            'total_signals_today': len(self.last_signals),
            'market_open': self.is_market_open(),
            'update_interval': self.update_interval,
            'last_update': datetime.now().isoformat()
        }
    
    def get_symbol_status(self, symbol: str) -> Optional[Dict]:
        """Get status for a specific symbol."""
        if symbol not in self.price_history:
            return None
        
        latest_price = self.price_history[symbol][-1] if self.price_history[symbol] else None
        latest_rsi = self.rsi_history[symbol][-1] if symbol in self.rsi_history and self.rsi_history[symbol] else None
        last_signal = self.last_signals.get(symbol)
        
        return {
            'symbol': symbol,
            'latest_price': latest_price,
            'latest_rsi': latest_rsi,
            'last_signal_time': last_signal.isoformat() if last_signal else None,
            'data_points': len(self.price_history[symbol]),
            'rsi_points': len(self.rsi_history.get(symbol, []))
        }


# Global signal generator instance
signal_generator = None

def get_signal_generator() -> Optional[RealTimeSignalGenerator]:
    """Get the global signal generator instance."""
    return signal_generator

def initialize_signal_generator(angel_auth: AngelOneAuth, data_manager: DataManager, 
                              database_manager: DatabaseManager, websocket_manager=None) -> RealTimeSignalGenerator:
    """Initialize the global signal generator."""
    global signal_generator
    signal_generator = RealTimeSignalGenerator(
        angel_auth=angel_auth,
        data_manager=data_manager,
        database_manager=database_manager,
        websocket_manager=websocket_manager
    )
    return signal_generator