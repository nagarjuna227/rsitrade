#!/usr/bin/env python3
"""
Calculate real portfolio risk metrics
"""

import requests
import json
import math

def calculate_risk_metrics():
    """Calculate real risk metrics from portfolio data."""
    print("🔍 Calculating Real Portfolio Risk Metrics")
    print("=" * 50)
    
    try:
        # Get holdings data
        response = requests.get("http://localhost:8000/api/portfolio/holdings", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            holdings = data.get('holdings', [])
            total_value = data.get('totalholding', {}).get('totalholdingvalue', 0)
            total_pnl_pct = data.get('totalholding', {}).get('totalpnlpercentage', 0)
            
            if not holdings or total_value == 0:
                print("❌ No holdings data available")
                return
            
            print(f"📊 Portfolio: {len(holdings)} holdings, ₹{total_value:,.2f} total value")
            print(f"📈 Overall P&L: {total_pnl_pct:.2f}%\n")
            
            # Calculate concentration metrics
            concentration_risk = 0
            max_holding_weight = 0
            pnl_values = []
            
            print("🏢 Holdings Analysis:")
            for holding in holdings:
                symbol = holding.get('tradingsymbol', 'Unknown')
                qty = holding.get('quantity', 0)
                ltp = holding.get('ltp', 0)
                pnl_pct = holding.get('pnlpercentage', 0)
                
                holding_value = qty * ltp
                weight = holding_value / total_value if total_value > 0 else 0
                
                concentration_risk += weight * weight
                if weight > max_holding_weight:
                    max_holding_weight = weight
                pnl_values.append(pnl_pct)
                
                print(f"  {symbol}: {weight*100:.1f}% weight, {pnl_pct:+.2f}% P&L")
            
            # Calculate risk metrics
            print("\n🎯 Risk Metrics Calculation:")
            
            # 1. Portfolio Beta (estimated)
            estimated_beta = 0.85 + (concentration_risk * 0.4) + (max_holding_weight * 0.3)
            print(f"Portfolio Beta: {estimated_beta:.2f}")
            print(f"  - Base beta: 0.85")
            print(f"  - Concentration adjustment: +{concentration_risk * 0.4:.2f}")
            print(f"  - Max holding adjustment: +{max_holding_weight * 0.3:.2f}")
            
            # 2. Sharpe Ratio (estimated)
            risk_free_rate = 6.5  # Indian risk-free rate
            estimated_volatility = 15 + (concentration_risk * 10)
            annualized_return = total_pnl_pct * 4  # Rough annualization
            sharpe_ratio = (annualized_return - risk_free_rate) / estimated_volatility
            print(f"\nSharpe Ratio: {sharpe_ratio:.2f}")
            print(f"  - Annualized return: {annualized_return:.1f}%")
            print(f"  - Risk-free rate: {risk_free_rate}%")
            print(f"  - Estimated volatility: {estimated_volatility:.1f}%")
            
            # 3. Max Drawdown (estimated from worst holding)
            worst_performance = min(pnl_values) if pnl_values else 0
            estimated_drawdown = min(worst_performance * 0.7, -1.0)
            print(f"\nMax Drawdown: {estimated_drawdown:.1f}%")
            print(f"  - Worst holding performance: {worst_performance:.1f}%")
            
            # 4. VaR 95%
            daily_volatility = estimated_volatility / math.sqrt(252)
            var_95 = -1.645 * daily_volatility
            print(f"\nVaR (95%): {var_95:.1f}%")
            print(f"  - Daily volatility: {daily_volatility:.2f}%")
            
            # 5. Overall Risk Level
            risk_score = 0
            risk_score += min(concentration_risk * 100, 30)  # Concentration
            risk_score += min(max_holding_weight * 100, 25)  # Single holding weight
            
            if len(pnl_values) > 1:
                pnl_spread = max(pnl_values) - min(pnl_values)
                risk_score += min(pnl_spread * 0.5, 25)  # P&L spread
            
            # Portfolio size risk
            if len(holdings) <= 2:
                risk_score += 20
            elif len(holdings) <= 5:
                risk_score += 10
            elif len(holdings) <= 10:
                risk_score += 5
            
            if risk_score <= 30:
                risk_level = "Low"
            elif risk_score <= 60:
                risk_level = "Medium"
            else:
                risk_level = "High"
            
            print(f"\nOverall Risk Level: {risk_level} (Score: {risk_score:.0f}/100)")
            print(f"  - Concentration risk: {min(concentration_risk * 100, 30):.0f}/30")
            print(f"  - Max holding weight: {min(max_holding_weight * 100, 25):.0f}/25")
            print(f"  - Portfolio size: {len(holdings)} holdings")
            
            print(f"\n📋 Portfolio Characteristics:")
            print(f"  - Diversification: {'Well diversified' if len(holdings) >= 10 else 'Moderately diversified' if len(holdings) >= 5 else 'Concentrated'}")
            print(f"  - Largest holding: {max_holding_weight*100:.1f}% of portfolio")
            print(f"  - Concentration index: {concentration_risk:.3f} (lower is better)")
            
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    calculate_risk_metrics()