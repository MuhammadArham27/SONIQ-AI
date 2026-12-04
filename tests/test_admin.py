from app import db

def test_admin_workflows(admin_client,user_client):
    a,b=admin_client,user_client;uid=b.get('/api/me').json()['id'];b.post('/api/feedback',json={'message':'Test feedback'});fid=a.get('/api/admin').json()['feedback'][0]['id'];assert a.patch('/api/studio/admin/feedback/'+str(fid),json={'status':'resolved'}).status_code==200;assert a.get('/api/studio/admin/monitor').json()['feedback'][0]['status']=='resolved'
    assert a.patch('/api/studio/admin/track/1',json={'title':'Renamed'}).status_code==200;assert b.get('/api/tracks?q=Renamed').json()[0]['id']==1
    assert a.patch('/api/studio/admin/user/'+str(uid),json={'role':'admin'}).status_code==200;assert b.get('/api/me').status_code==401
    a.get('/api/audio/99999');m=a.get('/api/studio/admin/monitor').json();assert any(x['action']=='api_error' and x['status']==404 for x in m['requests'])
    with db() as c:
        c.executemany('insert into audit(ts,action,status) values(0,?,400)',[('test',)]*2050)
    a.get('/api/audio/99999')
    with db() as c:assert c.execute('select count(*) from audit').fetchone()[0]<=2000
