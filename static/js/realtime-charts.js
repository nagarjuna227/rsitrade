/**
 * Real-time Chart Manager for Angel One Smart API
 * Handles live candlestick charts, RSI overlay, and real-time signal visualization
 */

class RealTimeChartManager {
    constructor() {
        this.charts = new Map();
        this.wsConnection = null;
        this.activeSymbols = new Set();
        this.chartConfigs = new Map();
        this.rsiData = new Map();
        this.signalData = new Map();
        this.priceAlerts = new Map();
        
        // Chart colors
        this.colors = {
            bullish: '#00d084',
            bearish: '#ff6b6b',
            rsi: '#6c5ce7',
            buy_signal: '#00b894',
            sell_signal: '#e17055',
            volume: '#74b9ff'
        };
        
        this.initializeWebSocket();
    }
    
    /**
     * Initialize WebSocket connection for real-time data
     */
    initializeWebSocket() {
        try {
            // Use WebSocket for real-time updates (will be implemented with Angel One feeds)
            this.startPollingUpdates();
        } catch (error) {
            console.error('WebSocket initialization failed, falling back to polling:', error);
            this.startPollingUpdates();
        }
    }
    
    /**
     * Start polling updates (fallback for WebSocket)
     */
    startPollingUpdates() {
        setInterval(() => {
            this.updateAllCharts();
        }, 5000); // Update every 5 seconds
    }
    
    /**
     * Create a new real-time chart for a symbol
     */
    async createChart(containerId, symbol, timeframe = '5minute') {
        const container = document.getElementById(containerId);
        if (!container) {
            console.error(`Container ${containerId} not found`);
            return null;
        }
        
        // Create canvas element
        const canvas = document.createElement('canvas');
        canvas.id = `chart-${symbol}-${Date.now()}`;
        canvas.style.width = '100%';
        canvas.style.height = '400px';
        container.appendChild(canvas);
        
        const ctx = canvas.getContext('2d');
        
        // Fetch initial data
        const chartData = await this.fetchChartData(symbol, timeframe);
        if (!chartData) {
            console.error(`Failed to fetch data for ${symbol}`);
            return null;
        }
        
        // Create Chart.js configuration
        const config = this.createChartConfig(symbol, chartData);
        const chart = new Chart(ctx, config);
        
        // Store chart and configuration
        this.charts.set(symbol, chart);
        this.chartConfigs.set(symbol, { containerId, timeframe });
        this.activeSymbols.add(symbol);
        
        // Initialize RSI and signal data
        this.initializeIndicatorData(symbol, chartData);
        
        return chart;
    }
    
    /**
     * Fetch chart data from Angel One Smart API
     */
    async fetchChartData(symbol, timeframe, limit = 100) {
        try {
            const response = await fetch(`/api/market/chart-data`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    symbol: symbol,
                    timeframe: timeframe,
                    limit: limit
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            return this.formatChartData(data);
            
        } catch (error) {
            console.error(`Error fetching chart data for ${symbol}:`, error);
            // Return sample data for development
            return this.generateSampleData(symbol, limit);
        }
    }
    
    /**
     * Format chart data for Chart.js
     */
    formatChartData(rawData) {
        if (!rawData || !rawData.data) {
            return null;
        }
        
        return rawData.data.map(candle => ({
            x: new Date(candle.timestamp),
            o: parseFloat(candle.open),
            h: parseFloat(candle.high),
            l: parseFloat(candle.low),
            c: parseFloat(candle.close),
            v: parseInt(candle.volume)
        }));
    }
    
    /**
     * Create Chart.js configuration with candlestick and RSI
     */
    createChartConfig(symbol, data) {
        return {
            type: 'candlestick',
            data: {
                datasets: [
                    {
                        label: `${symbol} Price`,
                        data: data,
                        borderColor: this.colors.bullish,
                        backgroundColor: this.colors.bullish,
                        borderWidth: 1
                    },
                    {
                        label: 'RSI',
                        data: [],
                        type: 'line',
                        yAxisID: 'rsi',
                        borderColor: this.colors.rsi,
                        backgroundColor: 'transparent',
                        tension: 0.4,
                        pointRadius: 0,
                        borderWidth: 2
                    },
                    {
                        label: 'Buy Signals',
                        data: [],
                        type: 'scatter',
                        backgroundColor: this.colors.buy_signal,
                        borderColor: this.colors.buy_signal,
                        pointRadius: 6,
                        pointStyle: 'triangle',
                        rotation: 0
                    },
                    {
                        label: 'Sell Signals',
                        data: [],
                        type: 'scatter',
                        backgroundColor: this.colors.sell_signal,
                        borderColor: this.colors.sell_signal,
                        pointRadius: 6,
                        pointStyle: 'triangle',
                        rotation: 180
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                scales: {
                    x: {
                        type: 'time',
                        time: {
                            unit: 'minute',
                            displayFormats: {
                                minute: 'HH:mm',
                                hour: 'HH:mm'
                            }
                        },
                        title: {
                            display: true,
                            text: 'Time'
                        }
                    },
                    y: {
                        position: 'left',
                        title: {
                            display: true,
                            text: 'Price (₹)'
                        },
                        grid: {
                            color: 'rgba(0,0,0,0.1)'
                        }
                    },
                    rsi: {
                        type: 'linear',
                        position: 'right',
                        min: 0,
                        max: 100,
                        title: {
                            display: true,
                            text: 'RSI'
                        },
                        grid: {
                            display: false
                        },
                        ticks: {
                            callback: function(value) {
                                if (value === 30 || value === 70) {
                                    return value;
                                }
                                return value % 20 === 0 ? value : '';
                            }
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        callbacks: {
                            title: function(context) {
                                return new Date(context[0].parsed.x).toLocaleString();
                            },
                            label: function(context) {
                                const data = context.raw;
                                if (data.o !== undefined) {
                                    return [
                                        `Open: ₹${data.o.toFixed(2)}`,
                                        `High: ₹${data.h.toFixed(2)}`,
                                        `Low: ₹${data.l.toFixed(2)}`,
                                        `Close: ₹${data.c.toFixed(2)}`,
                                        `Volume: ${data.v.toLocaleString()}`
                                    ];
                                }
                                return `${context.dataset.label}: ${data.y.toFixed(2)}`;
                            }
                        }
                    },
                    annotation: {
                        annotations: {
                            rsi30: {
                                type: 'line',
                                scaleID: 'rsi',
                                value: 30,
                                borderColor: this.colors.buy_signal,
                                borderWidth: 1,
                                borderDash: [5, 5],
                                label: {
                                    content: 'Oversold (30)',
                                    enabled: true,
                                    position: 'start'
                                }
                            },
                            rsi70: {
                                type: 'line',
                                scaleID: 'rsi',
                                value: 70,
                                borderColor: this.colors.sell_signal,
                                borderWidth: 1,
                                borderDash: [5, 5],
                                label: {
                                    content: 'Overbought (70)',
                                    enabled: true,
                                    position: 'start'
                                }
                            }
                        }
                    }
                }
            }
        };
    }
    
    /**
     * Initialize indicator data for a symbol
     */
    async initializeIndicatorData(symbol, chartData) {
        try {
            // Calculate RSI
            const rsiValues = await this.calculateRSI(chartData);
            this.rsiData.set(symbol, rsiValues);
            
            // Generate signals based on RSI
            const signals = this.generateSignals(chartData, rsiValues);
            this.signalData.set(symbol, signals);
            
            // Update chart with indicators
            this.updateChartIndicators(symbol);
            
        } catch (error) {
            console.error(`Error initializing indicators for ${symbol}:`, error);
        }
    }
    
    /**
     * Calculate RSI values
     */
    async calculateRSI(data, period = 14) {
        if (data.length < period + 1) {
            return [];
        }
        
        const rsiValues = [];
        
        for (let i = period; i < data.length; i++) {
            let gains = 0;
            let losses = 0;
            
            for (let j = i - period + 1; j <= i; j++) {
                const change = data[j].c - data[j - 1].c;
                if (change > 0) {
                    gains += change;
                } else {
                    losses -= change;
                }
            }
            
            const avgGain = gains / period;
            const avgLoss = losses / period;
            const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
            const rsi = 100 - (100 / (1 + rs));
            
            rsiValues.push({
                x: data[i].x,
                y: rsi
            });
        }
        
        return rsiValues;
    }
    
    /**
     * Generate buy/sell signals based on RSI
     */
    generateSignals(priceData, rsiData) {
        const signals = {
            buy: [],
            sell: []
        };
        
        for (let i = 0; i < rsiData.length; i++) {
            const rsi = rsiData[i].y;
            const pricePoint = priceData.find(p => p.x.getTime() === rsiData[i].x.getTime());
            
            if (pricePoint) {
                if (rsi <= 30) {
                    signals.buy.push({
                        x: pricePoint.x,
                        y: pricePoint.l, // Show signal at low price
                        rsi: rsi,
                        price: pricePoint.c
                    });
                } else if (rsi >= 70) {
                    signals.sell.push({
                        x: pricePoint.x,
                        y: pricePoint.h, // Show signal at high price
                        rsi: rsi,
                        price: pricePoint.c
                    });
                }
            }
        }
        
        return signals;
    }
    
    /**
     * Update chart with RSI and signals
     */
    updateChartIndicators(symbol) {
        const chart = this.charts.get(symbol);
        const rsiData = this.rsiData.get(symbol);
        const signalData = this.signalData.get(symbol);
        
        if (!chart || !rsiData || !signalData) {
            return;
        }
        
        // Update RSI dataset
        chart.data.datasets[1].data = rsiData;
        
        // Update signal datasets
        chart.data.datasets[2].data = signalData.buy;
        chart.data.datasets[3].data = signalData.sell;
        
        chart.update('none'); // No animation for real-time updates
    }
    
    /**
     * Update all active charts with new data
     */
    async updateAllCharts() {
        for (const symbol of this.activeSymbols) {
            await this.updateChart(symbol);
        }
    }
    
    /**
     * Update a specific chart with new data
     */
    async updateChart(symbol) {
        try {
            const config = this.chartConfigs.get(symbol);
            if (!config) return;
            
            // Fetch latest data point
            const newData = await this.fetchLatestData(symbol);
            if (!newData) return;
            
            const chart = this.charts.get(symbol);
            if (!chart) return;
            
            // Add new data point
            chart.data.datasets[0].data.push(newData);
            
            // Keep only last 100 points for performance
            if (chart.data.datasets[0].data.length > 100) {
                chart.data.datasets[0].data.shift();
            }
            
            // Recalculate indicators
            await this.updateIndicators(symbol, chart.data.datasets[0].data);
            
            chart.update('none');
            
        } catch (error) {
            console.error(`Error updating chart for ${symbol}:`, error);
        }
    }
    
    /**
     * Fetch latest data point from Angel One API
     */
    async fetchLatestData(symbol) {
        try {
            const response = await fetch(`/api/market/live-price`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ symbol: symbol })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            return {
                x: new Date(),
                o: parseFloat(data.open),
                h: parseFloat(data.high),
                l: parseFloat(data.low),
                c: parseFloat(data.close),
                v: parseInt(data.volume)
            };
            
        } catch (error) {
            console.error(`Error fetching latest data for ${symbol}:`, error);
            return null;
        }
    }
    
    /**
     * Update indicators with new data
     */
    async updateIndicators(symbol, priceData) {
        const rsiValues = await this.calculateRSI(priceData);
        const signals = this.generateSignals(priceData, rsiValues);
        
        this.rsiData.set(symbol, rsiValues);
        this.signalData.set(symbol, signals);
        
        this.updateChartIndicators(symbol);
        
        // Check for new signals
        this.checkNewSignals(symbol, signals);
    }
    
    /**
     * Check for new trading signals and notify
     */
    checkNewSignals(symbol, signals) {
        const lastBuy = signals.buy[signals.buy.length - 1];
        const lastSell = signals.sell[signals.sell.length - 1];
        
        // Check if signal is from last 5 minutes
        const fiveMinutesAgo = new Date(Date.now() - 5 * 60 * 1000);
        
        if (lastBuy && lastBuy.x > fiveMinutesAgo) {
            this.showSignalAlert(symbol, 'BUY', lastBuy.price, lastBuy.rsi);
        }
        
        if (lastSell && lastSell.x > fiveMinutesAgo) {
            this.showSignalAlert(symbol, 'SELL', lastSell.price, lastSell.rsi);
        }
    }
    
    /**
     * Show signal alert notification
     */
    showSignalAlert(symbol, type, price, rsi) {
        // Create notification
        if (Notification.permission === 'granted') {
            new Notification(`${type} Signal: ${symbol}`, {
                body: `Price: ₹${price.toFixed(2)}, RSI: ${rsi.toFixed(1)}`,
                icon: '/static/images/logo.png'
            });
        }
        
        // Show in-app alert
        const alertContainer = document.getElementById('alert-container');
        if (alertContainer) {
            const alertClass = type === 'BUY' ? 'success' : 'warning';
            const alert = document.createElement('div');
            alert.className = `alert alert-${alertClass} alert-dismissible fade show`;
            alert.innerHTML = `
                <strong>${type} Signal!</strong> ${symbol} at ₹${price.toFixed(2)} (RSI: ${rsi.toFixed(1)})
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            `;
            
            alertContainer.appendChild(alert);
            
            // Auto-remove after 10 seconds
            setTimeout(() => {
                alert.remove();
            }, 10000);
        }
    }
    
    /**
     * Generate sample data for development
     */
    generateSampleData(symbol, limit) {
        const data = [];
        const now = new Date();
        let price = 1000 + Math.random() * 1000;
        
        for (let i = limit; i >= 0; i--) {
            const timestamp = new Date(now.getTime() - i * 5 * 60 * 1000);
            const change = (Math.random() - 0.5) * 20;
            
            const open = price;
            const close = price + change;
            const high = Math.max(open, close) + Math.random() * 10;
            const low = Math.min(open, close) - Math.random() * 10;
            const volume = Math.floor(Math.random() * 100000) + 10000;
            
            data.push({
                x: timestamp,
                o: open,
                h: high,
                l: low,
                c: close,
                v: volume
            });
            
            price = close;
        }
        
        return data;
    }
    
    /**
     * Request notification permission
     */
    requestNotificationPermission() {
        if ('Notification' in window) {
            Notification.requestPermission();
        }
    }
    
    /**
     * Destroy a chart
     */
    destroyChart(symbol) {
        const chart = this.charts.get(symbol);
        if (chart) {
            chart.destroy();
            this.charts.delete(symbol);
            this.chartConfigs.delete(symbol);
            this.activeSymbols.delete(symbol);
            this.rsiData.delete(symbol);
            this.signalData.delete(symbol);
        }
    }
    
    /**
     * Destroy all charts
     */
    destroyAllCharts() {
        for (const symbol of this.activeSymbols) {
            this.destroyChart(symbol);
        }
    }
}

// Global chart manager instance
let chartManager = null;

// Initialize chart manager when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    chartManager = new RealTimeChartManager();
    chartManager.requestNotificationPermission();
});

// Export for use in other modules
window.RealTimeChartManager = RealTimeChartManager;
window.chartManager = chartManager;