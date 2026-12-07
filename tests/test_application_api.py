import pytest
from fastapi.testclient import TestClient
from backend.main import app

@pytest.mark.parametrize('x,y,g',[('price','quantity','category'),('temperature','humidity','station'),('distance','duration','route')])
def test_live_api(x,y,g):
    with TestClient(app) as client:
        raw=f'{x},{y},{g}\n10,1,A\n12,2,A\n14,3,B\n100,4,B\n'.encode()
        uploaded=client.post('/api/datasets',files={'file':('api_test.csv',raw,'text/csv')})
        assert uploaded.status_code==200,uploaded.text
        ds=uploaded.json(); path='/api/datasets/'+ds['id']
        try:
            answer=client.post(path+'/agent',json={'question':f'average {x}'})
            assert answer.status_code==200,answer.text
            assert answer.json()['tool_results'][0]['result']['mean']==34
            explore=client.post(path+'/explore',json={'budget':8})
            assert explore.status_code==200,explore.text
            result=explore.json(); assert result['status']=='success'
            assert result['dataset_id']==ds['id']
            report={'dataset':ds['name'],'profile':ds['profile'],**result}
            for fmt in ('csv','pdf'):
                response=client.post('/api/reports/export/'+fmt,json=report)
                assert response.status_code==200,response.text
                assert response.content.startswith(b'%PDF-' if fmt=='pdf' else b'\xef\xbb\xbf')
            assert client.post(path+'/explore',json={'budget':65}).status_code==422
            assert client.post(path+'/agent',json={'question':''}).status_code==422
            assert client.get(path).json()['rows']==ds['rows']
        finally:
            assert client.delete(path).status_code==200
