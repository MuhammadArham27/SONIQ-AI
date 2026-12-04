def test_recognition(user_client,seeded_tracks):
    a=user_client;raw=(seeded_tracks/'1.wav').read_bytes();f={'file':('sample.wav',raw)};assert a.post('/api/studio/match',files=f,data={'mode':'bad'}).status_code==400
    assert a.post('/api/studio/match',files={'file':('bad.wav',b'bad')},data={'mode':'clip'}).status_code==422
    for mode in ['clip','hum']:
        r=a.post('/api/studio/match',files=f,data={'mode':mode});assert r.status_code==200,r.text;ts=r.json();assert len(ts)<=8;assert [t['score'] for t in ts]==sorted([t['score'] for t in ts],reverse=True)
    assert a.get('/api/studio/audio/1').status_code==200;assert a.get('/api/studio/similar/1?mode=audio').status_code==200;assert a.get('/api/studio/similar/1?mode=lyrics').status_code==200

def test_matching_catalogue_cap(user_client,seeded_tracks,monkeypatch):
    from app import db
    import advanced
    # Exercise real endpoint iteration, with deterministic mock descriptors so
    # the 300-track cap test does not perform 300 full audio FFTs.
    with db() as c:
        c.executemany("insert into tracks(id,title,artist,genre,language,mood,activity,bpm,energy,path) values(?,?,?,?,?,?,?,?,?,?)",[(i,f'Test {i}','Test','Other','Instrumental','relaxed','study',90,.5,'demo/1.wav') for i in range(100,420)])
    descriptor={'vector':[1.,0.],'fingerprint':[[1.,0.]]*6,'notes':[1,2,3,4,5],'tempo':90,'duration':1};calls=[]
    monkeypatch.setattr(advanced,'features',lambda source:descriptor)
    def score(a,b):calls.append(1);return .5
    monkeypatch.setattr(advanced,'clip_score',score)
    r=user_client.post('/api/studio/match',files={'file':('sample.wav',b'fixture')},data={'mode':'clip'});assert r.status_code==200,r.text;assert len(calls)==300;assert len(r.json())==8
