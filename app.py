import os, sqlite3, json, secrets, hashlib, time, math, re, datetime, pathlib, contextlib, io, wave
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from argon2 import PasswordHasher
import numpy as np
from seed import TRACKS, generate
from catalogue_categories import install as install_categories, listening_languages
ROOT=pathlib.Path(__file__).resolve().parent; DATA=pathlib.Path(os.environ.get('SONIQ_DATA',str(ROOT/'data'))); DATA.mkdir(parents=True,exist_ok=True); (DATA/'audio').mkdir(exist_ok=True)
from soniq.db.tools import sqlite_path
DB=sqlite_path(os.environ['DATABASE_URL']) if os.environ.get('DATABASE_URL') else DATA/'soniq.db'
DB.parent.mkdir(parents=True,exist_ok=True)
PH=PasswordHasher(); app=FastAPI(title='SONIQ AI',version='2.0.0'); app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@contextlib.contextmanager
def db():
    c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
    try:yield c;c.commit()
    finally:c.close()
with db() as c:
    c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,name TEXT,pw TEXT,role TEXT DEFAULT 'user',prefs TEXT DEFAULT '{}');CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,expires REAL);CREATE TABLE IF NOT EXISTS tracks(id INTEGER PRIMARY KEY,title TEXT,artist TEXT,genre TEXT,language TEXT,mood TEXT,activity TEXT,bpm REAL,energy REAL,path TEXT,owner INTEGER REFERENCES users(id) ON DELETE CASCADE,album TEXT DEFAULT 'Original demos',lyrics TEXT DEFAULT '');CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,kind TEXT,seconds REAL,ts REAL);CREATE TABLE IF NOT EXISTS likes(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,PRIMARY KEY(uid,tid));CREATE TABLE IF NOT EXISTS playlists(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,name TEXT,share TEXT UNIQUE);CREATE TABLE IF NOT EXISTS playlist_items(pid INTEGER REFERENCES playlists(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,PRIMARY KEY(pid,tid));CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,message TEXT,ts REAL);CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY,host INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,position REAL DEFAULT 0,playing INTEGER DEFAULT 0,updated REAL);CREATE TABLE IF NOT EXISTS room_members(code TEXT REFERENCES rooms(code) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(code,uid));''')
    # Add missing optional columns for pre-v1-style catalogues without replacing rows.
    columns={r[1] for r in c.execute('PRAGMA table_info(tracks)')}
    if 'album' not in columns:c.execute("ALTER TABLE tracks ADD COLUMN album TEXT DEFAULT 'Original demos'")
    if 'lyrics' not in columns:c.execute("ALTER TABLE tracks ADD COLUMN lyrics TEXT DEFAULT ''")
    for i,(title,artist,genre,lang,mood,activity,bpm) in enumerate(TRACKS,1):
        if c.execute("SELECT 1 FROM sqlite_master WHERE name='catalogue_tombstone'").fetchone() and c.execute('SELECT 1 FROM catalogue_tombstone WHERE tid=?',(i,)).fetchone():continue
        c.execute('INSERT OR IGNORE INTO tracks(id,title,artist,genre,language,mood,activity,bpm,energy,path) VALUES(?,?,?,?,?,?,?,?,?,?)',(i,title,artist,genre,lang,mood,activity,bpm,min(1,bpm/150),f'demo/{i}.wav'))
    admin=os.environ.get('SONIQ_ADMIN_EMAIL'); pw=os.environ.get('SONIQ_ADMIN_PASSWORD')
    if admin and pw and len(pw)>=12:c.execute('INSERT OR IGNORE INTO users(email,name,pw,role) VALUES(?,?,?,?)',(admin.lower(),'Administrator',PH.hash(pw),'admin'))
generate(ROOT/'demo')
def rows(c,q,args=()):return [dict(x) for x in c.execute(q,args)]
def tokenhash(t):return hashlib.sha256(t.encode()).hexdigest()
def current(r):
    t=r.cookies.get('soniq_session','')
    with db() as c:u=c.execute('SELECT users.* FROM users JOIN sessions ON users.id=sessions.uid WHERE token=? AND expires>?',(tokenhash(t),time.time())).fetchone()
    if not u:raise HTTPException(401,'Please sign in')
    return dict(u)
def admin(r):
    u=current(r)
    if u['role']!='admin':raise HTTPException(403,'Administrator required')
    return u
install_categories(app, db, admin)
@app.middleware('http')
async def guard(r,call_next):
    if r.method in ('POST','PUT','DELETE','PATCH') and r.url.path.startswith('/api/') and r.headers.get('x-soniq-request')!='1':return JSONResponse({'detail':'Missing request header'},403)
    res=await call_next(r);res.headers['X-Content-Type-Options']='nosniff';res.headers['Referrer-Policy']='same-origin';res.headers['X-Frame-Options']='DENY';return res
class Auth(BaseModel):email:str=Field(max_length=254);password:str=Field(min_length=8,max_length=128);name:str=Field(default='',max_length=80);remember:bool=True;languages:list[str]=Field(default_factory=list,max_length=10);handle:str|None=Field(default=None,max_length=30)
DUMMY_HASH=PH.hash(secrets.token_urlsafe(32))
def auth_limit(r,a,action):
    key=tokenhash((r.client.host if r.client else 'local')+'|'+a.email.strip().lower()+'|'+action)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');c.execute('DELETE FROM auth_attempts WHERE ts<?',(time.time()-600,))
        if c.execute('SELECT count(*) FROM auth_attempts WHERE k=?',(key,)).fetchone()[0]>=10:raise HTTPException(429,'Too many attempts. Try again later.')
        c.execute('INSERT INTO auth_attempts VALUES(?,?)',(key,time.time()))
with db() as c:c.execute('CREATE TABLE IF NOT EXISTS auth_attempts(k TEXT,ts REAL)')
def session(u, remember=True, connection=None):
    token = secrets.token_urlsafe(32)
    values = (tokenhash(token), u['id'], time.time() + (604800 if remember else 86400))
    transaction = db() if connection is None else contextlib.nullcontext(connection)
    with transaction as c:
        c.execute('INSERT INTO sessions VALUES(?,?,?)', values)
    response = JSONResponse({
        'id': u['id'], 'name': u['name'], 'email': u['email'],
        'role': u['role'], 'prefs': json.loads(u['prefs']),
    })
    response.set_cookie(
        'soniq_session', token, httponly=True, samesite='strict',
        secure=os.getenv('SONIQ_HTTPS') == '1', max_age=604800 if remember else None,
    )
    return response
@app.get('/')
def home():return FileResponse(ROOT/'static'/'index.html')
@app.get('/api/health')
def health():return {'status':'ok','version':'2.0','catalogue':'local demo and private imports','external_streaming':False}
@app.post('/api/register')
def register(a:Auth,r:Request):
    auth_limit(r,a,'register')
    if len(a.password)<10:raise HTTPException(422,'Password must contain at least 10 characters')
    e=a.email.strip().lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',e):raise HTTPException(400,'Invalid email')
    if a.handle is not None and (not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]{2,29}',a.handle)):raise HTTPException(422,'Handle must be 3–30 letters, digits or underscores')
    password_hash = PH.hash(a.password)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        languages = listening_languages(c, a.languages)
        if c.execute('SELECT 1 FROM users WHERE email=? COLLATE NOCASE', (e,)).fetchone():
            raise HTTPException(409, 'An account already uses this email. Log in or use a different email.')
        handle = a.handle.lower() if a.handle else None
        if handle and c.execute('SELECT 1 FROM social_profiles WHERE handle=?', (handle,)).fetchone():
            raise HTTPException(409, 'That handle is taken. Choose another or leave it blank.')
        prefs = {'languages': languages} if languages else {}
        uid = c.execute(
            'INSERT INTO users(email,name,pw,prefs) VALUES(?,?,?,?)',
            (e, a.name.strip() or e.split('@')[0], password_hash, json.dumps(prefs)),
        ).lastrowid
        if handle:
            c.execute('UPDATE social_profiles SET handle=? WHERE uid=?', (handle, uid))
        u = dict(c.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone())
        return session(u, a.remember, c)
@app.post('/api/login')
def login(a:Auth,r:Request):
    auth_limit(r,a,'login')
    with db() as c:u=c.execute('SELECT * FROM users WHERE email=?',(a.email.strip().lower(),)).fetchone()
    try:valid=PH.verify(u['pw'] if u else DUMMY_HASH,a.password) and u is not None
    except Exception:valid=False
    if not valid:raise HTTPException(401,'Incorrect email or password')
    return session(dict(u),a.remember)
@app.post('/api/logout')
def logout(r:Request):
    with db() as c:c.execute('DELETE FROM sessions WHERE token=?',(tokenhash(r.cookies.get('soniq_session','')),))
    res=JSONResponse({'ok':True});res.delete_cookie('soniq_session');return res
@app.get('/api/me')
def me(r:Request):
    u=current(r);return {k:u[k] for k in ('id','name','email','role')}|{'prefs':json.loads(u['prefs'])}
@app.put('/api/preferences')
def prefs(r:Request,p:dict):
    u = current(r)
    changes = {k: str(v)[:100] for k, v in p.items()
               if k in ('genre', 'language', 'mood', 'activity', 'theme', 'weather', 'occasion')}
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        saved = json.loads(c.execute('SELECT prefs FROM users WHERE id=?', (u['id'],)).fetchone()[0])
        if 'languages' in p:
            changes['languages'] = listening_languages(c, p['languages'])
            changes['language'] = ''
        elif 'language' in changes and changes['language'] != saved.get('language', ''):
            saved.pop('languages', None)
        saved.update(changes)
        c.execute('UPDATE users SET prefs=? WHERE id=?', (json.dumps(saved), u['id']))
    return saved
def catalogue(c,uid):return rows(c,'SELECT id,title,artist,genre,language,mood,activity,bpm,energy,album,lyrics,source,provider_id,preview_url,artwork_url,licence FROM tracks WHERE owner IS NULL OR owner=?',(uid,))
def permitted(c,uid,tid):
    t=c.execute('SELECT * FROM tracks WHERE id=? AND (owner IS NULL OR owner=?)',(tid,uid)).fetchone()
    if not t:raise HTTPException(404,'Track not found')
    return t
@app.get('/api/tracks')
def tracks(r:Request,q:str='',genre:str='',language:str=''):
    u=current(r)
    with db() as c:ts=catalogue(c,u['id']);liked={x['tid'] for x in rows(c,'SELECT tid FROM likes WHERE uid=?',(u['id'],))}
    return [t|{'liked':t['id'] in liked} for t in ts if (not q or q.casefold() in ' '.join(str(t[k]) for k in ('title','artist','album','genre','language','lyrics')).casefold()) and (not genre or t['genre'].lower()==genre.lower()) and (not language or t['language'].lower()==language.lower())]
@app.get('/api/audio/{tid}')
def audio(tid:int,r:Request):
    u=current(r)
    with db() as c:t=permitted(c,u['id'],tid)
    from catalogue import storage_path,TYPES
    if t['source']!='local':raise HTTPException(404,'Provider audio is not stored locally')
    p=storage_path(t,ROOT,DATA)
    if not p or not p.is_file():raise HTTPException(404,'Audio unavailable')
    kind=t['media_type']
    if not kind:raise HTTPException(422,'Unsupported audio type')
    return FileResponse(p,media_type=kind,headers={'Content-Disposition':'inline','X-Content-Type-Options':'nosniff'})
def valid_audio_container(content,ext):
    # Validate actual container, not merely the suffix. Other codecs receive a
    # signature check only; optional decoder/browser determines playability.
    if ext=='.wav':
        try:
            with wave.open(io.BytesIO(content),'rb') as w:
                return w.getnchannels()>0 and w.getframerate()>0 and w.getnframes()>0 and len(w.readframes(w.getnframes()))==w.getnframes()*w.getnchannels()*w.getsampwidth()
        except (wave.Error,EOFError,ValueError,OverflowError):return False
    if ext=='.ogg':return content.startswith(b'OggS') and len(content)>27
    if ext=='.flac':return content.startswith(b'fLaC') and len(content)>42
    if ext=='.m4a':return len(content)>16 and content[4:8]==b'ftyp'
    if ext=='.mp3':return len(content)>10 and (content[:3]==b'ID3' or (content[0]==255 and content[1]&224==224))
    return False
@app.post('/api/import')
async def import_track(r:Request,file:UploadFile=File(...),title:str=Form(...),artist:str=Form('Unknown'),genre:str=Form('Other'),language:str=Form('Unknown'),mood:str=Form('relaxed'),activity:str=Form('relax'),bpm:float=Form(90),album:str=Form('Personal library'),lyrics:str=Form(''),rights:str=Form('no')):
    return await managed['upload'](r,file,title,artist,album,language,genre,mood,activity,bpm,lyrics,rights,legacy=True)
class Event(BaseModel):tid:int;kind:str;seconds:float=Field(default=0,ge=0,le=3600)
@app.post('/api/events')
def event(r:Request,e:Event):
    u=current(r)
    if e.kind not in ('play','listen','skip','complete','dislike'):raise HTTPException(400,'Invalid event')
    with db() as c:c.execute('BEGIN IMMEDIATE');permitted(c,u['id'],e.tid);c.execute('INSERT INTO events(uid,tid,kind,seconds,ts) VALUES(?,?,?,?,?)',(u['id'],e.tid,e.kind,e.seconds,time.time()))
    return {'ok':True}
@app.post('/api/likes/{tid}')
def like(r:Request,tid:int):
    u=current(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');permitted(c,u['id'],tid);exists=c.execute('SELECT 1 FROM likes WHERE uid=? AND tid=?',(u['id'],tid)).fetchone();c.execute('DELETE FROM likes WHERE uid=? AND tid=?' if exists else 'INSERT INTO likes(uid,tid) VALUES(?,?)',(u['id'],tid))
    return {'liked':not bool(exists)}
def recommend(c,uid,mood='',activity='',language='',genre='',exclude=0,weather='',occasion='',query='',member_ids=None):
    ts=catalogue(c,uid)
    if member_ids is not None:
        public_ids={r[0] for r in c.execute('SELECT id FROM tracks WHERE owner IS NULL')};ts=[t for t in ts if t['id'] in public_ids]
    p=json.loads(c.execute('SELECT prefs FROM users WHERE id=?',(uid,)).fetchone()[0]); text=query.lower(); mood=mood or next((x for x in ['happy','sad','romantic','energetic','relaxed'] if x in text),'');activity=activity or next((x for x in ['study','gym','sleep','travel','gaming','party','relax'] if x in text),'');activity={'studying':'study','workout':'gym','sleeping':'sleep'}.get(activity,activity)
    if 'peaceful' in text or 'calm' in text:mood=mood or 'relaxed'
    if 'workout' in text:activity=activity or 'gym'
    mood=mood or ({'rainy':'relaxed','sunny':'happy','cloudy':'relaxed'}.get(weather,''));activity=activity or ({'festival':'party','birthday':'party','party':'party'}.get(occasion,''));mood=mood or p.get('mood','');activity=activity or p.get('activity','');genre=genre or p.get('genre','')
    preferred_languages = {value.casefold() for value in (
        [language] if language else p.get('languages') or [p.get('language', '')]
    ) if value}
    ids=member_ids or [uid]; marks=','.join('?' for _ in ids); hist=rows(c,f'SELECT uid,tid,kind,seconds FROM events WHERE uid IN ({marks})',ids); likes=rows(c,f'SELECT uid,tid FROM likes WHERE uid IN ({marks})',ids)
    weights={}; own={}; byid={t['id']:t for t in ts}
    for e in hist:weights[e['tid']]=weights.get(e['tid'],0)+{'play':.3,'listen':min(e['seconds']/30,2),'complete':2,'skip':-1,'dislike':-3}[e['kind']]
    for e in likes:weights[e['tid']]=weights.get(e['tid'],0)+4
    positives=[(byid[k],v) for k,v in weights.items() if k in byid and v>0]
    for e in rows(c,'SELECT uid,tid FROM likes'):own.setdefault(e['uid'],set()).add(e['tid'])
    ownset=set().union(*(own.get(i,set()) for i in ids));coll={}
    for other,s in own.items():
        if other in ids or not ownset or not s:continue
        sim=len(ownset&s)/math.sqrt(len(ownset)*len(s))
        for tid in s-ownset:coll[tid]=coll.get(tid,0)+sim
    popular={e['tid']:e['n'] for e in rows(c,"SELECT tid,count(*) n FROM events WHERE kind='play' GROUP BY tid")}; out=[]
    def similarity(a,b):return (.26*(a['genre']==b['genre'])+.19*(a['mood']==b['mood'])+.15*(a['activity']==b['activity'])+.1*(a['language']==b['language'])+.3*max(0,1-abs(a['bpm']-b['bpm'])/90))
    for t in ts:
        if t['id']==exclude or weights.get(t['id'],0)<-2:continue
        reasons=[];score=0
        if (t['language'] or '').casefold() in preferred_languages:
            score += 2
            reasons.append(f"Matches language: {t['language']}")
        for key,val,w in [('mood',mood,3),('activity',activity,3),('genre',genre,2)]:
            if val and val.lower()==t[key].lower():score+=w;reasons.append(f'Matches {key}: {val}')
        if positives:
            s=sum(similarity(t,x)*w for x,w in positives)/sum(w for _,w in positives);score+=s*2;reasons.append('Similar to your listening profile')
        if coll.get(t['id']):score+=min(coll[t['id']],2);reasons.append('Liked by listeners with similar taste')
        score+=min(math.log1p(popular.get(t['id'],0))*.12,.8);score-=min(max(weights.get(t['id'],0),0)*.05,.6)
        if not reasons:reasons=['Explore your library' if not positives else 'Discovery pick']
        out.append(t|{'score':round(score,3),'reason':' · '.join(reasons)})
    return sorted(out,key=lambda x:(-x['score'],x['id']))
@app.get('/api/recommend')
def rec(r:Request,mood:str='',activity:str='',language:str='',genre:str='',weather:str='',occasion:str='',q:str='',exclude:int=0):
    u=current(r)
    with db() as c:return recommend(c,u['id'],mood,activity,language,genre,exclude,weather,occasion,q)
@app.get('/api/similar/{tid}')
def similar(r:Request,tid:int):
    u=current(r)
    with db() as c:t=permitted(c,u['id'],tid);return recommend(c,u['id'],t['mood'],t['activity'],t['language'],t['genre'],tid)
@app.get('/api/trending')
def trending(r:Request):
    u=current(r)
    with db() as c:return rows(c,"SELECT t.id,t.title,t.artist,t.genre,t.mood,t.language,t.activity,t.bpm,count(e.id) plays FROM tracks t LEFT JOIN events e ON e.tid=t.id AND e.kind='play' WHERE t.owner IS NULL OR t.owner=? GROUP BY t.id ORDER BY plays DESC,t.id",(u['id'],))
@app.get('/api/history')
def history(r:Request):
    u=current(r)
    with db() as c:return rows(c,"SELECT t.id,t.title,t.artist,t.genre,t.mood,t.language,t.activity,t.bpm,max(e.ts) last_played FROM events e JOIN tracks t ON t.id=e.tid WHERE e.uid=? AND e.kind='play' GROUP BY t.id ORDER BY last_played DESC",(u['id'],))
class Playlist(BaseModel):name:str=Field(min_length=1,max_length=100);tracks:list[int]=Field(default_factory=list,max_length=500)
@app.get('/api/playlists')
def playlists(r:Request):
    u=current(r)
    with db() as c:
        ps=rows(c,'SELECT * FROM playlists WHERE uid=?',(u['id'],))
        for p in ps:p['tracks']=rows(c,'SELECT t.id,t.title,t.artist,t.genre,t.mood,t.bpm FROM tracks t JOIN playlist_items i ON i.tid=t.id WHERE i.pid=?',(p['id'],))
    return ps
@app.post('/api/playlists')
def create_playlist(r:Request,p:Playlist):
    u=current(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        for tid in p.tracks:permitted(c,u['id'],tid)
        pid=c.execute('INSERT INTO playlists(uid,name,share) VALUES(?,?,?)',(u['id'],p.name,secrets.token_urlsafe(12))).lastrowid;c.executemany('INSERT OR IGNORE INTO playlist_items VALUES(?,?)',[(pid,tid) for tid in p.tracks])
    return {'id':pid}
def owned_playlist(c,uid,pid):
    if not c.execute('SELECT 1 FROM playlists WHERE id=? AND uid=?',(pid,uid)).fetchone():raise HTTPException(404,'Playlist not found')
@app.put('/api/playlists/{pid}')
def update_playlist(r:Request,pid:int,p:Playlist):
    u=current(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');owned_playlist(c,u['id'],pid)
        for tid in p.tracks:permitted(c,u['id'],tid)
        c.execute('UPDATE playlists SET name=? WHERE id=?',(p.name,pid));c.execute('DELETE FROM playlist_items WHERE pid=?',(pid,));c.executemany('INSERT OR IGNORE INTO playlist_items VALUES(?,?)',[(pid,tid) for tid in p.tracks])
    return {'ok':True}
@app.delete('/api/playlists/{pid}')
def delete_playlist(r:Request,pid:int):
    u=current(r)
    with db() as c:owned_playlist(c,u['id'],pid);c.execute('DELETE FROM playlists WHERE id=?',(pid,))
    return {'ok':True}
@app.get('/api/shared/{code}')
def shared(code:str,r:Request):
    current(r)
    with db() as c:
        p=c.execute('SELECT id,name FROM playlists WHERE share=?',(code,)).fetchone()
        if not p:raise HTTPException(404,'Playlist not found')
        return {'name':p['name'],'tracks':rows(c,'SELECT t.id,t.title,t.artist,t.genre,t.mood,t.bpm FROM tracks t JOIN playlist_items i ON i.tid=t.id WHERE i.pid=? AND t.owner IS NULL',(p['id'],))}
@app.get('/api/analytics')
def analytics(r:Request):
    u=current(r);uid=u['id']
    with db() as c:
        e=rows(c,"SELECT e.*,t.genre,t.artist,t.mood,t.title FROM events e JOIN tracks t ON t.id=e.tid WHERE uid=? ORDER BY ts",(uid,));nlikes=c.execute('SELECT count(*) FROM likes WHERE uid=?',(uid,)).fetchone()[0];deleted={x['kind']:x for x in rows(c,'SELECT * FROM deleted_totals WHERE uid=?',(uid,))}
    from collections import Counter
    plays=[x for x in e if x['kind']=='play']; counts=lambda k:dict(Counter(x[k] for x in plays).most_common());daily={}
    for x in e:
        if x['kind']=='listen':d=datetime.datetime.fromtimestamp(x['ts'],datetime.timezone.utc).date().isoformat();daily[d]=daily.get(d,0)+x['seconds']
    return {'plays':len(plays)+deleted.get('play',{}).get('n',0),'seconds':sum(daily.values())+deleted.get('listen',{}).get('seconds',0),'artists':len(counts('artist')),'likes':nlikes,'genres':counts('genre'),'moods':counts('mood'),'top_songs':counts('title'),'top_artists':counts('artist'),'daily':daily,'skips':sum(x['kind']=='skip' for x in e),'completes':sum(x['kind']=='complete' for x in e)}
@app.get('/api/export')
def export(r:Request):
    u=current(r)
    with db() as c:return {'profile':{k:u[k] for k in ('email','name','prefs')},'events':rows(c,'SELECT * FROM events WHERE uid=?',(u['id'],)),'likes':rows(c,'SELECT tid FROM likes WHERE uid=?',(u['id'],)),'playlists':playlists(r),'analytics':analytics(r)}
@app.delete('/api/account')
def delete_account(r:Request):
    u=current(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');paths=managed['account_cleanup'](c,u['id']);c.execute('DELETE FROM users WHERE id=?',(u['id'],))
    for p in paths:managed['unlink'](p)
    res=JSONResponse({'ok':True});res.delete_cookie('soniq_session');return res
@app.post('/api/feedback')
def feedback(r:Request,p:dict):
    u=current(r);msg=str(p.get('message',''))[:2000]
    if not msg.strip():raise HTTPException(400,'Empty feedback')
    with db() as c:c.execute('INSERT INTO feedback(uid,message,ts) VALUES(?,?,?)',(u['id'],msg,time.time()))
    return {'ok':True}
@app.get('/api/admin')
def admin_stats(r:Request):
    admin(r)
    with db() as c:return {'counts':{t:c.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ('users','tracks','events','playlists','feedback')},'users':rows(c,'SELECT id,name,email,role FROM users'),'feedback':rows(c,'SELECT * FROM feedback ORDER BY ts DESC'),'tracks':rows(c,'SELECT id,title,artist,genre,owner FROM tracks WHERE owner IS NULL')}
@app.post('/api/rooms')
def room_create(r:Request):
    u=current(r);code=secrets.token_hex(4)
    with db() as c:c.execute('INSERT INTO rooms(code,host,updated) VALUES(?,?,?)',(code,u['id'],time.time()));c.execute('INSERT INTO room_members VALUES(?,?)',(code,u['id']))
    return {'code':code}
@app.post('/api/rooms/{code}/join')
def room_join(r:Request,code:str):
    u=current(r)
    with db() as c:
        if not c.execute('SELECT 1 FROM rooms WHERE code=?',(code,)).fetchone():raise HTTPException(404,'Room not found')
        c.execute('INSERT OR IGNORE INTO room_members VALUES(?,?)',(code,u['id']))
    return {'code':code}
def room_member(c,code,uid):
    room=c.execute('SELECT r.* FROM rooms r JOIN room_members m ON m.code=r.code WHERE r.code=? AND m.uid=?',(code,uid)).fetchone()
    if not room:raise HTTPException(404,'Join this room first')
    return dict(room)
@app.get('/api/rooms/{code}')
def room_get(r:Request,code:str):
    u=current(r)
    with db() as c:
        room=room_member(c,code,u['id']);members=rows(c,'SELECT u.id,u.name FROM users u JOIN room_members m ON m.uid=u.id WHERE m.code=?',(code,));return room|{'members':members,'recommendations':recommend(c,u['id'],member_ids=[m['id'] for m in members])[:8]}
@app.put('/api/rooms/{code}')
def room_update(r:Request,code:str,p:dict):
    u=current(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE');room=room_member(c,code,u['id'])
        if room['host']!=u['id']:raise HTTPException(403,'Host only')
        tid=int(p.get('tid',0));t=permitted(c,u['id'],tid)
        if t['owner'] is not None:raise HTTPException(400,'Private audio cannot be shared')
        c.execute('UPDATE rooms SET tid=?,position=?,playing=?,updated=? WHERE code=?',(tid,max(0,float(p.get('position',0))),int(bool(p.get('playing',False))),time.time(),code))
    return {'ok':True}

from catalogue import install as install_catalogue
from fastapi.exception_handlers import http_exception_handler
@app.exception_handler(HTTPException)
async def error_handler(r,e):
    if isinstance(e.detail,dict) and 'error' in e.detail:return JSONResponse({'detail':e.detail['error']['message'],'error':e.detail['error']},status_code=e.status_code)
    return await http_exception_handler(r,e)
from advanced import install as install_advanced
install_advanced(app, db, current, admin, catalogue, permitted, recommend, rows, ROOT, DATA, PH, tokenhash)
with db() as c:
    c.executescript("DROP TRIGGER IF EXISTS track_release; CREATE TRIGGER track_release AFTER INSERT ON tracks BEGIN INSERT OR IGNORE INTO releases VALUES(new.id,CAST(strftime('%s','now') AS REAL)+CAST(substr(strftime('%f','now'),4) AS REAL)/1000.0); END;")

managed=install_catalogue(app,db,current,admin,permitted,ROOT,DATA)

@app.get('/api/landing')
def public_landing():
    with db() as c:return rows(c,"SELECT id,title,artist,language,source,artwork_url,preview_url,licence,source_url FROM tracks WHERE owner IS NULL AND source!='local' ORDER BY id LIMIT 100")

@app.get('/api/home')
def home_feed(r:Request):
    u=current(r)
    with db() as c:
        ts=recommend(c,u['id']);return {'made_for_you':ts[:20],'jump_back_in':history(r)[:10],'trending':trending(r)[:20],'daily_mixes':{l:[t for t in ts if t['language']==l][:10] for l in ('K-pop','Hindi','Telugu','English','Arabic')}}
@app.get('/api/radio/{tid}')
def radio(r:Request,tid:int):
    u=current(r)
    with db() as c:
        t=permitted(c,u['id'],tid);return recommend(c,u['id'],t['mood'],t['activity'],t['language'],t['genre'],tid)[:40]

from social import install as install_social
install_social(app,db,current,admin,recommend)
from portals import install as install_portals
install_portals(app,db,current,PH,tokenhash,ROOT,DUMMY_HASH)
from expansion import install as install_expansion
install_expansion(app,db,current,admin,permitted,recommend)
@app.get('/artist')
def artist_portal(r:Request):
    if current(r)['role']!='artist':raise HTTPException(403,'Artist role required')
    return FileResponse(ROOT/'static'/'artist.html')
@app.get('/dev/styleguide')
def styleguide():return FileResponse(ROOT/'static'/'styleguide.html')

from mood import install as install_moods
install_moods(app,db,current,permitted)
@app.get('/dev/moods')
def mood_guide():return FileResponse(ROOT/'static'/'moods.html')
@app.get('/api/admin/db/health')
def database_health(r:Request):
    admin(r)
    with db() as c:return {'dialect':'sqlite','migration_revision':None,'pool':None,'integrity':c.execute('PRAGMA integrity_check').fetchone()[0],'foreign_key_errors':len(c.execute('PRAGMA foreign_key_check').fetchall()),'portable_runtime':False}

from themes import install as install_themes
install_themes(app,DB,current,permitted,db)
from pathlib import Path
from fastapi.responses import FileResponse


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(
        Path(__file__).resolve().parent / "static" / "favicon.ico",
        media_type="image/x-icon"
    )
