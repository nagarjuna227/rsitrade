"""
Data Manager Module

Handles historical data retrieval and real-time data streaming from Angel One Smart API.
Implements the data acquisition pipeline described in the research paper.
"""

import os
import json
import time
import threading
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
import pandas as pd
import requests
import websocket

from ..auth.angel_one_auth import AngelOneAuth
from ..utils.config_manager import ConfigManager
from ..utils.logger import get_logger


class DataManager:
    """
    Manages data acquisition from Angel One Smart API.
    
    Features:
    - Historical OHLCV data retrieval
    - Real-time data streaming via WebSocket
    - Data cleaning and preprocessing
    - NIFTY 50 symbol management
    """
    
    def __init__(self, auth: Optional[AngelOneAuth] = None, config: Optional[ConfigManager] = None):
        """
        Initialize data manager.
        
        Args:
            auth: Angel One authentication instance
            config: Configuration manager instance
        """
        self.logger = get_logger(__name__)
        self.config = config or ConfigManager()
        self.auth = auth or AngelOneAuth()
        
        # API endpoints
        self.base_url = self.config.get('angel_one.base_url')
        self.historical_data_url = "/rest/secure/angelbroking/historical/v1/getCandleData"
        self.websocket_url = "wss://smartapiws.angelone.in/websocket"
        
        # Data configuration
        self.default_interval = self.config.get('data.default_interval', '5minute')
        self.symbols = self.config.get('data.symbols', [])
        
        # WebSocket related
        self.ws = None
        self.ws_thread = None
        self.is_streaming = False
        self.stream_callbacks = {}
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 0.1  # 100ms between requests
        
        # Data storage
        self.historical_data_cache = {}
        self.real_time_data = {}
    
    def _rate_limit(self) -> None:
        """Enforce rate limiting for API requests."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def get_historical_data(
        self,
        symbol: str,
        interval: str = None,
        from_date: str = None,
        to_date: str = None,
        period: str = "1y"
    ) -> pd.DataFrame:
        """
        Retrieve historical OHLCV data for a symbol.
        
        Args:
            symbol: Trading symbol (e.g., 'RELIANCE-EQ')
            interval: Data interval ('1minute', '5minute', '15minute', '1hour', '1day')
            from_date: Start date in 'YYYY-MM-DD' format
            to_date: End date in 'YYYY-MM-DD' format
            period: Period for data ('1y', '2y', '5y') if dates not specified
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            if not self.auth.is_authenticated():
                self.auth.authenticate()
            
            # Use default interval if not specified
            if interval is None:
                interval = self.default_interval
            
            # Calculate dates if not provided
            if not from_date or not to_date:
                to_date = datetime.now().strftime('%Y-%m-%d')
                
                if period == "1y":
                    from_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
                elif period == "2y":
                    from_date = (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d')
                elif period == "5y":
                    from_date = (datetime.now() - timedelta(days=1825)).strftime('%Y-%m-%d')
                else:
                    from_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
            
            # Check cache first
            cache_key = f"{symbol}_{interval}_{from_date}_{to_date}"
            if cache_key in self.historical_data_cache:
                self.logger.debug(f"Returning cached data for {symbol}")
                return self.historical_data_cache[cache_key]
            
            # Get symbol token (this would need to be implemented based on Angel One's symbol master)
            symbol_token = self._get_symbol_token(symbol)
            if not symbol_token:
                raise ValueError(f"Could not find token for symbol: {symbol}")
            
            # Prepare request payload
            payload = {
                "exchange": self._get_exchange_for_symbol(symbol),
                "symboltoken": symbol_token,
                "interval": interval,
                "fromdate": from_date + " 09:15",
                "todate": to_date + " 15:30"
            }
            
            # Rate limiting
            self._rate_limit()
            
            # Make API request
            url = f"{self.base_url}{self.historical_data_url}"
            headers = self.auth.get_headers()
            
            self.logger.info(f"Fetching historical data for {symbol} from {from_date} to {to_date}")
            
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=30
            )
            
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') and data.get('data'):
                # Convert to DataFrame
                df = self._process_historical_data(data['data'], symbol)
                
                # Cache the data
                self.historical_data_cache[cache_key] = df
                
                self.logger.info(f"Retrieved {len(df)} records for {symbol}")
                return df
            else:
                error_msg = data.get('message', 'Failed to retrieve historical data')
                raise Exception(f"Angel One API error: {error_msg}")
                
        except Exception as e:
            self.logger.error(f"Error retrieving historical data for {symbol}: {str(e)}")
            raise
    
    def _get_symbol_token(self, symbol: str) -> Optional[str]:
        """
        Get symbol token from Angel One's symbol master.
        
        Note: This is a simplified implementation. In practice, you would
        need to download and parse Angel One's symbol master file.
        """
        # This is a placeholder implementation
        # You would need to implement proper symbol token lookup
        symbol_tokens = {
            'RELIANCE-EQ': '2885',
            'TCS-EQ': '11536',
            'HDFCBANK-EQ': '1333',
            'HINDUNILVR-EQ': '356',
            'INFY-EQ': '1594',
            'ICICIBANK-EQ': '4963',
            'HDFC-EQ': '1330',
            'KOTAKBANK-EQ': '1922',
            'BHARTIARTL-EQ': '10604',
            'ITC-EQ': '424'
        }
        
        return symbol_tokens.get(symbol)
    
    def _get_exchange_for_symbol(self, symbol: str) -> str:
        """Get exchange for symbol."""
        if symbol.endswith('-EQ'):
            return 'NSE'
        elif symbol.endswith('-FUT'):
            return 'NFO'
        else:
            return 'NSE'  # Default to NSE
    
    def _process_historical_data(self, raw_data: List[List], symbol: str) -> pd.DataFrame:
        """
        Process raw historical data into a clean DataFrame.
        
        Args:
            raw_data: Raw data from Angel One API
            symbol: Symbol name
            
        Returns:
            Processed DataFrame with OHLCV data
        """
        try:
            # Convert to DataFrame
            df = pd.DataFrame(raw_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            
            # Convert timestamp to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Convert price and volume columns to numeric
            price_columns = ['open', 'high', 'low', 'close']
            for col in price_columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
            
            # Add symbol column
            df['symbol'] = symbol
            
            # Set timestamp as index
            df.set_index('timestamp', inplace=True)
            
            # Sort by timestamp
            df.sort_index(inplace=True)
            
            # Data cleaning
            df = self._clean_data(df)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error processing historical data: {str(e)}")
            raise
    
    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate data.
        
        Args:
            df: Raw DataFrame
            
        Returns:
            Cleaned DataFrame
        """
        try:
            # Remove rows with missing values
            df = df.dropna()
            
            # Remove invalid prices (negative or zero)
            df = df[(df['open'] > 0) & (df['high'] > 0) & (df['low'] > 0) & (df['close'] > 0)]
            
            # Validate OHLC relationship
            valid_ohlc = (
                (df['high'] >= df['open']) &
                (df['high'] >= df['close']) &
                (df['low'] <= df['open']) &
                (df['low'] <= df['close']) &
                (df['high'] >= df['low'])
            )
            
            df = df[valid_ohlc]
            
            # Remove outliers (price changes > 20% in one period)
            df['price_change'] = df['close'].pct_change()
            df = df[abs(df['price_change']) <= 0.20]
            df = df.drop('price_change', axis=1)
            
            self.logger.debug(f"Data cleaning complete. Rows remaining: {len(df)}")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error cleaning data: {str(e)}")
            return df
    
    def get_multiple_symbols_data(
        self,
        symbols: List[str] = None,
        interval: str = None,
        period: str = "1y"
    ) -> Dict[str, pd.DataFrame]:
        """
        Get historical data for multiple symbols.
        
        Args:
            symbols: List of symbols. If None, uses configured symbols.
            interval: Data interval
            period: Time period
            
        Returns:
            Dictionary mapping symbols to DataFrames
        """
        if symbols is None:
            symbols = self.symbols
        
        if not symbols:
            raise ValueError("No symbols specified")
        
        data_dict = {}
        
        for symbol in symbols:
            try:
                self.logger.info(f"Fetching data for {symbol}")
                df = self.get_historical_data(symbol, interval, period=period)
                data_dict[symbol] = df
                
                # Small delay between requests to avoid rate limiting
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Failed to fetch data for {symbol}: {str(e)}")
                continue
        
        self.logger.info(f"Successfully fetched data for {len(data_dict)} symbols")
        return data_dict
    
    def start_real_time_stream(self, symbols: List[str], callback: Callable[[Dict], None]) -> None:
        """
        Start real-time data streaming via WebSocket.
        
        Args:
            symbols: List of symbols to stream
            callback: Function to handle incoming data
        """
        try:
            if self.is_streaming:
                self.logger.warning("Real-time stream already active")
                return
            
            if not self.auth.is_authenticated():
                self.auth.authenticate()
            
            # Store callback
            for symbol in symbols:
                self.stream_callbacks[symbol] = callback
            
            # Start WebSocket connection
            self._start_websocket(symbols)
            
            self.logger.info(f"Started real-time streaming for {len(symbols)} symbols")
            
        except Exception as e:
            self.logger.error(f"Error starting real-time stream: {str(e)}")
            raise
    
    def _start_websocket(self, symbols: List[str]) -> None:
        """Start WebSocket connection for real-time data."""
        try:
            # Create WebSocket connection
            self.ws = websocket.WebSocketApp(
                self.websocket_url,
                on_open=lambda ws: self._on_websocket_open(ws, symbols),
                on_message=self._on_websocket_message,
                on_error=self._on_websocket_error,
                on_close=self._on_websocket_close
            )
            
            # Start WebSocket in separate thread
            self.ws_thread = threading.Thread(target=self.ws.run_forever)
            self.ws_thread.daemon = True
            self.ws_thread.start()
            
            self.is_streaming = True
            
        except Exception as e:
            self.logger.error(f"Error starting WebSocket: {str(e)}")
            raise
    
    def _on_websocket_open(self, ws, symbols: List[str]) -> None:
        """Handle WebSocket connection open."""
        try:
            self.logger.info("WebSocket connection opened")
            
            # Authenticate WebSocket
            auth_message = {
                "correlationID": "abc123",
                "action": 1,
                "params": {
                    "mode": 1,
                    "tokenList": [
                        {
                            "exchangeType": 1,
                            "tokens": [self._get_symbol_token(symbol) for symbol in symbols if self._get_symbol_token(symbol)]
                        }
                    ]
                }
            }
            
            ws.send(json.dumps(auth_message))
            
        except Exception as e:
            self.logger.error(f"Error in WebSocket open handler: {str(e)}")
    
    def _on_websocket_message(self, ws, message: str) -> None:
        """Handle incoming WebSocket messages."""
        try:
            data = json.loads(message)
            
            # Process real-time data
            if 'ltp' in data:  # Last traded price
                symbol_token = data.get('token')
                symbol = self._get_symbol_from_token(symbol_token)
                
                if symbol and symbol in self.stream_callbacks:
                    processed_data = {
                        'symbol': symbol,
                        'timestamp': datetime.now(),
                        'ltp': data.get('ltp'),
                        'volume': data.get('vol'),
                        'change': data.get('chg'),
                        'change_percent': data.get('chgp')
                    }
                    
                    # Store in real-time data
                    self.real_time_data[symbol] = processed_data
                    
                    # Call callback
                    self.stream_callbacks[symbol](processed_data)
            
        except Exception as e:
            self.logger.error(f"Error processing WebSocket message: {str(e)}")
    
    def _on_websocket_error(self, ws, error) -> None:
        """Handle WebSocket errors."""
        self.logger.error(f"WebSocket error: {str(error)}")
    
    def _on_websocket_close(self, ws, close_status_code, close_msg) -> None:
        """Handle WebSocket connection close."""
        self.logger.warning(f"WebSocket connection closed: {close_status_code} - {close_msg}")
        self.is_streaming = False
    
    def _get_symbol_from_token(self, token: str) -> Optional[str]:
        """Get symbol name from token."""
        # Reverse lookup for symbol tokens
        token_symbols = {
            '2885': 'RELIANCE-EQ',
            '11536': 'TCS-EQ',
            '1333': 'HDFCBANK-EQ',
            '356': 'HINDUNILVR-EQ',
            '1594': 'INFY-EQ',
            '4963': 'ICICIBANK-EQ',
            '1330': 'HDFC-EQ',
            '1922': 'KOTAKBANK-EQ',
            '10604': 'BHARTIARTL-EQ',
            '424': 'ITC-EQ'
        }
        
        return token_symbols.get(token)
    
    def stop_real_time_stream(self) -> None:
        """Stop real-time data streaming."""
        try:
            if not self.is_streaming:
                self.logger.warning("No active real-time stream to stop")
                return
            
            if self.ws:
                self.ws.close()
            
            self.is_streaming = False
            self.stream_callbacks.clear()
            
            self.logger.info("Stopped real-time data streaming")
            
        except Exception as e:
            self.logger.error(f"Error stopping real-time stream: {str(e)}")
    
    def get_latest_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get latest real-time data for a symbol.
        
        Args:
            symbol: Symbol name
            
        Returns:
            Latest data or None if not available
        """
        return self.real_time_data.get(symbol)
    
    async def get_latest_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get latest quote data from Angel One API.
        
        Args:
            symbol: Symbol name (e.g., 'RELIANCE-EQ')
            
        Returns:
            Latest quote data with price, change, volume, etc.
        """
        try:
            if not self.auth or not self.auth.is_authenticated():
                self.logger.warning("Not authenticated with Angel One API")
                return None

            # Rate limiting
            self._rate_limit()

            # Make API call to Angel One for latest quote
            headers = {
                "Authorization": f"Bearer {self.auth.session_token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-UserType": "USER",
                "X-SourceID": "WEB",
                "X-ClientLocalIP": "192.168.1.1",
                "X-ClientPublicIP": "192.168.1.1",
                "X-MACAddress": "fe80::1",
                "X-PrivateKey": self.auth.config.get('angel_one.api_key')
            }

            # Angel One LTP (Last Traded Price) API endpoint
            url = f"{self.base_url}/rest/secure/angelbroking/order/v1/getLtpData"
            
            # Symbol format for Angel One API
            payload = {
                "exchange": "NSE",
                "tradingsymbol": symbol,
                "symboltoken": self._get_symbol_token(symbol)  # You'd need to implement this
            }

            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') and data.get('data'):
                    quote_data = data['data']
                    return {
                        "symbol": symbol,
                        "price": float(quote_data.get('ltp', 0)),
                        "change": float(quote_data.get('change', 0)),
                        "change_percent": float(quote_data.get('pChange', 0)),
                        "volume": int(quote_data.get('volume', 0)),
                        "high": float(quote_data.get('high', 0)),
                        "low": float(quote_data.get('low', 0)),
                        "open": float(quote_data.get('open', 0)),
                        "close": float(quote_data.get('close', 0)),
                        "timestamp": datetime.now().isoformat()
                    }
            
            self.logger.warning(f"Failed to get quote for {symbol}: {response.status_code}")
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting latest quote for {symbol}: {e}")
            return None

    def _get_symbol_token(self, symbol: str) -> str:
        """
        Get symbol token for Angel One API.
        For now, return a placeholder. In production, you'd maintain a symbol master.
        """
        # This is a simplified mapping - in production you'd fetch from Angel One symbol master
        symbol_tokens = {
            'RELIANCE-EQ': '2885',
            'TCS-EQ': '11536', 
            'INFY-EQ': '1594',
            'HDFC-EQ': '1333',
            'ICICIBANK-EQ': '4963'
        }
        return symbol_tokens.get(symbol, '2885')  # Default to Reliance token
    
    def _determine_signal(self, rsi_value: float) -> str:
        """Determine trading signal based on RSI value."""
        if rsi_value <= 30:
            return "BUY"
        elif rsi_value >= 70:
            return "SELL" 
        else:
            return "HOLD"
    
    async def get_historical_data_api(self, symbol: str, period: str = "1month") -> Optional[Dict[str, Any]]:
        """
        Get historical data from Angel One API.
        
        Args:
            symbol: Symbol name
            period: Time period (1month, 3months, 1year, etc.)
            
        Returns:
            Historical data with OHLCV and RSI
        """
        try:
            if not self.auth or not self.auth.is_authenticated():
                self.logger.warning("Not authenticated with Angel One API")
                return None
            
            # Convert period to days
            period_days = {
                "1month": 30,
                "3months": 90,
                "6months": 180,
                "1year": 365
            }.get(period, 30)
            
            # Get historical data using existing method
            end_date = datetime.now()
            start_date = end_date - timedelta(days=period_days)
            
            data = self.get_historical_data(
                symbol=symbol,
                timeframe='1day',
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )
            
            if data is not None and not data.empty:
                # Convert DataFrame to API format
                result = {
                    "symbol": symbol,
                    "data": []
                }
                
                for _, row in data.iterrows():
                    result["data"].append({
                        "date": row.name.strftime('%Y-%m-%d') if hasattr(row.name, 'strftime') else str(row.name),
                        "open": float(row.get('open', 0)),
                        "high": float(row.get('high', 0)),
                        "low": float(row.get('low', 0)),
                        "close": float(row.get('close', 0)),
                        "volume": int(row.get('volume', 0)),
                        "rsi": float(row.get('rsi', 50))
                    })
                
                return result
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting historical data for {symbol}: {e}")
            return None
    
    def create_combined_dataset(self, symbols: List[str] = None, period: str = "5y") -> pd.DataFrame:
        """
        Create combined dataset for correlation analysis as described in the paper.
        
        Args:
            symbols: List of symbols to include
            period: Time period for data
            
        Returns:
            Combined DataFrame with daily returns
        """
        try:
            if symbols is None:
                symbols = self.symbols
            
            # Get historical data for all symbols
            data_dict = self.get_multiple_symbols_data(symbols, interval='1day', period=period)
            
            # Create combined DataFrame with closing prices
            combined_data = {}
            
            for symbol, df in data_dict.items():
                if not df.empty:
                    combined_data[symbol] = df['close']
            
            if not combined_data:
                raise ValueError("No data available for any symbols")
            
            # Create combined DataFrame
            combined_df = pd.DataFrame(combined_data)
            
            # Calculate daily returns
            returns_df = combined_df.pct_change().dropna()
            
            # Add metadata
            returns_df.attrs['data_period'] = period
            returns_df.attrs['symbols'] = list(combined_data.keys())
            returns_df.attrs['created_at'] = datetime.now()
            
            self.logger.info(f"Created combined dataset with {len(returns_df)} rows and {len(returns_df.columns)} symbols")
            
            return returns_df
            
        except Exception as e:
            self.logger.error(f"Error creating combined dataset: {str(e)}")
            raise
    
    def save_data(self, df: pd.DataFrame, filename: str) -> None:
        """
        Save DataFrame to file.
        
        Args:
            df: DataFrame to save
            filename: Output filename
        """
        try:
            filepath = f"data/{filename}"
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            if filename.endswith('.csv'):
                df.to_csv(filepath)
            elif filename.endswith('.parquet'):
                df.to_parquet(filepath)
            else:
                df.to_csv(f"{filepath}.csv")
            
            self.logger.info(f"Saved data to {filepath}")
            
        except Exception as e:
            self.logger.error(f"Error saving data: {str(e)}")
    
    async def get_holdings(self) -> Optional[Dict[str, Any]]:
        """
        Get all holdings from Angel One API.
        
        Returns:
            Holdings data with profit/loss information
        """
        try:
            if not self.auth or not self.auth.is_authenticated():
                self.logger.warning("Angel One not authenticated, cannot fetch holdings")
                return None
            
            url = f"{self.base_url}/rest/secure/angelbroking/portfolio/v1/getAllHolding"
            headers = {
                'Authorization': f'Bearer {self.auth.session_token}',
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'X-UserType': 'USER',
                'X-SourceID': 'WEB',
                'X-ClientLocalIP': '192.168.1.1',
                'X-ClientPublicIP': '192.168.1.1', 
                'X-MACAddress': 'fe80::1',
                'X-PrivateKey': self.auth.config.get('angel_one.api_key')
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') and data.get('data'):
                    self.logger.info(f"Retrieved holdings data successfully")
                    return data['data']
                else:
                    self.logger.warning(f"No holdings data available: {data.get('message', 'Unknown error')}")
                    return None
            else:
                self.logger.error(f"Failed to get holdings: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error fetching holdings: {str(e)}")
            return None
    
    async def get_positions(self) -> Optional[List[Dict[str, Any]]]:
        """
        Get current positions from Angel One API.
        
        Returns:
            List of current positions
        """
        try:
            if not self.auth or not self.auth.is_authenticated():
                self.logger.warning("Angel One not authenticated, cannot fetch positions")
                return None
            
            url = f"{self.base_url}/rest/secure/angelbroking/order/v1/getPosition"
            headers = {
                'Authorization': f'Bearer {self.auth.session_token}',
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'X-UserType': 'USER',
                'X-SourceID': 'WEB',
                'X-ClientLocalIP': '192.168.1.1',
                'X-ClientPublicIP': '192.168.1.1',
                'X-MACAddress': 'fe80::1',
                'X-PrivateKey': self.auth.config.get('angel_one.api_key')
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') and data.get('data'):
                    self.logger.info(f"Retrieved {len(data['data'])} positions")
                    return data['data']
                else:
                    self.logger.warning(f"No positions data available: {data.get('message', 'Unknown error')}")
                    return []
            else:
                self.logger.error(f"Failed to get positions: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error fetching positions: {str(e)}")
            return None
            raise