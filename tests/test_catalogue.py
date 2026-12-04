import io,wave

def test_demo_and_audio(user_client):
    a=user_client;assert len(a.get('/api/tracks').json())==16;r=a.get('/api/audio/1');assert r.status_code==200 and r.headers['content-type'].startswith('audio/');assert int(r.headers['content-length'])==len(r.content)
    with wave.open(io.BytesIO(r.content)) as w:assert w.getsampwidth()==2 and w.getnframes()>0

def test_import_validation(user_client,seeded_tracks):
    a=user_client;files={'file':('x.wav',(seeded_tracks/'1.wav').read_bytes())};assert a.post('/api/import',files=files,data={'title':'x'}).status_code==400
    assert a.post('/api/import',files={'file':('x.wav',b'<html>bad</html>')},data={'title':'x','rights':'yes'}).status_code==422
    assert a.post('/api/import',files={'file':('x.wav',b'0'*(30*1024*1024+1))},data={'title':'x','rights':'yes'}).status_code==413
    assert a.post('/api/import',files=files,data={'title':'x','rights':'yes'}).status_code==200

def test_publish_rights(admin_client,seeded_tracks):
    a=admin_client;files={'file':('x.wav',(seeded_tracks/'1.wav').read_bytes())};d={'title':'Public','artist':'Soniq Studio'};assert a.post('/api/studio/admin/publish',files=files,data=d).status_code==400
    assert a.post('/api/studio/admin/publish',files={'file':('x.mp3',b'x')},data=d|{'rights':'yes'}).status_code==400
    assert a.post('/api/studio/admin/publish',files={'file':('fake.wav',b'not a WAV')},data=d|{'rights':'yes'}).status_code==422
    assert a.post('/api/studio/admin/publish',files=files,data=d|{'rights':'yes'}).status_code==200
