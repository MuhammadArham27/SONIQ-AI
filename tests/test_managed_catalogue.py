import io, os, pathlib, wave, json, sqlite3
from concurrent.futures import ThreadPoolExecutor
import numpy as np, soundfile as sf, pytest
from PIL import Image
from app import db,DATA,app
from fastapi.testclient import TestClient
from conftest import H

def audio_bytes(fmt='WAV',seconds=1,frequency=313):
    out=io.BytesIO();sr=22050;y=.2*np.sin(np.arange(int(sr*seconds))*frequency*2*np.pi/sr);sf.write(out,y,sr,format=fmt);return out.getvalue()
def cover_bytes():
    b=io.BytesIO();Image.new('RGB',(48,48),'purple').save(b,format='PNG');return b.getvalue()
def upload(c,name='mine.wav',raw=None,**fields):
    d={'title':'My song','artist':'Test artist','language':'Hindi','rights':'yes'}|fields;files={'file':(name,audio_bytes() if raw is None else raw)}
    if d.pop('with_cover',False):files['cover']=('art.png',cover_bytes())
    return c.post('/api/tracks',data=d,files=files)

def paths(tid):
    with db() as c:
        t=dict(c.execute('SELECT * FROM tracks WHERE id=?',(tid,)).fetchone());return DATA/t['path'], DATA/'managed'/t['cover'] if t['cover'] else None
@pytest.mark.parametrize('fmt,ext',[('WAV','wav'),('FLAC','flac'),('MP3','mp3'),('OGG','ogg')])
def test_formats(user_client,fmt,ext):
    r=upload(user_client,'song.'+ext,audio_bytes(fmt));assert r.status_code==200,r.text;tid=r.json()['id'];a=user_client.get(f'/api/audio/{tid}');assert a.status_code==200 and a.headers['x-content-type-options']=='nosniff';assert a.headers['content-disposition']=='inline'
@pytest.mark.parametrize('name,raw,status',[('x.mp3',b'not audio',422),('x.wav',b'',422),('x.wav',b'RIFF0000WAVE',422),('../x.wav',b'',400),('a'*201+'.wav',b'',400)])
def test_invalid_uploads(user_client,name,raw,status):
    assert upload(user_client,name,raw).status_code==status

def test_wrong_ext_limits_and_metadata(user_client,monkeypatch):
    a=user_client;raw=audio_bytes();assert upload(a,'wrong.flac',raw).status_code==422;assert upload(a,rights='no').status_code==400;assert upload(a,title=' ').status_code==422;assert upload(a,language='invalid').status_code==422
    monkeypatch.setenv('SONIQ_MAX_UPLOAD_BYTES','10');assert upload(a,raw=raw).status_code==413;monkeypatch.delenv('SONIQ_MAX_UPLOAD_BYTES');monkeypatch.setenv('SONIQ_MAX_DURATION','0.5');assert upload(a,raw=raw).status_code==413;monkeypatch.delenv('SONIQ_MAX_DURATION');monkeypatch.setenv('SONIQ_QUOTA_BYTES','1');assert upload(a,raw=raw).status_code==413

def test_duplicate_cover_rate(user_client,monkeypatch):
    a=user_client;one=upload(a,with_cover=True);assert one.status_code==200,one.text;tid=one.json()['id'];two=upload(a,title='Different');assert two.json()=={'id':tid,'duplicate':True};assert upload(a,raw=audio_bytes(frequency=450)).json()['id']==tid;assert a.get(f'/api/tracks/{tid}/cover').headers['content-type']=='image/png';monkeypatch.setenv('SONIQ_UPLOADS_PER_HOUR','1');assert upload(a,raw=audio_bytes(frequency=500),title='Different').status_code==429

def test_bad_cover(user_client):
    r=user_client.post('/api/tracks',data={'title':'x','artist':'y','rights':'yes'},files={'file':('a.wav',audio_bytes()),'cover':('x.png',b'not a png')});assert r.status_code==422

def test_private_permissions_moderation(user_client,second_user,admin_client):
    a,b,m=user_client,second_user,admin_client;tid=upload(a).json()['id'];assert a.get('/api/me/uploads').json()[0]['visibility']=='private';assert b.get(f'/api/tracks/{tid}').status_code==404;assert b.get(f'/api/audio/{tid}').status_code==404;assert b.delete(f'/api/tracks/{tid}').status_code==404;assert b.patch(f'/api/tracks/{tid}',json={'title':'x'}).status_code==404
    assert tid not in [t['id'] for t in b.get('/api/tracks').json()];assert tid not in [t['id'] for t in b.get('/api/recommend').json()];code=a.post('/api/rooms').json()['code'];assert tid not in [t['id'] for t in a.get('/api/rooms/'+code).json()['recommendations']];assert a.patch(f'/api/tracks/{tid}',json={'title':'Changed'}).status_code==200
    assert a.post(f'/api/tracks/{tid}/submit-public').status_code==200;assert a.get('/api/me/uploads').json()[0]['visibility']=='pending';assert b.post(f'/api/admin/tracks/{tid}/approve',json={'reason':'Approved'}).status_code==403;assert m.post(f'/api/admin/tracks/{tid}/reject',json={'reason':'Need more rights evidence'}).status_code==200;assert a.get('/api/me/uploads').json()[0]['visibility']=='rejected';assert a.post(f'/api/tracks/{tid}/submit-public').status_code==200;assert m.post(f'/api/admin/tracks/{tid}/approve',json={'reason':'Verified rights'}).status_code==200;assert b.get(f'/api/tracks/{tid}').status_code==200;assert b.get(f'/api/audio/{tid}').status_code==200

def test_delete_cascade_disk_and_links(user_client,second_user):
    a,b=user_client,second_user;tid=upload(a,with_cover=True).json()['id'];audio,cover=paths(tid);assert audio.exists() and cover.exists();pid=a.post('/api/playlists',json={'name':'Mine','tracks':[tid]}).json()['id'];assert a.delete(f'/api/playlists/{pid}/items/{tid}').status_code==200;assert a.get(f'/api/tracks/{tid}').status_code==200;assert a.put(f'/api/playlists/{pid}',json={'name':'Mine','tracks':[tid]}).status_code==200;assert a.post(f'/api/likes/{tid}').status_code==200;assert a.post('/api/events',json={'tid':tid,'kind':'play'}).status_code==200;assert a.get(f'/api/studio/audio/{tid}').status_code==200
    uid=a.get('/api/me').json()['id'];with_tables=['catalogue_library','catalogue_queue']
    with db() as c:
        c.execute('INSERT INTO catalogue_library VALUES(?,?)',(uid,tid));c.execute('INSERT INTO catalogue_queue VALUES(?,?,?)',(uid,tid,0));c.execute('INSERT INTO dismissed VALUES(?,?)',(uid,tid))
    assert a.get(f'/api/tracks/{tid}/impact').json()['playlists']==1;assert a.delete(f'/api/tracks/{tid}').status_code==200;assert not audio.exists() and not cover.exists();assert a.delete(f'/api/tracks/{tid}').status_code==404
    for route in ['/api/tracks','/api/recommend','/api/trending','/api/history','/api/me/library','/api/me/uploads']:assert tid not in [x['id'] for x in a.get(route).json()],route
    assert a.get('/api/playlists').json()[0]['tracks']==[];assert a.get('/api/analytics').json()['plays']==1
    with db() as c:
        for table in ['playlist_items','likes','events','audio_index','dismissed','releases',*with_tables]:assert c.execute(f'SELECT count(*) FROM {table} WHERE tid=?',(tid,)).fetchone()[0]==0,table
        assert c.execute('PRAGMA foreign_key_check').fetchall()==[]

def test_takedown_restore_purge_tombstone(user_client,admin_client):
    a,m=user_client,admin_client;raw=audio_bytes();tid=upload(a,raw=raw,with_cover=True).json()['id'];audio,cover=paths(tid);a.post(f'/api/tracks/{tid}/submit-public');m.post(f'/api/admin/tracks/{tid}/approve',json={'reason':'verified rights'});code=a.post('/api/rooms').json()['code'];assert a.put('/api/rooms/'+code,json={'tid':tid,'position':1,'playing':True}).status_code==200;assert m.post(f'/api/admin/tracks/{tid}/takedown',json={'reason':''}).status_code==422;assert a.post(f'/api/tracks/{tid}/report',json={'reason':'copyright'}).status_code==200
    assert m.post(f'/api/admin/tracks/{tid}/takedown',json={'reason':'copyright claim'}).status_code==200;assert a.get('/api/rooms/'+code).json()['tid'] is None;assert a.get(f'/api/tracks/{tid}').status_code==404;assert audio.exists() and cover.exists();assert upload(a,raw=raw,title='new name').status_code==409;assert m.get('/api/admin/trash').json()[0]['id']==tid;assert m.post(f'/api/admin/tracks/{tid}/restore',json={'reason':'claim withdrawn'}).status_code==200;assert a.get(f'/api/tracks/{tid}').status_code==200
    assert m.post(f'/api/admin/tracks/{tid}/takedown',json={'reason':'new claim'}).status_code==200;assert m.request('DELETE',f'/api/admin/tracks/{tid}/purge',json={'reason':'permanent removal'}).status_code==200;assert not audio.exists() and not cover.exists();assert upload(a,raw=raw).status_code==409;assert {'takedown','restore','purge'}<={x['action'] for x in m.get('/api/admin/catalogue-audit').json()}
    with pytest.raises(sqlite3.IntegrityError):
        with db() as c:c.execute('DELETE FROM catalogue_audit')

def test_bulk_metadata(user_client,admin_client):
    a,m=user_client,admin_client;old=a.get('/api/tracks/1').json()['title'];r=m.post('/api/admin/tracks/import',json={'rows':[{'id':1,'title':'New title'}]});assert r.json()['written']==0;assert a.get('/api/tracks/1').json()['title']==old
    r=m.post('/api/admin/tracks/import',json={'dry_run':False,'rows':[{'id':1,'title':'New title'},{'id':99999,'title':'Missing'}]});assert r.json()['written']==0 and r.json()['errors'][0]['row']==2;assert a.get('/api/tracks/1').json()['title']==old
    assert m.post('/api/admin/tracks/import',json={'dry_run':False,'rows':[{'id':1,'title':'New title'}]}).json()['written']==1;assert a.get('/api/tracks/1').json()['title']=='New title'

def test_account_disk_cleanup(user_client,admin_client):
    a,m=user_client,admin_client;tid=upload(a,with_cover=True).json()['id'];p,c=paths(tid);tid2=upload(a,raw=audio_bytes(frequency=410),title='another',with_cover=True).json()['id'];p2,c2=paths(tid2);m.post(f'/api/admin/tracks/{tid2}/takedown',json={'reason':'quality issue'});assert a.delete('/api/account').status_code==200;assert all(not x.exists() for x in [p,c,p2,c2]);assert a.get('/api/me').status_code==401
    with db() as con:assert not con.execute('SELECT 1 FROM tracks WHERE id IN (?,?)',(tid,tid2)).fetchone();assert not con.execute('SELECT 1 FROM catalogue_trash WHERE id=?',(tid2,)).fetchone()

def test_delete_race(user_client):
    a=user_client;tid=upload(a).json()['id'];token=a.cookies.get('soniq_session');pid=a.post('/api/playlists',json={'name':'race'}).json()['id']
    def op(i):
        with TestClient(app,headers=H,cookies={'soniq_session':token}) as c:
            if i==0:return c.delete(f'/api/tracks/{tid}').status_code
            if i%2:return c.post(f'/api/likes/{tid}').status_code
            return c.put(f'/api/playlists/{pid}',json={'name':'race','tracks':[tid]}).status_code
    with ThreadPoolExecutor(max_workers=5) as e:results=list(e.map(op,range(12)))
    assert all(x in (200,404) for x in results),results
    with db() as c:assert c.execute('PRAGMA foreign_key_check').fetchall()==[]

def test_provider_references(user_client,admin_client,monkeypatch):
    from backend import providers
    data=json.loads((pathlib.Path(__file__).parent/'fixtures/providers/itunes.json').read_text());monkeypatch.setattr(providers,'fetch',lambda *a,**k:data)
    a,m=user_client,admin_client;r=a.get('/api/providers/search?provider=itunes&q=test&language=English');assert r.status_code==200,r.text;assert len(r.json())==1;ref={'provider':'itunes','provider_id':'123'};one=a.post('/api/tracks/from-provider',json=ref);assert one.status_code==200,one.text;tid=one.json()['id'];assert a.post('/api/tracks/from-provider',json=ref).json()['id']==tid;assert a.get('/api/audio/'+str(tid)).status_code==404;assert a.get('/api/me/library').json()[0]['id']==tid;assert a.delete('/api/me/library/'+str(tid)).status_code==200;assert a.get('/api/tracks/'+str(tid)).status_code==200
    with db() as c:assert c.execute('SELECT path FROM tracks WHERE id=?',(tid,)).fetchone()[0]==''
    assert m.post(f'/api/admin/tracks/{tid}/takedown',json={'reason':'provider removed'}).status_code==200;assert a.post('/api/tracks/from-provider',json=ref).status_code==409

def test_new_route_access(client,user_client):
    # client and user_client share a fixture, so sign out after admin role checks.
    for method,route,data in [('GET','/api/admin/trash',None),('GET','/api/admin/moderation',None),('GET','/api/admin/catalogue-audit',None),('POST','/api/admin/tracks/import',{'rows':[]}),('POST','/api/admin/tracks/1/approve',{'reason':'test reason'}),('POST','/api/admin/tracks/1/reject',{'reason':'test reason'}),('POST','/api/admin/tracks/1/takedown',{'reason':'test reason'}),('POST','/api/admin/tracks/1/restore',{'reason':'test reason'}),('DELETE','/api/admin/tracks/1/purge',{'reason':'test reason'}),('POST','/api/admin/tracks/bulk-takedown',{'reason':'test reason','ids':[1]})]:
        assert client.request(method,route,json=data).status_code==403,route
    client.post('/api/logout');assert upload(client).status_code==401

def test_home_radio_queue_delete(user_client,admin_client):
    a,m=user_client,admin_client;tid=upload(a).json()['id'];assert a.put('/api/queue',json={'tracks':[tid,1]}).status_code==200;assert a.get('/api/queue').json()==[tid,1];assert tid in [t['id'] for t in a.get('/api/home').json()['made_for_you']];assert a.get('/api/radio/'+str(tid)).status_code==200;assert a.delete('/api/tracks/'+str(tid)).status_code==200;assert a.get('/api/queue').json()==[1];assert a.get('/api/radio/'+str(tid)).status_code==404;assert tid not in [t['id'] for t in a.get('/api/home').json()['made_for_you']]

def test_password_policy_and_rate(client):
    assert client.post('/api/register',json={'email':'pw@example.test','password':'123456789'}).status_code==422
    for i in range(10):assert client.post('/api/login',json={'email':'no@example.test','password':'wrongpassword'}).status_code==401
    assert client.post('/api/login',json={'email':'no@example.test','password':'wrongpassword'}).status_code==429

def test_owner_can_withdraw_approved_upload(user_client,admin_client,second_user):
    a,m,b=user_client,admin_client,second_user;tid=upload(a,with_cover=True).json()['id'];p,c=paths(tid);assert a.post(f'/api/tracks/{tid}/submit-public').status_code==200;assert m.post(f'/api/admin/tracks/{tid}/approve',json={'reason':'verified rights'}).status_code==200;assert b.get(f'/api/tracks/{tid}').status_code==200;assert a.get(f'/api/tracks/{tid}/impact').status_code==200;assert a.delete(f'/api/tracks/{tid}').status_code==200;assert b.get(f'/api/tracks/{tid}').status_code==404;assert not p.exists() and not c.exists()
