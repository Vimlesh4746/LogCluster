"""TF-IDF + DBSCAN pipeline. Alert labels are never used for training."""
import numpy as np
from sklearn.cluster import DBSCAN
from .vectorizer import build_tfidf


def run_pipeline(df, eps=0.4, min_samples=5):
    """Cluster identical processed messages once, weighted by frequency.
    Equivalent to clustering every row (DBSCAN supports sample_weight) but much faster."""
    uniq, inverse, counts = np.unique(df['processed'].values, return_inverse=True, return_counts=True)
    X, _ = build_tfidf(uniq)
    db = DBSCAN(eps=eps, min_samples=min_samples, metric='cosine', algorithm='brute', n_jobs=-1)
    db.fit(X, sample_weight=counts)
    out = df.copy()
    out['cluster'] = db.labels_[inverse]
    out['noise'] = out['cluster'] == -1
    return out, {'unique_messages': int(len(uniq)), 'features': int(X.shape[1])}


def cluster_summary(df, n_rep=3):
    rows = []
    for cid, g in df.groupby('cluster'):
        top = g['processed'].value_counts().head(n_rep).index
        reps = [g.loc[g['processed'] == p, 'original'].iloc[0] for p in top]
        rows.append({'cluster': int(cid), 'count': int(len(g)),
                     'percent': round(100 * len(g) / len(df), 2), 'representatives': reps})
    rows.sort(key=lambda r: (r['cluster'] == -1, -r['count']))
    return rows


def overview(df):
    n = len(df)
    return {'total_logs': n, 'clusters': int(df[df.cluster >= 0]['cluster'].nunique()),
            'anomalies': int(df.noise.sum()), 'noise_pct': round(float(100 * df.noise.mean()), 2) if n else 0.0}


def evaluate(df):
    """Post-hoc only: compare noise points with BGL alert labels, if present."""
    a = df['alert']
    if a.isna().all() or not a.fillna(False).astype(bool).any():
        return None
    y, p = a.fillna(False).astype(bool), df['noise']
    tp = int((y & p).sum()); fp = int((~y & p).sum()); fn = int((y & ~p).sum())
    pr = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    return {'alerts': int(y.sum()), 'precision': round(pr, 3), 'recall': round(rc, 3), 'f1': round(f1, 3)}
