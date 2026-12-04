"""LogCluster: Flask backend. Run with `python app.py`."""
import io, os, sqlite3, time
from datetime import datetime
import pandas as pd
from flask import Flask, jsonify, redirect, render_template, request, send_file, flash, url_for
from werkzeug.utils import secure_filename
from ml.preprocessing import load_logs
from ml.clustering import run_pipeline, cluster_summary, overview, evaluate

BASE = os.path.dirname(os.path.abspath(__file__))
UPLOADS, REPORTS, DB = (os.path.join(BASE, d) for d in ('uploads', 'reports', 'history.db'))
SAMPLE = os.path.join(BASE, 'dataset', 'BGL.log')
ALLOWED = {'txt', 'log', 'csv'}

app = Flask(__name__)
app.secret_key = 'logcluster-demo'
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024  # 1 GB
STATE = {'file': None, 'path': None, 'df': None, 'summary': None, 'stats': None, 'params': None, 'eval': None, 'meta': None}


def db():
    con = sqlite3.connect(DB)
    con.execute('''CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, ts TEXT, file TEXT, logs INT,
                   clusters INT, anomalies INT, noise_pct REAL, eps REAL, min_samples INT)''')
    return con


def preview(path, n=8):
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        return [next(f, '').rstrip('\n')[:220] for _ in range(n)]


def need_results():
    return STATE['df'] is not None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    with db() as con:
        runs = con.execute('SELECT ts,file,logs,clusters,anomalies,noise_pct,eps,min_samples FROM runs ORDER BY id DESC LIMIT 5').fetchall()
    return render_template('dashboard.html', runs=runs, ready=need_results(), page='dashboard')


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if request.form.get('sample'):
            path, name = SAMPLE, 'BGL.log (sample)'
            if not os.path.exists(path):
                flash('Sample dataset missing. Run python make_sample.py first.', 'danger')
                return redirect(url_for('upload'))
        else:
            f = request.files.get('file')
            if not f or not f.filename:
                flash('Choose a TXT, LOG or CSV file first.', 'danger')
                return redirect(url_for('upload'))
            ext = f.filename.rsplit('.', 1)[-1].lower() if '.' in f.filename else ''
            if ext not in ALLOWED:
                flash(f'.{ext or "(none)"} files are not supported. Upload a .txt, .log or .csv file.', 'danger')
                return redirect(url_for('upload'))
            name = secure_filename(f.filename)
            path = os.path.join(UPLOADS, name)
            f.save(path)
            if os.path.getsize(path) == 0:
                flash('That file is empty.', 'danger')
                return redirect(url_for('upload'))
        STATE.update(file=name, path=path, meta={'size_kb': round(os.path.getsize(path) / 1024, 1)}, preview=preview(path))
        flash(f'Loaded {name}. Set the parameters below and run the analysis.', 'success')
        return redirect(url_for('upload'))
    return render_template('upload.html', page='upload', st=STATE)


@app.route('/run', methods=['POST'])
def run():
    if not STATE['path']:
        flash('Upload a dataset (or use the sample) before running the analysis.', 'danger')
        return redirect(url_for('upload'))
    try:
        eps = float(request.form.get('eps', 0.4)); ms = int(request.form.get('min_samples', 5))
        mx = int(request.form.get('max_rows', 20000))
        if not (0 < eps <= 1) or ms < 1 or mx < 50:
            raise ValueError
    except ValueError:
        flash('Invalid parameters: eps must be in (0, 1], min_samples at least 1, sample size at least 50.', 'danger')
        return redirect(url_for('upload'))
    try:
        t = time.time()
        df, info = load_logs(STATE['path'], mx)
        if len(df) < 2:
            raise ValueError('The file has too few valid log records to cluster.')
        res, extra = run_pipeline(df, eps, ms)
    except Exception as e:
        flash(f'Analysis failed: {e}', 'danger')
        return redirect(url_for('upload'))
    ov = overview(res)
    STATE.update(df=res, summary=cluster_summary(res), stats=ov, eval=evaluate(res),
                 params={'eps': eps, 'min_samples': ms, 'max_rows': mx, 'seconds': round(time.time() - t, 2), **info, **extra})
    with db() as con:
        con.execute('INSERT INTO runs(ts,file,logs,clusters,anomalies,noise_pct,eps,min_samples) VALUES (?,?,?,?,?,?,?,?)',
                    (datetime.now().strftime('%Y-%m-%d %H:%M'), STATE['file'], ov['total_logs'], ov['clusters'], ov['anomalies'], ov['noise_pct'], eps, ms))
    flash(f'Analysis complete: {ov["clusters"]} clusters and {ov["anomalies"]} potential anomalies found.', 'success')
    return redirect(url_for('dashboard'))


@app.route('/clusters')
def clusters():
    return render_template('clusters.html', page='clusters', ready=need_results(), summary=STATE['summary'])


@app.route('/explorer')
def explorer():
    return render_template('explorer.html', page='explorer', ready=need_results(), anomaly_only=False,
                           cluster_ids=sorted(STATE['df'].cluster.unique().tolist()) if need_results() else [])


@app.route('/anomalies')
def anomalies():
    return render_template('anomalies.html', page='anomalies', ready=need_results(), anomaly_only=True, cluster_ids=[])


@app.route('/reports')
def reports():
    return render_template('reports.html', page='reports', ready=need_results())


@app.route('/api/stats')
def api_stats():
    if not need_results():
        return jsonify(ready=False)
    return jsonify(ready=True, file=STATE['file'], stats=STATE['stats'], params=STATE['params'], eval=STATE['eval'],
                   clusters=[{'cluster': c['cluster'], 'count': c['count']} for c in STATE['summary']])


@app.route('/api/logs')
def api_logs():
    if not need_results():
        return jsonify(error='Run an analysis first.'), 400
    df = STATE['df']
    q, cl, an = request.args.get('q', '').strip(), request.args.get('cluster', ''), request.args.get('anomaly')
    if q:
        df = df[df.original.str.contains(q, case=False, regex=False)]
    if cl not in ('', 'all'):
        try: df = df[df.cluster == int(cl)]
        except ValueError: return jsonify(error='Invalid cluster id.'), 400
    if an == '1':
        df = df[df.noise]
    pp = min(max(int(request.args.get('per_page', 25)), 5), 100)
    page = max(int(request.args.get('page', 1)), 1)
    pages = max((len(df) + pp - 1) // pp, 1)
    part = df.iloc[(page - 1) * pp: page * pp]
    rows = [{'id': int(i), 'original': r.original, 'processed': r.processed, 'cluster': int(r.cluster), 'noise': bool(r.noise)}
            for i, r in part.iterrows()]
    return jsonify(rows=rows, total=len(df), page=page, pages=pages)


def _csv(df, name):
    buf = io.BytesIO(df.to_csv(index=False).encode('utf-8'))
    open(os.path.join(REPORTS, name), 'wb').write(buf.getvalue())
    return send_file(buf, mimetype='text/csv', as_attachment=True, download_name=name)


@app.route('/download/<kind>')
def download(kind):
    if not need_results():
        flash('Run an analysis before downloading reports.', 'danger')
        return redirect(url_for('reports'))
    df = STATE['df']
    if kind == 'clusters.csv':
        rows = [{'cluster_id': c['cluster'], 'records': c['count'], 'percent': c['percent'],
                 'representative_1': (c['representatives'] + ['', '', ''])[0], 'representative_2': (c['representatives'] + ['', '', ''])[1],
                 'representative_3': (c['representatives'] + ['', '', ''])[2]} for c in STATE['summary']]
        return _csv(pd.DataFrame(rows), 'logcluster_clusters.csv')
    if kind == 'anomalies.csv':
        out = df[df.noise][['original', 'processed', 'cluster']].rename(columns={'cluster': 'cluster_label'})
        out['status'] = 'potential anomaly (DBSCAN noise)'
        return _csv(out, 'logcluster_anomalies.csv')
    if kind == 'report.pdf':
        from report import build_pdf
        path = os.path.join(REPORTS, 'logcluster_report.pdf')
        build_pdf(path, STATE)
        return send_file(path, as_attachment=True, download_name='logcluster_report.pdf')
    flash('Unknown report type.', 'danger')
    return redirect(url_for('reports'))


@app.errorhandler(413)
def too_big(e):
    flash('File too large.', 'danger')
    return redirect(url_for('upload'))


if __name__ == '__main__':
    app.run(debug=False, port=5000)
