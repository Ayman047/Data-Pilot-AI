"""Render a supplied report snapshot; never execute or trust it as new analysis."""
import csv
import io
import json
from xml.sax.saxutils import escape


def report_rows(report):
    if not isinstance(report, dict) or not isinstance(report.get('dataset'), str):
        raise ValueError('Invalid report snapshot')
    insights = report.get('insights', [])
    if not isinstance(insights, list) or len(insights) > 100:
        raise ValueError('Invalid insights')
    rows = [('Dataset', report['dataset']), ('Status', str(report.get('status', 'unknown')))]
    profile = report.get('profile', {})
    for key in ('rows', 'columns', 'duplicates', 'missingTotal'):
        if key in profile:
            rows.append((key, str(profile[key])))
    for item in insights:
        if not isinstance(item, dict) or not isinstance(item.get('message'), str):
            raise ValueError('Invalid finding')
        rows.append(('Finding', item['message']))
        rows.append(('Evidence', json.dumps(item, ensure_ascii=False, allow_nan=False)))
    for error in report.get('errors', []):
        rows.append(('Execution error', json.dumps(error, ensure_ascii=False)))
    if sum(len(a)+len(b) for a,b in rows) > 500000:
        raise ValueError('Report exceeds export size limit')
    return rows


def csv_export(report):
    def safe(s):
        return "'" + s if s.lstrip().startswith(('=', '+', '-', '@')) or s.startswith(('\t','\r','\n')) else s
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(['Section', 'Content'])
    writer.writerows((safe(a), safe(b)) for a,b in report_rows(report))
    return out.getvalue().encode('utf-8-sig')


def pdf_export(report):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4
    styles = getSampleStyleSheet()
    out = io.BytesIO()
    story = [Paragraph('DataPilot AI — Analytical report', styles['Title'])]
    for section, content in report_rows(report):
        story.append(Paragraph(escape(section), styles['Heading3']))
        # Split long evidence into bounded paragraphs to permit page breaks.
        for start in range(0, len(content) or 1, 1500):
            story.append(Paragraph(escape(content[start:start+1500]).replace('\n','<br/>'), styles['BodyText']))
        story.append(Spacer(1, 6))
    SimpleDocTemplate(out, pagesize=A4).build(story)
    return out.getvalue()
