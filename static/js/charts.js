const PALETTE = ['#4ea1ff','#2fd29a','#7c9cff','#38bdf8','#a3e635','#22d3ee','#818cf8','#34d399','#60a5fa','#6ee7b7','#93c5fd','#5eead4'];
Chart.defaults.color = '#8d98b1'; Chart.defaults.borderColor = '#2b3347';
const colorFor = (c, i) => c.cluster === -1 ? '#f5b942' : PALETTE[i % PALETTE.length];
function distChart(id, clusters) {
  const el = document.getElementById(id); if (!el) return;
  new Chart(el, {type: 'bar', data: {labels: clusters.map(c => c.cluster === -1 ? 'Noise' : 'C' + c.cluster),
    datasets: [{label: 'Records', data: clusters.map(c => c.count), backgroundColor: clusters.map(colorFor)}]},
    options: {maintainAspectRatio: false, plugins: {legend: {display: false}}, scales: {y: {beginAtZero: true}}}});
}
function shareChart(id, stats) {
  const el = document.getElementById(id); if (!el) return;
  new Chart(el, {type: 'doughnut', data: {labels: ['Clustered', 'Noise'], datasets: [{data: [stats.total_logs - stats.anomalies, stats.anomalies], backgroundColor: ['#2fd29a', '#f5b942'], borderWidth: 0}]},
    options: {maintainAspectRatio: false, cutout: '65%'}});
}
