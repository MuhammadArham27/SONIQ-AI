# Database dictionary and relations (SQLite v2.4)

Generated from a fresh database. SQL below is the actual DDL, not a proposed PostgreSQL schema. See DATABASE_AUDIT_V23.md for the original v2.3 schema.

```mermaid
erDiagram
  artist_applications {
    INTEGER uid PK
    TEXT name
    TEXT description
    TEXT status
    REAL ts
  }
  artist_profiles {
    INTEGER uid PK
    TEXT name
    REAL verified_at
  }
  audio_index {
    INTEGER tid PK
    REAL stamp
    TEXT payload
  }
  audit {
    INTEGER id PK
    REAL ts
    TEXT action
    INTEGER status
  }
  auth_attempts {
    TEXT k
    REAL ts
  }
  blocks {
    INTEGER uid PK
    INTEGER target PK
  }
  catalogue_audit {
    INTEGER id PK
    INTEGER actor
    INTEGER tid
    TEXT action
    TEXT reason
    REAL ts
  }
  catalogue_library {
    INTEGER uid PK
    INTEGER tid PK
  }
  catalogue_queue {
    INTEGER uid PK
    INTEGER tid FK
    INTEGER pos PK
  }
  catalogue_reports {
    INTEGER id PK
    INTEGER uid FK
    INTEGER tid
    TEXT reason
    TEXT status
    REAL ts
  }
  catalogue_sequence {
    INTEGER n
  }
  catalogue_tombstone {
    INTEGER tid PK
    TEXT sha256
    TEXT source
    TEXT provider_id
    TEXT name_key
  }
  catalogue_trash {
    INTEGER id PK
    TEXT snapshot
    TEXT reason
    REAL removed_at
  }
  catalogue_uploads {
    INTEGER uid FK
    REAL ts
  }
  collaborators {
    INTEGER pid PK
    INTEGER uid PK
    TEXT role
  }
  deleted_totals {
    INTEGER uid PK
    TEXT kind PK
    INTEGER n
    REAL seconds
  }
  device_active {
    INTEGER uid PK
    TEXT device_id
  }
  devices {
    INTEGER uid PK
    TEXT device_id PK
    TEXT name
    INTEGER tid FK
    REAL position
    INTEGER playing
    REAL last_seen
  }
  dismissed {
    INTEGER uid PK
    INTEGER tid PK
  }
  eq_settings {
    INTEGER uid PK
    TEXT payload
  }
  events {
    INTEGER id PK
    INTEGER uid FK
    INTEGER tid FK
    TEXT kind
    REAL seconds
    REAL ts
  }
  feedback {
    INTEGER id PK
    INTEGER uid FK
    TEXT message
    REAL ts
  }
  follows {
    INTEGER uid PK
    TEXT artist PK
    REAL since
  }
  friend_invites {
    TEXT code PK
    INTEGER uid FK
    REAL expires
    INTEGER remaining
  }
  friendships {
    INTEGER id PK
    INTEGER lo FK
    INTEGER hi FK
    INTEGER requester
    TEXT status
    REAL ts
  }
  invite_redemptions {
    TEXT code PK
    INTEGER uid PK
  }
  jam_members {
    INTEGER jid PK
    INTEGER uid PK
  }
  jam_queue {
    INTEGER id PK
    INTEGER jid FK
    INTEGER tid FK
    INTEGER uid FK
  }
  likes {
    INTEGER uid PK
    INTEGER tid PK
  }
  mood_catalog {
    TEXT name PK
    TEXT tokens
  }
  mood_events {
    INTEGER id PK
    INTEGER uid FK
    TEXT mood FK
    TEXT source
    REAL created_at
  }
  playlist_items {
    INTEGER pid PK
    INTEGER tid PK
  }
  playlists {
    INTEGER id PK
    INTEGER uid FK
    TEXT name
    TEXT share
  }
  portal_attempts {
    TEXT key
    REAL ts
  }
  portal_sessions {
    TEXT token PK
    INTEGER uid FK
    TEXT session_hash FK
    REAL expires
  }
  portal_signins {
    INTEGER id PK
    INTEGER uid
    INTEGER success
    REAL ts
  }
  provider_cache {
    TEXT source PK
    TEXT provider_id PK
    TEXT payload
    REAL expires
  }
  rec_log {
    INTEGER id PK
    INTEGER uid FK
    REAL ts
    TEXT tids
  }
  recovery {
    INTEGER uid PK
    TEXT digest
  }
  releases {
    INTEGER tid PK
    REAL added
  }
  resolved {
    INTEGER fid PK
    TEXT status
  }
  room_members {
    TEXT code PK
    INTEGER uid PK
  }
  rooms {
    TEXT code PK
    INTEGER host FK
    INTEGER tid FK
    REAL position
    INTEGER playing
    REAL updated
  }
  sessions {
    TEXT token PK
    INTEGER uid FK
    REAL expires
  }
  settings {
    INTEGER uid PK
    TEXT payload
  }
  social_activity {
    INTEGER uid PK
    INTEGER tid FK
    REAL ts
  }
  social_jams {
    INTEGER id PK
    INTEGER host FK
    INTEGER tid FK
    REAL position
    INTEGER playing
    REAL updated
  }
  social_limits {
    INTEGER uid FK
    TEXT kind
    REAL ts
  }
  social_profiles {
    INTEGER uid PK
    TEXT handle
    TEXT visibility
    INTEGER activity
    INTEGER private_session
    TEXT requests
    INTEGER shares
    INTEGER compatibility
  }
  social_reports {
    INTEGER id PK
    INTEGER reporter FK
    INTEGER target FK
    TEXT reason
    REAL ts
    TEXT status
  }
  social_shares {
    INTEGER id PK
    INTEGER sender FK
    INTEGER recipient FK
    INTEGER tid FK
    TEXT message
    REAL ts
    REAL read_at
  }
  timed_lyrics {
    INTEGER tid PK
    TEXT lrc
    INTEGER declared_by FK
    REAL declared_at
  }
  tracks {
    INTEGER id PK
    TEXT title
    TEXT artist
    TEXT genre
    TEXT language
    TEXT mood
    TEXT activity
    REAL bpm
    REAL energy
    TEXT path
    INTEGER owner FK
    TEXT album
    TEXT lyrics
    INTEGER created_by
    TEXT source
    TEXT licence
    TEXT source_url
    REAL rights_declaration_at
    TEXT sha256
    TEXT cover
    TEXT media_type
    INTEGER size
    REAL duration
    INTEGER bpm_estimated
    TEXT visibility
    TEXT moderation_reason
    TEXT provider_id
    TEXT isrc
    TEXT preview_url
    TEXT artwork_url
    TEXT name_key
    INTEGER mood_estimated
  }
  user_mood_settings {
    INTEGER uid PK
    TEXT payload
    TEXT active FK
    REAL changed_at
  }
  users {
    INTEGER id PK
    TEXT email
    TEXT name
    TEXT pw
    TEXT role
    TEXT prefs
  }
  users ||--o{ artist_applications : "uid"
  users ||--o{ artist_profiles : "uid"
  tracks ||--o{ audio_index : "tid"
  users ||--o{ blocks : "target"
  tracks ||--o{ catalogue_library : "tid"
  users ||--o{ catalogue_library : "uid"
  tracks ||--o{ catalogue_queue : "tid"
  users ||--o{ catalogue_queue : "uid"
  users ||--o{ catalogue_reports : "uid"
  users ||--o{ catalogue_uploads : "uid"
  users ||--o{ collaborators : "uid"
  playlists ||--o{ collaborators : "pid"
  users ||--o{ deleted_totals : "uid"
  users ||--o{ device_active : "uid"
  tracks ||--o{ devices : "tid"
  users ||--o{ devices : "uid"
  tracks ||--o{ dismissed : "tid"
  users ||--o{ dismissed : "uid"
  users ||--o{ eq_settings : "uid"
  tracks ||--o{ events : "tid"
  users ||--o{ events : "uid"
  users ||--o{ feedback : "uid"
  users ||--o{ follows : "uid"
  users ||--o{ friend_invites : "uid"
  users ||--o{ friendships : "hi"
  users ||--o{ invite_redemptions : "uid"
  friend_invites ||--o{ invite_redemptions : "code"
  users ||--o{ jam_members : "uid"
  social_jams ||--o{ jam_members : "jid"
  users ||--o{ jam_queue : "uid"
  tracks ||--o{ jam_queue : "tid"
  social_jams ||--o{ jam_queue : "jid"
  tracks ||--o{ likes : "tid"
  users ||--o{ likes : "uid"
  mood_catalog ||--o{ mood_events : "mood"
  users ||--o{ mood_events : "uid"
  tracks ||--o{ playlist_items : "tid"
  playlists ||--o{ playlist_items : "pid"
  users ||--o{ playlists : "uid"
  sessions ||--o{ portal_sessions : "session_hash"
  users ||--o{ portal_sessions : "uid"
  users ||--o{ rec_log : "uid"
  users ||--o{ recovery : "uid"
  tracks ||--o{ releases : "tid"
  feedback ||--o{ resolved : "fid"
  users ||--o{ room_members : "uid"
  rooms ||--o{ room_members : "code"
  tracks ||--o{ rooms : "tid"
  users ||--o{ rooms : "host"
  users ||--o{ sessions : "uid"
  users ||--o{ settings : "uid"
  tracks ||--o{ social_activity : "tid"
  users ||--o{ social_activity : "uid"
  tracks ||--o{ social_jams : "tid"
  users ||--o{ social_jams : "host"
  users ||--o{ social_limits : "uid"
  users ||--o{ social_profiles : "uid"
  users ||--o{ social_reports : "target"
  tracks ||--o{ social_shares : "tid"
  users ||--o{ social_shares : "recipient"
  users ||--o{ timed_lyrics : "declared_by"
  tracks ||--o{ timed_lyrics : "tid"
  users ||--o{ tracks : "owner"
  mood_catalog ||--o{ user_mood_settings : "active"
  users ||--o{ user_mood_settings : "uid"
```

Cardinality is illustrative: nullable foreign keys can also represent zero parents; exact rules are below.

## Foreign key cascade rules
| Parent | Child | Column and action |
|---|---|---|
| users | artist_applications | uid → id (CASCADE) |
| users | artist_profiles | uid → id (CASCADE) |
| tracks | audio_index | tid → id (CASCADE) |
| users | blocks | target → id (CASCADE); uid → id (CASCADE) |
| tracks | catalogue_library | tid → id (CASCADE) |
| users | catalogue_library | uid → id (CASCADE) |
| tracks | catalogue_queue | tid → id (CASCADE) |
| users | catalogue_queue | uid → id (CASCADE) |
| users | catalogue_reports | uid → id (CASCADE) |
| users | catalogue_uploads | uid → id (CASCADE) |
| users | collaborators | uid → id (CASCADE) |
| playlists | collaborators | pid → id (CASCADE) |
| users | deleted_totals | uid → id (CASCADE) |
| users | device_active | uid → id (CASCADE) |
| tracks | devices | tid → id (SET NULL) |
| users | devices | uid → id (CASCADE) |
| tracks | dismissed | tid → id (CASCADE) |
| users | dismissed | uid → id (CASCADE) |
| users | eq_settings | uid → id (CASCADE) |
| tracks | events | tid → id (CASCADE) |
| users | events | uid → id (CASCADE) |
| users | feedback | uid → id (CASCADE) |
| users | follows | uid → id (CASCADE) |
| users | friend_invites | uid → id (CASCADE) |
| users | friendships | hi → id (CASCADE); lo → id (CASCADE) |
| users | invite_redemptions | uid → id (CASCADE) |
| friend_invites | invite_redemptions | code → code (CASCADE) |
| users | jam_members | uid → id (CASCADE) |
| social_jams | jam_members | jid → id (CASCADE) |
| users | jam_queue | uid → id (CASCADE) |
| tracks | jam_queue | tid → id (CASCADE) |
| social_jams | jam_queue | jid → id (CASCADE) |
| tracks | likes | tid → id (CASCADE) |
| users | likes | uid → id (CASCADE) |
| mood_catalog | mood_events | mood → name (NO ACTION) |
| users | mood_events | uid → id (CASCADE) |
| tracks | playlist_items | tid → id (CASCADE) |
| playlists | playlist_items | pid → id (CASCADE) |
| users | playlists | uid → id (CASCADE) |
| sessions | portal_sessions | session_hash → token (CASCADE) |
| users | portal_sessions | uid → id (CASCADE) |
| users | rec_log | uid → id (CASCADE) |
| users | recovery | uid → id (CASCADE) |
| tracks | releases | tid → id (CASCADE) |
| feedback | resolved | fid → id (CASCADE) |
| users | room_members | uid → id (CASCADE) |
| rooms | room_members | code → code (CASCADE) |
| tracks | rooms | tid → id (SET NULL) |
| users | rooms | host → id (CASCADE) |
| users | sessions | uid → id (CASCADE) |
| users | settings | uid → id (CASCADE) |
| tracks | social_activity | tid → id (CASCADE) |
| users | social_activity | uid → id (CASCADE) |
| tracks | social_jams | tid → id (SET NULL) |
| users | social_jams | host → id (CASCADE) |
| users | social_limits | uid → id (CASCADE) |
| users | social_profiles | uid → id (CASCADE) |
| users | social_reports | target → id (CASCADE); reporter → id (CASCADE) |
| tracks | social_shares | tid → id (SET NULL) |
| users | social_shares | recipient → id (CASCADE); sender → id (CASCADE) |
| users | timed_lyrics | declared_by → id (CASCADE) |
| tracks | timed_lyrics | tid → id (CASCADE) |
| users | tracks | owner → id (CASCADE) |
| mood_catalog | user_mood_settings | active → name (NO ACTION) |
| users | user_mood_settings | uid → id (CASCADE) |

## Exact DDL, indexes and triggers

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

### index: idx_mood_events_mood
```sql
CREATE INDEX idx_mood_events_mood ON mood_events(mood)
```

### index: idx_mood_events_user_time
```sql
CREATE INDEX idx_mood_events_user_time ON mood_events(uid,created_at)
```

### index: idx_user_mood_active
```sql
CREATE INDEX idx_user_mood_active ON user_mood_settings(active)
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

### table: mood_catalog
```sql
CREATE TABLE mood_catalog(name TEXT PRIMARY KEY, tokens TEXT NOT NULL)
```

### table: mood_events
```sql
CREATE TABLE mood_events(id INTEGER PRIMARY KEY, uid INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, mood TEXT NOT NULL REFERENCES mood_catalog(name), source TEXT NOT NULL CHECK(source IN ('manual','track','context','ai','camera')), created_at REAL NOT NULL)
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
CREATE TABLE tracks(id INTEGER PRIMARY KEY,title TEXT,artist TEXT,genre TEXT,language TEXT,mood TEXT,activity TEXT,bpm REAL,energy REAL,path TEXT,owner INTEGER REFERENCES users(id) ON DELETE CASCADE,album TEXT DEFAULT 'Original demos',lyrics TEXT DEFAULT '', created_by INTEGER, source TEXT DEFAULT 'local', licence TEXT DEFAULT '', source_url TEXT DEFAULT '', rights_declaration_at REAL, sha256 TEXT, cover TEXT, media_type TEXT, size INTEGER DEFAULT 0, duration REAL, bpm_estimated INTEGER DEFAULT 0, visibility TEXT DEFAULT 'private', moderation_reason TEXT DEFAULT '', provider_id TEXT, isrc TEXT, preview_url TEXT, artwork_url TEXT, name_key TEXT, mood_estimated INTEGER NOT NULL DEFAULT 0 CHECK(mood_estimated IN (0,1)))
```

### table: user_mood_settings
```sql
CREATE TABLE user_mood_settings(uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, payload TEXT NOT NULL, active TEXT NOT NULL REFERENCES mood_catalog(name), changed_at REAL NOT NULL)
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
