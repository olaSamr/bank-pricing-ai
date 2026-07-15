/**
 * Bank Pricing AI - Interactive Dashboard
 * Primis Bank branded UI with live chart updates
 */

const PRIMIS_GREEN = '#CCFF00';
const PRIMIS_GREEN_DARK = '#84BD00';
const PRIMIS_GREEN_DIM = 'rgba(204, 255, 0, 0.15)';

// Chart.js global config
Chart.defaults.color = '#8b9bb4';
Chart.defaults.borderColor = '#1e2a3a';
Chart.defaults.font.family = 'Inter, sans-serif';

// ============ TAB NAVIGATION ============
document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
        const group = tab.closest('.panel');
        group.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        group.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById(`tab-${tab.dataset.tab}`).classList.add('active');
    });
});

// ============ YIELD CURVE CHART ============
const yieldCtx = document.getElementById('yield-curve-chart').getContext('2d');
const yieldChart = new Chart(yieldCtx, {
    type: 'line',
    data: {
        labels: ['1M', '3M', '6M', '1Y', '2Y', '5Y', '10Y', '30Y'],
        datasets: [{
            label: 'Current Curve',
            data: [4.20, 4.40, 4.60, 4.70, 4.50, 4.30, 4.20, 4.40],
            borderColor: PRIMIS_GREEN,
            backgroundColor: PRIMIS_GREEN_DIM,
            borderWidth: 2.5,
            pointBackgroundColor: PRIMIS_GREEN,
            pointBorderColor: PRIMIS_GREEN,
            pointRadius: 4,
            pointHoverRadius: 6,
            fill: true,
            tension: 0.4,
        }, {
            label: '30 Days Ago',
            data: [4.10, 4.30, 4.50, 4.60, 4.45, 4.25, 4.15, 4.35],
            borderColor: 'rgba(139, 155, 180, 0.4)',
            borderWidth: 1.5,
            borderDash: [5, 5],
            pointRadius: 0,
            fill: false,
            tension: 0.4,
        }]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                display: true,
                position: 'top',
                labels: { boxWidth: 12, padding: 16, font: { size: 11 } }
            }
        },
        scales: {
            y: {
                min: 3.5,
                max: 5.5,
                grid: { color: 'rgba(30, 42, 58, 0.5)' },
                ticks: { callback: v => v.toFixed(1) + '%' }
            },
            x: {
                grid: { display: false }
            }
        }
    }
});

// ============ PERFORMANCE CHART ============
const perfCtx = document.getElementById('performance-chart').getContext('2d');

function generateCumulativePnL(days, trend, noise) {
    const data = [];
    let cumulative = 0;
    for (let i = 0; i < days; i++) {
        cumulative += trend + (Math.random() - 0.5) * noise;
        data.push(cumulative);
    }
    return data;
}

const perfChart = new Chart(perfCtx, {
    type: 'line',
    data: {
        labels: Array.from({ length: 252 }, (_, i) => i + 1),
        datasets: [{
            label: 'RL Agent',
            data: generateCumulativePnL(252, 1.5, 3),
            borderColor: PRIMIS_GREEN,
            borderWidth: 2,
            pointRadius: 0,
            tension: 0.3,
        }, {
            label: 'Fixed Spread',
            data: generateCumulativePnL(252, 0.8, 2.5),
            borderColor: '#ff5252',
            borderWidth: 1.5,
            pointRadius: 0,
            tension: 0.3,
            borderDash: [4, 4],
        }, {
            label: 'Adaptive Rules',
            data: generateCumulativePnL(252, 1.0, 2.8),
            borderColor: '#ffc107',
            borderWidth: 1.5,
            pointRadius: 0,
            tension: 0.3,
            borderDash: [2, 2],
        }]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                display: true,
                position: 'top',
                labels: { boxWidth: 12, padding: 10, font: { size: 10 } }
            }
        },
        scales: {
            y: {
                grid: { color: 'rgba(30, 42, 58, 0.5)' },
                ticks: { font: { size: 10 } }
            },
            x: {
                grid: { display: false },
                ticks: { maxTicksLimit: 6, font: { size: 10 } }
            }
        }
    }
});

// ============ EXPLAINABILITY CHART ============
const explainCtx = document.getElementById('explainability-chart').getContext('2d');
const explainChart = new Chart(explainCtx, {
    type: 'radar',
    data: {
        labels: ['Fed Rate', 'Yield Curve', 'VIX', 'Competitor', 'Unemployment', 'GDP', 'Consumer Conf.'],
        datasets: [{
            label: 'Feature Importance',
            data: [85, 62, 58, 72, 45, 28, 32],
            backgroundColor: PRIMIS_GREEN_DIM,
            borderColor: PRIMIS_GREEN,
            borderWidth: 2,
            pointBackgroundColor: PRIMIS_GREEN,
            pointRadius: 4,
        }]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
            r: {
                beginAtZero: true,
                max: 100,
                grid: { color: 'rgba(30, 42, 58, 0.5)' },
                angleLines: { color: 'rgba(30, 42, 58, 0.5)' },
                pointLabels: { font: { size: 10 } },
                ticks: { display: false }
            }
        }
    }
});

// ============ SCENARIO ANALYSIS ============
const scenarioCtx = document.getElementById('scenario-chart').getContext('2d');
let scenarioChart = null;

function updateRangeDisplays() {
    document.getElementById('fed-change-val').textContent =
        document.getElementById('fed-change').value + 'bp';
    document.getElementById('unemp-shock-val').textContent =
        parseFloat(document.getElementById('unemp-shock').value).toFixed(1) + 'pp';
    document.getElementById('horizon-val').textContent =
        document.getElementById('horizon').value + 'd';
}

document.querySelectorAll('.control-group input[type="range"]').forEach(input => {
    input.addEventListener('input', updateRangeDisplays);
});

document.getElementById('run-scenario').addEventListener('click', () => {
    const fedChange = parseInt(document.getElementById('fed-change').value);
    const unempShock = parseFloat(document.getElementById('unemp-shock').value);
    const horizon = parseInt(document.getElementById('horizon').value);

    const nims = [];
    const delinquencies = [];
    const labels = [];

    for (let d = 0; d < horizon; d++) {
        labels.push(d);
        const nim = 3.5 - (fedChange / 10000) * (d / horizon) * 100 + (Math.random() - 0.5) * 0.1;
        nims.push(nim);
        const delinq = 2.5 + unempShock * 0.5 * (d / horizon) + (Math.random() - 0.5) * 0.1;
        delinquencies.push(delinq);
    }

    if (scenarioChart) scenarioChart.destroy();

    scenarioChart = new Chart(scenarioCtx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'NIM (%)',
                data: nims,
                borderColor: PRIMIS_GREEN,
                borderWidth: 2,
                pointRadius: 0,
                tension: 0.3,
                yAxisID: 'y',
            }, {
                label: 'Delinquency (%)',
                data: delinquencies,
                borderColor: '#ff5252',
                borderWidth: 2,
                pointRadius: 0,
                tension: 0.3,
                yAxisID: 'y1',
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: { boxWidth: 12, padding: 16, font: { size: 11 } }
                }
            },
            scales: {
                y: {
                    position: 'left',
                    grid: { color: 'rgba(30, 42, 58, 0.5)' },
                    ticks: { callback: v => v.toFixed(1) + '%', font: { size: 10 } },
                    title: { display: true, text: 'NIM', font: { size: 10 } }
                },
                y1: {
                    position: 'right',
                    grid: { display: false },
                    ticks: { callback: v => v.toFixed(1) + '%', font: { size: 10 } },
                    title: { display: true, text: 'Delinquency', font: { size: 10 } }
                },
                x: {
                    grid: { display: false },
                    ticks: { maxTicksLimit: 6, font: { size: 10 } },
                    title: { display: true, text: 'Days', font: { size: 10 } }
                }
            }
        }
    });
});

// ============ LIVE MARKET SIMULATION ============
function animateMarketData() {
    const fedRate = 4.25 + (Math.random() - 0.5) * 0.1;
    const yield10y = 4.20 + (Math.random() - 0.5) * 0.1;
    const vix = 18.5 + (Math.random() - 0.5) * 2;
    const nim = 3.52 + (Math.random() - 0.5) * 0.1;

    document.getElementById('fed-rate').textContent = fedRate.toFixed(2) + '%';
    document.getElementById('yield-10y').textContent = yield10y.toFixed(2) + '%';
    document.getElementById('vix').textContent = vix.toFixed(1);
    document.getElementById('nim').textContent = nim.toFixed(2) + '%';
}

setInterval(animateMarketData, 5000);

// ============ INITIAL ANIMATIONS ============
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.pricing-card').forEach((card, i) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        setTimeout(() => {
            card.style.transition = 'all 0.4s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, i * 100);
    });

    document.querySelectorAll('.market-card').forEach((card, i) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(10px)';
        setTimeout(() => {
            card.style.transition = 'all 0.3s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, i * 80);
    });
});
