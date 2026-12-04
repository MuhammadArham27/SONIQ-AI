import datetime as dt
from app import db

def test_utc_and_baseline(user_client):
    a=user_client;uid=a.get('/api/me').json()['id'];ts=dt.datetime(2025,12,31,23,59,tzinfo=dt.timezone.utc).timestamp()
    with db() as c:
        c.executemany('insert into events(uid,tid,kind,seconds,ts) values(?,?,?,?,?)',[(uid,tid,'play',0,ts+i) for i,tid in enumerate([1,1,2,2,1,2,3,3,1,4])]);c.executemany('insert into events(uid,tid,kind,seconds,ts) values(?,?,?,?,?)',[(uid,1,'listen',60,ts),(uid,1,'listen',120,ts+120)])
    r=a.get('/api/studio/recap?year=2025').json();assert r['year_minutes']==1;assert r['period_seconds']['day']=={'2025-12-31':60,'2026-01-01':120};assert r['period_seconds']['month']=={'2025-12':60,'2026-01':120};assert r['period_seconds']['week']=={'2026-W01':180};assert r['evolution']
    m=a.get('/api/studio/model').json();assert m['train_plays']==8 and m['held_out']==2 and m['hit_at_5']==.5
    assert a.get('/api/export').json()['analytics']['seconds']==180
