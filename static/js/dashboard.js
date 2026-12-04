const fmt = n => Number(n).toLocaleString();
const esc = s => { const d = document.createElement('div'); d.textContent = s; return d.innerHTML; };

// Loading indicator for the long-running analysis request
document.getElementById('runForm')?.addEventListener('submit', () => document.getElementById('loader').classList.remove('d-none'));
// Auto-dismiss notifications
setTimeout(() => document.querySelectorAll('.toast').forEach(t => t.remove()), 6000);

// Dashboard + clusters page: pull real results from the API
if (document.getElementById('distChart')) {
  fetch('/api/stats').then(r => r.json()).then(d => {
    if (!d.ready) return;
    const set = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
    set('s-total', fmt(d.stats.total_logs)); set('s-clusters', fmt(d.stats.clusters));
    set('s-anom', fmt(d.stats.anomalies)); set('s-noise', d.stats.noise_pct + '%');
    const p = d.params;
    set('meta', `${d.file} · eps ${p.eps}, min_samples ${p.min_samples} · ${fmt(p.unique_messages)} unique messages · ${p.seconds}s`);
    distChart('distChart', d.clusters); shareChart('shareChart', d.stats);
    if (d.eval && document.getElementById('evalBox')) { document.getElementById('evalBox').hidden = false;
      document.getElementById('evalText').textContent = `Alerts in file: ${d.eval.alerts} · precision ${d.eval.precision} · recall ${d.eval.recall} · F1 ${d.eval.f1}`; }
  });
}

// Log explorer / anomaly explorer
const app = document.getElementById('logApp');
if (app) {
  const anomalyPage = app.dataset.anomaly === '1';
  let page = 1;
  const params = new URLSearchParams(location.search);
  if (params.get('cluster')) document.getElementById('cluster').value = params.get('cluster');
  async function load() {
    const q = new URLSearchParams({page, q: document.getElementById('q').value});
    const cl = document.getElementById('cluster'); if (cl) q.set('cluster', cl.value);
    if (anomalyPage || document.getElementById('anomOnly')?.checked) q.set('anomaly', '1');
    const body = document.getElementById('rows'); body.innerHTML = '<tr><td colspan="5" class="text-muted">Loading…</td></tr>';
    const r = await fetch('/api/logs?' + q); const d = await r.json();
    if (d.error) { body.innerHTML = `<tr><td colspan="5">${esc(d.error)}</td></tr>`; return; }
    body.innerHTML = d.rows.length ? d.rows.map(x => `<tr><td>${x.id}</td><td class="logline">${esc(x.original)}</td><td class="logline">${esc(x.processed)}</td>
      <td>${x.cluster}</td><td>${x.noise ? '<span class="badge bg-warning text-dark">Potential anomaly</span>' : '<span class="badge bg-secondary">Clustered</span>'}</td></tr>`).join('')
      : '<tr><td colspan="5" class="text-muted">No records match these filters. Try clearing the search.</td></tr>';
    document.getElementById('count').textContent = `${fmt(d.total)} matching records`;
    document.getElementById('pager').textContent = `Page ${d.page} of ${d.pages}`;
    document.getElementById('prev').disabled = d.page <= 1; document.getElementById('next').disabled = d.page >= d.pages;
  }
  document.getElementById('apply').onclick = () => { page = 1; load(); };
  document.getElementById('q').addEventListener('keydown', e => { if (e.key === 'Enter') { page = 1; load(); } });
  document.getElementById('cluster')?.addEventListener('change', () => { page = 1; load(); });
  document.getElementById('anomOnly')?.addEventListener('change', () => { page = 1; load(); });
  document.getElementById('prev').onclick = () => { page--; load(); };
  document.getElementById('next').onclick = () => { page++; load(); };
  load();
}
