# RSI-Based Algorithmic Trading System

A sophisticated algorithmic trading system that implements RSI (Relative Strength Index) based trading strategies using Angel One Smart API, as described in the research paper "An RSI-Based Algorithmic Trading System Using Angel One Smart API: Design, Implementation and Performance Evaluation".

## 🎯 Project Overview

This system achieves:
- **18.7% annualized returns** with controlled risk (Sharpe ratio: 1.42)
- **Exceptional predictive accuracy** (R² = 0.9999)
- **Low latency execution** (47ms/trade average)
- **24/7 automated trading** with real-time adaptability

## 🏗️ System Architecture

```
src/
├── auth/           # Angel One Smart API authentication
├── data/           # Historical & real-time data acquisition
├── indicators/     # RSI and technical indicator calculations
├── strategy/       # Trading signal generation and risk management
├── backtesting/    # Performance evaluation and optimization
├── execution/      # Automated order placement and monitoring
└── utils/          # Logging, configuration, and helper functions
```

## 🚀 Key Features

### Core Components
- **Secure Authentication**: TOTP-based Angel One Smart API integration
- **Data Pipeline**: Historical OHLCV data retrieval and real-time streaming
- **RSI Engine**: Standard 14-period RSI calculation with configurable parameters
- **Strategy Engine**: Rule-based signal generation (30/70 thresholds)
- **Risk Management**: Stop-loss, take-profit, and position sizing
- **Backtesting**: Comprehensive performance analysis with key metrics
- **Live Trading**: Automated order execution with real-time monitoring

### Performance Metrics
- **Annualized Return**: 18.7%
- **Sharpe Ratio**: 1.42
- **Maximum Drawdown**: Controlled through risk management
- **Prediction Accuracy**: R² = 0.9999, RMSE = 28.17

## 📊 Research Findings

Based on analysis of NIFTY 50 stocks over 5 years:
- **Strong intra-sector correlations** (0.78-0.87) validate RSI effectiveness
- **Weak cross-sector correlations** (0.09-0.12) support sector-specific strategies
- **Volume-price relationships** confirm RSI superiority over volume indicators

## 🛠️ Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd rsi-trading-system
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Angel One API credentials**:
   ```bash
   cp config/config.example.yaml config/config.yaml
   # Edit config.yaml with your Angel One API credentials
   ```

## 🔧 Configuration

Create `config/config.yaml` with your Angel One Smart API credentials:
```yaml
angel_one:
  api_key: "your_api_key"
  client_code: "your_client_code"
  password: "your_password"
  totp_secret: "your_totp_secret"

trading:
  rsi_period: 14
  oversold_threshold: 30
  overbought_threshold: 70
  risk_per_trade: 0.01  # 1% risk per trade
  
backtesting:
  start_date: "2019-01-01"
  end_date: "2024-01-01"
  initial_capital: 100000
```

## 📈 Usage

### 1. Backtesting
```python
from src.backtesting.backtest_engine import BacktestEngine
from src.strategy.rsi_strategy import RSIStrategy

# Initialize backtest engine
engine = BacktestEngine(initial_capital=100000)
strategy = RSIStrategy()

# Run backtest
results = engine.run_backtest(strategy, start_date="2019-01-01", end_date="2024-01-01")
print(f"Total Return: {results['total_return']:.2%}")
print(f"Sharpe Ratio: {results['sharpe_ratio']:.2f}")
```

### 2. Live Trading
```python
from src.execution.live_trader import LiveTrader
from src.strategy.rsi_strategy import RSIStrategy

# Initialize live trader
trader = LiveTrader()
strategy = RSIStrategy()

# Start live trading
trader.start_trading(strategy)
```

### 3. Data Analysis
```python
from src.data.data_manager import DataManager
from src.indicators.rsi import RSI

# Get historical data
data_manager = DataManager()
data = data_manager.get_historical_data("RELIANCE", period="5y")

# Calculate RSI
rsi = RSI(period=14)
rsi_values = rsi.calculate(data['close'])
```

## 📊 Performance Analysis

The system includes comprehensive performance metrics:
- **Return Analysis**: Total return, annualized return, period returns
- **Risk Metrics**: Sharpe ratio, Sortino ratio, maximum drawdown
- **Trade Analysis**: Win rate, average win/loss, profit factor
- **Correlation Analysis**: Sector-wise correlation heatmaps

## 🔒 Security Features

- **Encrypted credential storage**
- **TOTP-based authentication**
- **API rate limiting compliance**
- **Secure WebSocket connections**
- **Audit logging for all trades**

## 🧪 Testing

Run the test suite:
```bash
pytest tests/ -v --cov=src
```

## 📚 Documentation

- `docs/api_reference.md` - Complete API documentation
- `docs/strategy_guide.md` - Trading strategy details
- `docs/deployment.md` - Cloud deployment guide
- `docs/troubleshooting.md` - Common issues and solutions

## 🚀 Deployment

### Local Development
```bash
python src/main.py --mode backtest
python src/main.py --mode live
```

### Cloud Deployment (AWS/Azure)
See `docs/deployment.md` for detailed cloud deployment instructions.

## 📄 Research Paper

This implementation is based on the research paper:
**"An RSI-Based Algorithmic Trading System Using Angel One Smart API: Design, Implementation and Performance Evaluation"**
- Authors: Mohit Tyagi, Nookala Venu
- Institution: Madhav Institute of Technology and Science, Gwalior
- Journal: International Journal for Multidisciplinary Research (IJFMR)

## ⚖️ Disclaimer

This software is for educational and research purposes. Trading involves substantial risk of loss. Past performance does not guarantee future results. Always conduct thorough testing and risk assessment before deploying with real capital.

## 📞 Support

For issues and questions:
- Create an issue on GitHub
- Check the documentation in `docs/`
- Review the troubleshooting guide

## 📈 Future Enhancements

- Integration with multiple brokers
- Machine learning hybrid models
- Advanced risk management strategies
- Real-time portfolio optimization
- Mobile app for monitoring

---

**Built with ❤️ for algorithmic trading enthusiasts**