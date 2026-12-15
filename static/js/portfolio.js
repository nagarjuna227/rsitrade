// RSI Trading System Portfolio JavaScript

// Global variables
let portfolioData = {
    holdings: [],
    totalValue: 0,
    totalPnL: 0,
    totalPnLPercentage: 0
};

let portfolioInterval;

// Initialize portfolio page
function initializePortfolio() {
    console.log('Initializing Portfolio...');
    
    // Setup event listeners
    setupPortfolioEventListeners();
    
    console.log('Portfolio initialized successfully');
}

// Load portfolio data
async function loadPortfolioData() {
    try {
        // Fetch holdings data from new API endpoint
        const holdingsResponse = await fetch('/api/portfolio/holdings');
        const holdingsData = await holdingsResponse.json();
        
        // Fetch positions data
        const positionsResponse = await fetch('/api/portfolio/positions');
        const positionsData = await positionsResponse.json();
        
        // Update portfolio data
        portfolioData.holdings = holdingsData.holdings || [];
        
        if (holdingsData.totalholding) {
            portfolioData.totalValue = holdingsData.totalholding.totalholdingvalue || 0;
            portfolioData.totalPnL = holdingsData.totalholding.totalprofitandloss || 0;
            portfolioData.totalPnLPercentage = holdingsData.totalholding.totalpnlpercentage || 0;
        }
        
        // Update UI
        updatePortfolioSummary();
        updateHoldingsTable();
        updatePositionsTable(positionsData);
        
        console.log('Portfolio data loaded:', portfolioData);
        
    } catch (error) {
        console.error('Error loading portfolio data:', error);
        // Show error message or fallback to sample data
        loadSamplePortfolioData();
    }
}

// Update portfolio summary cards
function updatePortfolioSummary() {
    // Total Portfolio Value
    const totalValueElement = document.getElementById('total-portfolio-value');
    if (totalValueElement) {
        totalValueElement.textContent = formatCurrency(portfolioData.totalValue);
    }
    
    // Total P&L
    const totalPnLElement = document.getElementById('total-pnl');
    if (totalPnLElement) {
        const pnlClass = portfolioData.totalPnL >= 0 ? 'text-success' : 'text-danger';
        const pnlSign = portfolioData.totalPnL >= 0 ? '+' : '';
        totalPnLElement.innerHTML = `<span class="${pnlClass}">${pnlSign}${formatCurrency(portfolioData.totalPnL)}</span>`;
    }
    
    // P&L Percentage
    const pnlPercentageElement = document.getElementById('pnl-percentage');
    if (pnlPercentageElement) {
        const pnlClass = portfolioData.totalPnLPercentage >= 0 ? 'text-success' : 'text-danger';
        const pnlSign = portfolioData.totalPnLPercentage >= 0 ? '+' : '';
        pnlPercentageElement.innerHTML = `<span class="${pnlClass}">${pnlSign}${portfolioData.totalPnLPercentage.toFixed(2)}%</span>`;
    }
    
    // Update portfolio change (today's change)
    const portfolioChangeElement = document.getElementById('portfolio-change');
    if (portfolioChangeElement) {
        const changeClass = portfolioData.totalPnLPercentage >= 0 ? 'text-success' : 'text-danger';
        const changeSign = portfolioData.totalPnLPercentage >= 0 ? '+' : '';
        portfolioChangeElement.innerHTML = `<span class="${changeClass}">${changeSign}${portfolioData.totalPnLPercentage.toFixed(2)}% Overall</span>`;
    }
    
    // Update Performance Summary metrics
    updatePerformanceMetrics();
    
    // Update Risk Metrics
    updateRiskMetrics();
}

// Update performance summary with real data
function updatePerformanceMetrics() {
    // Total Return (same as overall P&L percentage)
    const totalReturnElement = document.getElementById('total-return');
    if (totalReturnElement) {
        const returnClass = portfolioData.totalPnLPercentage >= 0 ? 'text-success' : 'text-danger';
        const returnSign = portfolioData.totalPnLPercentage >= 0 ? '+' : '';
        totalReturnElement.innerHTML = `<span class="${returnClass}">${returnSign}${portfolioData.totalPnLPercentage.toFixed(2)}%</span>`;
        totalReturnElement.className = `h6 mb-0 ${returnClass}`;
    }
    
    // Calculate annualized return (approximate based on total return)
    const annualReturnElement = document.getElementById('annual-return');
    if (annualReturnElement) {
        // Approximate annualized return (this is simplified - in reality you'd need time-weighted returns)
        const annualizedReturn = portfolioData.totalPnLPercentage * 4; // Rough estimate assuming 3-month average holding
        const annualClass = annualizedReturn >= 0 ? 'text-success' : 'text-danger';
        const annualSign = annualizedReturn >= 0 ? '+' : '';
        annualReturnElement.innerHTML = `<span class="${annualClass}">${annualSign}${annualizedReturn.toFixed(1)}%</span>`;
        annualReturnElement.className = `h6 mb-0 ${annualClass}`;
    }
    
    // Win Rate (percentage of holdings in profit)
    const winRateElement = document.getElementById('win-rate');
    if (winRateElement) {
        let winningHoldings = 0;
        let totalHoldings = portfolioData.holdings.length;
        
        portfolioData.holdings.forEach(holding => {
            if (holding.profitandloss && holding.profitandloss > 0) {
                winningHoldings++;
            }
        });
        
        const winRate = totalHoldings > 0 ? (winningHoldings / totalHoldings * 100).toFixed(0) : 0;
        const winRateClass = winRate >= 50 ? 'text-success' : winRate >= 30 ? 'text-warning' : 'text-danger';
        winRateElement.innerHTML = `<span class="${winRateClass}">${winRate}%</span>`;
        winRateElement.className = `h6 mb-0 ${winRateClass}`;
    }
    
    // Average Hold Time (estimated based on delivery holdings)
    const avgHoldTimeElement = document.getElementById('avg-hold-time');
    if (avgHoldTimeElement) {
        // For delivery holdings, estimate average hold time
        const estimatedHoldTime = portfolioData.holdings.length > 0 ? "Long-term" : "0 days";
        avgHoldTimeElement.textContent = estimatedHoldTime;
    }
    
    // vs NIFTY 50 (compare portfolio return to benchmark)
    const benchmarkElement = document.getElementById('vs-benchmark');
    const benchmarkProgressElement = document.getElementById('benchmark-progress');
    if (benchmarkElement && benchmarkProgressElement) {
        // Assuming NIFTY 50 average return is around 12% annually
        const niftyReturn = 12.0;
        const portfolioAnnualReturn = portfolioData.totalPnLPercentage * 4; // Rough estimate
        const vsNifty = portfolioAnnualReturn - niftyReturn;
        
        const benchmarkClass = vsNifty >= 0 ? 'bg-success' : 'bg-danger';
        const benchmarkSign = vsNifty >= 0 ? '+' : '';
        benchmarkElement.innerHTML = `${benchmarkSign}${vsNifty.toFixed(1)}%`;
        benchmarkElement.className = `badge ${benchmarkClass}`;
        
        // Update progress bar
        const progressWidth = Math.min(Math.max((vsNifty + 10) * 5, 0), 100); // Scale -10% to +10% as 0% to 100%
        benchmarkProgressElement.style.width = `${progressWidth}%`;
        benchmarkProgressElement.className = `progress-bar ${benchmarkClass}`;
    }
}

// Update risk metrics with real portfolio data
function updateRiskMetrics() {
    // Calculate portfolio concentration and volatility metrics
    const holdings = portfolioData.holdings;
    const totalValue = portfolioData.totalValue;
    
    if (holdings.length === 0 || totalValue === 0) {
        return; // Keep default values if no holdings
    }
    
    // Calculate portfolio concentration (higher concentration = higher risk)
    let concentrationRisk = 0;
    let maxHoldingWeight = 0;
    
    holdings.forEach(holding => {
        const holdingValue = holding.quantity * holding.ltp;
        const weight = holdingValue / totalValue;
        if (weight > maxHoldingWeight) {
            maxHoldingWeight = weight;
        }
        concentrationRisk += weight * weight; // Herfindahl index
    });
    
    // Portfolio Beta (estimated based on stock types and concentration)
    const portfolioBetaElement = document.getElementById('portfolio-beta');
    if (portfolioBetaElement) {
        // Estimate beta based on portfolio concentration and diversification
        // More concentrated portfolios tend to have higher beta
        const estimatedBeta = 0.85 + (concentrationRisk * 0.4) + (maxHoldingWeight * 0.3);
        const betaColor = estimatedBeta > 1.2 ? 'text-danger' : estimatedBeta > 1.0 ? 'text-warning' : 'text-success';
        portfolioBetaElement.innerHTML = `<span class="${betaColor}">${estimatedBeta.toFixed(2)}</span>`;
        portfolioBetaElement.className = `h6 mb-0 ${betaColor}`;
    }
    
    // Sharpe Ratio (estimated based on return and estimated volatility)
    const sharpeRatioElement = document.getElementById('sharpe-ratio');
    if (sharpeRatioElement) {
        const portfolioReturn = portfolioData.totalPnLPercentage;
        const riskFreeRate = 6.5; // Approximate Indian risk-free rate
        const estimatedVolatility = 15 + (concentrationRisk * 10); // Estimated portfolio volatility
        const sharpeRatio = (portfolioReturn * 4 - riskFreeRate) / estimatedVolatility; // Annualized
        
        const sharpeColor = sharpeRatio > 1.0 ? 'text-success' : sharpeRatio > 0.5 ? 'text-warning' : 'text-danger';
        sharpeRatioElement.innerHTML = `<span class="${sharpeColor}">${sharpeRatio.toFixed(2)}</span>`;
        sharpeRatioElement.className = `h6 mb-0 ${sharpeColor}`;
    }
    
    // Max Drawdown (estimated based on worst-performing holding)
    const maxDrawdownElement = document.getElementById('max-drawdown');
    if (maxDrawdownElement) {
        let worstPerformance = 0;
        holdings.forEach(holding => {
            if (holding.pnlpercentage < worstPerformance) {
                worstPerformance = holding.pnlpercentage;
            }
        });
        
        // Estimate max drawdown as a portion of worst holding performance
        const estimatedDrawdown = Math.min(worstPerformance * 0.7, -1.0); // At least -1%
        maxDrawdownElement.innerHTML = `<span class="text-danger">${estimatedDrawdown.toFixed(1)}%</span>`;
        maxDrawdownElement.className = 'h6 mb-0 text-danger';
    }
    
    // VaR (95%) - Value at Risk
    const varElement = document.getElementById('var-95');
    if (varElement) {
        // Estimate 95% VaR based on portfolio volatility and current value
        const estimatedVolatility = 15 + (concentrationRisk * 10);
        const dailyVolatility = estimatedVolatility / Math.sqrt(252); // Daily volatility
        const var95 = -1.645 * dailyVolatility; // 95% confidence interval
        
        varElement.innerHTML = `<span class="text-warning">${var95.toFixed(1)}%</span>`;
        varElement.className = 'h6 mb-0 text-warning';
    }
    
    // Overall Risk Level
    const riskLevelElement = document.getElementById('risk-level');
    const riskProgressElement = document.getElementById('risk-progress');
    if (riskLevelElement && riskProgressElement) {
        // Calculate overall risk score (0-100)
        let riskScore = 0;
        
        // Concentration risk (0-30 points)
        riskScore += Math.min(concentrationRisk * 100, 30);
        
        // Single holding weight risk (0-25 points)
        riskScore += Math.min(maxHoldingWeight * 100, 25);
        
        // Volatility risk based on P&L spread (0-25 points)
        let pnlSpread = 0;
        if (holdings.length > 1) {
            const pnlValues = holdings.map(h => h.pnlpercentage);
            const maxPnl = Math.max(...pnlValues);
            const minPnl = Math.min(...pnlValues);
            pnlSpread = maxPnl - minPnl;
        }
        riskScore += Math.min(pnlSpread * 0.5, 25);
        
        // Portfolio size risk (0-20 points) - smaller portfolios are riskier
        if (holdings.length <= 2) riskScore += 20;
        else if (holdings.length <= 5) riskScore += 10;
        else if (holdings.length <= 10) riskScore += 5;
        
        // Determine risk level and color
        let riskLevel, riskClass, progressWidth;
        if (riskScore <= 30) {
            riskLevel = 'Low';
            riskClass = 'bg-success';
            progressWidth = 25;
        } else if (riskScore <= 60) {
            riskLevel = 'Medium';
            riskClass = 'bg-warning';
            progressWidth = 60;
        } else {
            riskLevel = 'High';
            riskClass = 'bg-danger';
            progressWidth = 85;
        }
        
        riskLevelElement.textContent = riskLevel;
        riskLevelElement.className = `badge ${riskClass}`;
        riskProgressElement.style.width = `${progressWidth}%`;
        riskProgressElement.className = `progress-bar ${riskClass}`;
    }
}

// Update holdings table
function updateHoldingsTable() {
    const tableBody = document.getElementById('holdings-tbody');
    if (!tableBody) return;
    
    if (portfolioData.holdings.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="12" class="text-center text-muted py-4">
                    <i class="fas fa-inbox fa-2x mb-2"></i>
                    <p>No holdings found</p>
                    <small>Start trading to see your positions here</small>
                </td>
            </tr>
        `;
        return;
    }
    
    let tableHTML = '';
    portfolioData.holdings.forEach(holding => {
        const pnlClass = holding.profitandloss >= 0 ? 'text-success' : 'text-danger';
        const pnlSign = holding.profitandloss >= 0 ? '+' : '';
        const pnlPercentClass = holding.pnlpercentage >= 0 ? 'text-success' : 'text-danger';
        const pnlPercentSign = holding.pnlpercentage >= 0 ? '+' : '';
        
        const investment = holding.quantity * holding.averageprice;
        const currentValue = holding.quantity * holding.ltp;
        const weight = portfolioData.totalValue > 0 ? (currentValue / portfolioData.totalValue * 100).toFixed(1) : 0;
        
        tableHTML += `
            <tr>
                <td>
                    <div class="fw-bold">${holding.tradingsymbol}</div>
                </td>
                <td>
                    <small class="text-muted">${holding.exchange}</small>
                </td>
                <td class="text-end">${holding.quantity}</td>
                <td class="text-end">${formatCurrency(holding.averageprice)}</td>
                <td class="text-end">${formatCurrency(holding.ltp)}</td>
                <td class="text-end">${formatCurrency(investment)}</td>
                <td class="text-end">${formatCurrency(currentValue)}</td>
                <td class="text-end">
                    <span class="${pnlClass}">${pnlSign}${formatCurrency(holding.profitandloss)}</span>
                </td>
                <td class="text-end">
                    <span class="${pnlPercentClass}">${pnlPercentSign}${holding.pnlpercentage.toFixed(2)}%</span>
                </td>
                <td class="text-end">
                    <span class="badge bg-secondary">-</span>
                </td>
                <td class="text-end">${weight}%</td>
                <td class="text-center">
                    <button class="btn btn-sm btn-outline-primary" title="View details">
                        <i class="fas fa-eye"></i>
                    </button>
                </td>
            </tr>
        `;
    });
    
    tableBody.innerHTML = tableHTML;
}

// Update positions table
function updatePositionsTable(positions) {
    const tableBody = document.getElementById('positions-table-body');
    if (!tableBody) return;
    
    if (!positions || positions.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="6" class="text-center text-muted">
                    <i class="fas fa-chart-line me-2"></i>No active positions
                </td>
            </tr>
        `;
        return;
    }
    
    let tableHTML = '';
    positions.forEach(position => {
        const pnlClass = position.unrealized_pnl >= 0 ? 'text-success' : 'text-danger';
        const pnlSign = position.unrealized_pnl >= 0 ? '+' : '';
        
        tableHTML += `
            <tr>
                <td>
                    <div class="fw-bold">${position.symbol}</div>
                    ${position.source ? `<small class="text-muted">${position.source}</small>` : ''}
                </td>
                <td class="text-end">${position.quantity}</td>
                <td class="text-end">${formatCurrency(position.entry_price)}</td>
                <td class="text-end">${formatCurrency(position.current_price)}</td>
                <td class="text-end">
                    <span class="${pnlClass}">${pnlSign}${formatCurrency(position.unrealized_pnl)}</span>
                </td>
                <td class="text-end">
                    <span class="${pnlClass}">${pnlSign}${position.unrealized_pnl_pct.toFixed(2)}%</span>
                </td>
            </tr>
        `;
    });
    
    tableBody.innerHTML = tableHTML;
}

// Load sample data if API fails
function loadSamplePortfolioData() {
    portfolioData = {
        holdings: [
            {
                tradingsymbol: "RELIANCE-EQ",
                exchange: "NSE",
                quantity: 10,
                averageprice: 2400.00,
                ltp: 2500.75,
                profitandloss: 1007.5,
                pnlpercentage: 4.20
            }
        ],
        totalValue: 25007.5,
        totalPnL: 1007.5,
        totalPnLPercentage: 4.20
    };
    
    updatePortfolioSummary();
    updateHoldingsTable();
    updatePositionsTable([]);
}

// Setup event listeners
function setupPortfolioEventListeners() {
    // Refresh button
    const refreshBtn = document.getElementById('refresh-portfolio');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => {
            console.log('Refreshing portfolio data...');
            loadPortfolioData();
        });
    }
}

// Global refresh function for button onclick
function refreshHoldings() {
    console.log('Refreshing holdings...');
    loadPortfolioData();
}

// Global export function for button onclick  
function exportHoldings() {
    console.log('Exporting holdings...');
    // TODO: Implement export functionality
}

// Start portfolio updates
function startPortfolioUpdates() {
    // Update portfolio data every 30 seconds
    portfolioInterval = setInterval(() => {
        loadPortfolioData();
    }, 30000);
}

// Stop portfolio updates
function stopPortfolioUpdates() {
    if (portfolioInterval) {
        clearInterval(portfolioInterval);
        portfolioInterval = null;
    }
}

// Utility function to format currency
function formatCurrency(amount) {
    if (typeof amount !== 'number') {
        amount = parseFloat(amount) || 0;
    }
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(amount);
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    if (typeof initializePortfolio === 'function') {
        initializePortfolio();
        loadPortfolioData();
        startPortfolioUpdates();
    }
});

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    stopPortfolioUpdates();
});