/**
 * Analytics Page JavaScript
 * Handles real-time analytics data for the RSI Trading System
 */

class AnalyticsManager {
    constructor() {
        this.initializeAnalytics();
        this.setupEventListeners();
        this.startDataRefresh();
    }

    async initializeAnalytics() {
        console.log('Initializing Analytics Dashboard...');
        await this.loadAnalyticsData();
    }

    setupEventListeners() {
        // Refresh button
        const refreshBtn = document.getElementById('refresh-analytics');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.loadAnalyticsData());
        }

        // Time period selector
        const periodSelector = document.getElementById('analytics-period');
        if (periodSelector) {
            periodSelector.addEventListener('change', () => this.loadAnalyticsData());
        }
    }

    async loadAnalyticsData() {
        try {
            console.log('Loading analytics data...');

            // Load all analytics data in parallel
            const [performanceData, signalsData, sectorData] = await Promise.all([
                this.fetchPerformanceMetrics(),
                this.fetchSignalAnalysis(),
                this.fetchSectorPerformance()
            ]);

            // Update UI with real data
            this.updatePerformanceMetrics(performanceData);
            this.updateSignalAnalysis(signalsData);
            this.updateSectorPerformance(sectorData);

            console.log('Analytics data loaded successfully');
        } catch (error) {
            console.error('Error loading analytics data:', error);
            this.showError('Failed to load analytics data');
        }
    }

    async fetchPerformanceMetrics() {
        const response = await fetch('/api/analytics/performance');
        if (!response.ok) throw new Error('Failed to fetch performance metrics');
        return await response.json();
    }

    async fetchSignalAnalysis() {
        const response = await fetch('/api/analytics/signals');
        if (!response.ok) throw new Error('Failed to fetch signal analysis');
        return await response.json();
    }

    async fetchSectorPerformance() {
        const response = await fetch('/api/analytics/sectors');
        if (!response.ok) throw new Error('Failed to fetch sector performance');
        return await response.json();
    }

    updatePerformanceMetrics(data) {
        // Update YTD Return
        const ytdElement = document.getElementById('ytd-return');
        if (ytdElement && data.ytd_return !== undefined) {
            ytdElement.textContent = `${data.ytd_return >= 0 ? '+' : ''}${data.ytd_return.toFixed(2)}%`;
            ytdElement.className = data.ytd_return >= 0 ? 'h5 mb-0 font-weight-bold text-success' : 'h5 mb-0 font-weight-bold text-danger';
        }

        // Update Sharpe Ratio
        const sharpeElement = document.getElementById('sharpe-ratio-display');
        if (sharpeElement && data.sharpe_ratio !== undefined) {
            sharpeElement.textContent = data.sharpe_ratio.toFixed(2);
        }

        // Update Win Rate
        const winRateElement = document.getElementById('win-rate');
        if (winRateElement && data.win_rate !== undefined) {
            winRateElement.textContent = `${data.win_rate.toFixed(1)}%`;
        }

        // Update Total Trades
        const totalTradesElement = document.getElementById('total-trades');
        if (totalTradesElement && data.total_trades !== undefined) {
            totalTradesElement.textContent = data.total_trades;
        }
    }

    updateSignalAnalysis(data) {
        // Update signal statistics
        const totalSignalsElement = document.getElementById('total-signals');
        if (totalSignalsElement && data.total_signals !== undefined) {
            totalSignalsElement.textContent = data.total_signals;
        }

        const buySignalsElement = document.getElementById('buy-signals');
        if (buySignalsElement && data.buy_signals !== undefined) {
            buySignalsElement.textContent = data.buy_signals;
        }

        const sellSignalsElement = document.getElementById('sell-signals');
        if (sellSignalsElement && data.sell_signals !== undefined) {
            sellSignalsElement.textContent = data.sell_signals;
        }

        const accuracyElement = document.getElementById('signal-accuracy');
        if (accuracyElement && data.accuracy !== undefined) {
            accuracyElement.textContent = `${data.accuracy.toFixed(1)}%`;
        }

        const responseTimeElement = document.getElementById('avg-response-time');
        if (responseTimeElement && data.avg_response_time !== undefined) {
            responseTimeElement.textContent = `${data.avg_response_time}ms`;
        }
    }

    updateSectorPerformance(data) {
        const sectorTableBody = document.getElementById('sector-performance-table');
        if (!sectorTableBody || !data.sectors) return;

        // Clear existing rows
        sectorTableBody.innerHTML = '';

        // Add real sector data
        data.sectors.forEach(sector => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td class="font-weight-bold">${sector.name}</td>
                <td class="${sector.return >= 0 ? 'text-success' : 'text-danger'}">
                    ${sector.return >= 0 ? '+' : ''}${sector.return.toFixed(1)}%
                </td>
                <td class="text-muted">${sector.trades}</td>
            `;
            sectorTableBody.appendChild(row);
        });
    }

    startDataRefresh() {
        // Refresh analytics data every 5 minutes
        setInterval(() => {
            this.loadAnalyticsData();
        }, 5 * 60 * 1000);
    }

    showError(message) {
        // Show error notification
        const errorAlert = document.createElement('div');
        errorAlert.className = 'alert alert-danger alert-dismissible fade show';
        errorAlert.innerHTML = `
            <strong>Error:</strong> ${message}
            <button type="button" class="close" data-dismiss="alert">
                <span>&times;</span>
            </button>
        `;
        
        const container = document.querySelector('.container-fluid');
        if (container) {
            container.insertBefore(errorAlert, container.firstChild);
            
            // Auto-dismiss after 5 seconds
            setTimeout(() => {
                errorAlert.remove();
            }, 5000);
        }
    }
}

// Initialize analytics when page loads
document.addEventListener('DOMContentLoaded', function() {
    window.analyticsManager = new AnalyticsManager();
});