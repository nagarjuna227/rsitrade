// Dashboard Charts JavaScript

// Chart.js configuration and management for RSI Trading System

let chartInstances = {};
let chartColors = {
    primary: '#007bff',
    success: '#28a745',
    danger: '#dc3545',
    warning: '#ffc107',
    info: '#17a2b8',
    secondary: '#6c757d'
};

// Initialize all dashboard charts
function initializeDashboardCharts() {
    initializeRSIPriceChart();
    initializeSectorChart();
    initializeRSIGauge();
}

// Initialize RSI & Price Chart
function initializeRSIPriceChart() {
    const ctx = document.getElementById('rsi-price-chart');
    if (!ctx) return;

    // Sample data for initialization
    const sampleData = generateSampleData();

    chartInstances.rsiPrice = new Chart(ctx, {
        type: 'line',
        data: {
            labels: sampleData.labels,
            datasets: [{
                label: 'Price (₹)',
                data: sampleData.prices,
                borderColor: chartColors.primary,
                backgroundColor: 'rgba(0, 123, 255, 0.1)',
                yAxisID: 'price',
                tension: 0.4,
                pointRadius: 2,
                pointHoverRadius: 5
            }, {
                label: 'RSI',
                data: sampleData.rsi,
                borderColor: chartColors.success,
                backgroundColor: 'rgba(40, 167, 69, 0.1)',
                yAxisID: 'rsi',
                tension: 0.4,
                pointRadius: 2,
                pointHoverRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            scales: {
                x: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Time'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.1)'
                    }
                },
                price: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: {
                        display: true,
                        text: 'Price (₹)',
                        color: chartColors.primary
                    },
                    grid: {
                        color: 'rgba(0, 123, 255, 0.1)'
                    },
                    ticks: {
                        callback: function(value) {
                            return '₹' + value.toFixed(2);
                        }
                    }
                },
                rsi: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    min: 0,
                    max: 100,
                    title: {
                        display: true,
                        text: 'RSI',
                        color: chartColors.success
                    },
                    grid: {
                        drawOnChartArea: false,
                        color: 'rgba(40, 167, 69, 0.1)'
                    },
                    ticks: {
                        stepSize: 10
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
                        title: function(tooltipItems) {
                            return tooltipItems[0].label;
                        },
                        label: function(context) {
                            if (context.datasetIndex === 0) {
                                return `Price: ₹${context.raw.toFixed(2)}`;
                            } else {
                                return `RSI: ${context.raw.toFixed(2)}`;
                            }
                        }
                    }
                },
                annotation: {
                    annotations: {
                        oversoldLine: {
                            type: 'line',
                            yMin: 30,
                            yMax: 30,
                            scaleID: 'rsi',
                            borderColor: chartColors.danger,
                            borderWidth: 2,
                            borderDash: [5, 5],
                            label: {
                                content: 'Oversold (30)',
                                enabled: true,
                                position: 'end'
                            }
                        },
                        overboughtLine: {
                            type: 'line',
                            yMin: 70,
                            yMax: 70,
                            scaleID: 'rsi',
                            borderColor: chartColors.danger,
                            borderWidth: 2,
                            borderDash: [5, 5],
                            label: {
                                content: 'Overbought (70)',
                                enabled: true,
                                position: 'end'
                            }
                        }
                    }
                }
            }
        }
    });

    // Add RSI threshold zones
    addRSIZones();
}

// Initialize Sector Distribution Chart
function initializeSectorChart() {
    const ctx = document.getElementById('sector-chart');
    if (!ctx) return;

    chartInstances.sector = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Banking', 'Information Technology', 'FMCG', 'Energy', 'Healthcare', 'Others'],
            datasets: [{
                data: [25, 30, 15, 12, 10, 8],
                backgroundColor: [
                    chartColors.primary,
                    chartColors.success,
                    chartColors.warning,
                    chartColors.danger,
                    chartColors.info,
                    chartColors.secondary
                ],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '50%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 15,
                        usePointStyle: true
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.raw;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${percentage}%`;
                        }
                    }
                }
            },
            animation: {
                animateRotate: true,
                animateScale: true
            }
        }
    });
}

// Initialize RSI Gauge (for trading page)
function initializeRSIGauge() {
    const ctx = document.getElementById('rsi-gauge');
    if (!ctx) return;

    const currentRSI = 45; // Sample current RSI value

    chartInstances.rsiGauge = new Chart(ctx, {
        type: 'doughnut',
        data: {
            datasets: [{
                data: [currentRSI, 100 - currentRSI],
                backgroundColor: [
                    getRSIColor(currentRSI),
                    'rgba(0, 0, 0, 0.1)'
                ],
                borderWidth: 0,
                cutout: '70%'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            rotation: -90,
            circumference: 180,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    enabled: false
                }
            },
            animation: {
                animateRotate: true
            }
        },
        plugins: [{
            id: 'centerText',
            beforeDraw: function(chart) {
                const width = chart.width;
                const height = chart.height;
                const ctx = chart.ctx;
                const centerX = width / 2;
                const centerY = height / 2;

                ctx.restore();
                ctx.font = 'bold 24px Arial';
                ctx.fillStyle = getRSIColor(currentRSI);
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillText(currentRSI.toFixed(0), centerX, centerY - 10);

                ctx.font = '12px Arial';
                ctx.fillStyle = '#666';
                ctx.fillText('RSI', centerX, centerY + 15);
                ctx.save();
            }
        }]
    });
}

// Add RSI threshold zones to the main chart
function addRSIZones() {
    if (!chartInstances.rsiPrice) return;

    // Add background zones for RSI levels
    const chart = chartInstances.rsiPrice;
    const originalDraw = chart.draw;
    
    chart.draw = function() {
        const ctx = this.ctx;
        const chartArea = this.chartArea;
        
        // Save context
        ctx.save();
        
        // Draw oversold zone (0-30)
        ctx.fillStyle = 'rgba(220, 53, 69, 0.1)';
        const oversoldY = this.scales.rsi.getPixelForValue(30);
        const bottomY = this.scales.rsi.getPixelForValue(0);
        ctx.fillRect(chartArea.left, oversoldY, chartArea.width, bottomY - oversoldY);
        
        // Draw overbought zone (70-100)
        ctx.fillStyle = 'rgba(220, 53, 69, 0.1)';
        const overboughtY = this.scales.rsi.getPixelForValue(70);
        const topY = this.scales.rsi.getPixelForValue(100);
        ctx.fillRect(chartArea.left, topY, chartArea.width, overboughtY - topY);
        
        // Restore context
        ctx.restore();
        
        // Call original draw
        originalDraw.call(this);
    };
}

// Update RSI chart with new data
function updateRSIChart(symbol, data) {
    if (!chartInstances.rsiPrice || !data) return;

    const chart = chartInstances.rsiPrice;
    
    // Update data
    chart.data.labels = data.labels || data.dates;
    chart.data.datasets[0].data = data.prices;
    chart.data.datasets[1].data = data.rsi;
    
    // Update chart title
    chart.options.plugins.title = {
        display: true,
        text: `${symbol} - Price & RSI Analysis`
    };
    
    chart.update('active');
}

// Update RSI gauge
function updateRSIGauge(rsiValue) {
    if (!chartInstances.rsiGauge) return;

    const chart = chartInstances.rsiGauge;
    chart.data.datasets[0].data = [rsiValue, 100 - rsiValue];
    chart.data.datasets[0].backgroundColor[0] = getRSIColor(rsiValue);
    
    chart.update('active');
}

// Get RSI color based on value
function getRSIColor(rsiValue) {
    if (rsiValue <= 30) {
        return chartColors.success; // Oversold - potential buy
    } else if (rsiValue >= 70) {
        return chartColors.danger; // Overbought - potential sell
    } else {
        return chartColors.warning; // Neutral
    }
}

// Generate sample data for initialization
function generateSampleData() {
    const labels = [];
    const prices = [];
    const rsi = [];
    
    const basePrice = 100;
    let currentPrice = basePrice;
    
    for (let i = 0; i < 30; i++) {
        // Generate date labels
        const date = new Date();
        date.setDate(date.getDate() - (29 - i));
        labels.push(date.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }));
        
        // Generate realistic price movement
        const change = (Math.random() - 0.5) * 4; // ±2% change
        currentPrice += change;
        prices.push(Math.max(currentPrice, 50)); // Minimum price of 50
        
        // Generate RSI values (simplified)
        const rsiValue = 30 + (Math.random() * 40); // Between 30-70 mostly
        rsi.push(Math.min(Math.max(rsiValue, 0), 100));
    }
    
    return { labels, prices, rsi };
}

// Performance chart for backtest results
function createPerformanceChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.dates,
            datasets: [{
                label: 'Portfolio Value',
                data: data.portfolio_values,
                borderColor: chartColors.primary,
                backgroundColor: 'rgba(0, 123, 255, 0.1)',
                fill: true,
                tension: 0.4
            }, {
                label: 'Benchmark',
                data: data.benchmark_values,
                borderColor: chartColors.secondary,
                backgroundColor: 'rgba(108, 117, 125, 0.1)',
                fill: false,
                tension: 0.4,
                borderDash: [5, 5]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: false,
                    title: {
                        display: true,
                        text: 'Portfolio Value (₹)'
                    },
                    ticks: {
                        callback: function(value) {
                            return '₹' + (value / 1000).toFixed(0) + 'K';
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    position: 'top'
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        label: function(context) {
                            const value = context.raw;
                            return context.dataset.label + ': ₹' + value.toLocaleString('en-IN');
                        }
                    }
                }
            }
        }
    });
}

// Destroy all charts (cleanup)
function destroyAllCharts() {
    Object.values(chartInstances).forEach(chart => {
        if (chart) chart.destroy();
    });
    chartInstances = {};
}

// Resize charts on window resize
window.addEventListener('resize', () => {
    Object.values(chartInstances).forEach(chart => {
        if (chart) chart.resize();
    });
});

// Export functions
window.chartInstances = chartInstances;
window.updateRSIChart = updateRSIChart;
window.updateRSIGauge = updateRSIGauge;
window.createPerformanceChart = createPerformanceChart;
window.initializeDashboardCharts = initializeDashboardCharts;