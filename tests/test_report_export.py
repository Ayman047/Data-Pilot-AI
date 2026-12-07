import csv
import io
import pytest
from backend.report_export import csv_export, pdf_export
from backend.agent.insight_priority import prioritize_insights

@pytest.mark.parametrize('name', ['retail.csv', 'weather.csv', '=SUM(1,2)', '<tag>&.csv'])
def test_exports(name):
    report = {'dataset':name,'status':'partial','profile':{'rows':10},'insights':[{'message':'Mean < 10 & count > 2','evidence':{'count':3}}], 'errors':[{'error_type':'ValueError'}]}
    rows = list(csv.reader(io.StringIO(csv_export(report).decode('utf-8-sig'))))
    assert rows[1][1] == ("'"+name if name.startswith('=') else name)
    assert ['Finding','Mean < 10 & count > 2'] in rows
    assert pdf_export(report).startswith(b'%PDF-')

@pytest.mark.parametrize('report',[{}, {'dataset':'x','insights':'bad'}, {'dataset':'x','insights':[{}]}])
def test_invalid(report):
    with pytest.raises(ValueError): csv_export(report)

def test_combined_dedup():
    a={'kind':'anomaly','tool':'detect_outliers','scope':None,'evidence':{'result.column':'x','result.outlier_count':1}}
    b={'kind':'distribution_and_outliers','scope':None,'sources':[{'tool':a['tool'],'evidence':a['evidence']}]}
    c={**a,'scope':{'analyzed_rows':5}}
    assert prioritize_insights([a,b,c]) == [b,c]
