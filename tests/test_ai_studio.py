import json,io
import pytest
@pytest.mark.parametrize('language,query,expected',[('en','happy','happy'),('hi','खुश','happy'),('te','సంతోషం','happy'),('ta','மகிழ்ச்சி','happy')])
def test_intent(user_client,language,query,expected):
    r=user_client.post('/api/studio/assistant',json={'query':query,'language':language});assert r.status_code==200;assert r.json()['tracks'][0]['mood']==expected;assert 'rules' in r.json()['source']

def test_ollama_mock(user_client,monkeypatch):
    a=user_client;a.put('/api/studio/settings',json={'llm':True});monkeypatch.setenv('SONIQ_OLLAMA_MODEL','test-model')
    monkeypatch.setattr('urllib.request.urlopen',lambda *a,**kw:io.BytesIO(b'{"response":"Local test response"}'));r=a.post('/api/studio/assistant',json={'query':'study'}).json();assert r['source']=='local Ollama' and r['reply']=='Local test response'
    def timeout(*a,**kw):raise TimeoutError()
    monkeypatch.setattr('urllib.request.urlopen',timeout);assert 'unavailable' in a.post('/api/studio/assistant',json={'query':'study'}).json()['source']
    monkeypatch.delenv('SONIQ_OLLAMA_MODEL');assert 'rules' in a.post('/api/studio/assistant',json={'query':'study'}).json()['source']

def test_weather_and_expression_consent(user_client,monkeypatch):
    a=user_client;assert a.get('/api/studio/weather?city=Hyderabad').status_code==403;assert a.post('/api/studio/expression',files={'file':('x.jpg',b'bad')}).status_code==403
    a.put('/api/studio/settings',json={'weather':True});calls=[]
    def get(url,**kw):
        calls.append(url);return io.BytesIO(json.dumps({'results':[{'name':'Hyderabad','latitude':17,'longitude':78}]} if 'geocoding' in url else {'current':{'weather_code':61}}).encode())
    monkeypatch.setattr('urllib.request.urlopen',get);assert a.get('/api/studio/weather?city=').status_code==400;assert calls==[]
    assert a.get('/api/studio/weather?city=Hyderabad').json()['weather']=='rainy';assert len(calls)==2

def test_optional_expression(user_client):
    pytest.importorskip('cv2',reason='OpenCV not installed');pytest.importorskip('deepface',reason='DeepFace not installed')
    user_client.put('/api/studio/settings',json={'camera':True});assert user_client.post('/api/studio/expression',files={'file':('bad.jpg',b'invalid')}).status_code==422
