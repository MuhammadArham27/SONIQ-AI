# Database dictionary v2.5
SQLite runtime; theme-only Alembic revision theme_0001. Legacy SQL and foreign-key limitations remain.
## ER diagram
```mermaid
erDiagram
    USERS ||--o{ ARTIST_APPLICATIONS : "uid"
    USERS ||--o{ ARTIST_PROFILES : "uid"
    TRACKS ||--o{ AUDIO_INDEX : "tid"
    USERS ||--o{ BLOCKS : "target"
    USERS ||--o{ BLOCKS : "uid"
    TRACKS ||--o{ CATALOGUE_LIBRARY : "tid"
    USERS ||--o{ CATALOGUE_LIBRARY : "uid"
    TRACKS ||--o{ CATALOGUE_QUEUE : "tid"
    USERS ||--o{ CATALOGUE_QUEUE : "uid"
    USERS ||--o{ CATALOGUE_REPORTS : "uid"
    USERS ||--o{ CATALOGUE_UPLOADS : "uid"
    USERS ||--o{ COLLABORATORS : "uid"
    PLAYLISTS ||--o{ COLLABORATORS : "pid"
    USERS ||--o{ DELETED_TOTALS : "uid"
    USERS ||--o{ DEVICE_ACTIVE : "uid"
    TRACKS ||--o{ DEVICES : "tid"
    USERS ||--o{ DEVICES : "uid"
    TRACKS ||--o{ DISMISSED : "tid"
    USERS ||--o{ DISMISSED : "uid"
    USERS ||--o{ EQ_SETTINGS : "uid"
    TRACKS ||--o{ EVENTS : "tid"
    USERS ||--o{ EVENTS : "uid"
    USERS ||--o{ FEEDBACK : "uid"
    USERS ||--o{ FOLLOWS : "uid"
    USERS ||--o{ FRIEND_INVITES : "uid"
    USERS ||--o{ FRIENDSHIPS : "hi"
    USERS ||--o{ FRIENDSHIPS : "lo"
    USERS ||--o{ INVITE_REDEMPTIONS : "uid"
    FRIEND_INVITES ||--o{ INVITE_REDEMPTIONS : "code"
    USERS ||--o{ JAM_MEMBERS : "uid"
    SOCIAL_JAMS ||--o{ JAM_MEMBERS : "jid"
    USERS ||--o{ JAM_QUEUE : "uid"
    TRACKS ||--o{ JAM_QUEUE : "tid"
    SOCIAL_JAMS ||--o{ JAM_QUEUE : "jid"
    THEME_CATALOG ||--o{ LANGUAGE_THEME_MAP : "theme_id"
    TRACKS ||--o{ LIKES : "tid"
    USERS ||--o{ LIKES : "uid"
    MOOD_CATALOG ||--o{ MOOD_EVENTS : "mood"
    USERS ||--o{ MOOD_EVENTS : "uid"
    MOOD_CATALOG ||--o{ MOOD_THEME_TINTS : "mood"
    THEME_CATALOG ||--o{ MOOD_THEME_TINTS : "theme_id"
    PALETTE_COLOURS ||--o{ MOOD_THEME_TINTS : "palette_colour_id"
    TRACKS ||--o{ PLAYLIST_ITEMS : "tid"
    PLAYLISTS ||--o{ PLAYLIST_ITEMS : "pid"
    USERS ||--o{ PLAYLISTS : "uid"
    SESSIONS ||--o{ PORTAL_SESSIONS : "session_hash"
    USERS ||--o{ PORTAL_SESSIONS : "uid"
    USERS ||--o{ REC_LOG : "uid"
    USERS ||--o{ RECOVERY : "uid"
    TRACKS ||--o{ RELEASES : "tid"
    FEEDBACK ||--o{ RESOLVED : "fid"
    USERS ||--o{ ROOM_MEMBERS : "uid"
    ROOMS ||--o{ ROOM_MEMBERS : "code"
    TRACKS ||--o{ ROOMS : "tid"
    USERS ||--o{ ROOMS : "host"
    USERS ||--o{ SESSIONS : "uid"
    USERS ||--o{ SETTINGS : "uid"
    TRACKS ||--o{ SOCIAL_ACTIVITY : "tid"
    USERS ||--o{ SOCIAL_ACTIVITY : "uid"
    TRACKS ||--o{ SOCIAL_JAMS : "tid"
    USERS ||--o{ SOCIAL_JAMS : "host"
    USERS ||--o{ SOCIAL_LIMITS : "uid"
    USERS ||--o{ SOCIAL_PROFILES : "uid"
    USERS ||--o{ SOCIAL_REPORTS : "target"
    USERS ||--o{ SOCIAL_REPORTS : "reporter"
    TRACKS ||--o{ SOCIAL_SHARES : "tid"
    USERS ||--o{ SOCIAL_SHARES : "recipient"
    USERS ||--o{ SOCIAL_SHARES : "sender"
    USERS ||--o{ THEME_EVENTS : "user_id"
    THEME_CATALOG ||--o{ THEME_EVENTS : "theme_id"
    MOOD_CATALOG ||--o{ THEME_EVENTS : "mood"
    THEME_CATALOG ||--o{ THEME_PALETTES : "theme_id"
    USERS ||--o{ TIMED_LYRICS : "declared_by"
    TRACKS ||--o{ TIMED_LYRICS : "tid"
    USERS ||--o{ TRACKS : "owner"
    MOOD_CATALOG ||--o{ USER_MOOD_SETTINGS : "active"
    USERS ||--o{ USER_MOOD_SETTINGS : "uid"
    USERS ||--o{ USER_THEME_SETTINGS : "user_id"
    THEME_CATALOG ||--o{ USER_THEME_SETTINGS : "theme_id"
    PALETTE_COLOURS ||--o{ USER_THEME_SETTINGS : "accent_colour_id"
```
## Actual columns, constraints and indexes

### artist_applications
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| name | TEXT | False | None |
| description | TEXT | False | None |
| status | TEXT | True | 'pending' |
| ts | REAL | False | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### artist_profiles
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| name | TEXT | False | None |
| verified_at | REAL | True | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### audio_index
| Column | Type | Nullable | Default |
|---|---|---|---|
| tid | INTEGER | True | None |
| stamp | REAL | True | None |
| payload | TEXT | True | None |
- PK: `{"constrained_columns": ["tid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### audit
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| ts | REAL | True | None |
| action | TEXT | True | None |
| status | INTEGER | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### auth_attempts
| Column | Type | Nullable | Default |
|---|---|---|---|
| k | TEXT | True | None |
| ts | REAL | True | None |
- PK: `{"name": null, "constrained_columns": []}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### blocks
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| target | INTEGER | True | None |
- PK: `{"constrained_columns": ["uid", "target"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["target"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[{"sqltext": "uid<>target", "name": null}]`
- Indexes: `[]`

### catalogue_audit
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| actor | INTEGER | False | None |
| tid | INTEGER | False | None |
| action | TEXT | False | None |
| reason | TEXT | False | None |
| ts | REAL | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### catalogue_library
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| tid | INTEGER | True | None |
- PK: `{"constrained_columns": ["uid", "tid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### catalogue_queue
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| tid | INTEGER | True | None |
| pos | INTEGER | True | None |
- PK: `{"constrained_columns": ["uid", "pos"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### catalogue_reports
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| uid | INTEGER | True | None |
| tid | INTEGER | True | None |
| reason | TEXT | True | None |
| status | TEXT | True | 'open' |
| ts | REAL | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### catalogue_sequence
| Column | Type | Nullable | Default |
|---|---|---|---|
| n | INTEGER | False | None |
- PK: `{"name": null, "constrained_columns": []}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### catalogue_tombstone
| Column | Type | Nullable | Default |
|---|---|---|---|
| tid | INTEGER | True | None |
| sha256 | TEXT | True | None |
| source | TEXT | True | None |
| provider_id | TEXT | True | None |
| name_key | TEXT | True | None |
- PK: `{"constrained_columns": ["tid"], "name": null}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### catalogue_trash
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| snapshot | TEXT | False | None |
| reason | TEXT | False | None |
| removed_at | REAL | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### catalogue_uploads
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| ts | REAL | False | None |
- PK: `{"name": null, "constrained_columns": []}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[{"name": "cat_upload_time", "column_names": ["uid", "ts"], "unique": 0, "dialect_options": {}}]`

### collaborators
| Column | Type | Nullable | Default |
|---|---|---|---|
| pid | INTEGER | True | None |
| uid | INTEGER | True | None |
| role | TEXT | True | None |
- PK: `{"constrained_columns": ["pid", "uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["pid"], "referred_schema": null, "referred_table": "playlists", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[{"sqltext": "role IN ('viewer','editor')", "name": null}]`
- Indexes: `[]`

### deleted_totals
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| kind | TEXT | True | None |
| n | INTEGER | True | None |
| seconds | REAL | True | None |
- PK: `{"constrained_columns": ["uid", "kind"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### device_active
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| device_id | TEXT | False | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### devices
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| device_id | TEXT | True | None |
| name | TEXT | True | None |
| tid | INTEGER | True | None |
| position | REAL | True | None |
| playing | INTEGER | True | None |
| last_seen | REAL | True | None |
- PK: `{"constrained_columns": ["uid", "device_id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### dismissed
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| tid | INTEGER | True | None |
- PK: `{"constrained_columns": ["uid", "tid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### eq_settings
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| payload | TEXT | False | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### events
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| uid | INTEGER | True | None |
| tid | INTEGER | True | None |
| kind | TEXT | True | None |
| seconds | REAL | True | None |
| ts | REAL | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### feedback
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| uid | INTEGER | True | None |
| message | TEXT | True | None |
| ts | REAL | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### follows
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| artist | TEXT | True | None |
| since | REAL | True | None |
- PK: `{"constrained_columns": ["uid", "artist"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### friend_invites
| Column | Type | Nullable | Default |
|---|---|---|---|
| code | TEXT | True | None |
| uid | INTEGER | True | None |
| expires | REAL | True | None |
| remaining | INTEGER | True | None |
- PK: `{"constrained_columns": ["code"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### friendships
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| lo | INTEGER | False | None |
| hi | INTEGER | False | None |
| requester | INTEGER | False | None |
| status | TEXT | False | None |
| ts | REAL | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["hi"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["lo"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[{"name": null, "column_names": ["lo", "hi"]}]`
- Checks: `[{"sqltext": "status IN ('pending','accepted','declined')", "name": null}, {"sqltext": "lo<hi", "name": null}, {"sqltext": "requester=lo OR requester=hi", "name": null}]`
- Indexes: `[]`

### invite_redemptions
| Column | Type | Nullable | Default |
|---|---|---|---|
| code | TEXT | True | None |
| uid | INTEGER | True | None |
- PK: `{"constrained_columns": ["code", "uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["code"], "referred_schema": null, "referred_table": "friend_invites", "referred_columns": ["code"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### jam_members
| Column | Type | Nullable | Default |
|---|---|---|---|
| jid | INTEGER | True | None |
| uid | INTEGER | True | None |
- PK: `{"constrained_columns": ["jid", "uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["jid"], "referred_schema": null, "referred_table": "social_jams", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### jam_queue
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| jid | INTEGER | True | None |
| tid | INTEGER | True | None |
| uid | INTEGER | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["jid"], "referred_schema": null, "referred_table": "social_jams", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### language_theme_map
| Column | Type | Nullable | Default |
|---|---|---|---|
| language | VARCHAR(20) | False | None |
| theme_id | INTEGER | False | None |
- PK: `{"constrained_columns": ["language"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["theme_id"], "referred_schema": null, "referred_table": "theme_catalog", "referred_columns": ["id"], "options": {"ondelete": "RESTRICT"}}]`
- Unique: `[]`
- Checks: `[{"sqltext": "language IN ('K-pop','Hindi','Telugu','Arabic','English')", "name": null}]`
- Indexes: `[{"name": "ix_language_theme_map_theme_id", "column_names": ["theme_id"], "unique": 0, "dialect_options": {}}]`

### likes
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| tid | INTEGER | True | None |
- PK: `{"constrained_columns": ["uid", "tid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### mood_catalog
| Column | Type | Nullable | Default |
|---|---|---|---|
| name | TEXT | True | None |
| tokens | TEXT | False | None |
- PK: `{"constrained_columns": ["name"], "name": null}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### mood_events
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| uid | INTEGER | False | None |
| mood | TEXT | False | None |
| source | TEXT | False | None |
| created_at | REAL | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["mood"], "referred_schema": null, "referred_table": "mood_catalog", "referred_columns": ["name"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[{"sqltext": "source IN ('manual','track','context','ai','camera')", "name": null}]`
- Indexes: `[{"name": "idx_mood_events_mood", "column_names": ["mood"], "unique": 0, "dialect_options": {}}, {"name": "idx_mood_events_user_time", "column_names": ["uid", "created_at"], "unique": 0, "dialect_options": {}}]`

### mood_theme_tints
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | False | None |
| mood | VARCHAR(40) | False | None |
| theme_id | INTEGER | False | None |
| palette_colour_id | INTEGER | False | None |
| position | INTEGER | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["mood"], "referred_schema": null, "referred_table": "mood_catalog", "referred_columns": ["name"], "options": {"ondelete": "RESTRICT"}}, {"name": null, "constrained_columns": ["theme_id"], "referred_schema": null, "referred_table": "theme_catalog", "referred_columns": ["id"], "options": {"ondelete": "CASCADE"}}, {"name": null, "constrained_columns": ["palette_colour_id"], "referred_schema": null, "referred_table": "palette_colours", "referred_columns": ["id"], "options": {"ondelete": "RESTRICT"}}]`
- Unique: `[{"name": null, "column_names": ["mood", "theme_id", "position"]}]`
- Checks: `[{"sqltext": "position>=0", "name": null}]`
- Indexes: `[{"name": "ix_mood_theme_tints_mood", "column_names": ["mood"], "unique": 0, "dialect_options": {}}, {"name": "ix_mood_theme_tints_palette_colour_id", "column_names": ["palette_colour_id"], "unique": 0, "dialect_options": {}}, {"name": "ix_mood_theme_tints_theme_id", "column_names": ["theme_id"], "unique": 0, "dialect_options": {}}]`

### palette_colours
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | False | None |
| name | VARCHAR(40) | False | None |
| hex | VARCHAR(7) | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[{"name": null, "column_names": ["name"]}]`
- Checks: `[{"sqltext": "length(hex)=7 AND substr(hex,1,1)='#'", "name": "palette_hex_length"}]`
- Indexes: `[]`

### playlist_items
| Column | Type | Nullable | Default |
|---|---|---|---|
| pid | INTEGER | True | None |
| tid | INTEGER | True | None |
- PK: `{"constrained_columns": ["pid", "tid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["pid"], "referred_schema": null, "referred_table": "playlists", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### playlists
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| uid | INTEGER | True | None |
| name | TEXT | True | None |
| share | TEXT | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[{"name": null, "column_names": ["share"]}]`
- Checks: `[]`
- Indexes: `[]`

### portal_attempts
| Column | Type | Nullable | Default |
|---|---|---|---|
| key | TEXT | True | None |
| ts | REAL | True | None |
- PK: `{"name": null, "constrained_columns": []}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[{"name": "portal_attempts_time", "column_names": ["key", "ts"], "unique": 0, "dialect_options": {}}]`

### portal_sessions
| Column | Type | Nullable | Default |
|---|---|---|---|
| token | TEXT | True | None |
| uid | INTEGER | True | None |
| session_hash | TEXT | False | None |
| expires | REAL | False | None |
- PK: `{"constrained_columns": ["token"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["session_hash"], "referred_schema": null, "referred_table": "sessions", "referred_columns": ["token"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### portal_signins
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| uid | INTEGER | True | None |
| success | INTEGER | False | None |
| ts | REAL | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### provider_cache
| Column | Type | Nullable | Default |
|---|---|---|---|
| source | TEXT | True | None |
| provider_id | TEXT | True | None |
| payload | TEXT | True | None |
| expires | REAL | True | None |
- PK: `{"constrained_columns": ["source", "provider_id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### rec_log
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| uid | INTEGER | True | None |
| ts | REAL | True | None |
| tids | TEXT | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### recovery
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| digest | TEXT | True | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### releases
| Column | Type | Nullable | Default |
|---|---|---|---|
| tid | INTEGER | True | None |
| added | REAL | True | None |
- PK: `{"constrained_columns": ["tid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### resolved
| Column | Type | Nullable | Default |
|---|---|---|---|
| fid | INTEGER | True | None |
| status | TEXT | True | None |
- PK: `{"constrained_columns": ["fid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["fid"], "referred_schema": null, "referred_table": "feedback", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### room_members
| Column | Type | Nullable | Default |
|---|---|---|---|
| code | TEXT | True | None |
| uid | INTEGER | True | None |
- PK: `{"constrained_columns": ["code", "uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["code"], "referred_schema": null, "referred_table": "rooms", "referred_columns": ["code"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### rooms
| Column | Type | Nullable | Default |
|---|---|---|---|
| code | TEXT | True | None |
| host | INTEGER | True | None |
| tid | INTEGER | True | None |
| position | REAL | True | 0 |
| playing | INTEGER | True | 0 |
| updated | REAL | True | None |
- PK: `{"constrained_columns": ["code"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["host"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### sessions
| Column | Type | Nullable | Default |
|---|---|---|---|
| token | TEXT | True | None |
| uid | INTEGER | True | None |
| expires | REAL | True | None |
- PK: `{"constrained_columns": ["token"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### settings
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| payload | TEXT | True | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### social_activity
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| tid | INTEGER | False | None |
| ts | REAL | False | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### social_jams
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| host | INTEGER | True | None |
| tid | INTEGER | True | None |
| position | REAL | True | 0 |
| playing | INTEGER | True | 0 |
| updated | REAL | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["host"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### social_limits
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| kind | TEXT | True | None |
| ts | REAL | True | None |
- PK: `{"name": null, "constrained_columns": []}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[{"name": "social_limits_time", "column_names": ["uid", "kind", "ts"], "unique": 0, "dialect_options": {}}]`

### social_profiles
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| handle | TEXT | False | None |
| visibility | TEXT | True | 'friends' |
| activity | INTEGER | True | 0 |
| private_session | INTEGER | True | 0 |
| requests | TEXT | True | 'everyone' |
| shares | INTEGER | True | 1 |
| compatibility | INTEGER | True | 0 |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[{"name": null, "column_names": ["handle"]}]`
- Checks: `[]`
- Indexes: `[]`

### social_reports
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| reporter | INTEGER | True | None |
| target | INTEGER | True | None |
| reason | TEXT | True | None |
| ts | REAL | True | None |
| status | TEXT | True | 'open' |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["target"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["reporter"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### social_shares
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| sender | INTEGER | True | None |
| recipient | INTEGER | True | None |
| tid | INTEGER | True | None |
| message | TEXT | False | None |
| ts | REAL | False | None |
| read_at | REAL | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["recipient"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["sender"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[{"name": "social_inbox", "column_names": ["recipient", "id"], "unique": 0, "dialect_options": {}}]`

### theme_catalog
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | False | None |
| slug | VARCHAR(40) | False | None |
| name | VARCHAR(80) | False | None |
| description | TEXT | False | None |
| is_active | BOOLEAN | False | None |
| created_at | DATETIME | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[{"name": null, "column_names": ["slug"]}]`
- Checks: `[]`
- Indexes: `[]`

### theme_events
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | False | None |
| user_id | INTEGER | False | None |
| theme_id | INTEGER | False | None |
| mood | VARCHAR(40) | True | None |
| source | VARCHAR(12) | False | None |
| created_at | DATETIME | False | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["user_id"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {"ondelete": "CASCADE"}}, {"name": null, "constrained_columns": ["theme_id"], "referred_schema": null, "referred_table": "theme_catalog", "referred_columns": ["id"], "options": {"ondelete": "RESTRICT"}}, {"name": null, "constrained_columns": ["mood"], "referred_schema": null, "referred_table": "mood_catalog", "referred_columns": ["name"], "options": {"ondelete": "RESTRICT"}}]`
- Unique: `[]`
- Checks: `[{"sqltext": "source IN ('manual','language','settings')", "name": null}]`
- Indexes: `[{"name": "ix_theme_events_mood", "column_names": ["mood"], "unique": 0, "dialect_options": {}}, {"name": "ix_theme_events_theme_id", "column_names": ["theme_id"], "unique": 0, "dialect_options": {}}, {"name": "ix_theme_events_user_id", "column_names": ["user_id"], "unique": 0, "dialect_options": {}}]`

### theme_palettes
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | False | None |
| theme_id | INTEGER | False | None |
| scheme | VARCHAR(5) | False | None |
| role | VARCHAR(30) | False | None |
| hex | VARCHAR(7) | False | None |
| is_derived | BOOLEAN | False | None |
| adjusted_from | VARCHAR(40) | True | None |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["theme_id"], "referred_schema": null, "referred_table": "theme_catalog", "referred_columns": ["id"], "options": {"ondelete": "CASCADE"}}]`
- Unique: `[{"name": null, "column_names": ["theme_id", "scheme", "role"]}]`
- Checks: `[{"sqltext": "scheme IN ('light','dark')", "name": null}]`
- Indexes: `[{"name": "ix_theme_palettes_theme_id", "column_names": ["theme_id"], "unique": 0, "dialect_options": {}}]`

### theme_schema_revision
| Column | Type | Nullable | Default |
|---|---|---|---|
| version_num | VARCHAR(32) | False | None |
- PK: `{"constrained_columns": ["version_num"], "name": "theme_schema_revision_pkc"}`
- FK / cascade: `[]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### timed_lyrics
| Column | Type | Nullable | Default |
|---|---|---|---|
| tid | INTEGER | True | None |
| lrc | TEXT | False | None |
| declared_by | INTEGER | True | None |
| declared_at | REAL | False | None |
- PK: `{"constrained_columns": ["tid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["declared_by"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}, {"name": null, "constrained_columns": ["tid"], "referred_schema": null, "referred_table": "tracks", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[]`

### tracks
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| title | TEXT | True | None |
| artist | TEXT | True | None |
| genre | TEXT | True | None |
| language | TEXT | True | None |
| mood | TEXT | True | None |
| activity | TEXT | True | None |
| bpm | REAL | True | None |
| energy | REAL | True | None |
| path | TEXT | True | None |
| owner | INTEGER | True | None |
| album | TEXT | True | 'Original demos' |
| lyrics | TEXT | True | '' |
| created_by | INTEGER | True | None |
| source | TEXT | True | 'local' |
| licence | TEXT | True | '' |
| source_url | TEXT | True | '' |
| rights_declaration_at | REAL | True | None |
| sha256 | TEXT | True | None |
| cover | TEXT | True | None |
| media_type | TEXT | True | None |
| size | INTEGER | True | 0 |
| duration | REAL | True | None |
| bpm_estimated | INTEGER | True | 0 |
| visibility | TEXT | True | 'private' |
| moderation_reason | TEXT | True | '' |
| provider_id | TEXT | True | None |
| isrc | TEXT | True | None |
| preview_url | TEXT | True | None |
| artwork_url | TEXT | True | None |
| name_key | TEXT | True | None |
| mood_estimated | INTEGER | False | 0 |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["owner"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[{"sqltext": "mood_estimated IN (0,1)", "name": null}]`
- Indexes: `[{"name": "cat_hash", "column_names": ["sha256"], "unique": 0, "dialect_options": {}}, {"name": "cat_owner", "column_names": ["owner"], "unique": 0, "dialect_options": {}}, {"name": "cat_provider", "column_names": ["source", "provider_id"], "unique": 0, "dialect_options": {}}]`

### user_mood_settings
| Column | Type | Nullable | Default |
|---|---|---|---|
| uid | INTEGER | True | None |
| payload | TEXT | False | None |
| active | TEXT | False | None |
| changed_at | REAL | False | None |
- PK: `{"constrained_columns": ["uid"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["active"], "referred_schema": null, "referred_table": "mood_catalog", "referred_columns": ["name"], "options": {}}, {"name": null, "constrained_columns": ["uid"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {}}]`
- Unique: `[]`
- Checks: `[]`
- Indexes: `[{"name": "idx_user_mood_active", "column_names": ["active"], "unique": 0, "dialect_options": {}}]`

### user_theme_settings
| Column | Type | Nullable | Default |
|---|---|---|---|
| user_id | INTEGER | False | None |
| theme_id | INTEGER | False | None |
| scheme | VARCHAR(6) | False | None |
| intensity | VARCHAR(8) | False | None |
| follow_language | BOOLEAN | False | None |
| follow_mood | BOOLEAN | False | None |
| particles | BOOLEAN | False | None |
| reduce_motion | BOOLEAN | False | None |
| high_contrast | BOOLEAN | False | None |
| large_text | BOOLEAN | False | None |
| accent_colour_id | INTEGER | True | None |
| updated_at | DATETIME | False | None |
- PK: `{"constrained_columns": ["user_id"], "name": null}`
- FK / cascade: `[{"name": null, "constrained_columns": ["user_id"], "referred_schema": null, "referred_table": "users", "referred_columns": ["id"], "options": {"ondelete": "CASCADE"}}, {"name": null, "constrained_columns": ["theme_id"], "referred_schema": null, "referred_table": "theme_catalog", "referred_columns": ["id"], "options": {"ondelete": "RESTRICT"}}, {"name": null, "constrained_columns": ["accent_colour_id"], "referred_schema": null, "referred_table": "palette_colours", "referred_columns": ["id"], "options": {"ondelete": "RESTRICT"}}]`
- Unique: `[]`
- Checks: `[{"sqltext": "scheme IN ('light','dark','system')", "name": null}, {"sqltext": "intensity IN ('subtle','normal','vivid')", "name": null}]`
- Indexes: `[{"name": "ix_user_theme_settings_accent_colour_id", "column_names": ["accent_colour_id"], "unique": 0, "dialect_options": {}}, {"name": "ix_user_theme_settings_theme_id", "column_names": ["theme_id"], "unique": 0, "dialect_options": {}}]`

### users
| Column | Type | Nullable | Default |
|---|---|---|---|
| id | INTEGER | True | None |
| email | TEXT | True | None |
| name | TEXT | True | None |
| pw | TEXT | True | None |
| role | TEXT | True | 'user' |
| prefs | TEXT | True | '{}' |
- PK: `{"constrained_columns": ["id"], "name": null}`
- FK / cascade: `[]`
- Unique: `[{"name": null, "column_names": ["email"]}]`
- Checks: `[]`
- Indexes: `[]`
