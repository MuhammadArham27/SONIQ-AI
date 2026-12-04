"""Mood selection with explicit consent, manual precedence and server-side dwell."""
import json,time, pathlib, datetime
from typing import Literal
from pydantic import BaseModel,Field
from fastapi import Request,HTTPException
CONFIG=pathlib.Path(__file__).parent/'config'/'moods.json'
MOODS=json.loads(CONFIG.read_text(encoding='utf-8'))
DEFAULT={'enabled':True,'intensity':'normal','particles':False,'follow_track':True,'locked':False,'selected':'auto','context_opt_in':False,'dwell_seconds':20}
class Settings(BaseModel):
    enabled:bool=True
    intensity:Literal['subtle','normal','vivid']='normal'
    particles:bool=False
    follow_track:bool=True
    locked:bool=False
    selected:str=Field(default='auto',max_length=40)
    context_opt_in:bool=False
    dwell_seconds:int=Field(default=20,ge=0,le=120)
class Change(BaseModel):
    mood:str=Field(default='auto',max_length=40)
    source:Literal['manual','track','context','ai','camera']='manual'
    track_id:int|None=None
    confirmed:bool=False
    lock:bool=False
    activity:str=Field(default='',max_length=40)
    weather:str=Field(default='',max_length=40)

def error(status,code,message):raise HTTPException(status,{'error':{'code':code,'message':message}})
def valid(mood):
    if mood not in MOODS:error(422,'invalid_mood','Unknown mood')
    return mood

def resolve(settings,active,source,candidate,now,last):
    """Manual selection wins, then locked current; automatic changes observe dwell."""
    if not settings['enabled']:return 'auto','disabled'
    if source=='manual':return candidate,'manual selection'
    if settings['locked']:return active,'locked mood'
    if settings['selected']!='auto':return settings['selected'],'manual selection takes priority'
    if source=='track' and not settings['follow_track']:return active,'track following disabled'
    if source=='context' and not settings['context_opt_in']:return active,'context disabled'
    if now-last < settings['dwell_seconds'] and candidate!=active:return active,'minimum dwell time'
    return candidate,source+' suggestion'

def install(app,db,current,permitted):
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS mood_catalog(name TEXT PRIMARY KEY, tokens TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS user_mood_settings(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, payload TEXT NOT NULL, active TEXT NOT NULL REFERENCES mood_catalog(name), changed_at REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS mood_events(id INTEGER PRIMARY KEY, uid INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, mood TEXT NOT NULL REFERENCES mood_catalog(name), source TEXT NOT NULL CHECK(source IN ('manual','track','context','ai','camera')), created_at REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_mood_events_user_time ON mood_events(uid,created_at);
        CREATE INDEX IF NOT EXISTS idx_mood_events_mood ON mood_events(mood);
        CREATE INDEX IF NOT EXISTS idx_user_mood_active ON user_mood_settings(active);''')
        for name,tokens in MOODS.items():c.execute('INSERT INTO mood_catalog(name,tokens) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET tokens=excluded.tokens',(name,json.dumps(tokens)))
        if 'mood_estimated' not in {r[1] for r in c.execute('PRAGMA table_info(tracks)')}:
            c.execute('ALTER TABLE tracks ADD COLUMN mood_estimated INTEGER NOT NULL DEFAULT 0 CHECK(mood_estimated IN (0,1))')
            c.execute("UPDATE tracks SET mood_estimated=1 WHERE source!='local'")
    def read(c,uid):
        row=c.execute('SELECT payload,active,changed_at FROM user_mood_settings WHERE uid=?',(uid,)).fetchone()
        return (json.loads(row[0]),row[1],row[2]) if row else (DEFAULT.copy(),'auto',0)
    def save(c,uid,s,active,ts):
        c.execute('INSERT INTO user_mood_settings VALUES(?,?,?,?) ON CONFLICT(uid) DO UPDATE SET payload=excluded.payload,active=excluded.active,changed_at=excluded.changed_at',(uid,json.dumps(s),active,ts))
    def response(s,active,ts,reason):return s|{'active':active,'changed_at':ts,'reason':reason}
    def consent(c,uid,key):
        row=c.execute('SELECT payload FROM settings WHERE uid=?',(uid,)).fetchone();return bool(row and json.loads(row[0]).get(key) is True)
    def context(activity,weather):
        return {'study':'focus','gym':'energetic','sleep':'sleep','party':'party'}.get(activity) or {'rainy':'melancholic-rain','sunny':'happy'}.get(weather) or ('sleep' if datetime.datetime.now(datetime.timezone.utc).hour<5 else 'relaxed')
    @app.get('/api/moods')
    def catalog():return MOODS
    @app.get('/api/me/mood-settings')
    def get(r:Request):
        uid=current(r)['id']
        with db() as c:s,a,t=read(c,uid)
        return response(s,a,t,'saved settings')
    @app.put('/api/me/mood-settings')
    def put(r:Request,p:Settings):
        uid=current(r)['id'];s=p.model_dump();valid(s['selected'])
        with db() as c:
            c.execute('BEGIN IMMEDIATE');old,a,t=read(c,uid);new=s['selected'] if s['selected']!='auto' else a
            if new!=a:t=time.time();c.execute('INSERT INTO mood_events(uid,mood,source,created_at) VALUES(?,?,?,?)',(uid,new,'manual',t))
            save(c,uid,s,new,t)
        return response(s,new,t,'settings saved')
    @app.post('/api/me/mood')
    def change(r:Request,p:Change):
        uid=current(r)['id'];candidate=valid(p.mood);now=time.time()
        with db() as c:
            c.execute('BEGIN IMMEDIATE');s,a,t=read(c,uid)
            if p.source=='manual':
                s['selected']=candidate;s['locked']=p.lock
                if candidate=='auto':candidate=a
            if p.source=='track':
                if p.track_id is None:error(422,'track_required','Track ID required')
                track=permitted(c,uid,p.track_id);candidate=track['mood'] if track['mood'] in MOODS else 'auto'
            if p.source=='context':
                if not s['context_opt_in']:error(403,'consent_required','Enable context suggestions first')
                candidate=context(p.activity,p.weather)
            if p.source in ('camera','ai'):
                if p.source=='camera' and not consent(c,uid,'camera'):error(403,'consent_required','Camera permission required')
                if not p.confirmed:error(422,'confirmation_required','Confirm suggested mood manually')
            new,reason=resolve(s,a,p.source,candidate,now,t)
            # Explicit accepted changes are logged only when actually changing the active mood.
            if new!=a:c.execute('INSERT INTO mood_events(uid,mood,source,created_at) VALUES(?,?,?,?)',(uid,new,p.source,now));t=now
            save(c,uid,s,new,t)
        return response(s,new,t,reason)
    @app.get('/api/me/mood/suggest')
    def suggest(r:Request,track_id:int|None=None,activity:str='',weather:str=''):
        uid=current(r)['id']
        with db() as c:
            s,a,t=read(c,uid)
            if not s['enabled']:return {'mood':'auto','reason':'Mood themes disabled','source':'disabled'}
            if s['selected']!='auto' or s['locked']:return {'mood':s['selected'] if s['selected']!='auto' else a,'reason':'Manual or locked selection','source':'manual'}
            if track_id is not None and s['follow_track']:
                track=permitted(c,uid,track_id)
                if track['mood'] in MOODS:return {'mood':track['mood'],'reason':'Playing track mood tag','source':'track'}
            if s['context_opt_in']:return {'mood':context(activity,weather),'reason':'Opted-in context; time fallback uses UTC','source':'context'}
            return {'mood':a,'reason':'No permitted context; retain current theme','source':'none'}
    @app.get('/api/me/mood/history')
    def history(r:Request,year:int|None=None):
        uid=current(r)['id']
        if year is None:year=datetime.datetime.now(datetime.timezone.utc).year
        if not 1970<=year<=2100:error(422,'invalid_year','Year must be between 1970 and 2100')
        start=datetime.datetime(year,1,1,tzinfo=datetime.timezone.utc).timestamp();end=datetime.datetime(year+1,1,1,tzinfo=datetime.timezone.utc).timestamp()
        with db() as c:
            counts={x[0]:x[1] for x in c.execute('SELECT mood,count(*) FROM mood_events WHERE uid=? AND created_at>=? AND created_at<? GROUP BY mood',(uid,start,end))}
        return {'year':year,'changes_by_mood':counts,'total':sum(counts.values())}
