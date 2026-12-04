from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from xml.sax.saxutils import escape


def _table(data, widths=None):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#12305a')), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                           ('FONTSIZE', (0, 0), (-1, -1), 8), ('GRID', (0, 0), (-1, -1), .25, colors.grey), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    return t


def build_pdf(path, S):
    st, ov, p = getSampleStyleSheet(), S['stats'], S['params']
    small = st['BodyText'].clone('s', fontSize=7.5, leading=9)
    el = [Paragraph('LogCluster Analysis Report', st['Title']),
          Paragraph(f'INT396 Unsupervised Learning, CA1 | Dataset: {escape(S["file"])} | Generated {datetime.now():%Y-%m-%d %H:%M}', st['Normal']),
          Spacer(1, 12), Paragraph('Summary', st['Heading2']),
          _table([['Metric', 'Value'], ['Logs analysed', ov['total_logs']], ['Clusters discovered', ov['clusters']],
                  ['Potential anomalies (noise)', ov['anomalies']], ['Noise percentage', f'{ov["noise_pct"]}%']], [200, 120]),
          Spacer(1, 10), Paragraph('Parameters', st['Heading2']),
          Paragraph(f'TF-IDF + DBSCAN (cosine). eps={p["eps"]}, min_samples={p["min_samples"]}, sample size={p["max_rows"]}, '
                    f'{p["unique_messages"]} unique normalised messages, {p["features"]} TF-IDF features.', st['Normal'])]
    if S['eval']:
        e = S['eval']
        el += [Paragraph('Post-hoc evaluation against BGL alert labels', st['Heading2']),
               Paragraph(f'Labels were not used for training. Alerts: {e["alerts"]}, precision {e["precision"]}, recall {e["recall"]}, F1 {e["f1"]}.', st['Normal'])]
    el += [Paragraph('Clusters', st['Heading2']),
           _table([['ID', 'Records', '%', 'Representative message']] +
                  [[c['cluster'], c['count'], c['percent'], Paragraph(escape(c['representatives'][0][:160]), small)] for c in S['summary']],
                  [35, 55, 40, 380])]
    an = S['df'][S['df'].noise].head(40)
    el += [Paragraph('Potential anomalies (first 40)', st['Heading2']),
           Paragraph('DBSCAN noise points are statistically unusual messages. They are potential anomalies, not confirmed attacks.', st['Normal']),
           Spacer(1, 6), _table([['Original log message']] + [[Paragraph(escape(o[:200]), small)] for o in an.original], [510])]
    SimpleDocTemplate(path, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36).build(el)
