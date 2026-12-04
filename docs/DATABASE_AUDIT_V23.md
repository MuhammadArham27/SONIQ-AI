# Original v2.3 database audit

Raw sqlite3 connections in app.py db(); modules receive this helper. FK enforcement is enabled per connection. Existing schema is created at startup with raw SQLite DDL and incremental ALTERs. SQLAlchemy is used by the new tooling only; business logic is not portable.

## Exact schema (table, index, trigger definitions from fresh v2.3 startup)

### index: cat_hash
```sql
CREATE INDEX cat_hash ON tracks(sha256)
```

### index: cat_owner
```sql
CREATE INDEX cat_owner ON tracks(owner)
```

### index: cat_provider
```sql
CREATE INDEX cat_provider ON tracks(source,provider_id)
```

### index: cat_upload_time
```sql
CREATE INDEX cat_upload_time ON catalogue_uploads(uid,ts)
```

### index: portal_attempts_time
```sql
CREATE INDEX portal_attempts_time ON portal_attempts(key,ts)
```

### index: social_inbox
```sql
CREATE INDEX social_inbox ON social_shares(recipient,id)
```

### index: social_limits_time
```sql
CREATE INDEX social_limits_time ON social_limits(uid,kind,ts)
```

### table: artist_applications
```sql
CREATE TABLE artist_applications(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,name TEXT NOT NULL,description TEXT NOT NULL,status TEXT DEFAULT 'pending',ts REAL NOT NULL)
```

### table: artist_profiles
```sql
CREATE TABLE artist_profiles(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,name TEXT NOT NULL,verified_at REAL)
```

### table: audio_index
```sql
CREATE TABLE audio_index(tid INTEGER PRIMARY KEY REFERENCES tracks(id) ON DELETE CASCADE, stamp REAL, payload TEXT)
```

### table: audit
```sql
CREATE TABLE audit(id INTEGER PRIMARY KEY,ts REAL, action TEXT, status INTEGER)
```

### table: auth_attempts
```sql
CREATE TABLE auth_attempts(k TEXT,ts REAL)
```

### table: blocks
```sql
CREATE TABLE blocks(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,target INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(uid,target),CHECK(uid<>target))
```

### table: catalogue_audit
```sql
CREATE TABLE catalogue_audit(id INTEGER PRIMARY KEY, actor INTEGER NOT NULL, tid INTEGER NOT NULL, action TEXT NOT NULL, reason TEXT NOT NULL, ts REAL NOT NULL)
```

### table: catalogue_library
```sql
CREATE TABLE catalogue_library(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,PRIMARY KEY(uid,tid))
```

### table: catalogue_queue
```sql
CREATE TABLE catalogue_queue(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,pos INTEGER,PRIMARY KEY(uid,pos))
```

### table: catalogue_reports
```sql
CREATE TABLE catalogue_reports(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER,reason TEXT,status TEXT DEFAULT 'open',ts REAL)
```

### table: catalogue_sequence
```sql
CREATE TABLE catalogue_sequence(n INTEGER NOT NULL)
```

### table: catalogue_tombstone
```sql
CREATE TABLE catalogue_tombstone(tid INTEGER PRIMARY KEY, sha256 TEXT, source TEXT, provider_id TEXT, name_key TEXT)
```

### table: catalogue_trash
```sql
CREATE TABLE catalogue_trash(id INTEGER PRIMARY KEY, snapshot TEXT NOT NULL, reason TEXT NOT NULL, removed_at REAL NOT NULL)
```

### table: catalogue_uploads
```sql
CREATE TABLE catalogue_uploads(uid INTEGER REFERENCES users(id) ON DELETE CASCADE, ts REAL NOT NULL)
```

### table: collaborators
```sql
CREATE TABLE collaborators(pid INTEGER REFERENCES playlists(id) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,role TEXT CHECK(role IN ('viewer','editor')),PRIMARY KEY(pid,uid))
```

### table: deleted_totals
```sql
CREATE TABLE deleted_totals(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,kind TEXT,n INTEGER,seconds REAL,PRIMARY KEY(uid,kind))
```

### table: device_active
```sql
CREATE TABLE device_active(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,device_id TEXT NOT NULL)
```

### table: devices
```sql
CREATE TABLE devices(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,device_id TEXT,name TEXT,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,position REAL,playing INTEGER,last_seen REAL,PRIMARY KEY(uid,device_id))
```

### table: dismissed
```sql
CREATE TABLE dismissed(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,PRIMARY KEY(uid,tid))
```

### table: eq_settings
```sql
CREATE TABLE eq_settings(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,payload TEXT NOT NULL)
```

### table: events
```sql
CREATE TABLE events(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,kind TEXT,seconds REAL,ts REAL)
```

### table: feedback
```sql
CREATE TABLE feedback(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,message TEXT,ts REAL)
```

### table: follows
```sql
CREATE TABLE follows(uid INTEGER REFERENCES users(id) ON DELETE CASCADE, artist TEXT, since REAL, PRIMARY KEY(uid,artist))
```

### table: friend_invites
```sql
CREATE TABLE friend_invites(code TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,expires REAL,remaining INTEGER)
```

### table: friendships
```sql
CREATE TABLE friendships(id INTEGER PRIMARY KEY,lo INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,hi INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,requester INTEGER NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','accepted','declined')),ts REAL NOT NULL, UNIQUE(lo,hi),CHECK(lo<hi),CHECK(requester=lo OR requester=hi))
```

### table: invite_redemptions
```sql
CREATE TABLE invite_redemptions(code TEXT REFERENCES friend_invites(code) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(code,uid))
```

### table: jam_members
```sql
CREATE TABLE jam_members(jid INTEGER REFERENCES social_jams(id) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(jid,uid))
```

### table: jam_queue
```sql
CREATE TABLE jam_queue(id INTEGER PRIMARY KEY,jid INTEGER REFERENCES social_jams(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE)
```

### table: likes
```sql
CREATE TABLE likes(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,PRIMARY KEY(uid,tid))
```

### table: playlist_items
```sql
CREATE TABLE playlist_items(pid INTEGER REFERENCES playlists(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,PRIMARY KEY(pid,tid))
```

### table: playlists
```sql
CREATE TABLE playlists(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,name TEXT,share TEXT UNIQUE)
```

### table: portal_attempts
```sql
CREATE TABLE portal_attempts(key TEXT,ts REAL)
```

### table: portal_sessions
```sql
CREATE TABLE portal_sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,session_hash TEXT NOT NULL REFERENCES sessions(token) ON DELETE CASCADE,expires REAL NOT NULL)
```

### table: portal_signins
```sql
CREATE TABLE portal_signins(id INTEGER PRIMARY KEY,uid INTEGER,success INTEGER NOT NULL,ts REAL NOT NULL)
```

### table: provider_cache
```sql
CREATE TABLE provider_cache(source TEXT,provider_id TEXT,payload TEXT,expires REAL,PRIMARY KEY(source,provider_id))
```

### table: rec_log
```sql
CREATE TABLE rec_log(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,ts REAL, tids TEXT)
```

### table: recovery
```sql
CREATE TABLE recovery(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, digest TEXT)
```

### table: releases
```sql
CREATE TABLE releases(tid INTEGER PRIMARY KEY REFERENCES tracks(id) ON DELETE CASCADE, added REAL)
```

### table: resolved
```sql
CREATE TABLE resolved(fid INTEGER PRIMARY KEY REFERENCES feedback(id) ON DELETE CASCADE, status TEXT)
```

### table: room_members
```sql
CREATE TABLE room_members(code TEXT REFERENCES rooms(code) ON DELETE CASCADE,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,PRIMARY KEY(code,uid))
```

### table: rooms
```sql
CREATE TABLE rooms(code TEXT PRIMARY KEY,host INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,position REAL DEFAULT 0,playing INTEGER DEFAULT 0,updated REAL)
```

### table: sessions
```sql
CREATE TABLE sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id) ON DELETE CASCADE,expires REAL)
```

### table: settings
```sql
CREATE TABLE settings(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, payload TEXT)
```

### table: social_activity
```sql
CREATE TABLE social_activity(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,tid INTEGER NOT NULL REFERENCES tracks(id) ON DELETE CASCADE,ts REAL NOT NULL)
```

### table: social_jams
```sql
CREATE TABLE social_jams(id INTEGER PRIMARY KEY,host INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,position REAL DEFAULT 0,playing INTEGER DEFAULT 0,updated REAL)
```

### table: social_limits
```sql
CREATE TABLE social_limits(uid INTEGER REFERENCES users(id) ON DELETE CASCADE,kind TEXT,ts REAL)
```

### table: social_profiles
```sql
CREATE TABLE social_profiles(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,handle TEXT NOT NULL UNIQUE COLLATE NOCASE,visibility TEXT DEFAULT 'friends',activity INTEGER DEFAULT 0,private_session INTEGER DEFAULT 0,requests TEXT DEFAULT 'everyone',shares INTEGER DEFAULT 1,compatibility INTEGER DEFAULT 0)
```

### table: social_reports
```sql
CREATE TABLE social_reports(id INTEGER PRIMARY KEY,reporter INTEGER REFERENCES users(id) ON DELETE CASCADE,target INTEGER REFERENCES users(id) ON DELETE CASCADE,reason TEXT,ts REAL,status TEXT DEFAULT 'open')
```

### table: social_shares
```sql
CREATE TABLE social_shares(id INTEGER PRIMARY KEY,sender INTEGER REFERENCES users(id) ON DELETE CASCADE,recipient INTEGER REFERENCES users(id) ON DELETE CASCADE,tid INTEGER REFERENCES tracks(id) ON DELETE SET NULL,message TEXT NOT NULL,ts REAL NOT NULL,read_at REAL)
```

### table: timed_lyrics
```sql
CREATE TABLE timed_lyrics(tid INTEGER PRIMARY KEY REFERENCES tracks(id) ON DELETE CASCADE,lrc TEXT NOT NULL,declared_by INTEGER REFERENCES users(id) ON DELETE CASCADE,declared_at REAL NOT NULL)
```

### table: tracks
```sql
CREATE TABLE tracks(id INTEGER PRIMARY KEY,title TEXT,artist TEXT,genre TEXT,language TEXT,mood TEXT,activity TEXT,bpm REAL,energy REAL,path TEXT,owner INTEGER REFERENCES users(id) ON DELETE CASCADE,album TEXT DEFAULT 'Original demos',lyrics TEXT DEFAULT '', created_by INTEGER, source TEXT DEFAULT 'local', licence TEXT DEFAULT '', source_url TEXT DEFAULT '', rights_declaration_at REAL, sha256 TEXT, cover TEXT, media_type TEXT, size INTEGER DEFAULT 0, duration REAL, bpm_estimated INTEGER DEFAULT 0, visibility TEXT DEFAULT 'private', moderation_reason TEXT DEFAULT '', provider_id TEXT, isrc TEXT, preview_url TEXT, artwork_url TEXT, name_key TEXT)
```

### table: users
```sql
CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,name TEXT,pw TEXT,role TEXT DEFAULT 'user',prefs TEXT DEFAULT '{}')
```

### trigger: cat_audit_delete
```sql
CREATE TRIGGER cat_audit_delete BEFORE DELETE ON catalogue_audit BEGIN SELECT RAISE(ABORT,'append-only audit'); END
```

### trigger: cat_audit_update
```sql
CREATE TRIGGER cat_audit_update BEFORE UPDATE ON catalogue_audit BEGIN SELECT RAISE(ABORT,'append-only audit'); END
```

### trigger: device_track_delete
```sql
CREATE TRIGGER device_track_delete BEFORE DELETE ON tracks BEGIN UPDATE devices SET position=0,playing=0 WHERE tid=old.id; END
```

### trigger: social_activity_play
```sql
CREATE TRIGGER social_activity_play AFTER INSERT ON events WHEN new.kind='play' AND EXISTS(SELECT 1 FROM social_profiles WHERE uid=new.uid AND activity=1 AND private_session=0) AND EXISTS(SELECT 1 FROM tracks WHERE id=new.tid AND owner IS NULL) BEGIN INSERT OR REPLACE INTO social_activity VALUES(new.uid,new.tid,new.ts); END
```

### trigger: social_track_delete
```sql
CREATE TRIGGER social_track_delete BEFORE DELETE ON tracks BEGIN UPDATE social_jams SET playing=0,position=0 WHERE tid=old.id; END
```

### trigger: social_user
```sql
CREATE TRIGGER social_user AFTER INSERT ON users BEGIN INSERT INTO social_profiles(uid,handle) VALUES(new.id,'listener-'||new.id); END
```

### trigger: track_release
```sql
CREATE TRIGGER track_release AFTER INSERT ON tracks BEGIN INSERT OR IGNORE INTO releases VALUES(new.id,CAST(strftime('%s','now') AS REAL)+CAST(substr(strftime('%f','now'),4) AS REAL)/1000.0); END
```

## Portability findings

### app.py
- `PRAGMA`: 2 textual occurrences
- `INSERT OR IGNORE`: 6 textual occurrences
- `BEGIN IMMEDIATE`: 7 textual occurrences
- `lastrowid`: 2 textual occurrences
- `sqlite_master`: 1 textual occurrences
- `strftime`: 2 textual occurrences
- `CREATE TRIGGER`: 1 textual occurrences
- `rowid`: 2 textual occurrences

### advanced.py
- `INSERT OR IGNORE`: 1 textual occurrences
- `INSERT OR REPLACE`: 4 textual occurrences
- `BEGIN IMMEDIATE`: 2 textual occurrences
- `strftime`: 3 textual occurrences

### catalogue.py
- `PRAGMA`: 1 textual occurrences
- `INSERT OR IGNORE`: 1 textual occurrences
- `INSERT OR REPLACE`: 3 textual occurrences
- `BEGIN IMMEDIATE`: 13 textual occurrences
- `CREATE TRIGGER`: 2 textual occurrences

### social.py
- `INSERT OR IGNORE`: 4 textual occurrences
- `INSERT OR REPLACE`: 2 textual occurrences
- `BEGIN IMMEDIATE`: 14 textual occurrences
- `lastrowid`: 2 textual occurrences
- `CREATE TRIGGER`: 3 textual occurrences
- `rowid`: 2 textual occurrences

### portals.py
- `BEGIN IMMEDIATE`: 1 textual occurrences

### expansion.py
- `INSERT OR REPLACE`: 4 textual occurrences
- `BEGIN IMMEDIATE`: 5 textual occurrences
- `CREATE TRIGGER`: 1 textual occurrences

Existing theme: static/style.css, redesign.css, catalogue.css and portal.css; studio.js applies accent variable; body.light is current theme selector. Track mood tags are stored in tracks.mood and used by recommend(); user preferences JSON stores mood. Existing schema includes JSON serialized in TEXT and epoch seconds in REAL. Legacy tables lack uniform PKs, NOT NULL and FK indexes. Migration and normalized portable models require further work.