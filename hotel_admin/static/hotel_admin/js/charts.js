// Configuration et gestion des graphiques Chart.js
class HotelCharts {
    constructor() {
        this.charts = new Map();
        this.defaultColors = [
            '#3498db', '#2ecc71', '#e74c3c', '#f39c12', '#9b59b6',
            '#1abc9c', '#d35400', '#c0392b', '#16a085', '#8e44ad'
        ];
    }
    
    initStatsChart() {
        const ctx = document.getElementById('statsChart');
        if (!ctx) return;
        
        this.statsChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Revenu (XOF)',
                        data: [],
                        borderColor: '#3498db',
                        backgroundColor: 'rgba(52, 152, 219, 0.1)',
                        borderWidth: 2,
                        fill: true,
                        tension: 0.4
                    },
                    {
                        label: 'Taux d\'occupation (%)',
                        data: [],
                        borderColor: '#2ecc71',
                        backgroundColor: 'rgba(46, 204, 113, 0.1)',
                        borderWidth: 2,
                        fill: true,
                        tension: 0.4,
                        yAxisID: 'y1'
                    }
                ]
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
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: 'Revenu (XOF)'
                        },
                        grid: {
                            borderDash: [5, 5]
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'Occupation (%)'
                        },
                        grid: {
                            drawOnChartArea: false
                        },
                        min: 0,
                        max: 100
                    }
                },
                plugins: {
                    legend: {
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) {
                                    label += ': ';
                                }
                                if (context.parsed.y !== null) {
                                    if (context.dataset.yAxisID === 'y1') {
                                        label += context.parsed.y + '%';
                                    } else {
                                        label += new Intl.NumberFormat('fr-FR').format(context.parsed.y) + ' XOF';
                                    }
                                }
                                return label;
                            }
                        }
                    }
                }
            }
        });
        
        return this.statsChart;
    }
    
    initRevenueChart(ctx, data) {
        return new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Revenu par type de chambre',
                    data: data.values,
                    backgroundColor: this.defaultColors,
                    borderColor: this.defaultColors.map(color => color + 'dd'),
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.dataset.label + ': ' + 
                                    new Intl.NumberFormat('fr-FR').format(context.parsed.y) + ' XOF';
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Revenu (XOF)'
                        }
                    }
                }
            }
        });
    }
    
    initOccupancyChart(ctx, data) {
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.dates,
                datasets: [{
                    label: 'Taux d\'occupation (%)',
                    data: data.occupancy,
                    borderColor: '#2ecc71',
                    backgroundColor: 'rgba(46, 204, 113, 0.1)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        min: 0,
                        max: 100,
                        title: {
                            display: true,
                            text: 'Taux d\'occupation (%)'
                        }
                    }
                }
            }
        });
    }
    
    initPieChart(ctx, data) {
        return new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.values,
                    backgroundColor: this.defaultColors,
                    borderColor: '#fff',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = Math.round((context.parsed / total) * 100);
                                return context.label + ': ' + percentage + '%';
                            }
                        }
                    }
                }
            }
        });
    }
    
    async loadChartData(period = 'week') {
        try {
            const data = await HotelAdmin.loadData(`/hotel_admin/api/stats/?period=${period}`);
            
            if (this.statsChart) {
                this.statsChart.data.labels = data.labels;
                this.statsChart.data.datasets[0].data = data.revenue;
                this.statsChart.data.datasets[1].data = data.occupancy;
                this.statsChart.update();
            }
            
            return data;
        } catch (error) {
            console.error('Error loading chart data:', error);
            HotelAdmin.showNotification('Erreur lors du chargement des données du graphique', 'danger');
        }
    }
    
    destroy() {
        this.charts.forEach((chart, id) => {
            chart.destroy();
        });
        this.charts.clear();
    }
}

// Initialisation globale
document.addEventListener('DOMContentLoaded', function() {
    window.hotelCharts = new HotelCharts();
    
    // Initialiser le graphique principal s'il existe
    const statsChart = document.getElementById('statsChart');
    if (statsChart) {
        window.hotelCharts.initStatsChart();
        window.hotelCharts.loadChartData('week');
    }
    
    // Initialiser les autres graphiques
    document.querySelectorAll('[data-chart]').forEach(element => {
        const chartType = element.dataset.chart;
        const chartData = JSON.parse(element.dataset.chartData || '{}');
        
        switch (chartType) {
            case 'revenue':
                window.hotelCharts.charts.set(element.id, window.hotelCharts.initRevenueChart(element, chartData));
                break;
            case 'occupancy':
                window.hotelCharts.charts.set(element.id, window.hotelCharts.initOccupancyChart(element, chartData));
                break;
            case 'pie':
                window.hotelCharts.charts.set(element.id, window.hotelCharts.initPieChart(element, chartData));
                break;
        }
    });
});

// Fonction globale pour le chargement des données
async function loadChartData(period) {
    if (window.hotelCharts) {
        return await window.hotelCharts.loadChartData(period);
    }
}