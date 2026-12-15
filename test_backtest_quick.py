#!/usr/bin/env python3
"""Quick test of the backtest API endpoint."""

import requests
import json
from datetime import datetime

def test_backtest_api():
    """Test the backtest API endpoint."""
    
    # Test data for backtest
    test_data = {
        'symbols': ['RELIANCE-EQ'],
        'start_date': '2024-01-01',
        'end_date': '2024-03-31', 
        'initial_capital': 100000,
        'rsi_oversold': 30,
        'rsi_overbought': 70
    }

    try:
        print("🚀 Testing backtest API endpoint...")
        response = requests.post('http://localhost:8000/api/backtest', json=test_data, timeout=30)
        print(f'Status Code: {response.status_code}')
        
        if response.status_code == 200:
            result = response.json()
            print(f'✅ Backtest successful!')
            print(f'Total Return: {result["total_return_pct"]:.2f}%')
            print(f'Final Portfolio Value: ₹{result["final_portfolio_value"]:,.2f}')
            print(f'Number of Trades: {len(result["trades"])}')
            print(f'Risk Metrics: Beta {result["risk_metrics"]["beta"]}, Volatility {result["risk_metrics"]["volatility_pct"]}%')
        else:
            print(f'❌ Error: {response.text}')
            
    except Exception as e:
        print(f'❌ Connection error: {e}')

if __name__ == "__main__":
    test_backtest_api()