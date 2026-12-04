"""Friendship and sharing APIs. All access is checked in the same transaction as writes."""
import re, time, secrets, hashlib, json
from fastapi import Request, HTTPException, Query
from pydantic import BaseModel, Field

def error(status,code,message):
    raise HTTPException(status,{'error':{'code':code,'message':message}})
class Target(BaseModel): user_id:int=Field(gt=0)
class Share(BaseModel): track_id:int=Field(gt=0); recipients:list[int]=Field(min_length=1,max_length=20); message:str=Field(default='',max_length=500)
class Privacy(BaseModel): visibility:str='friends'; activity:bool=False; private_session:bool=False; requests:str='everyone'; shares:bool=True; compatibility:bool=False
class Invite(BaseModel): hours:int=Field(default=24,ge=1,le=168); uses:int=Field(default=1,ge=1,le=20)
class Report(BaseModel): user_id:int=Field(gt=0); reason:str=Field(min_length=3,max_length=500)
class Collaborator(Target): role:str='viewer'
class Blend(BaseModel): friends:list[int]=Field(min_length=1,max_length=5)
class JamQueue(BaseModel): track_id:int=Field(gt=0)
class JamState(BaseModel): track_id:int=Field(gt=0); position:float=Field(ge=0,le=86400); playing:bool

def install(app,db,current,admin,recommend):
    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS social_profiles(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,handle TEXT NOT NULL UNIQUE COLLATE NOCASE,visibility TEXT DEFAULT 'friends',activity INTEGER DEFAULT 0,private_session INTEGER DEFAULT 0,requests TEXT DEFAULT 'everyone',shares INTEGER DEFAULT 1,compatibility INTEGER DEFAULT 0);
        INSERT OR IGNORE INTO social_profiles(uid,handle) SELECT id,'listener-'||id FROM users;
        CREATE TRIGGER IF NOT EXISTS social_user AFTER INSERT ON users BEGIN INSERT INTO social_profiles(uid,handle) VALUES(new.id,'listener-'||new.id); END;
        CREATE TABLE IF NOT EXISTS friendships(id INTEGER PRIMARY KEY,lo INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,hi INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,requester INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','accepted','declined')),ts REAL NOT NULL, UNIQUE(lo,hi),CHECK(lo<hi),CHECK(requester=lo OR requester=hi));
        CREATE TABLE IF NOT EXISTS blocks(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,target INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(uid,target),CHECK(uid<>target));
        CREATE TABLE IF NOT EXISTS social_activity(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,tid INTEGER NOT NULL REFERENCES tracks(id) ON DELETE CASCADE,ts REAL NOT NULL);
        CREATE TRIGGER IF NOT EXISTS social_activity_play AFTER INSERT ON events WHEN new.kind='play' AND EXISTS(SELECT 1 FROM social_profiles WHERE uid=new.uid AND activity=1 AND private_session=0) AND EXISTS(SELECT 1 FROM tracks WHERE id=new.tid AND owner IS NULL) BEGIN INSERT OR REPLACE INTO social_activity VALUES(new.uid,new.tid,new.ts); END;
        CREATE TABLE IF NOT EXISTS social_shares(id INTEGER PRIMARY KEY,sender INTEGER REFERENCES users(id) ON DELETE CASCADE,recipient INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,message TEXT NOT NULL,ts REAL NOT NULL,read_at REAL);
        CREATE INDEX IF NOT EXISTS social_inbox ON social_shares(recipient,id);
        CREATE TABLE IF NOT EXISTS friend_invites(code TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,expires REAL,remaining INTEGER);
        CREATE TABLE IF NOT EXISTS invite_redemptions(code TEXT REFERENCES friend_invites(code) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(code,uid));
        CREATE TABLE IF NOT EXISTS social_reports(id INTEGER PRIMARY KEY,reporter INTEGER REFERENCES users(id) ON DELETE CASCADE,target INTEGER REFERENCES users(id) ON DELETE CASCADE,reason TEXT,ts REAL,status TEXT DEFAULT 'open');
        CREATE TABLE IF NOT EXISTS social_limits(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,kind TEXT,ts REAL);
        CREATE INDEX IF NOT EXISTS social_limits_time ON social_limits(uid,kind,ts);
        CREATE TABLE IF NOT EXISTS collaborators(pid INTEGER REFERENCES playlists(id) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,role TEXT CHECK(role IN ('viewer','editor')),PRIMARY KEY(pid,uid));
        CREATE TABLE IF NOT EXISTS social_jams(id INTEGER PRIMARY KEY,host INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,position REAL DEFAULT 0,playing INTEGER DEFAULT 0,updated REAL);
        CREATE TABLE IF NOT EXISTS jam_members(jid INTEGER REFERENCES social_jams(id) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(jid,uid));
        CREATE TABLE IF NOT EXISTS jam_queue(id INTEGER PRIMARY KEY,jid INTEGER REFERENCES social_jams(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE);
        CREATE TRIGGER IF NOT EXISTS social_track_delete BEFORE DELETE ON tracks BEGIN UPDATE social_jams SET playing=0,position=0 WHERE tid=old.id; END;
        ''')
    def pair(a,b):return (min(a,b),max(a,b))
    def blocked(c,a,b):return c.execute('SELECT 1 FROM blocks WHERE (uid=? AND target=?) OR (uid=? AND target=?)',(a,b,b,a)).fetchone() is not None
    def friend(c,a,b):return not blocked(c,a,b) and c.execute("SELECT 1 FROM friendships WHERE lo=? AND hi=? AND status='accepted'",pair(a,b)).fetchone() is not None
    def profile(c,b):return c.execute('SELECT uid,handle,visibility,activity,private_session,requests,shares,compatibility FROM social_profiles WHERE uid=?',(b,)).fetchone()
    def public(c,b):
        x=c.execute('SELECT u.id,p.handle AS name,p.handle FROM users u JOIN social_profiles p ON p.uid=u.id WHERE u.id=?',(b,)).fetchone()
        return dict(x) if x else None
    def target(c,a,b):
        if not profile(c,b) or blocked(c,a,b):error(404,'not_found','Listener not found')
    def friends(c,a):return [x[0] for x in c.execute("SELECT CASE WHEN lo=? THEN hi ELSE lo END FROM friendships WHERE (lo=? OR hi=?) AND status='accepted'",(a,a,a)) if not blocked(c,a,x[0])]
    def limit(c,a,k,n):
        now=time.time();c.execute('DELETE FROM social_limits WHERE ts<?',(now-3600,))
        if c.execute('SELECT count(*) FROM social_limits WHERE uid=? AND kind=?',(a,k)).fetchone()[0]>=n:error(429,'rate_limit','Try again later')
        c.execute('INSERT INTO social_limits VALUES(?,?,?)',(a,k,now))
    def request_friend(c,a,b):
        if a==b:error(400,'self_request','Choose another listener')
        target(c,a,b);p=profile(c,b)
        if p['requests']=='nobody' or (p['requests']=='mutual' and not set(friends(c,a))&set(friends(c,b))):error(404,'not_found','Listener unavailable')
        old=c.execute('SELECT * FROM friendships WHERE lo=? AND hi=?',pair(a,b)).fetchone()
        if old and old['status']!='declined':error(409,'duplicate','Request already exists')
        if c.execute("SELECT count(*) FROM friendships WHERE requester=? AND status='pending'",(a,)).fetchone()[0]>=30:error(429,'pending_limit','Too many pending requests')
        limit(c,a,'request',30)
        c.execute('DELETE FROM friendships WHERE lo=? AND hi=?',pair(a,b));return c.execute('INSERT INTO friendships(lo,hi,requester,status,ts) VALUES(?,?,?,\'pending\',?)',(*pair(a,b),a,time.time())).lastrowid
    def disconnect(c,a,b):
        c.execute('DELETE FROM friendships WHERE lo=? AND hi=?',pair(a,b))
        c.execute('DELETE FROM social_shares WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)',(a,b,b,a))
        for x,y in [(a,b),(b,a)]:
            c.execute('DELETE FROM collaborators WHERE uid=? AND pid IN (SELECT id FROM playlists WHERE uid=?)',(x,y));c.execute('DELETE FROM jam_members WHERE uid=? AND jid IN (SELECT id FROM social_jams WHERE host=?)',(x,y));c.execute('DELETE FROM jam_queue WHERE uid=? AND jid IN (SELECT id FROM social_jams WHERE host=?)',(x,y))
    @app.get('/api/friends/settings')
    def settings(r:Request):
        a=current(r)['id']
        with db() as c:return dict(profile(c,a))
    @app.put('/api/friends/settings')
    def set_settings(r:Request,p:Privacy):
        a=current(r)['id']
        if p.visibility not in ('everyone','friends','private') or p.requests not in ('everyone','mutual','nobody'):error(422,'invalid_setting','Invalid privacy preference')
        with db() as c:
            c.execute('UPDATE social_profiles SET visibility=?,activity=?,private_session=?,requests=?,shares=?,compatibility=? WHERE uid=?',(p.visibility,p.activity,p.private_session,p.requests,p.shares,p.compatibility,a))
            if not p.activity or p.private_session:c.execute('DELETE FROM social_activity WHERE uid=?',(a,))
        return {'ok':True}
    @app.get('/api/users/search')
    def search(r:Request,q:str=Query(min_length=1,max_length=40),after:int=0):
        a=current(r)['id'];q=q.lstrip('@').lower()
        with db() as c:return [public(c,x[0]) for x in c.execute('SELECT uid FROM social_profiles WHERE instr(lower(handle),?)>0 AND uid>? AND uid<>? AND visibility<>\'private\' ORDER BY uid LIMIT 100',(q,max(0,after),a)) if not blocked(c,a,x[0])][:30]
    @app.get('/api/users/{handle}')
    def get_profile(r:Request,handle:str):
        a=current(r)['id']
        with db() as c:
            p=c.execute('SELECT * FROM social_profiles WHERE handle=? COLLATE NOCASE',(handle.lstrip('@'),)).fetchone()
            if not p:error(404,'not_found','Listener not found')
            b=p['uid'];target(c,a,b)
            if a!=b and (p['visibility']=='private' or (p['visibility']=='friends' and not friend(c,a,b))):error(404,'not_found','Listener not found')
            return public(c,b)|{'mutual_friends':len(set(friends(c,a))&set(friends(c,b)))}
    @app.post('/api/friends/requests')
    def send(r:Request,p:Target):
        a=current(r)['id']
        with db() as c:c.execute('BEGIN IMMEDIATE');return {'id':request_friend(c,a,p.user_id)}
    @app.post('/api/friends/requests/{rid}/{action}')
    def decide(r:Request,rid:int,action:str):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE');f=c.execute("SELECT * FROM friendships WHERE id=? AND status='pending' AND (lo=? OR hi=?)",(rid,a,a)).fetchone()
            if not f:error(404,'not_found','Request not found')
            b=f['hi'] if f['lo']==a else f['lo'];target(c,a,b)
            if action=='cancel' and f['requester']==a:c.execute('DELETE FROM friendships WHERE id=?',(rid,))
            elif action in ('accept','decline') and f['requester']!=a:c.execute('UPDATE friendships SET status=? WHERE id=?',('accepted' if action=='accept' else 'declined',rid))
            else:error(403,'forbidden','Action not allowed')
        return {'ok':True}
    @app.get('/api/friends')
    def list_friends(r:Request):
        a=current(r)['id']
        with db() as c:
            pending=[]
            for f in c.execute("SELECT * FROM friendships WHERE (lo=? OR hi=?) AND status='pending'",(a,a)):
                b=f['hi'] if f['lo']==a else f['lo'];pending.append(public(c,b)|{'request_id':f['id'],'incoming':f['requester']!=a})
            suggestions=set().union(*(set(friends(c,b)) for b in friends(c,a))) - set(friends(c,a)) - {a}
            return {'friends':[public(c,b) for b in friends(c,a)],'requests':pending,'blocked':[public(c,x[0]) for x in c.execute('SELECT target FROM blocks WHERE uid=?',(a,))],'suggestions':[public(c,b) for b in sorted(suggestions) if not blocked(c,a,b) and profile(c,b)['visibility']!='private'][:30]}
    @app.delete('/api/friends/{b}')
    def remove(r:Request,b:int):
        a=current(r)['id']
        with db() as c:c.execute('BEGIN IMMEDIATE');disconnect(c,a,b)
        return {'ok':True}
    @app.post('/api/blocks/{b}')
    def block(r:Request,b:int):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if a==b or not profile(c,b):error(404,'not_found','Listener not found')
            disconnect(c,a,b);c.execute('INSERT OR IGNORE INTO blocks VALUES(?,?)',(a,b))
            shared=[x[0] for x in c.execute('SELECT a.jid FROM jam_members a JOIN jam_members b ON a.jid=b.jid WHERE a.uid=? AND b.uid=?',(a,b))]
            for j in shared:
                c.execute('DELETE FROM jam_queue WHERE jid=? AND uid=?',(j,a));c.execute('DELETE FROM jam_members WHERE jid=? AND uid=?',(j,a))
        return {'ok':True}
    @app.delete('/api/blocks/{b}')
    def unblock(r:Request,b:int):
        a=current(r)['id']
        with db() as c:c.execute('DELETE FROM blocks WHERE uid=? AND target=?',(a,b))
        return {'ok':True}
    @app.get('/api/friends/activity')
    def activity(r:Request):
        a=current(r)['id'];out=[]
        with db() as c:
            for b in friends(c,a):
                p=profile(c,b)
                if p['activity'] and not p['private_session']:
                    e=c.execute("SELECT t.id track_id,t.title,t.artist,e.ts FROM social_activity e JOIN tracks t ON t.id=e.tid WHERE e.uid=? AND t.owner IS NULL AND e.ts>? ORDER BY e.ts DESC LIMIT 1",(b,time.time()-86400)).fetchone()
                    if e:out.append(public(c,b)|dict(e))
        return sorted(out,key=lambda x:-x['ts'])
    @app.post('/api/shares')
    def share(r:Request,p:Share):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM tracks WHERE id=? AND owner IS NULL',(p.track_id,)).fetchone():error(404,'not_found','Public track not found')
            for b in set(p.recipients):
                if not friend(c,a,b) or not profile(c,b)['shares']:error(404,'not_found','Recipient unavailable')
            limit(c,a,'share',60)
            for b in set(p.recipients):c.execute('INSERT INTO social_shares(sender,recipient,tid,message,ts) VALUES(?,?,?,?,?)',(a,b,p.track_id,p.message,time.time()))
        return {'sent':len(set(p.recipients))}
    @app.get('/api/shares/inbox')
    def inbox(r:Request,after:int=0):
        a=current(r)['id']
        with db() as c:return [dict(x) for x in c.execute('SELECT s.id,p.handle sender,s.tid track_id,t.title,t.artist,s.message,s.ts,s.read_at FROM social_shares s JOIN social_profiles p ON p.uid=s.sender LEFT JOIN tracks t ON t.id=s.tid WHERE s.recipient=? AND s.id>? ORDER BY s.id LIMIT 50',(a,max(0,after)))]
    @app.post('/api/shares/{sid}/read')
    def read(r:Request,sid:int):
        a=current(r)['id']
        with db() as c:
            if not c.execute('UPDATE social_shares SET read_at=coalesce(read_at,?) WHERE id=? AND recipient=?',(time.time(),sid,a)).rowcount:error(404,'not_found','Share not found')
        return {'ok':True}
    @app.post('/api/invites')
    def invite(r:Request,p:Invite):
        a=current(r)['id'];code=secrets.token_urlsafe(24)
        with db() as c:c.execute('BEGIN IMMEDIATE');limit(c,a,'invite',10);c.execute('INSERT INTO friend_invites VALUES(?,?,?,?)',(hashlib.sha256(code.encode()).hexdigest(),a,time.time()+p.hours*3600,p.uses))
        return {'code':code,'expires_in':p.hours*3600}
    @app.post('/api/invites/{code}/redeem')
    def redeem(r:Request,code:str):
        a=current(r)['id'];h=hashlib.sha256(code.encode()).hexdigest()
        with db() as c:
            c.execute('BEGIN IMMEDIATE');i=c.execute('SELECT * FROM friend_invites WHERE code=? AND expires>? AND remaining>0',(h,time.time())).fetchone()
            if not i or c.execute('SELECT 1 FROM invite_redemptions WHERE code=? AND uid=?',(h,a)).fetchone():error(404,'not_found','Invite unavailable')
            rid=request_friend(c,a,i['uid']);c.execute('UPDATE friend_invites SET remaining=remaining-1 WHERE code=?',(h,));c.execute('INSERT INTO invite_redemptions VALUES(?,?)',(h,a))
        return {'id':rid}
    @app.get('/api/friends/{b}/compatibility')
    def compatibility(r:Request,b:int):
        a=current(r)['id']
        with db() as c:
            if not friend(c,a,b) or not profile(c,a)['compatibility'] or not profile(c,b)['compatibility']:error(404,'not_found','Compatibility unavailable')
            def likes(u):return {x[0] for x in c.execute('SELECT l.tid FROM likes l JOIN tracks t ON t.id=l.tid WHERE l.uid=? AND t.owner IS NULL',(u,))}
            x,y=likes(a),likes(b);return {'score':round(100*len(x&y)/len(x|y),1) if x|y else None,'method':'Jaccard overlap of public liked tracks'}
    @app.post('/api/reports/user')
    def report(r:Request,p:Report):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE');target(c,a,p.user_id);limit(c,a,'report',10);c.execute('INSERT INTO social_reports(reporter,target,reason,ts) VALUES(?,?,?,?)',(a,p.user_id,p.reason,time.time()))
        return {'ok':True}
    def mod(r):
        u=current(r)
        if u['role'] not in ('admin','moderator'):error(403,'forbidden','Moderator required')
        return u
    @app.get('/api/admin/social-reports')
    def reports(r:Request):
        mod(r)
        with db() as c:return [dict(x) for x in c.execute('SELECT * FROM social_reports ORDER BY id DESC LIMIT 100')]
    @app.post('/api/admin/social-reports/{rid}/resolve')
    def resolve(r:Request,rid:int):
        mod(r)
        with db() as c:
            if not c.execute("UPDATE social_reports SET status='resolved' WHERE id=?",(rid,)).rowcount:error(404,'not_found','Report not found')
        return {'ok':True}
    @app.get('/api/friends/export')
    def export(r:Request):
        a=current(r)['id']
        return {'connections':list_friends(r),'inbox':inbox(r),'settings':settings(r)}
    @app.post('/api/playlists/{pid}/collaborators')
    def collab(r:Request,pid:int,p:Collaborator):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute('SELECT 1 FROM playlists WHERE id=? AND uid=?',(pid,a)).fetchone() or not friend(c,a,p.user_id):error(404,'not_found','Playlist or friend unavailable')
            if p.role not in ('editor','viewer'):error(422,'invalid_role','Invalid role')
            c.execute('INSERT OR REPLACE INTO collaborators VALUES(?,?,?)',(pid,p.user_id,p.role))
        return {'ok':True}
    @app.get('/api/friends/collaborations')
    def collaborations(r:Request):
        a=current(r)['id']
        with db() as c:return [dict(x) for x in c.execute('SELECT p.id,p.name,c.role FROM collaborators c JOIN playlists p ON p.id=c.pid WHERE c.uid=?',(a,))]
    @app.get('/api/friends/collaborations/{pid}')
    def collaboration(r:Request,pid:int):
        a=current(r)['id']
        with db() as c:
            p=c.execute('SELECT p.*,c.role FROM playlists p JOIN collaborators c ON p.id=c.pid WHERE p.id=? AND c.uid=?',(pid,a)).fetchone()
            if not p or not friend(c,a,p['uid']):error(404,'not_found','Playlist not found')
            return {'id':pid,'name':p['name'],'role':p['role'],'tracks':[dict(x) for x in c.execute('SELECT t.id,t.title,t.artist FROM playlist_items i JOIN tracks t ON t.id=i.tid WHERE i.pid=? AND t.owner IS NULL',(pid,))]}
    @app.post('/api/friends/collaborations/{pid}/tracks')
    def add_collab(r:Request,pid:int,p:JamQueue):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE');x=c.execute('SELECT p.uid,c.role FROM collaborators c JOIN playlists p ON p.id=c.pid WHERE c.pid=? AND c.uid=?',(pid,a)).fetchone()
            if not x or x['role']!='editor' or not friend(c,a,x['uid']):error(404,'not_found','Editable playlist unavailable')
            if not c.execute('SELECT 1 FROM tracks WHERE id=? AND owner IS NULL',(p.track_id,)).fetchone():error(404,'not_found','Public track unavailable')
            c.execute('INSERT OR IGNORE INTO playlist_items VALUES(?,?)',(pid,p.track_id))
        return {'ok':True}
    @app.post('/api/blends')
    def blend(r:Request,p:Blend):
        a=current(r)['id']
        with db() as c:
            if any(not friend(c,a,b) or not profile(c,b)['compatibility'] for b in p.friends) or not profile(c,a)['compatibility']:error(404,'not_found','Opted-in friends required')
            return {'tracks':recommend(c,a,member_ids=[a,*set(p.friends)])[:20],'method':'Hybrid group mix; generated on request'}
    def member(c,j,a):
        x=c.execute('SELECT j.* FROM social_jams j JOIN jam_members m ON j.id=m.jid WHERE j.id=? AND m.uid=?',(j,a)).fetchone()
        if not x or (a!=x['host'] and not friend(c,a,x['host'])):error(404,'not_found','Jam unavailable')
        if any(blocked(c,a,b[0]) for b in c.execute('SELECT uid FROM jam_members WHERE jid=?',(j,))):error(404,'not_found','Jam unavailable')
        return x
    @app.post('/api/jams')
    def jam(r:Request):
        a=current(r)['id']
        with db() as c:
            j=c.execute('INSERT INTO social_jams(host,updated) VALUES(?,?)',(a,time.time())).lastrowid;c.execute('INSERT INTO jam_members VALUES(?,?)',(j,a))
        return {'id':j}
    @app.post('/api/jams/{j}/join')
    def join(r:Request,j:int):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE');x=c.execute('SELECT host FROM social_jams WHERE id=?',(j,)).fetchone()
            if not x or (a!=x['host'] and not friend(c,a,x['host'])):error(404,'not_found','Jam unavailable')
            if any(blocked(c,a,b[0]) for b in c.execute('SELECT uid FROM jam_members WHERE jid=?',(j,))):error(404,'not_found','Jam unavailable')
            c.execute('INSERT OR IGNORE INTO jam_members VALUES(?,?)',(j,a))
        return {'ok':True}
    @app.get('/api/jams/{j}')
    def jam_info(r:Request,j:int):
        a=current(r)['id']
        with db() as c:
            x=member(c,j,a);return dict(x)|{'members':[public(c,b[0]) for b in c.execute('SELECT uid FROM jam_members WHERE jid=?',(j,)) if not blocked(c,a,b[0])],'queue':[dict(b) for b in c.execute('SELECT q.id,t.id track_id,t.title,t.artist FROM jam_queue q JOIN tracks t ON t.id=q.tid WHERE q.jid=? ORDER BY q.id',(j,))],'sync':'Approximate polling state'}
    @app.post('/api/jams/{j}/queue')
    def jam_add(r:Request,j:int,p:JamQueue):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE');member(c,j,a)
            if not c.execute('SELECT 1 FROM tracks WHERE id=? AND owner IS NULL',(p.track_id,)).fetchone():error(404,'not_found','Public track not found')
            c.execute('INSERT INTO jam_queue(jid,tid,uid) VALUES(?,?,?)',(j,p.track_id,a))
        return {'ok':True}
    @app.put('/api/jams/{j}')
    def jam_state(r:Request,j:int,p:JamState):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE');x=member(c,j,a)
            if x['host']!=a:error(403,'forbidden','Host only')
            if not c.execute('SELECT 1 FROM tracks WHERE id=? AND owner IS NULL',(p.track_id,)).fetchone():error(404,'not_found','Public track not found')
            c.execute('UPDATE social_jams SET tid=?,position=?,playing=?,updated=? WHERE id=?',(p.track_id,p.position,p.playing,time.time(),j))
        return {'ok':True}
    @app.post('/api/jams/{j}/leave')
    def leave(r:Request,j:int):
        a=current(r)['id']
        with db() as c:
            c.execute('BEGIN IMMEDIATE');x=member(c,j,a)
            if x['host']==a:c.execute('DELETE FROM social_jams WHERE id=?',(j,))
            else:c.execute('DELETE FROM jam_members WHERE jid=? AND uid=?',(j,a))
        return {'ok':True}
