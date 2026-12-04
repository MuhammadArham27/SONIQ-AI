"""Separate administration entry point, with short-lived portal authorization.
Legacy admin API sessions remain supported for v2.2 compatibility.
"""
import time,secrets
from fastapi import Request, HTTPException
from fastapi.responses import FileResponse,JSONResponse
from pydantic import BaseModel,Field
class PortalAuth(BaseModel):email:str=Field(max_length=254);password:str=Field(max_length=128)
def install(app,db,current,PH,tokenhash,ROOT,DUMMY_HASH):
    with db() as c:c.executescript('''CREATE TABLE IF NOT EXISTS portal_sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,session_hash TEXT NOT NULL REFERENCES sessions(token) ON DELETE CASCADE,expires REAL NOT NULL);CREATE TABLE IF NOT EXISTS portal_signins(id INTEGER PRIMARY KEY,uid INTEGER,success INTEGER NOT NULL,ts REAL NOT NULL);CREATE TABLE IF NOT EXISTS portal_attempts(key TEXT,ts REAL);CREATE INDEX IF NOT EXISTS portal_attempts_time ON portal_attempts(key,ts);''')
    @app.get('/app')
    def listener():return FileResponse(ROOT/'static'/'index.html')
    @app.get('/admin/login')
    def page_login():return FileResponse(ROOT/'static'/'admin-login.html')
    @app.post('/api/portal/admin/login')
    def login(r:Request,p:PortalAuth):
        key=tokenhash((r.client.host if r.client else 'local')+'|'+p.email.lower().strip());now=time.time()
        with db() as c:
            c.execute('BEGIN IMMEDIATE');c.execute('DELETE FROM portal_attempts WHERE ts<?',(now-600,))
            if c.execute('SELECT count(*) FROM portal_attempts WHERE key=?',(key,)).fetchone()[0]>=5:raise HTTPException(429,'Too many administrator login attempts')
            c.execute('INSERT INTO portal_attempts VALUES(?,?)',(key,now));u=c.execute('SELECT * FROM users WHERE email=?',(p.email.lower().strip(),)).fetchone()
        try:valid=PH.verify(u['pw'] if u else DUMMY_HASH,p.password) and u is not None and u['role'] in ('admin','moderator')
        except Exception:valid=False
        with db() as c:
            c.execute('INSERT INTO portal_signins(uid,success,ts) VALUES(?,?,?)',(u['id'] if u else None,int(valid),now))
            if valid:
                raw=secrets.token_urlsafe(32);portal=secrets.token_urlsafe(32);h=tokenhash(raw);expiry=now+900
                c.execute('INSERT INTO sessions VALUES(?,?,?)',(h,u['id'],expiry));c.execute('INSERT INTO portal_sessions VALUES(?,?,?,?)',(tokenhash(portal),u['id'],h,expiry))
        if not valid:raise HTTPException(401,'Invalid administrator credentials')
        import os
        res=JSONResponse({'role':u['role'],'expires_in':900});secure=os.getenv('SONIQ_HTTPS')=='1'
        for k,v in [('soniq_session',raw),('soniq_admin_portal',portal)]:res.set_cookie(k,v,httponly=True,samesite='strict',secure=secure,max_age=900)
        return res
    def authorize(r):
        u=current(r)
        if u['role'] not in ('admin','moderator'):raise HTTPException(403,'Administrator required')
        with db() as c:
            row=c.execute('SELECT 1 FROM portal_sessions WHERE token=? AND uid=? AND session_hash=? AND expires>?',(tokenhash(r.cookies.get('soniq_admin_portal','')),u['id'],tokenhash(r.cookies.get('soniq_session','')),time.time())).fetchone()
            if not row:raise HTTPException(403,'Sign in through the admin portal')
        return u
    @app.get('/admin')
    def page_admin(r:Request):authorize(r);return FileResponse(ROOT/'static'/'admin.html')
    @app.get('/api/portal/admin/session')
    def info(r:Request):
        u=authorize(r);return {'name':u['name'],'role':u['role']}
    @app.get('/api/portal/admin/signins')
    def signins(r:Request):
        u=authorize(r)
        if u['role']!='admin':raise HTTPException(403,'Administrator required')
        with db() as c:return [dict(x) for x in c.execute('SELECT * FROM portal_signins ORDER BY id DESC LIMIT 100')]
