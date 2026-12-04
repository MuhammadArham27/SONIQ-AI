import time,hashlib
from app import db
from conftest import PW,H
from fastapi.testclient import TestClient
from app import app

def test_credentials_and_cookie(client):
    r=client.post('/api/register',json={'email':'x@example.test','password':'short'});assert r.status_code==422
    r=client.post('/api/register',json={'email':'x@example.test','password':PW});assert r.status_code==200
    cookie=r.headers['set-cookie'].lower();assert 'httponly' in cookie and 'samesite=strict' in cookie
    token=client.cookies.get('soniq_session')
    with db() as c:
        row=c.execute('select pw from users where email=?',('x@example.test',)).fetchone();assert row[0].startswith('$argon2') and PW not in row[0]
        assert c.execute('select token from sessions').fetchone()[0]==hashlib.sha256(token.encode()).hexdigest()
    assert client.post('/api/register',json={'email':'x@example.test','password':PW}).status_code==409
    assert client.post('/api/login',json={'email':'x@example.test','password':'incorrect'}).status_code==401
    with db() as c:c.execute('update sessions set expires=?',(time.time()-1,))
    assert client.get('/api/me').status_code==401
    assert client.post('/api/login',json={'email':'x@example.test','password':PW}).status_code==200
    assert client.post('/api/logout').status_code==200;assert client.get('/api/me').status_code==401

def test_recovery_revokes_all_sessions(user_client):
    a=user_client;b=TestClient(app,headers=H);email='alice@example.test';assert b.post('/api/login',json={'email':email,'password':PW}).status_code==200
    assert a.post('/api/studio/recovery',json={'password':'wrong'}).status_code==403
    code=a.post('/api/studio/recovery',json={'password':PW}).json()['code'];new={'email':email,'code':code,'password':'newpass12345'}
    assert a.post('/api/studio/reset',json=new).status_code==200;assert a.get('/api/me').status_code==401;assert b.get('/api/me').status_code==401
    assert a.post('/api/studio/reset',json=new).status_code==400;assert a.post('/api/login',json={'email':email,'password':new['password']}).status_code==200
