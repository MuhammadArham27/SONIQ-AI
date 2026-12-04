import math,json
import pytest
from app import db
from mood import MOODS,DEFAULT,resolve
from conftest import H

def lum(h):
    a=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    a=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in a]
    return sum(x*y for x,y in zip(a,(.2126,.7152,.0722)))
def contrast(a,b):
    x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
def mix(a,b,t):return '#'+''.join(f'{round(int(a[i:i+2],16)*t+int(b[i:i+2],16)*(1-t)):02x}' for i in (1,3,5))
def ratios():
    results={}
    for m,definition in MOODS.items():
        assert set(definition)=={'dark','light','motion','shape','particles','hints'}
        for theme in ('dark','light'):
            t=definition[theme];assert len(t['gradient'])==3
            vals=[]
            for intensity in (.35,.75,1):
                colors=[mix(a,b,intensity) for a,b in zip(t['gradient'],MOODS['auto'][theme]['gradient'])]+[t['surface']]
                # sample convex RGB mixes, not rendered browser pixels
                samples=[mix(a,b,i/10) for a in colors for b in colors for i in range(11)]
                vals += [contrast(t[k],bg) for bg in samples for k in ('text','muted','accent')]
            results[m+'/'+theme]=min(vals)
    return results

def test_palette_tokens_and_contrast():
    assert len(MOODS)==12
    for k,v in ratios().items():assert v>=4.5,(k,v)

@pytest.mark.parametrize('setting,active,source,candidate,now,last,want',[
 ({},'happy','manual','sad',1,1,'sad'),
 ({'locked':True},'happy','track','sad',90,0,'happy'),
 ({'selected':'focus'},'focus','context','sad',90,0,'focus'),
 ({},'happy','track','sad',10,0,'happy'),
 ({},'happy','track','sad',21,0,'sad'),
 ({'follow_track':False},'happy','track','sad',90,0,'happy'),
 ({'context_opt_in':False},'happy','context','sad',90,0,'happy'),
 ({'enabled':False},'happy','manual','sad',90,0,'auto'),
])
def test_resolution(setting,active,source,candidate,now,last,want):assert resolve(DEFAULT|setting,active,source,candidate,now,last)[0]==want

def test_mood_api(user_client,second_user,monkeypatch):
    import mood
    class Clock:
        def __init__(self):self.now=100
        def time(self):return self.now
    clock=Clock();monkeypatch.setattr(mood,'time',clock)
    u=user_client;b=second_user
    assert len(u.get('/api/moods').json())==12
    assert u.get('/dev/moods').status_code==200
    assert u.post('/api/me/mood',json={'mood':'unknown'}).json()['error']['code']=='invalid_mood'
    assert u.post('/api/me/mood',json={'mood':'sad','source':'camera','confirmed':True}).status_code==403
    assert u.post('/api/me/mood',json={'mood':'sad','source':'ai'}).status_code==422
    assert u.post('/api/me/mood',json={'source':'context','weather':'rainy'}).status_code==403
    assert u.post('/api/me/mood',json={'mood':'happy','lock':True}).json()['active']=='happy'
    tid=u.get('/api/tracks').json()[0]['id']
    assert u.post('/api/me/mood',json={'source':'track','track_id':tid}).json()['active']=='happy'
    assert b.get('/api/me/mood-settings').json()['active']=='auto'
    assert u.put('/api/me/mood-settings',json=DEFAULT|{'selected':'auto','context_opt_in':True}).status_code==200
    clock.now=130
    assert u.get('/api/me/mood/suggest',params={'track_id':tid,'weather':'rainy'}).json()['source']=='track'
    assert u.get('/api/me/mood/suggest',params={'weather':'rainy'}).json()['mood']=='melancholic-rain'
    assert u.post('/api/me/mood',json={'source':'context','weather':'rainy'}).json()['active']=='melancholic-rain'
    clock.now=131
    assert u.post('/api/me/mood',json={'source':'track','track_id':tid}).json()['reason']=='minimum dwell time'
    assert u.post('/api/me/mood',json={'mood':'auto','lock':True}).json()['active']=='melancholic-rain'
    assert u.get('/api/me/mood/history?year=1970').json()['total']==2
    assert b.get('/api/me/mood/history?year=1970').json()['total']==0
    with db() as c:assert c.execute('SELECT count(*) FROM mood_events').fetchone()[0]==2
    assert u.delete('/api/account').status_code==200
    with db() as c:
        assert c.execute('SELECT count(*) FROM mood_events').fetchone()[0]==0
        assert c.execute('SELECT count(*) FROM user_mood_settings').fetchone()[0]==0

def test_auth_and_health(client,admin_client,user_client):
    # client and user_client share fixture, use an independent unauthenticated client
    from fastapi.testclient import TestClient
    from app import app
    with TestClient(app,headers=H) as c:assert c.get('/api/me/mood-settings').status_code==401
    assert user_client.get('/api/admin/db/health').status_code==403
    assert admin_client.get('/api/admin/db/health').json()['integrity']=='ok'
