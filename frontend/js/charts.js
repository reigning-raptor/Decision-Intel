/**
 * Chart.js wrapper configuration module.
 * Manages canvas initialization, data mapping, and chart destruction lifecycle.
 */
let chartInstances = {};

/**
 * Destroys all active Chart.js instances to clear memory and canvas contexts.
 */
export function destroyDashboardCharts() {
  ['frequencyChart', 'winRateChart', 'expectancyChart'].forEach(chartId => {
    if (chartInstances[chartId]) {
      try {
        chartInstances[chartId].destroy();
      } catch (err) {
        console.warn(`Failed to destroy chart instance ${chartId}:`, err);
      }
      chartInstances[chartId] = null;
    }
  });
}

/**
 * Renders Dashboard analytics charts using active knowledge base patterns data.
 * @param {Array} playbookEntries - Active knowledge base entries with metrics
 */
export function renderDashboardCharts(playbookEntries) {
  // 1. Destroy existing instances to clean canvas contexts and prevent overlaps
  ['frequencyChart', 'winRateChart', 'expectancyChart'].forEach(chartId => {
    if (chartInstances[chartId]) {
      chartInstances[chartId].destroy();
      chartInstances[chartId] = null;
    }
  });

  if (!playbookEntries || playbookEntries.length === 0) {
    return;
  }

  // Sort patterns by occurrence count descending for unified presentation
  const sortedEntries = [...playbookEntries].sort((a, b) => b.metrics.occurrence_count - a.metrics.occurrence_count);

  const labels = sortedEntries.map(entry => entry.setup_name);
  const frequencies = sortedEntries.map(entry => entry.metrics.occurrence_count);
  const winRates = sortedEntries.map(entry => Math.round(entry.metrics.win_rate * 100));
  const expectancies = sortedEntries.map(entry => entry.metrics.expectancy);

  // Layout color definitions
  const gridLineColor = '#334155'; // Slate 700
  const tickTextColor = '#94a3b8';  // Slate 400

  // Chart 1: Pattern Ingestion Frequencies (Bar Chart)
  const ctxFreq = document.getElementById('frequencyChart');
  if (ctxFreq) {
    chartInstances['frequencyChart'] = new Chart(ctxFreq, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          data: frequencies,
          backgroundColor: '#3b82f6', // Neon blue
          borderRadius: 6,
          barThickness: 24
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: { enabled: true }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: tickTextColor, font: { family: 'Inter' } }
          },
          y: {
            grid: { color: gridLineColor },
            ticks: { color: tickTextColor, stepSize: 1 }
          }
        }
      }
    });
  }

  // Chart 2: Win Rate by Setup Type (Horizontal Bar Chart)
  const ctxWin = document.getElementById('winRateChart');
  if (ctxWin) {
    chartInstances['winRateChart'] = new Chart(ctxWin, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          data: winRates,
          backgroundColor: '#10b981', // Emerald green
          borderRadius: 6,
          barThickness: 16
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (context) => ` Win Rate: ${context.parsed.x}%`
            }
          }
        },
        scales: {
          x: {
            grid: { color: gridLineColor },
            ticks: { color: tickTextColor },
            min: 0,
            max: 100
          },
          y: {
            grid: { display: false },
            ticks: { color: tickTextColor }
          }
        }
      }
    });
  }

  // Chart 3: Statistical Expectancy by Setup (Bar Chart)
  const ctxExp = document.getElementById('expectancyChart');
  if (ctxExp) {
    chartInstances['expectancyChart'] = new Chart(ctxExp, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          data: expectancies,
          backgroundColor: expectancies.map(value => value >= 0 ? '#10b981' : '#ef4444'), // Green for profitable, red for unprofitable
          borderRadius: 6,
          barThickness: 24
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: tickTextColor }
          },
          y: {
            grid: { color: gridLineColor },
            ticks: { color: tickTextColor }
          }
        }
      }
    });
  }
}
