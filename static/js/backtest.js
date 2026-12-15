// RSI Trading System Backtest JavaScript

// Global variables
let backtestResults = null;
let backtestChart = null;

// Initialize backtest page
function initializeBacktest() {
    console.log('Initializing Backtest...');
    setupBacktestEventListeners();
    loadDefaultSymbols();
}

// Setup event listeners
function setupBacktestEventListeners() {
    // Run backtest button
    const runBtn = document.getElementById('run-backtest');
    if (runBtn) {
        runBtn.addEventListener('click', runBacktest);
    }
    
    // Add symbol button
    const addSymbolBtn = document.getElementById('add-symbol');
    if (addSymbolBtn) {
        addSymbolBtn.addEventListener('click', addSymbol);
    }
    
    // Download results button
    const downloadBtn = document.getElementById('download-results');
    if (downloadBtn) {
        downloadBtn.addEventListener('click', downloadResults);
    }
    
    // Handle symbol selection from dropdown/multiselect
    const symbolSelect = document.getElementById('symbols');
    if (symbolSelect) {
        symbolSelect.addEventListener('change', handleSymbolSelection);
    }
    
    // Handle Enter key in symbol input
    const symbolInput = document.getElementById('symbol-input');
    if (symbolInput) {
        symbolInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addSymbol();
            }
        });
    }
    
    // Quick preset buttons
    const preset1M = document.getElementById('preset-1m');
    const preset3M = document.getElementById('preset-3m');
    const preset6M = document.getElementById('preset-6m');
    const preset1Y = document.getElementById('preset-1y');
    
    if (preset1M) preset1M.addEventListener('click', () => setDatePreset(1));
    if (preset3M) preset3M.addEventListener('click', () => setDatePreset(3));
    if (preset6M) preset6M.addEventListener('click', () => setDatePreset(6));
    if (preset1Y) preset1Y.addEventListener('click', () => setDatePreset(12));
}

// Load default symbols
function loadDefaultSymbols() {
    const symbolsList = document.getElementById('symbols-list');
    if (symbolsList) {
        const defaultSymbols = ['RELIANCE-EQ', 'TCS-EQ', 'INFY-EQ', 'HDFCBANK-EQ'];
        defaultSymbols.forEach(symbol => {
            addSymbolToList(symbol);
        });
    }
    
    // Set default dates
    setDefaultDates();
}

// Set date preset
function setDatePreset(months) {
    const endDate = new Date();
    const startDate = new Date();
    startDate.setMonth(endDate.getMonth() - months);
    
    const startDateInput = document.getElementById('start-date');
    const endDateInput = document.getElementById('end-date');
    
    if (startDateInput) {
        startDateInput.value = startDate.toISOString().split('T')[0];
    }
    if (endDateInput) {
        endDateInput.value = endDate.toISOString().split('T')[0];
    }
}

// Set default dates (last 1 year)
function setDefaultDates() {
    const endDate = new Date();
    const startDate = new Date();
    startDate.setFullYear(endDate.getFullYear() - 1);
    
    const startDateInput = document.getElementById('start-date');
    const endDateInput = document.getElementById('end-date');
    
    if (startDateInput) {
        startDateInput.value = startDate.toISOString().split('T')[0];
    }
    if (endDateInput) {
        endDateInput.value = endDate.toISOString().split('T')[0];
    }
}

// Add symbol to list
function addSymbol() {
    const symbolInput = document.getElementById('symbol-input');
    if (symbolInput && symbolInput.value.trim()) {
        addSymbolToList(symbolInput.value.trim().toUpperCase());
        symbolInput.value = '';
    }
}

// Add symbol to list UI
function addSymbolToList(symbol) {
    const symbolsList = document.getElementById('symbols-list');
    if (!symbolsList) return;
    
    // Check if symbol already exists
    const existingSymbols = getSelectedSymbols();
    if (existingSymbols.includes(symbol)) {
        return; // Don't add duplicates
    }
    
    const symbolTag = document.createElement('span');
    symbolTag.className = 'badge bg-primary me-2 mb-2';
    symbolTag.innerHTML = `
        ${symbol}
        <button type="button" class="btn-close btn-close-white ms-1" onclick="removeSymbol(this)"></button>
    `;
    symbolsList.appendChild(symbolTag);
}

// Handle symbol selection from dropdown
function handleSymbolSelection(event) {
    const selectedOptions = Array.from(event.target.selectedOptions);
    selectedOptions.forEach(option => {
        if (option.value) {
            addSymbolToList(option.value);
        }
    });
    
    // Clear selections to allow re-selection
    event.target.selectedIndex = -1;
}

// Remove symbol
function removeSymbol(button) {
    button.parentElement.remove();
}

// Get selected symbols
function getSelectedSymbols() {
    const symbolsList = document.getElementById('symbols-list');
    if (!symbolsList) return [];
    
    const symbols = [];
    symbolsList.querySelectorAll('.badge').forEach(badge => {
        const text = badge.textContent.trim();
        symbols.push(text);
    });
    return symbols;
}

// Run backtest
async function runBacktest() {
    const runBtn = document.getElementById('run-backtest');
    const progressContainer = document.getElementById('backtest-progress-container');
    const resultsContainer = document.getElementById('backtest-results');
    
    if (!runBtn) return;
    
    try {
        // Get form data
        const symbols = getSelectedSymbols();
        const startDate = document.getElementById('start-date')?.value;
        const endDate = document.getElementById('end-date')?.value;
        const initialCapital = parseFloat(document.getElementById('initial-capital')?.value) || 100000;
        
        if (symbols.length === 0) {
            alert('Please add at least one symbol');
            return;
        }
        
        if (!startDate || !endDate) {
            alert('Please select start and end dates');
            return;
        }
        
        // Show progress
        runBtn.disabled = true;
        runBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Running...';
        
        if (progressContainer) {
            progressContainer.style.display = 'block';
            updateProgress(0);
        }
        
        // Prepare request data
        const requestData = {
            symbols: symbols,
            start_date: startDate,
            end_date: endDate,
            initial_capital: initialCapital
        };
        
        console.log('Running backtest with:', requestData);
        
        // Simulate progress
        for (let i = 0; i <= 100; i += 10) {
            await new Promise(resolve => setTimeout(resolve, 200));
            updateProgress(i);
        }
        
        // Run backtest
        const response = await fetch('/api/backtest', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });
        
        if (response.ok) {
            backtestResults = await response.json();
            displayResults(backtestResults);
            
            if (resultsContainer) {
                resultsContainer.style.display = 'block';
            }
        } else {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
    } catch (error) {
        console.error('Backtest error:', error);
        alert(`Backtest failed: ${error.message}`);
    } finally {
        // Reset button
        runBtn.disabled = false;
        runBtn.innerHTML = '<i class="fas fa-play"></i> Run Backtest';
        
        if (progressContainer) {
            progressContainer.style.display = 'none';
        }
    }
}

// Update progress bar
function updateProgress(percentage) {
    const progressBar = document.getElementById('backtest-progress');
    const progressText = document.getElementById('progress-text');
    
    if (progressBar) {
        progressBar.style.width = `${percentage}%`;
        progressBar.textContent = `${percentage}%`;
    }
    
    if (progressText) {
        if (percentage < 30) {
            progressText.textContent = 'Fetching historical data...';
        } else if (percentage < 60) {
            progressText.textContent = 'Calculating RSI signals...';
        } else if (percentage < 90) {
            progressText.textContent = 'Running simulation...';
        } else {
            progressText.textContent = 'Generating results...';
        }
    }
}

// Display backtest results
function displayResults(results) {
    if (!results) return;
    
    console.log('Displaying results:', results);
    
    // Update summary metrics
    updateSummaryMetrics(results);
    
    // Update performance chart
    updatePerformanceChart(results);
    
    // Update trades table
    updateTradesTable(results);
    
    // Update detailed metrics
    updateDetailedMetrics(results);
}

// Update summary metrics
function updateSummaryMetrics(results) {
    const elements = {
        'total-return': results.total_return_pct || 0,
        'annual-return': results.annual_return_pct || 0,
        'max-drawdown': results.max_drawdown_pct || 0,
        'sharpe-ratio': results.sharpe_ratio || 0,
        'total-trades': results.total_trades || 0,
        'win-rate': results.win_rate_pct || 0,
        'final-portfolio': results.final_portfolio_value || 0
    };
    
    Object.entries(elements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            if (id === 'final-portfolio') {
                element.textContent = formatCurrency(value);
            } else if (id.includes('rate') || id.includes('return') || id.includes('drawdown')) {
                const sign = value >= 0 ? '+' : '';
                element.textContent = `${sign}${value.toFixed(2)}%`;
                element.className = value >= 0 ? 'text-success' : 'text-danger';
            } else {
                element.textContent = value.toFixed(2);
            }
        }
    });
}

// Update performance chart
function updatePerformanceChart(results) {
    const ctx = document.getElementById('performance-chart');
    if (!ctx) return;
    
    // Destroy existing chart
    if (backtestChart) {
        backtestChart.destroy();
    }
    
    // Create new chart with sample data for now
    const dates = results.daily_returns?.dates || [];
    const portfolioValues = results.daily_returns?.portfolio_values || [];
    
    backtestChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Portfolio Value',
                data: portfolioValues,
                borderColor: 'rgb(75, 192, 192)',
                backgroundColor: 'rgba(75, 192, 192, 0.1)',
                tension: 0.1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: false,
                    ticks: {
                        callback: function(value) {
                            return formatCurrency(value);
                        }
                    }
                }
            },
            plugins: {
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `Portfolio: ${formatCurrency(context.parsed.y)}`;
                        }
                    }
                }
            }
        }
    });
}

// Update trades table
function updateTradesTable(results) {
    const tableBody = document.getElementById('trades-table-body');
    if (!tableBody) return;
    
    const trades = results.trades || [];
    
    if (trades.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="8" class="text-center text-muted">
                    <i class="fas fa-chart-line me-2"></i>No trades executed
                </td>
            </tr>
        `;
        return;
    }
    
    let tableHTML = '';
    trades.forEach(trade => {
        const pnlClass = trade.pnl >= 0 ? 'text-success' : 'text-danger';
        const pnlSign = trade.pnl >= 0 ? '+' : '';
        
        tableHTML += `
            <tr>
                <td>${trade.symbol}</td>
                <td>
                    <span class="badge ${trade.action === 'BUY' ? 'bg-success' : 'bg-danger'}">
                        ${trade.action}
                    </span>
                </td>
                <td>${trade.quantity}</td>
                <td>${formatCurrency(trade.price)}</td>
                <td>${new Date(trade.date).toLocaleDateString()}</td>
                <td>${trade.rsi?.toFixed(1) || '-'}</td>
                <td class="${pnlClass}">${pnlSign}${formatCurrency(trade.pnl || 0)}</td>
                <td>${trade.reason || '-'}</td>
            </tr>
        `;
    });
    
    tableBody.innerHTML = tableHTML;
}

// Update detailed metrics
function updateDetailedMetrics(results) {
    // Additional metrics can be added here
    const volatility = document.getElementById('volatility');
    const beta = document.getElementById('beta');
    const var95 = document.getElementById('var-95');
    
    if (volatility) volatility.textContent = (results.volatility_pct || 0).toFixed(2) + '%';
    if (beta) beta.textContent = (results.beta || 1.0).toFixed(2);
    if (var95) var95.textContent = (results.var_95_pct || 0).toFixed(2) + '%';
}

// Download results
function downloadResults() {
    if (!backtestResults) {
        alert('No results to download');
        return;
    }
    
    const dataStr = JSON.stringify(backtestResults, null, 2);
    const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
    
    const exportFileDefaultName = `backtest_results_${new Date().toISOString().split('T')[0]}.json`;
    
    const linkElement = document.createElement('a');
    linkElement.setAttribute('href', dataUri);
    linkElement.setAttribute('download', exportFileDefaultName);
    linkElement.click();
}

// Utility function to format currency
function formatCurrency(amount) {
    if (typeof amount !== 'number') {
        amount = parseFloat(amount) || 0;
    }
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(amount);
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeBacktest();
});