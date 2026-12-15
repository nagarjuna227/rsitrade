#!/usr/bin/env python3
"""
Test script to show real portfolio performance data
"""

import requests
import json

def test_portfolio_performance():
    """Test portfolio performance calculation."""
    print("🔍 Testing Portfolio Performance Data")
    print("=" * 50)
    
    try:
        # Get holdings data
        response = requests.get("http://localhost:8000/api/portfolio/holdings", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            print("📊 Portfolio Holdings Summary:")
            print(f"Holdings count: {len(data.get('holdings', []))}")
            
            if 'totalholding' in data:
                total = data['totalholding']
                print(f"💰 Total Portfolio Value: ₹{total.get('totalholdingvalue', 0):,.2f}")
                print(f"💵 Total Investment: ₹{total.get('totalinvvalue', 0):,.2f}")
                print(f"📈 Total P&L: ₹{total.get('totalprofitandloss', 0):,.2f}")
                print(f"📊 Total P&L %: {total.get('totalpnlpercentage', 0):.2f}%")
                
                # Calculate performance metrics
                pnl_percentage = total.get('totalpnlpercentage', 0)
                
                print("\n🎯 Performance Metrics:")
                print(f"Total Return: {pnl_percentage:+.2f}%")
                print(f"Estimated Annualized Return: {pnl_percentage * 4:+.1f}%")
                
                # Calculate win rate
                winning_holdings = 0
                total_holdings = len(data.get('holdings', []))
                
                for holding in data.get('holdings', []):
                    if holding.get('profitandloss', 0) > 0:
                        winning_holdings += 1
                
                win_rate = (winning_holdings / total_holdings * 100) if total_holdings > 0 else 0
                print(f"Win Rate: {win_rate:.0f}% ({winning_holdings}/{total_holdings} holdings in profit)")
                
                # vs NIFTY comparison
                nifty_annual = 12.0  # Assumed NIFTY 50 annual return
                portfolio_annual = pnl_percentage * 4
                vs_nifty = portfolio_annual - nifty_annual
                print(f"vs NIFTY 50: {vs_nifty:+.1f}%")
            
            print("\n📋 Individual Holdings:")
            for holding in data.get('holdings', [])[:5]:  # Show first 5
                symbol = holding.get('tradingsymbol', 'Unknown')
                qty = holding.get('quantity', 0)
                pnl = holding.get('profitandloss', 0)
                pnl_pct = holding.get('pnlpercentage', 0)
                print(f"  {symbol}: {qty} shares, P&L: ₹{pnl:,.2f} ({pnl_pct:+.2f}%)")
                
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_portfolio_performance()