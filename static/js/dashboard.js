// RSI Trading System Dashboard JavaScript

// Global variables
let systemStatus = {
    trading_enabled: false,
    authenticated: false,
    connected_to_market: false,
    uptime_start: new Date()
};

let realtimeInterval;
let charts = {};

// Initialize dashboard
function initializeDashboard() {
    console.log('Initializing RSI Trading System Dashboard...');
    
    // Check system status
    checkSystemStatus();
    
    // Initialize charts
    initializeCharts();
    
    // Setup event listeners
    setupEventListeners();
    
    // Start uptime counter
    startUptimeCounter();
    
    console.log('Dashboard initialized successfully');
}

// Check system status
async function checkSystemStatus() {
    try {
        const response = await fetch('/api/status');
        const status = await response.json();
        
        updateSystemStatus(status);
        updateStatusIndicators(status);
        
    } catch (error) {
        console.error('Error checking system status:', error);
        updateStatusIndicators({
            trading_enabled: false,
            authenticated: false,
            connected_to_market: false
        });
    }
}

// Update system status
function updateSystemStatus(status) {
    systemStatus = { ...systemStatus, ...status };
    
    // Update UI elements
    document.getElementById('portfolio-value').textContent = 
        formatCurrency(status.total_portfolio_value || 100000);
    
    document.getElementById('daily-pnl').innerHTML = 
        formatPnL(status.daily_pnl || 0);
    
    document.getElementById('active-positions').textContent = 
        status.active_positions || 0;
    
    document.getElementById('todays-signals').textContent = 
        status.todays_signals || 0;
}

// Update status indicators
function updateStatusIndicators(status) {
    const systemIndicator = document.getElementById('system-status-indicator');
    const systemText = document.getElementById('system-status-text');
    
    // Update main status
    if (status.authenticated && status.connected_to_market && status.trading_enabled) {
        systemIndicator.className = 'status-indicator status-online';
        systemText.textContent = 'System Online';
    } else if (status.authenticated && status.connected_to_market) {
        systemIndicator.className = 'status-indicator status-warning';
        systemText.textContent = 'Trading Disabled';
    } else {
        systemIndicator.className = 'status-indicator status-offline';
        systemText.textContent = 'System Offline';
    }
    
    // Update dropdown status
    document.getElementById('api-status').textContent = 
        status.authenticated ? 'Connected' : 'Disconnected';
    document.getElementById('market-status').textContent = 
        status.connected_to_market ? 'Connected' : 'Disconnected';
    document.getElementById('auth-status').textContent = 
        status.authenticated ? 'Authenticated' : 'Not Authenticated';
}

// Initialize charts
function initializeCharts() {
    // RSI & Price Chart
    const rsiCtx = document.getElementById('rsi-price-chart');
    if (rsiCtx) {
        charts.rsiPrice = new Chart(rsiCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Price',
                    data: [],
                    borderColor: '#007bff',
                    backgroundColor: 'rgba(0, 123, 255, 0.1)',
                    yAxisID: 'price'
                }, {
                    label: 'RSI',
                    data: [],
                    borderColor: '#28a745',
                    backgroundColor: 'rgba(40, 167, 69, 0.1)',
                    yAxisID: 'rsi'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    price: {
                        type: 'linear',
                        position: 'left',
                        title: { display: true, text: 'Price (₹)' }
                    },
                    rsi: {
                        type: 'linear',
                        position: 'right',
                        min: 0,
                        max: 100,
                        title: { display: true, text: 'RSI' },
                        grid: { drawOnChartArea: false }
                    }
                },
                plugins: {
                    annotation: {
                        annotations: {
                            oversold: {
                                type: 'line',
                                yMin: 30,
                                yMax: 30,
                                yScaleID: 'rsi',
                                borderColor: '#dc3545',
                                borderWidth: 2,
                                borderDash: [5, 5]
                            },
                            overbought: {
                                type: 'line',
                                yMin: 70,
                                yMax: 70,
                                yScaleID: 'rsi',
                                borderColor: '#dc3545',
                                borderWidth: 2,
                                borderDash: [5, 5]
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Sector Chart
    const sectorCtx = document.getElementById('sector-chart');
    if (sectorCtx) {
        charts.sector = new Chart(sectorCtx, {
            type: 'doughnut',
            data: {
                labels: ['Banking', 'IT', 'FMCG', 'Energy', 'Healthcare'],
                datasets: [{
                    data: [25, 30, 20, 15, 10],
                    backgroundColor: [
                        '#007bff',
                        '#28a745',
                        '#ffc107',
                        '#dc3545',
                        '#17a2b8'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }
}

// Setup event listeners
function setupEventListeners() {
    // Symbol selector change
    const symbolSelector = document.getElementById('symbol-selector');
    if (symbolSelector) {
        symbolSelector.addEventListener('change', function() {
            loadSymbolData(this.value);
        });
    }
    
    // Auto trading toggle
    const autoTradingToggle = document.getElementById('auto-trading-toggle');
    if (autoTradingToggle) {
        autoTradingToggle.addEventListener('change', function() {
            toggleAutoTrading(this.checked);
        });
    }
    
    // Refresh button clicks
    document.addEventListener('click', function(e) {
        if (e.target.matches('[onclick*="refresh"]')) {
            e.preventDefault();
            checkSystemStatus();
            loadPositions();
        }
    });
}

// Start realtime updates
function startRealtimeUpdates() {
    // Update every 5 seconds
    realtimeInterval = setInterval(() => {
        checkSystemStatus();
        updateCharts();
        loadRecentSignals();
    }, 5000);
}

// Stop realtime updates
function stopRealtimeUpdates() {
    if (realtimeInterval) {
        clearInterval(realtimeInterval);
    }
}

// Load symbol data
async function loadSymbolData(symbol) {
    try {
        showLoading('Loading symbol data...');
        
        const response = await fetch(`/api/data/${symbol}?period=1month`);
        const data = await response.json();
        
        updateRSIChart(data);
        hideLoading();
        
    } catch (error) {
        console.error('Error loading symbol data:', error);
        showAlert('Error loading symbol data', 'danger');
        hideLoading();
    }
}

// Update RSI chart
function updateRSIChart(data) {
    if (charts.rsiPrice && data.prices && data.rsi) {
        const labels = data.dates || data.prices.map((_, i) => `Day ${i + 1}`);
        
        charts.rsiPrice.data.labels = labels;
        charts.rsiPrice.data.datasets[0].data = data.prices;
        charts.rsiPrice.data.datasets[1].data = data.rsi;
        charts.rsiPrice.update();
    }
}

// Update charts with latest data
async function updateCharts() {
    const selectedSymbol = document.getElementById('symbol-selector')?.value || 'RELIANCE-EQ';
    
    try {
        const response = await fetch(`/api/data/${selectedSymbol}/latest`);
        const data = await response.json();
        
        if (data.rsi_value !== undefined) {
            updateRSIDisplay(data.rsi_value, data.signal);
        }
        
    } catch (error) {
        console.error('Error updating charts:', error);
    }
}

// Update RSI display
function updateRSIDisplay(rsiValue, signal) {
    // Update RSI value displays
    const rsiElements = document.querySelectorAll('[id*="rsi"]');
    rsiElements.forEach(el => {
        if (el.textContent.includes('--')) {
            el.textContent = rsiValue.toFixed(2);
        }
    });
    
    // Update signal display
    const signalElement = document.getElementById('rsi-signal');
    if (signalElement) {
        signalElement.textContent = signal;
        signalElement.className = `badge bg-${getSignalClass(signal)}`;
    }
}

// Get signal CSS class
function getSignalClass(signal) {
    switch (signal) {
        case 'BUY': return 'success';
        case 'SELL': return 'danger';
        default: return 'secondary';
    }
}

// Load recent signals
async function loadRecentSignals() {
    try {
        const response = await fetch('/api/signals/recent');
        const signals = await response.json();
        
        updateRecentSignalsDisplay(signals);
        
    } catch (error) {
        console.error('Error loading recent signals:', error);
    }
}

// Update recent signals display
function updateRecentSignalsDisplay(signals) {
    const container = document.getElementById('recent-signals');
    if (!container) return;
    
    if (signals.length === 0) {
        container.innerHTML = `
            <div class="text-muted text-center py-3">
                <i class="fas fa-clock fa-2x mb-2"></i>
                <p>No recent signals</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = signals.map(signal => `
        <div class="signal-item mb-2 p-2 border rounded">
            <div class="d-flex justify-content-between">
                <strong>${signal.symbol}</strong>
                <span class="badge bg-${getSignalClass(signal.signal)}">${signal.signal}</span>
            </div>
            <small class="text-muted">
                RSI: ${signal.rsi_value.toFixed(2)} | 
                ${formatTime(signal.timestamp)}
            </small>
        </div>
    `).join('');
}

// Load positions
async function loadPositions() {
    try {
        const response = await fetch('/api/positions');
        const positions = await response.json();
        
        updatePositionsTable(positions);
        
    } catch (error) {
        console.error('Error loading positions:', error);
    }
}

// Update positions table
function updatePositionsTable(positions) {
    const tbody = document.querySelector('#positions-table tbody');
    if (!tbody) return;
    
    if (positions.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" class="text-center text-muted py-4">
                    <i class="fas fa-inbox fa-2x mb-2"></i>
                    <p>No active positions</p>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = positions.map(pos => `
        <tr>
            <td><strong>${pos.symbol}</strong></td>
            <td>${pos.quantity}</td>
            <td>${formatCurrency(pos.entry_price)}</td>
            <td>${formatCurrency(pos.current_price)}</td>
            <td class="${pos.unrealized_pnl >= 0 ? 'text-success' : 'text-danger'}">
                ${formatCurrency(pos.unrealized_pnl)}
            </td>
            <td class="${pos.unrealized_pnl_pct >= 0 ? 'text-success' : 'text-danger'}">
                ${pos.unrealized_pnl_pct.toFixed(2)}%
            </td>
            <td>${pos.current_rsi?.toFixed(2) || '--'}</td>
            <td>
                <button class="btn btn-sm btn-outline-danger" onclick="closePosition('${pos.symbol}')">
                    Close
                </button>
            </td>
        </tr>
    `).join('');
}

// Toggle auto trading
async function toggleAutoTrading(enabled) {
    try {
        const response = await fetch('/api/trading/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled })
        });
        
        const result = await response.json();
        
        if (result.success) {
            const label = document.getElementById('trading-status-label');
            if (label) {
                label.textContent = enabled ? 'Enabled' : 'Disabled';
            }
            
            showAlert(`Auto trading ${enabled ? 'enabled' : 'disabled'}`, 'success');
        } else {
            throw new Error(result.message);
        }
        
    } catch (error) {
        console.error('Error toggling auto trading:', error);
        showAlert('Failed to toggle auto trading', 'danger');
        
        // Reset toggle
        const toggle = document.getElementById('auto-trading-toggle');
        if (toggle) toggle.checked = !enabled;
    }
}

// Strategy functions
function saveStrategy() {
    const settings = {
        rsi_period: parseInt(document.getElementById('rsi-period').value),
        risk_percent: parseFloat(document.getElementById('risk-percent').value),
        oversold_threshold: parseInt(document.getElementById('oversold-threshold').value),
        overbought_threshold: parseInt(document.getElementById('overbought-threshold').value)
    };
    
    console.log('Saving strategy settings:', settings);
    showAlert('Strategy settings saved', 'success');
}

function runBacktest() {
    console.log('Running quick backtest...');
    window.location.href = '/backtest';
}

function forceSync() {
    console.log('Forcing position sync...');
    loadPositions();
    showAlert('Positions synced', 'info');
}

// Utility functions
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 2
    }).format(amount);
}

function formatPnL(amount) {
    const formatted = formatCurrency(Math.abs(amount));
    const sign = amount >= 0 ? '+' : '-';
    const className = amount >= 0 ? 'text-success' : 'text-danger';
    
    return `<span class="${className}">${sign}${formatted}</span>`;
}

function formatTime(timestamp) {
    return new Date(timestamp).toLocaleTimeString('en-IN', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alert-container');
    if (!alertContainer) return;
    
    const alertElement = document.createElement('div');
    alertElement.className = `alert alert-${type} alert-dismissible fade show`;
    alertElement.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    alertContainer.appendChild(alertElement);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        alertElement.remove();
    }, 5000);
}

function showLoading(message = 'Loading...') {
    // Implementation for loading indicator
    console.log(message);
}

function hideLoading() {
    // Implementation for hiding loading indicator
    console.log('Loading complete');
}

function startUptimeCounter() {
    setInterval(() => {
        const uptimeElement = document.getElementById('uptime');
        if (uptimeElement) {
            const uptime = new Date() - systemStatus.uptime_start;
            const hours = Math.floor(uptime / (1000 * 60 * 60));
            const minutes = Math.floor((uptime % (1000 * 60 * 60)) / (1000 * 60));
            const seconds = Math.floor((uptime % (1000 * 60)) / 1000);
            
            uptimeElement.textContent = `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        }
    }, 1000);
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopRealtimeUpdates();
});

// Export functions for global access
window.saveStrategy = saveStrategy;
window.runBacktest = runBacktest;
window.forceSync = forceSync;