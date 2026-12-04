"""Log parsing and normalisation. Original messages are always preserved."""
import random
import re
import pandas as pd

# BGL: label ts date node time node type component level message...
BGL_RE = re.compile(r'^(\S+)\s+\d{9,10}\s+\d{4}\.\d{2}\.\d{2}\s+\S+\s+\d{4}-\d{2}-\d{2}-[\d.\-]+\s+\S+\s+(\S+\s+\S+\s+\S+)\s+(.*)$')
PATTERNS = [
    (re.compile(r'\b\d{4}[-./]\d{2}[-./]\d{2}[-T ]?[\d:.\-]*'), ' '),   # dates / timestamps
    (re.compile(r'\b\d{2}:\d{2}:\d{2}\b'), ' '),
    (re.compile(r'\b[RQ]\d{2}(-\w+)+(:\w+(-\w+)*)?'), ' '),             # BGL node ids
    (re.compile(r'0x[0-9a-f]+', re.I), ' '),                             # hex values
    (re.compile(r'\b\d{1,3}(\.\d{1,3}){3}\b'), ' '),                     # IPv4
    (re.compile(r'(/[\w.\-]+){2,}'), ' '),                               # file paths
    (re.compile(r'\d+'), ' '),                                           # numbers
]
MSG_COLS = ['message', 'content', 'log', 'text', 'msg', 'raw']


def normalize(msg: str) -> str:
    s = str(msg).lower()
    for rx, rep in PATTERNS:
        s = rx.sub(rep, s)
    s = re.sub(r'[^a-z\s]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def _split(line):
    """Return (message, is_alert) for a raw log line."""
    m = BGL_RE.match(line)
    if m:
        return (m.group(2) + ' ' + m.group(3)).strip(), m.group(1) != '-'
    return line, None


def _read_lines(path, max_rows, seed):
    """Reservoir sampling: never holds the whole file in memory."""
    rng, out, n = random.Random(seed), [], 0
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line.strip():
                continue
            n += 1
            if not max_rows or len(out) < max_rows:
                out.append(line)
            else:
                j = rng.randint(0, n - 1)
                if j < max_rows:
                    out[j] = line
    return out, n


def load_logs(path, max_rows=5000, seed=42):
    """Parse a TXT/LOG/CSV file. Returns (DataFrame, info dict)."""
    if path.lower().endswith('.csv'):
        raw = pd.read_csv(path, dtype=str, on_bad_lines='skip', encoding_errors='ignore')
        col = next((c for c in raw.columns if c.lower() in MSG_COLS), None)
        if col is None:
            obj = [c for c in raw.columns if raw[c].dropna().str.len().mean() > 10]
            col = obj[0] if obj else raw.columns[0]
        total = len(raw)
        lines = raw[col].dropna().astype(str).tolist()
        if max_rows and len(lines) > max_rows:
            lines = random.Random(seed).sample(lines, max_rows)
    else:
        lines, total = _read_lines(path, max_rows, seed)
    rows = [(l,) + _split(l) for l in lines]
    df = pd.DataFrame(rows, columns=['original', 'message', 'alert'])
    df['processed'] = df['message'].map(normalize)
    valid = df['processed'].str.len() > 0
    info = {'total_in_file': int(total), 'loaded': len(df), 'invalid_dropped': int((~valid).sum())}
    df = df[valid].reset_index(drop=True)
    return df[['original', 'processed', 'alert']], info
