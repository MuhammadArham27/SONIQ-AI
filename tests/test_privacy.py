from app import db
from conftest import PW

def test_export_and_delete(user_client,second_user,seeded_tracks):
    a,b=user_client,second_user;uid=a.get('/api/me').json()['id'];a.put('/api/studio/settings',json={'camera':True,'mic':False});assert a.get('/api/studio/settings').json()=={'camera':True,'mic':False};a.post('/api/studio/recovery',json={'password':PW});a.post('/api/studio/follow',json={'artist':'Soniq Studio'});a.post('/api/studio/dismiss/1');a.post('/api/feedback',json={'message':'private'});a.post('/api/likes/1');a.post('/api/events',json={'tid':1,'kind':'play'});a.post('/api/playlists',json={'name':'Alice list','tracks':[1]});a.post('/api/rooms');tid=a.post('/api/import',files={'file':('mine.wav',(seeded_tracks/'1.wav').read_bytes())},data={'title':'mine','rights':'yes'}).json()['id'];a.get('/api/studio/audio/'+str(tid));assert b.get('/api/export').json()['events']==[];assert a.delete('/api/account').status_code==200;assert a.get('/api/me').status_code==401
    with db() as c:
        for t,key in [('users','id'),('sessions','uid'),('tracks','owner'),('events','uid'),('likes','uid'),('playlists','uid'),('feedback','uid'),('rooms','host'),('room_members','uid'),('settings','uid'),('follows','uid'),('dismissed','uid'),('recovery','uid'),('rec_log','uid')]:assert c.execute(f'select count(*) from {t} where {key}=?',(uid,)).fetchone()[0]==0,t
        assert c.execute('select count(*) from audio_index where tid=?',(tid,)).fetchone()[0]==0
    assert b.get('/api/me').status_code==200
