import pytest
from app import app
from fastapi.testclient import TestClient

def test_header_and_unauthenticated():
    c=TestClient(app);assert c.post('/api/register',json={'email':'x@y.z','password':'password123'}).status_code==403
    for p in ['/api/me','/api/tracks','/api/history','/api/export','/api/studio/settings','/api/admin']:assert c.get(p).status_code==401,p

@pytest.mark.parametrize('method,path,payload',[('GET','/api/admin',None),('GET','/api/studio/admin/monitor',None),('PATCH','/api/studio/admin/user/1',{'role':'user'}),('PATCH','/api/studio/admin/track/1',{'title':'no'}),('PATCH','/api/studio/admin/feedback/1',{'status':'resolved'})])
def test_nonadmin(user_client,method,path,payload):assert user_client.request(method,path,json=payload).status_code==403

def test_publish_nonadmin(user_client,seeded_tracks):
    assert user_client.post('/api/studio/admin/publish',files={'file':('a.wav',(seeded_tracks/'1.wav').read_bytes())},data={'title':'x','artist':'x','rights':'yes'}).status_code==403

def test_cross_user_private(user_client,second_user,seeded_tracks):
    a,b=user_client,second_user;tid=a.post('/api/import',files={'file':('private.wav',(seeded_tracks/'1.wav').read_bytes())},data={'title':'Private Unique','rights':'yes'}).json()['id'];pid=a.post('/api/playlists',json={'name':'Private','tracks':[tid,1]}).json()['id']
    assert b.get('/api/tracks?q=Private%20Unique').json()==[];assert b.get(f'/api/audio/{tid}').status_code==404
    assert b.post(f'/api/events',json={'tid':tid,'kind':'play'}).status_code==404
    assert b.put(f'/api/playlists/{pid}',json={'name':'bad','tracks':[1]}).status_code==404;assert b.delete(f'/api/playlists/{pid}').status_code==404
    assert b.get('/api/history').json()==[];assert b.get('/api/export').json()['playlists']==[]
    code=a.get('/api/playlists').json()[0]['share'];assert [t['id'] for t in b.get('/api/shared/'+code).json()['tracks']]==[1]
    room=a.post('/api/rooms').json()['code'];b.post('/api/rooms/'+room+'/join');assert a.put('/api/rooms/'+room,json={'tid':tid}).status_code==400
    a.post(f'/api/likes/{tid}')
    a.put('/api/preferences',json={'genre':'Other'})
    assert tid in [t['id'] for t in a.get('/api/recommend').json()[:8]]
    assert tid not in [t['id'] for t in a.get('/api/rooms/'+room).json()['recommendations']]

def test_injection_and_traversal(user_client):
    a=user_client;assert a.get('/api/tracks',params={'q':"' OR 1=1 --"}).json()==[];assert a.get('/api/audio/..%2F..%2Fapp.py').status_code in (404,422);assert a.get('/api/audio/99999').status_code==404
