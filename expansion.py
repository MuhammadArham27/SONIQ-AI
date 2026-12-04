"""Bounded local listening tools, artist applications and device state."""
import re,time,json,secrets
from fastapi import Request,HTTPException
from pydantic import BaseModel,Field
from social import error
class Lyrics(BaseModel):lrc:str=Field(max_length=20000);rights:bool=False
class EQ(BaseModel):gains:list[float]=Field(min_length=10,max_length=10);crossfade:float=Field(default=0,ge=0,le=12);normalise:bool=False
class Prompt(BaseModel):prompt:str=Field(min_length=1,max_length=500)
class Application(BaseModel):name:str=Field(min_length=2,max_length=80);description:str=Field(min_length=5,max_length=1000)
class Device(BaseModel):device_id:str=Field(min_length=8,max_length=80);name:str=Field(min_length=1,max_length=80);track_id:int|None=None;position:float=Field(default=0,ge=0,le=86400);playing:bool=False
class Transfer(BaseModel):device_id:str=Field(min_length=8,max_length=80)
def parse_lrc(text):
    lines=[]
    for line in text.splitlines():
        if not line.strip():continue
        m=re.fullmatch(r'\[(\d{1,3}):([0-5]\d)(?:\.(\d{1,3}))?\](.*)',line)
        if not m:error(422,'invalid_lrc','Use [mm:ss.xx] followed by each lyric line')
        lines.append({'seconds':int(m[1])*60+int(m[2])+float('0.'+(m[3] or '0')),'text':m[4].strip()})
    return sorted(lines,key=lambda x:x['seconds'])
def install(app,db,current,admin,permitted,recommend):
    with db() as c:c.executescript('''CREATE TABLE IF NOT EXISTS timed_lyrics(tid INTEGER PRIMARY KEY REFERENCES tracks(id) ON DELETE CASCADE,lrc TEXT NOT NULL,declared_by INTEGER REFERENCES users(id) ON DELETE CASCADE,declared_at REAL NOT NULL);CREATE TABLE IF NOT EXISTS eq_settings(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,payload TEXT NOT NULL);CREATE TABLE IF NOT EXISTS artist_applications(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,name TEXT NOT NULL,description TEXT NOT NULL,status TEXT DEFAULT 'pending',ts REAL NOT NULL);CREATE TABLE IF NOT EXISTS artist_profiles(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,name TEXT NOT NULL,verified_at REAL);CREATE TABLE IF NOT EXISTS devices(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,device_id TEXT,name TEXT,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,position REAL,playing INTEGER,last_seen REAL,PRIMARY KEY(uid,device_id));CREATE TABLE IF NOT EXISTS device_active(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,device_id TEXT NOT NULL);CREATE TRIGGER IF NOT EXISTS device_track_delete BEFORE DELETE ON tracks BEGIN UPDATE devices SET position=0,playing=0 WHERE tid=old.id; END;''')
    @app.get('/api/lyrics/{tid}')
    def lyrics(r:Request,tid:int):
        a=current(r)['id']
        with db() as c:
            permitted(c,a,tid);x=c.execute('SELECT lrc FROM timed_lyrics WHERE tid=?',(tid,)).fetchone()
            return {'lines':parse_lrc(x[0]) if x else [],'source':'User/admin supplied text only'}
    @app.put('/api/lyrics/{tid}')
    def write_lyrics(r:Request,tid:int,p:Lyrics):
        u=current(r)
        if not p.rights:error(422,'rights_required','Confirm permission to supply lyrics')
        lines=parse_lrc(p.lrc)
        with db() as c:
            c.execute('BEGIN IMMEDIATE');t=permitted(c,u['id'],tid)
            if t['owner']!=u['id'] and u['role']!='admin':error(403,'forbidden','Only track owner or administrator may edit lyrics')
            c.execute('INSERT OR REPLACE INTO timed_lyrics VALUES(?,?,?,?)',(tid,p.lrc,u['id'],time.time()))
        return {'lines':lines}
    @app.get('/api/eq')
    def eq(r:Request):
        a=current(r)['id']
        with db() as c:
            x=c.execute('SELECT payload FROM eq_settings WHERE uid=?',(a,)).fetchone();return json.loads(x[0]) if x else {'gains':[0]*10,'crossfade':0,'normalise':False}
    @app.put('/api/eq')
    def set_eq(r:Request,p:EQ):
        a=current(r)['id']
        if any(not -12<=g<=12 for g in p.gains):error(422,'invalid_gain','Gains must be between -12 and 12 dB')
        with db() as c:c.execute('INSERT OR REPLACE INTO eq_settings VALUES(?,?)',(a,p.model_dump_json()))
        return p.model_dump()
    @app.post('/api/ai/playlist')
    def ai_playlist(r:Request,p:Prompt):
        a=current(r)['id'];q=p.prompt.casefold();lang=next((v for k,v in [('telugu','Telugu'),('తెలుగు','Telugu'),('hindi','Hindi'),('हिंदी','Hindi'),('arabic','Arabic'),('العربية','Arabic'),('k-pop','K-pop'),('english','English'),('tamil','Tamil'),('தமிழ்','Tamil')] if k in q),'');weather='rainy' if any(k in q for k in ('rain','बारिश','వర్ష','மழை')) else '';mood='relaxed' if any(k in q for k in ('lo-fi','calm','शांत','శాంత','அமைதி')) else ''
        with db() as c:return {'engine':'Local rules; no Ollama call','filters':{'language':lang,'weather':weather,'mood':mood},'tracks':recommend(c,a,mood=mood,language=lang,weather=weather,query=q)[:20]}
    @app.post('/api/artist/apply')
    def apply(r:Request,p:Application):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT 1 FROM artist_applications WHERE uid=?',(a,)).fetchone():error(409,'duplicate','Application already exists')
            c.execute('INSERT INTO artist_applications(uid,name,description,ts) VALUES(?,?,?,?)',(a,p.name,p.description,time.time()))
        return {'status':'pending'}
    @app.get('/api/admin/artist-applications')
    def applications(r:Request):
        admin(r)
        with db() as c:return [dict(x) for x in c.execute('SELECT * FROM artist_applications ORDER BY ts DESC LIMIT 100')]
    @app.post('/api/admin/artist-applications/{uid}/approve')
    def approve(r:Request,uid:int):
        admin(r)
        with db() as c:
            c.execute('BEGIN IMMEDIATE');x=c.execute("SELECT a.name FROM artist_applications a JOIN users u ON u.id=a.uid WHERE a.uid=? AND a.status='pending' AND u.role='user'",(uid,)).fetchone()
            if not x:error(404,'not_found','Pending application not found')
            c.execute("UPDATE artist_applications SET status='approved' WHERE uid=?",(uid,));c.execute("UPDATE users SET role='artist' WHERE id=?",(uid,));c.execute('INSERT INTO artist_profiles VALUES(?,?,?)',(uid,x[0],time.time()));c.execute('DELETE FROM sessions WHERE uid=?',(uid,))
        return {'ok':True}
    @app.get('/api/artist/profile')
    def artist_profile(r:Request):
        u=current(r)
        if u['role']!='artist':error(403,'forbidden','Artist role required')
        with db() as c:
            x=c.execute('SELECT * FROM artist_profiles WHERE uid=?',(u['id'],)).fetchone();return {'profile':dict(x) if x else None,'tracks':[dict(t) for t in c.execute('SELECT id,title,artist,visibility FROM tracks WHERE created_by=?',(u['id'],))]}
    @app.post('/api/connect/devices')
    def device(r:Request,p:Device):
        a=current(r)['id'];now=time.time()
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if p.track_id is not None:permitted(c,a,p.track_id)
            c.execute('DELETE FROM devices WHERE uid=? AND last_seen<?',(a,now-86400))
            if c.execute('SELECT count(*) FROM devices WHERE uid=?',(a,)).fetchone()[0]>=20 and not c.execute('SELECT 1 FROM devices WHERE uid=? AND device_id=?',(a,p.device_id)).fetchone():error(429,'device_limit','Device limit reached')
            c.execute('INSERT OR REPLACE INTO devices VALUES(?,?,?,?,?,?,?)',(a,p.device_id,p.name,p.track_id,p.position,p.playing,now))
        return {'ok':True}
    @app.get('/api/connect/devices')
    def devices(r:Request):
        a=current(r)['id']
        with db() as c:return {'devices':[dict(x) for x in c.execute('SELECT device_id,name,tid,position,playing,last_seen FROM devices WHERE uid=? AND last_seen>?',(a,time.time()-86400))],'active':next((x[0] for x in c.execute('SELECT device_id FROM device_active WHERE uid=?',(a,))),None),'sync':'Approximate state only; no automatic remote playback'}
    @app.post('/api/connect/transfer')
    def transfer(r:Request,p:Transfer):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM devices WHERE uid=? AND device_id=? AND last_seen>?',(a,p.device_id,time.time()-86400)).fetchone():error(404,'not_found','Device not found')
            c.execute('INSERT OR REPLACE INTO device_active VALUES(?,?)',(a,p.device_id))
        return {'active':p.device_id}
