import time
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app import app,db
from conftest import H,PW

def uid(c):return c.get('/api/me').json()['id']
def connect(a,b):
    r=a.post('/api/friends/requests',json={'user_id':uid(b)});assert r.status_code==200,r.text
    assert b.post('/api/friends/requests/'+str(r.json()['id'])+'/accept').status_code==200

def test_portals(user_client,admin_client):
    assert user_client.get('/app').status_code==200
    assert user_client.get('/admin').status_code==403
    assert admin_client.get('/admin').status_code==403
    assert admin_client.post('/api/portal/admin/login',json={'email':'admin@example.com','password':'test-admin-1234'}).status_code==200
    assert admin_client.get('/admin').status_code==200
    assert admin_client.get('/api/portal/admin/signins').json()[0]['success']==1
    with db() as c:c.execute('UPDATE portal_sessions SET expires=?',(time.time()-1,))
    assert admin_client.get('/admin').status_code==403

def test_handle(client):
    assert client.post('/api/register',json={'email':'a@x.test','password':PW,'handle':'Alicia'}).status_code==200
    assert client.post('/api/register',json={'email':'b@x.test','password':PW,'handle':'alicia'}).status_code==409
    assert client.post('/api/register',json={'email':'c@x.test','password':PW,'handle':'bad@handle'}).status_code==422

def test_friend_privacy(user_client,second_user):
    a,b=user_client,second_user;bi=uid(b);ai=uid(a)
    assert a.post('/api/friends/requests',json={'user_id':ai}).status_code==400
    connect(a,b);assert len(a.get('/api/friends').json()['friends'])==1
    assert a.post('/api/friends/requests',json={'user_id':bi}).status_code==409
    a.post('/api/events',json={'tid':1,'kind':'play'});assert b.get('/api/friends/activity').json()==[]
    a.put('/api/friends/settings',json={'activity':True});assert b.get('/api/friends/activity').json()==[]
    a.post('/api/events',json={'tid':1,'kind':'play'});assert len(b.get('/api/friends/activity').json())==1
    a.put('/api/friends/settings',json={'activity':True,'private_session':True});assert b.get('/api/friends/activity').json()==[]
    a.post('/api/events',json={'tid':2,'kind':'play'});a.put('/api/friends/settings',json={'activity':True});assert b.get('/api/friends/activity').json()==[]
    a.post('/api/blocks/'+str(bi));assert b.post('/api/friends/requests',json={'user_id':ai}).status_code==404
    assert not b.get('/api/friends').json()['friends']

def test_sharing(user_client,second_user,admin_client):
    a,b=user_client,second_user;connect(a,b)
    assert a.post('/api/shares',json={'track_id':1,'recipients':[uid(b)],'message':'<script>alert(1)</script>'}).status_code==200
    item=b.get('/api/shares/inbox').json()[0];assert item['read_at'] is None
    assert a.post('/api/shares/'+str(item['id'])+'/read').status_code==404
    assert b.post('/api/shares/'+str(item['id'])+'/read').status_code==200
    assert admin_client.post('/api/admin/tracks/1/takedown',json={'reason':'Policy test'}).status_code==200
    assert b.get('/api/shares/inbox').json()[0]['track_id'] is None
    a.post('/api/blocks/'+str(uid(b)));assert b.get('/api/shares/inbox').json()==[]

def test_invite(user_client,second_user):
    a,b=user_client,second_user;code=a.post('/api/invites',json={}).json()['code'];assert b.post('/api/invites/'+code+'/redeem').status_code==200
    assert b.post('/api/invites/'+code+'/redeem').status_code==404

def test_collab_jam(user_client,second_user):
    a,b=user_client,second_user;connect(a,b);bi=uid(b);pid=a.post('/api/playlists',json={'name':'Shared','tracks':[1]}).json()['id'];path=f'/api/friends/collaborations/{pid}'
    assert a.post(f'/api/playlists/{pid}/collaborators',json={'user_id':bi,'role':'viewer'}).status_code==200
    assert b.get(path).status_code==200;assert b.post(path+'/tracks',json={'track_id':2}).status_code==404
    a.post(f'/api/playlists/{pid}/collaborators',json={'user_id':bi,'role':'editor'});assert b.post(path+'/tracks',json={'track_id':2}).status_code==200
    j=a.post('/api/jams').json()['id'];jp=f'/api/jams/{j}';assert b.post(jp+'/join').status_code==200;assert b.post(jp+'/queue',json={'track_id':2}).status_code==200
    state={'track_id':2,'position':1,'playing':True};assert b.put(jp,json=state).status_code==403;assert a.put(jp,json=state).status_code==200
    assert b.get(jp).json()['queue']==a.get(jp).json()['queue'];a.delete('/api/friends/'+str(bi));assert b.get(jp).status_code==404;assert b.get(path).status_code==404

def test_blend(user_client,second_user):
    a,b=user_client,second_user;connect(a,b);bi=uid(b);assert a.post('/api/blends',json={'friends':[bi]}).status_code==404
    for x in (a,b):x.put('/api/friends/settings',json={'compatibility':True});x.post('/api/likes/1')
    assert a.get(f'/api/friends/{bi}/compatibility').json()['score']==100;assert a.post('/api/blends',json={'friends':[bi]}).json()['tracks']

def test_concurrency(user_client,second_user):
    a,b=user_client,second_user;bi=uid(b)
    with ThreadPoolExecutor(max_workers=4) as ex:codes=list(ex.map(lambda _:a.post('/api/friends/requests',json={'user_id':bi}).status_code,range(4)))
    assert sorted(codes)==[200,409,409,409]

def test_cascade(user_client,second_user):
    a,b=user_client,second_user;connect(a,b);ai=uid(a);a.post('/api/shares',json={'track_id':1,'recipients':[uid(b)]});a.post('/api/invites',json={});a.post('/api/jams');assert a.delete('/api/account').status_code==200
    with db() as c:
        for table,col in [('social_profiles','uid'),('social_shares','sender'),('friend_invites','uid'),('social_jams','host'),('jam_members','uid')]:assert c.execute(f'SELECT count(*) FROM {table} WHERE {col}=?',(ai,)).fetchone()[0]==0
    assert b.get('/api/friends').json()['friends']==[]

def test_lyrics(user_client,admin_client):
    a=user_client;b=admin_client;p={'lrc':'[00:01.50] مرحبا\n[01:00] నమస్కారం','rights':True}
    assert a.put('/api/lyrics/1',json=p).status_code==403;assert b.put('/api/lyrics/1',json=p|{'rights':False}).status_code==422
    assert b.put('/api/lyrics/1',json=p|{'lrc':'[00:99] bad'}).status_code==422;assert b.put('/api/lyrics/1',json=p).status_code==200
    assert a.get('/api/lyrics/1').json()['lines'][0]=={'seconds':1.5,'text':'مرحبا'}

def test_eq_ai_devices(user_client,second_user):
    a,b=user_client,second_user;p={'gains':[1]*10,'crossfade':4,'normalise':True};assert a.put('/api/eq',json=p).status_code==200;assert a.get('/api/eq').json()==p;assert b.get('/api/eq').json()['gains']==[0]*10
    assert a.put('/api/eq',json=p|{'crossfade':13}).status_code==422;assert a.put('/api/eq',json=p|{'gains':[20]*10}).status_code==422
    x=a.post('/api/ai/playlist',json={'prompt':'వర్ష తెలుగు lo-fi'}).json();assert x['filters']['language']=='Telugu';assert x['tracks'];assert 'Local rules' in x['engine']
    d={'device_id':'device-1234','name':'Laptop','track_id':1};assert a.post('/api/connect/devices',json=d).status_code==200;assert b.get('/api/connect/devices').json()['devices']==[];assert b.post('/api/connect/transfer',json={'device_id':d['device_id']}).status_code==404;assert a.post('/api/connect/transfer',json={'device_id':d['device_id']}).status_code==200

def test_artist(user_client,admin_client):
    a,b=user_client,admin_client;ai=uid(a);assert a.get('/artist').status_code==403;assert a.post('/api/artist/apply',json={'name':'Test Artist','description':'Original music'}).status_code==200
    assert a.get('/api/admin/artist-applications').status_code==403;assert b.post(f'/api/admin/artist-applications/{ai}/approve').status_code==200;assert a.get('/api/me').status_code==401
    assert a.post('/api/login',json={'email':'alice@example.test','password':PW}).status_code==200;assert a.get('/artist').status_code==200
