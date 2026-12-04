from fastapi.testclient import TestClient
from app import app, ROOT
H={'X-Soniq-Request':'1'}
def client():return TestClient(app,headers=H)
def reg(c,email):
    r=c.post('/api/register',json={'email':email,'password':'strongpass123','name':'Listener'});assert r.status_code==200,r.text;return r.json()
def test_full_workflow():
    a,b=client(),client();ua=reg(a,'a@example.com');ub=reg(b,'b@example.com');assert a.get('/').status_code==200;assert a.get('/static/app.js').status_code==200;assert a.get('/api/me').json()['id']==ua['id'];ts=a.get('/api/tracks').json();assert len(ts)>=16
    assert a.get('/api/audio/1').content[:4]==b'RIFF';assert a.get('/api/recommend?mood=energetic&activity=gym').json()[0]['mood']=='energetic';assert a.get('/api/recommend?q=peaceful%20songs%20for%20studying').json()[0]['activity']=='study';assert a.get('/api/recommend?weather=rainy').json()[0]['mood']=='relaxed';assert a.get('/api/recommend?occasion=festival').json()[0]['activity']=='party'
    assert a.post('/api/likes/2').json()['liked'];assert b.post('/api/likes/2').json()['liked'];assert b.post('/api/likes/8').json()['liked'];assert any('similar taste' in x['reason'] for x in a.get('/api/recommend').json() if x['id']==8)
    for kind,s in [('play',0),('listen',15),('complete',0)]:assert a.post('/api/events',json={'tid':2,'kind':kind,'seconds':s}).status_code==200
    assert a.get('/api/analytics').json()['seconds']==15;assert a.get('/api/history').json()[0]['id']==2;assert a.get('/api/trending').json()[0]['id']==2
    f={'file':('mine.wav',(ROOT/'demo'/'1.wav').read_bytes(),'audio/wav')};r=a.post('/api/import',files=f,data={'title':'Private track','rights':'yes'});assert r.status_code==200,r.text;tid=r.json()['id'];assert b.get(f'/api/audio/{tid}').status_code==404;assert b.post(f'/api/likes/{tid}').status_code==404
    r=a.post('/api/playlists',json={'name':'Mix','tracks':[1,tid]});assert r.status_code==200;p=r.json()['id'];assert b.put(f'/api/playlists/{p}',json={'name':'Hijack','tracks':[2]}).status_code==404;share=a.get('/api/playlists').json()[0]['share'];assert [x['id'] for x in b.get('/api/shared/'+share).json()['tracks']]==[1]
    assert a.put(f'/api/playlists/{p}',json={'name':'Updated','tracks':[1,2]}).status_code==200;assert a.get('/api/playlists').json()[0]['name']=='Updated'
    code=a.post('/api/rooms').json()['code'];assert b.get('/api/rooms/'+code).status_code==404;assert b.post('/api/rooms/'+code+'/join').status_code==200;assert a.put('/api/rooms/'+code,json={'tid':1,'position':3,'playing':True}).status_code==200;assert b.get('/api/rooms/'+code).json()['position']==3;assert b.put('/api/rooms/'+code,json={'tid':2}).status_code==403;assert a.put('/api/rooms/'+code,json={'tid':tid}).status_code==400
    assert a.get('/api/admin').status_code==403;assert a.post('/api/feedback',json={'message':'Works'}).status_code==200;assert a.get('/api/export').status_code==200;assert a.delete('/api/account').status_code==200;assert a.get('/api/me').status_code==401;assert b.get('/api/me').status_code==200

def test_auth_and_security():
    c=TestClient(app);assert c.get('/api/tracks').status_code==401;assert c.post('/api/register',json={'email':'x@y.z','password':'password123'}).status_code==403
    c=client();reg(c,'security@example.com');assert c.post('/api/register',json={'email':'security@example.com','password':'password123'}).status_code==409;assert c.post('/api/events',json={'tid':1,'kind':'fake'}).status_code==400;assert c.post('/api/import',files={'file':('evil.html',b'html','text/html')},data={'title':'Bad','rights':'yes'}).status_code==400;assert c.put('/api/preferences',json={'genre':'Jazz','role':'admin'}).json()=={'genre':'Jazz'};assert c.get('/api/admin').status_code==403;assert c.post('/api/logout').status_code==200;assert c.get('/api/me').status_code==401;assert c.post('/api/login',json={'email':'security@example.com','password':'incorrect1'}).status_code==401;assert c.post('/api/login',json={'email':'security@example.com','password':'strongpass123'}).status_code==200

def test_admin():
    c=client();assert c.post('/api/login',json={'email':'admin@example.com','password':'test-admin-1234'}).status_code==200;r=c.get('/api/admin');assert r.status_code==200;assert 'counts' in r.json();assert all('pw' not in u for u in r.json()['users'])
