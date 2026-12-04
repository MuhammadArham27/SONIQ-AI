"""Additional routes, integrated with v1 account and catalogue permissions."""
import datetime as dt, json, os, secrets, time, re, urllib.request, pathlib, math
from collections import Counter, defaultdict
from fastapi import Request, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from intelligence import features, cosine, clip_score, hum_score, text_similarity

def install(app, db, current, admin, catalogue, permitted, recommend, rows, ROOT, DATA, PH, tokenhash):
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS audio_index(tid INTEGER PRIMARY KEY REFERENCES tracks(id) ON DELETE CASCADE, stamp REAL, payload TEXT);CREATE TABLE IF NOT EXISTS recovery(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, digest TEXT);CREATE TABLE IF NOT EXISTS settings(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, payload TEXT);CREATE TABLE IF NOT EXISTS follows(uid INTEGER REFERENCES users(id) ON DELETE CASCADE, artist TEXT, since REAL, PRIMARY KEY(uid,artist));CREATE TABLE IF NOT EXISTS releases(tid INTEGER PRIMARY KEY REFERENCES tracks(id) ON DELETE CASCADE, added REAL);CREATE TABLE IF NOT EXISTS dismissed(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,PRIMARY KEY(uid,tid));CREATE TABLE IF NOT EXISTS resolved(fid INTEGER PRIMARY KEY REFERENCES feedback(id) ON DELETE CASCADE, status TEXT);CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts REAL, action TEXT, status INTEGER);CREATE TABLE IF NOT EXISTS rec_log(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,ts REAL, tids TEXT);''')
    def settings(c,uid):
        row=c.execute('SELECT payload FROM settings WHERE uid=?',(uid,)).fetchone();return json.loads(row[0]) if row else {}
    def enabled(c,uid,key):return settings(c,uid).get(key,False) is True
    def index(c,uid,tid):
        from catalogue import storage_path
        t=permitted(c,uid,tid);p=storage_path(t,ROOT,DATA);stamp=p.stat().st_mtime;old=c.execute('SELECT stamp,payload FROM audio_index WHERE tid=?',(tid,)).fetchone()
        if old and old[0]==stamp:return json.loads(old[1])
        f=features(p);c.execute('INSERT OR REPLACE INTO audio_index VALUES(?,?,?)',(tid,stamp,json.dumps(f)));return f
    @app.middleware('http')
    async def monitor(request, call_next):
        start=time.time();status=500
        try:
            response=await call_next(request);status=response.status_code;return response
        finally:
            if request.url.path.startswith('/api/') and (status>=400 or request.url.path=='/api/recommend'):
                try:
                    with db() as c:
                        c.execute('INSERT INTO audit(ts,action,status) VALUES(?,?,?)',(start,'recommend' if request.url.path=='/api/recommend' else 'api_error',status));c.execute('DELETE FROM audit WHERE id NOT IN (SELECT id FROM audit ORDER BY id DESC LIMIT 2000)')
                except Exception:pass
    @app.get('/api/studio/settings')
    def get_settings(r:Request):
        u=current(r)
        with db() as c:return settings(c,u['id'])
    @app.put('/api/studio/settings')
    def put_settings(r:Request,p:dict):
        u=current(r);allowed={k:v for k,v in p.items() if k in ('mic','camera','llm','weather','compatibility','smartqueue','artwork','hideTrending','language','accent') and isinstance(v,(str,bool))};allowed={k:v for k,v in allowed.items() if k in ('language','accent') or isinstance(v,bool)}
        if 'accent' in allowed and not re.fullmatch(r'#[0-9a-fA-F]{6}',str(allowed['accent'])):raise HTTPException(400,'Invalid colour')
        with db() as c:c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(u['id'],json.dumps(allowed)))
        return allowed
    @app.post('/api/studio/recovery')
    def recovery(r:Request,p:dict):
        u=current(r)
        try:valid=PH.verify(u['pw'],str(p.get('password','')))
        except Exception:valid=False
        if not valid:raise HTTPException(403,'Password confirmation failed')
        key=secrets.token_urlsafe(32)
        with db() as c:c.execute('INSERT OR REPLACE INTO recovery VALUES(?,?)',(u['id'],tokenhash(key)))
        return {'code':key}
    @app.post('/api/studio/reset')
    def reset(p:dict):
        password=str(p.get('password',''));key=str(p.get('code',''))
        if not 10<=len(password)<=128 or len(key)>128:raise HTTPException(400,'Invalid recovery details')
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            u=c.execute('SELECT u.id FROM users u JOIN recovery r ON r.uid=u.id WHERE u.email=? AND r.digest=?',(str(p.get('email','')).strip().lower(),tokenhash(key))).fetchone()
            if not u:raise HTTPException(400,'Invalid recovery details')
            c.execute('UPDATE users SET pw=? WHERE id=?',(PH.hash(password),u[0]));c.execute('DELETE FROM sessions WHERE uid=?',(u[0],));c.execute('DELETE FROM recovery WHERE uid=?',(u[0],))
        return {'ok':True}
    @app.get('/api/studio/artists')
    def artists(r:Request):
        u=current(r)
        with db() as c:
            groups=defaultdict(list)
            for t in catalogue(c,u['id']):groups[t['artist']].append(t)
            followed={x['artist'] for x in rows(c,'SELECT artist FROM follows WHERE uid=?',(u['id'],))}
            return [{'artist':a,'tracks':ts,'albums':sorted(set(t['album'] for t in ts)),'following':a in followed} for a,ts in groups.items()]
    @app.post('/api/studio/follow')
    def follow(r:Request,p:dict):
        u=current(r);a=str(p.get('artist',''))[:100]
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not any(t['artist']==a for t in catalogue(c,u['id'])):raise HTTPException(404,'Artist unavailable')
            old=c.execute('SELECT 1 FROM follows WHERE uid=? AND artist=?',(u['id'],a)).fetchone()
            if old:c.execute('DELETE FROM follows WHERE uid=? AND artist=?',(u['id'],a))
            else:c.execute('INSERT INTO follows VALUES(?,?,?)',(u['id'],a,time.time()))
        return {'following':not bool(old)}
    @app.get('/api/studio/releases')
    def releases(r:Request):
        u=current(r)
        with db() as c:return rows(c,'SELECT t.id,t.title,t.artist,t.genre,t.mood,t.bpm,r.added FROM releases r JOIN tracks t ON t.id=r.tid JOIN follows f ON f.artist=t.artist AND f.uid=? WHERE r.added>f.since AND (t.owner IS NULL OR t.owner=?) AND NOT EXISTS(SELECT 1 FROM dismissed d WHERE d.uid=? AND d.tid=t.id) ORDER BY r.added DESC',(u['id'],u['id'],u['id']))
    @app.post('/api/studio/dismiss/{tid}')
    def dismiss(r:Request,tid:int):
        u=current(r)
        with db() as c:permitted(c,u['id'],tid);c.execute('INSERT OR IGNORE INTO dismissed VALUES(?,?)',(u['id'],tid))
        return {'ok':True}
    @app.get('/api/studio/audio/{tid}')
    def analyze(r:Request,tid:int):
        u=current(r)
        with db() as c:
            permitted(c,u['id'],tid)
            try:f=index(c,u['id'],tid)
            except Exception:raise HTTPException(422,'Audio decoding failed; use PCM WAV or install optional audio dependencies')
        return {k:f[k] for k in ('vector','tempo','duration','notes')}
    @app.get('/api/studio/similar/{tid}')
    def similar(r:Request,tid:int,mode:str='audio'):
        u=current(r)
        with db() as c:
            t=permitted(c,u['id'],tid);out=[]
            if mode=='audio':
                try:f=index(c,u['id'],tid)
                except Exception:raise HTTPException(422,'Could not decode source audio')
            elif mode!='lyrics':raise HTTPException(400,'Unknown similarity mode')
            for x in catalogue(c,u['id']):
                if x['id']==tid:continue
                try:s=cosine(f['vector'],index(c,u['id'],x['id'])['vector']) if mode=='audio' else text_similarity(t['lyrics'],x['lyrics'])
                except Exception:continue
                if s>0:out.append(x|{'score':round(s,3),'reason':mode+' similarity '+str(round(s,3))})
            return sorted(out,key=lambda x:-x['score'])[:20]
    @app.post('/api/studio/match')
    async def match(r:Request,file:UploadFile=File(...),mode:str=Form('clip')):
        u=current(r)
        if mode not in ('clip','hum'):raise HTTPException(400,'Invalid match mode')
        data=await file.read(5*1024*1024+1)
        if len(data)>5*1024*1024:raise HTTPException(413,'5 MB maximum')
        try:f=features(data)
        except Exception:raise HTTPException(422,'Use a short PCM WAV recording or optional decoder')
        out=[]
        with db() as c:
            for t in catalogue(c,u['id'])[:300]:
                try:
                    x=index(c,u['id'],t['id']);s=clip_score(f['fingerprint'],x['fingerprint']) if mode=='clip' else hum_score(f['notes'],x['notes'])
                except Exception:continue
                out.append(t|{'score':round(s,3),'reason':f'Approximate {mode} match: {s:.3f}; not identification certainty'})
        return sorted(out,key=lambda x:-x['score'])[:8]
    @app.post('/api/studio/expression')
    async def expression(r:Request,file:UploadFile=File(...)):
        u=current(r)
        with db() as c:
            if not enabled(c,u['id'],'camera'):raise HTTPException(403,'Enable camera permission in Studio settings')
        raw=await file.read(2*1024*1024+1)
        if len(raw)>2*1024*1024:raise HTTPException(413,'Image too large')
        try:import cv2;import numpy as np;from deepface import DeepFace
        except ImportError:raise HTTPException(503,'Optional DeepFace/OpenCV dependencies not installed')
        try:
            img=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
            if img is None or max(img.shape[:2])>2000:raise ValueError('Invalid image')
            result=DeepFace.analyze(img,actions=['emotion'],enforce_detection=True,silent=True)
            if len(result)!=1:raise ValueError('One face required')
            label=result[0]['dominant_emotion'];mood={'happy':'happy','sad':'sad','angry':'relaxed','neutral':'relaxed','surprise':'energetic'}.get(label,'relaxed')
        except Exception:raise HTTPException(422,'Expression model unavailable or no single face detected')
        return {'expression':label,'suggested_mood':mood,'notice':'Expression estimate, not a reliable measure of emotion. Confirm your own mood.'}
    @app.post('/api/studio/assistant')
    def assistant(r:Request,p:dict):
        u=current(r);q=str(p.get('query',''))[:1000];lang=str(p.get('language','en'))[:10];translation={'खुश':'happy','उदास':'sad','पढ़ाई':'study','शांत':'relaxed','व्यायाम':'gym','నిద్ర':'sleep','చదువు':'study','సంతోషం':'happy','ప్రశాంత':'relaxed','காதல்':'romantic','தூக்கம்':'sleep','படிப்பு':'study','மகிழ்ச்சி':'happy'};query=q+' '+' '.join(v for k,v in translation.items() if k in q);source='local intent rules';reply=''
        with db() as c:
            consent=enabled(c,u['id'],'llm');ts=recommend(c,u['id'],query=query)[:12]
        if consent and not os.getenv('SONIQ_OLLAMA_MODEL'):source='local rules (Ollama model not configured)'
        if consent and os.getenv('SONIQ_OLLAMA_MODEL'):
            try:
                body=json.dumps({'model':os.environ['SONIQ_OLLAMA_MODEL'],'stream':False,'prompt':'You are a music assistant. Reply briefly in language '+lang+'. Only recommend these catalogue titles: '+json.dumps([t['title'] for t in ts])+'. Request: '+q}).encode();req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=body,headers={'Content-Type':'application/json'});reply=json.loads(urllib.request.urlopen(req,timeout=25).read())['response'];source='local Ollama'
            except Exception:source='local rules (Ollama unavailable)'
        if not reply:reply=({'hi':'आपके लिए सुझाव: ','te':'మీ కోసం సూచనలు: ','ta':'உங்களுக்கான பரிந்துரைகள்: '}.get(lang,'Suggested mix: '))+', '.join(t['title'] for t in ts[:3])
        return {'reply':reply,'source':source,'tracks':ts}
    @app.get('/api/studio/weather')
    def weather(r:Request,city:str):
        from urllib.parse import urlencode
        u=current(r)
        with db() as c:
            if not enabled(c,u['id'],'weather'):raise HTTPException(403,'Enable weather requests first')
        city=city.strip()
        if not city or len(city)>100:raise HTTPException(400,'Enter a valid city')
        try:
            def get(url):return json.loads(urllib.request.urlopen(url,timeout=8).read())
            loc=get('https://geocoding-api.open-meteo.com/v1/search?'+urlencode({'name':city[:100],'count':1}));place=loc['results'][0];w=get('https://api.open-meteo.com/v1/forecast?'+urlencode({'latitude':place['latitude'],'longitude':place['longitude'],'current':'weather_code'}));code=w['current']['weather_code'];label='sunny' if code<=1 else 'cloudy' if code<=3 or code in (45,48) else 'rainy'
        except Exception:raise HTTPException(503,'Weather provider unavailable or city not found')
        return {'place':place['name'],'weather':label,'code':code}
    @app.get('/api/studio/recap')
    def recap(r:Request,year:int=dt.date.today().year):
        u=current(r)
        if not 1970<=year<=2100:raise HTTPException(400,'Invalid year')
        with db() as c:e=rows(c,'SELECT e.*,t.genre,t.artist,t.mood,t.title FROM events e JOIN tracks t ON t.id=e.tid WHERE uid=? ORDER BY ts',(u['id'],))
        groups={k:Counter() for k in ('day','week','month')};evolution=defaultdict(Counter);plays=[x for x in e if x['kind']=='play'];yearplays=[];seconds=0
        for x in e:
            d=dt.datetime.fromtimestamp(x['ts'],dt.timezone.utc);keys={'day':d.strftime('%Y-%m-%d'),'week':d.strftime('%G-W%V'),'month':d.strftime('%Y-%m')}
            if x['kind']=='listen':
                for k,v in keys.items():groups[k][v]+=x['seconds']
                if d.year==year:seconds+=x['seconds']
            if x['kind']=='play':
                evolution[keys['month']][x['genre']]+=1
                if d.year==year:yearplays.append(x)
        top=lambda xs,k:dict(Counter(x[k] for x in xs).most_common(10));g=top(plays,'genre');return {'year':year,'year_plays':len(yearplays),'year_minutes':round(seconds/60,1),'top_songs':top(yearplays,'title'),'top_artists':top(yearplays,'artist'),'profile':('Most-played genre: '+next(iter(g))) if g else 'Not enough listening data yet','period_seconds':groups,'evolution':evolution}
    @app.get('/api/studio/compatibility/{code}')
    def compatibility(r:Request,code:str):
        u=current(r)
        with db() as c:
            ids=[x['uid'] for x in rows(c,'SELECT uid FROM room_members WHERE code=?',(code,))]
            if u['id'] not in ids or not enabled(c,u['id'],'compatibility'):raise HTTPException(403,'Join room and opt in')
            def likes(uid):return {x['tid'] for x in rows(c,'SELECT l.tid FROM likes l JOIN tracks t ON t.id=l.tid WHERE l.uid=? AND t.owner IS NULL',(uid,))}
            own=likes(u['id']);out=[]
            for uid in ids:
                if uid==u['id'] or not enabled(c,uid,'compatibility'):continue
                other=likes(uid);union=own|other;name=c.execute('SELECT name FROM users WHERE id=?',(uid,)).fetchone()[0];out.append({'name':name,'score':round(100*len(own&other)/len(union)) if union else None,'shared_likes':len(own&other)})
            return out
    @app.get('/api/studio/model')
    def model(r:Request):
        u=current(r)
        with db() as c:
            # Temporal held-out next-track evaluation: only historical likes before split are not available, so use popularity baseline trained strictly on earlier plays.
            events=rows(c,"SELECT tid FROM events WHERE uid=? AND kind='play' ORDER BY ts,id",(u['id'],));n=len(events);split=int(n*.8);train=events[:split];test=events[split:];top=[t for t,_ in Counter(e['tid'] for e in train).most_common(5)];hits=sum(e['tid'] in top for e in test)
            logs=rows(c,'SELECT status,count(*) n FROM audit WHERE action=? GROUP BY status',('recommend',)) if u['role']=='admin' else []
            return {'method':'Temporal popularity baseline, not hybrid accuracy','train_plays':len(train),'held_out':len(test),'hit_at_5':hits/len(test) if train and test else None,'request_status':logs}
    @app.patch('/api/studio/admin/user/{uid}')
    def user_edit(r:Request,uid:int,p:dict):
        a=admin(r);role=p.get('role')
        if uid==a['id'] or role not in ('user','admin','moderator','artist'):raise HTTPException(400,'Cannot edit own role; invalid role')
        with db() as c:
            if not c.execute('UPDATE users SET role=? WHERE id=?',(role,uid)).rowcount:raise HTTPException(404,'User not found')
            c.execute('DELETE FROM sessions WHERE uid=?',(uid,))
        return {'ok':True}
    @app.patch('/api/studio/admin/track/{tid}')
    def track_edit(r:Request,tid:int,p:dict):
        admin(r);fields={k:str(v).strip()[:100] for k,v in p.items() if k in ('title','artist','genre','album','mood','language','activity') and str(v).strip()}
        if not fields:raise HTTPException(400,'No metadata provided')
        with db() as c:
            if not c.execute('UPDATE tracks SET '+','.join(k+'=?' for k in fields)+' WHERE id=? AND owner IS NULL',(*fields.values(),tid)).rowcount:raise HTTPException(404,'Public track not found')
        return {'ok':True}
    @app.patch('/api/studio/admin/feedback/{fid}')
    def resolve(r:Request,fid:int,p:dict):
        admin(r);status=p.get('status')
        if status not in ('open','resolved'):raise HTTPException(400,'Invalid status')
        with db() as c:
            if not c.execute('SELECT 1 FROM feedback WHERE id=?',(fid,)).fetchone():raise HTTPException(404,'Feedback not found')
            c.execute('INSERT OR REPLACE INTO resolved VALUES(?,?)',(fid,status))
        return {'ok':True}
    @app.get('/api/studio/admin/monitor')
    def monitor_stats(r:Request):
        admin(r)
        with db() as c:return {'requests':rows(c,'SELECT action,status,count(*) n FROM audit GROUP BY action,status'),'feedback':rows(c,'SELECT f.id,f.message,coalesce(r.status,\'open\') status FROM feedback f LEFT JOIN resolved r ON r.fid=f.id'),'index_count':c.execute('SELECT count(*) FROM audio_index').fetchone()[0]}

    @app.post('/api/studio/admin/publish')
    async def publish(
        r: Request, file: UploadFile = File(...), title: str = Form(...),
        artist: str = Form(...), genre: str = Form('Other'),
        language: str = Form('Instrumental'), rights: str = Form('no'),
        album: str = Form('Local releases'), mood: str = Form('relaxed'),
        activity: str = Form('relax'), bpm: float | None = Form(None),
    ):
        from app import managed
        return await managed['upload'](
            r, file, title, artist, album, language, genre, mood, activity,
            bpm, '', rights, public=True, legacy=True,
        )
