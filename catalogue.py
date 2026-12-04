
"""Managed catalogue. Active tracks remain in the legacy tracks table; trash is
separate so all legacy readers automatically exclude withdrawn tracks.
Restoration restores the track, not removed playlist/like/history references.
"""

import csv, hashlib, io, json, math, os, pathlib, re, secrets, time, unicodedata, wave

from fastapi import HTTPException, Request, File, Form, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from PIL import Image

import soundfile as sf

from catalogue_categories import LIMITS, options, resolve as resolve_category


TYPES = {
    '.wav': 'audio/wav',
    '.mp3': 'audio/mpeg',
    '.flac': 'audio/flac',
    '.ogg': 'audio/ogg',
    '.m4a': 'audio/mp4'
}

LANGUAGES = [
    'K-pop', 'Hindi', 'Telugu', 'English',
    'Arabic', 'Other', 'Instrumental', 'Unknown', 'Tamil'
]


def fail(status, code, message):
    raise HTTPException(
        status,
        {'error': {'code': code, 'message': message}}
    )


def norm(s):
    return ' '.join(
        unicodedata.normalize('NFKC', s).casefold().split()
    )


def digest(b):
    return hashlib.sha256(b).hexdigest()


def clean_filename(s):
    if (
        not s
        or len(s) > 200
        or any(x in s for x in ('/', '\\', '\x00', '..'))
        or any(ord(x) < 32 for x in s)
    ):
        fail(400, 'filename', 'Unsafe filename')

    return pathlib.Path(s).suffix.lower()


def signature(b, ext):
    return {
        '.wav': lambda: b[:4] == b'RIFF' and b[8:12] == b'WAVE',
        '.flac': lambda: b.startswith(b'fLaC'),
        '.ogg': lambda: b.startswith(b'OggS'),
        '.mp3': lambda: b.startswith(b'ID3') or (
            len(b) > 2 and b[0] == 255 and b[1] & 224 == 224
        ),
        '.m4a': lambda: b[4:8] == b'ftyp'
    }.get(ext, lambda: False)()


def validate_audio(raw, ext):

    if not signature(raw, ext):
        fail(
            422,
            'audio_type',
            'Audio content does not match its extension'
        )

    try:

        if ext == '.wav':

            with wave.open(io.BytesIO(raw), 'rb') as w:

                n = w.getnframes()
                rate = w.getframerate()
                width = w.getsampwidth()
                channels = w.getnchannels()

                if len(w.readframes(n)) != n * width * channels:
                    raise ValueError('truncated')

                seconds = n / rate

        else:

            with sf.SoundFile(io.BytesIO(raw)) as f:

                expected = {
                    '.mp3': {'MP3', 'MPEG'},
                    '.flac': {'FLAC'},
                    '.ogg': {'OGG'},
                    '.m4a': {'M4A', 'MP4'}
                }[ext]

                if f.format not in expected:
                    raise ValueError('format mismatch')

                seconds = len(f) / f.samplerate
                count = 0

                if seconds > float(
                    os.getenv('SONIQ_MAX_DURATION', '900')
                ):
                    fail(
                        413,
                        'duration',
                        'Audio duration exceeds the configured limit'
                    )

                if f.channels > 8 or f.samplerate > 192000:
                    raise ValueError(
                        'Unsupported channel count or sample rate'
                    )

                for block in f.blocks(
                    blocksize=65536,
                    dtype='float32'
                ):
                    count += len(block)

                if count != len(f):
                    raise ValueError('truncated')

        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError('empty')

    except HTTPException:
        raise

    except Exception:
        fail(
            422,
            'decode',
            'Audio is corrupt or this codec is not supported by the installed decoder'
        )

    if seconds > float(
        os.getenv('SONIQ_MAX_DURATION', '900')
    ):
        fail(
            413,
            'duration',
            'Audio duration exceeds the configured limit'
        )

    return seconds


class Metadata(BaseModel):

    title: str = Field(min_length=1, max_length=100)
    artist: str = Field(min_length=1, max_length=100)
    album: str = Field(default='Personal library', max_length=100)
    language: str = Field(default='Other', max_length=50)
    genre: str = Field(default='Other', max_length=50)
    mood: str = Field(default='relaxed', max_length=30)
    activity: str = Field(default='relax', max_length=30)
    bpm: float | None = Field(default=None, ge=30, le=250)
    lyrics: str = Field(default='', max_length=5000)
    licence: str = Field(
        default='User declared permission',
        max_length=300
    )
    source_url: str = Field(default='', max_length=500)


class Patch(BaseModel):

    title: str | None = Field(
        default=None, min_length=1, max_length=100
    )

    artist: str | None = Field(
        default=None, min_length=1, max_length=100
    )

    album: str | None = Field(default=None, max_length=100)
    language: str | None = Field(default=None, max_length=50)
    genre: str | None = Field(default=None, max_length=50)
    mood: str | None = Field(default=None, max_length=30)
    activity: str | None = Field(default=None, max_length=30)
    bpm: float | None = Field(default=None, ge=30, le=250)
    lyrics: str | None = Field(default=None, max_length=5000)
    licence: str | None = Field(default=None, max_length=300)
    source_url: str | None = Field(default=None, max_length=500)


class Reason(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class ProviderRef(BaseModel):
    provider: str
    provider_id: str = Field(min_length=1, max_length=100)


class Bulk(BaseModel):
    rows: list[dict] = Field(max_length=500)
    dry_run: bool = True
    all_or_nothing: bool = True


class BulkDelete(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=200)
    reason: str = Field(min_length=3, max_length=500)


def install(app, db, current, admin, permitted, ROOT, DATA):

    folder = DATA / 'managed'
    folder.mkdir(exist_ok=True)

    with db() as c:

        cols = {
            r[1] for r in c.execute('PRAGMA table_info(tracks)')
        }

        columns = {
            'created_by': 'INTEGER',
            'source': "TEXT DEFAULT 'local'",
            'licence': "TEXT DEFAULT ''",
            'source_url': "TEXT DEFAULT ''",
            'rights_declaration_at': 'REAL',
            'sha256': 'TEXT',
            'cover': 'TEXT',
            'media_type': 'TEXT',
            'size': 'INTEGER DEFAULT 0',
            'duration': 'REAL',
            'bpm_estimated': 'INTEGER DEFAULT 0',
            'visibility': "TEXT DEFAULT 'private'",
            'moderation_reason': "TEXT DEFAULT ''",
            'provider_id': 'TEXT',
            'provider_refreshed_at': 'REAL',
            'isrc': 'TEXT',
            'preview_url': 'TEXT',
            'artwork_url': 'TEXT',
            'name_key': 'TEXT'
        }

        for k, v in columns.items():

            if k not in cols:
                c.execute(
                    f'ALTER TABLE tracks ADD COLUMN {k} {v}'
                )

        c.execute(
            "UPDATE tracks SET visibility='public' "
            "WHERE owner IS NULL AND visibility='private'"
        )

        c.execute(
            'UPDATE tracks SET created_by=owner '
            'WHERE created_by IS NULL AND owner IS NOT NULL'
        )

        c.executescript('''
            CREATE TABLE IF NOT EXISTS catalogue_trash(
                id INTEGER PRIMARY KEY,
                snapshot TEXT NOT NULL,
                reason TEXT NOT NULL,
                removed_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS catalogue_audit(
                id INTEGER PRIMARY KEY,
                actor INTEGER NOT NULL,
                tid INTEGER NOT NULL,
                action TEXT NOT NULL,
                reason TEXT NOT NULL,
                ts REAL NOT NULL
            );

            CREATE TRIGGER IF NOT EXISTS cat_audit_update
            BEFORE UPDATE ON catalogue_audit
            BEGIN
                SELECT RAISE(ABORT,'append-only audit');
            END;

            CREATE TRIGGER IF NOT EXISTS cat_audit_delete
            BEFORE DELETE ON catalogue_audit
            BEGIN
                SELECT RAISE(ABORT,'append-only audit');
            END;

            CREATE TABLE IF NOT EXISTS catalogue_tombstone(
                tid INTEGER PRIMARY KEY,
                sha256 TEXT,
                source TEXT,
                provider_id TEXT,
                name_key TEXT
            );

            CREATE TABLE IF NOT EXISTS catalogue_uploads(
                uid INTEGER REFERENCES users(id) ON DELETE CASCADE,
                ts REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS catalogue_library(
                uid INTEGER REFERENCES users(id) ON DELETE CASCADE,
                tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,
                PRIMARY KEY(uid,tid)
            );

            CREATE TABLE IF NOT EXISTS catalogue_reports(
                id INTEGER PRIMARY KEY,
                uid INTEGER REFERENCES users(id) ON DELETE CASCADE,
                tid INTEGER,
                reason TEXT,
                status TEXT DEFAULT 'open',
                ts REAL
            );

            CREATE TABLE IF NOT EXISTS catalogue_queue(
                uid INTEGER REFERENCES users(id) ON DELETE CASCADE,
                tid INTEGER REFERENCES tracks(id) ON DELETE CASCADE,
                pos INTEGER,
                PRIMARY KEY(uid,pos)
            );

            CREATE TABLE IF NOT EXISTS deleted_totals(
                uid INTEGER REFERENCES users(id) ON DELETE CASCADE,
                kind TEXT,
                n INTEGER,
                seconds REAL,
                PRIMARY KEY(uid,kind)
            );

            CREATE TABLE IF NOT EXISTS catalogue_sequence(
                n INTEGER NOT NULL
            );

            INSERT INTO catalogue_sequence
            SELECT coalesce(max(id),0)
            FROM tracks
            WHERE NOT EXISTS(
                SELECT 1 FROM catalogue_sequence
            )
            HAVING NOT EXISTS(
                SELECT 1 FROM catalogue_sequence
            );

            CREATE INDEX IF NOT EXISTS cat_owner
                ON tracks(owner);

            CREATE INDEX IF NOT EXISTS cat_hash
                ON tracks(sha256);

            CREATE INDEX IF NOT EXISTS cat_provider
                ON tracks(source,provider_id);

            CREATE INDEX IF NOT EXISTS cat_upload_time
                ON catalogue_uploads(uid,ts);
        ''')

        for t in c.execute(
            'SELECT id,title,artist,path,owner,sha256,'
            'media_type,source FROM tracks'
        ).fetchall():

            p = storage_path(t, ROOT, DATA)

            h = t['sha256']
            kind = t['media_type']

            if (
                t['source'] == 'local'
                and p
                and p.is_file()
                and (not h or not kind)
            ):

                if p.stat().st_size <= 50 * 1024 * 1024:

                    raw = p.read_bytes()
                    h = digest(raw)

                    try:

                        validate_audio(
                            raw, p.suffix.lower()
                        )

                        kind = TYPES[p.suffix.lower()]

                    except (HTTPException, KeyError):

                        kind = None

            c.execute(
                'UPDATE tracks SET name_key=?,'
                'sha256=?,media_type=? WHERE id=?',
                (
                    norm(t['artist']) + '|' + norm(t['title']),
                    h,
                    kind,
                    t['id']
                )
            )

    def audit(c, actor, tid, action, reason):

        c.execute(
            'INSERT INTO catalogue_audit'
            '(actor,tid,action,reason,ts) VALUES(?,?,?,?,?)',
            (actor, tid, action, reason, time.time())
        )

    def next_id(c):

        c.execute(
            'UPDATE catalogue_sequence '
            'SET n=max(n,(SELECT coalesce(max(id),0) '
            'FROM tracks))+1'
        )

        return c.execute(
            'SELECT n FROM catalogue_sequence'
        ).fetchone()[0]

    def metadata(t):

        return {
            k: v
            for k, v in dict(t).items()
            if k not in (
                'path', 'sha256', 'cover', 'name_key'
            )
        }

    def lookup(c, tid):

        t = c.execute(
            'SELECT * FROM tracks WHERE id=?',
            (tid,)
        ).fetchone()

        if not t:
            fail(404, 'not_found', 'Track not found')

        return t

    def own(c, u, tid):

        t = lookup(c, tid)

        if (
            t['owner'] != u['id']
            and u['role'] != 'admin'
        ):
            fail(404, 'not_found', 'Track not found')

        return t

    def check_key(c, key, h, uid):

        if c.execute(
            'SELECT 1 FROM catalogue_tombstone '
            'WHERE (sha256 IS NOT NULL AND sha256=?) '
            'OR name_key=?',
            (h, key)
        ).fetchone():

            fail(
                409,
                'tombstone',
                'Track has been taken down'
            )

        old = c.execute(
            'SELECT id FROM tracks WHERE owner=? '
            'AND (sha256=? OR name_key=?)',
            (uid, h, key)
        ).fetchone()

        if old and c.execute(
            'SELECT owner FROM tracks WHERE id=?',
            (old[0],)
        ).fetchone()[0] is not None:

            return old[0]

        return None

    async def upload(
        r,
        file,
        title,
        artist,
        album,
        language,
        genre,
        mood,
        activity,
        bpm,
        lyrics,
        rights,
        cover=None,
        public=False,
        legacy=False,
        licence='User declared permission',
        source_url=''
    ):

        u = admin(r) if public else current(r)

        if rights != 'yes':

            fail(
                400,
                'rights',
                'Confirm that you own or have permission to use this audio'
            )

        ext = clean_filename(file.filename)

        if ext not in TYPES or public and ext != '.wav':
            fail(400, 'format', 'Unsupported audio format')

        limit = int(
            os.getenv(
                'SONIQ_MAX_UPLOAD_BYTES',
                str(50 * 1024 * 1024)
            )
        )

        if legacy:
            limit = min(limit, 30 * 1024 * 1024)

        raw = await file.read(limit + 1)

        if len(raw) > limit:
            fail(413, 'size', 'File exceeds configured size limit')

        if not raw:
            fail(422, 'empty', 'Empty audio')

        seconds = validate_audio(raw, ext)

        try:

            m = Metadata(
                title=title.strip(),
                artist=artist.strip(),
                album=album,
                language=language,
                genre=genre,
                mood=mood,
                activity=activity,
                bpm=bpm,
                lyrics=lyrics,
                licence=licence,
                source_url=source_url
            )

        except ValueError:

            fail(422, 'metadata', 'Invalid song metadata')

        if public:
            with db() as c:
                for category in LIMITS:
                    setattr(m, category, resolve_category(c, category, getattr(m, category)))

        elif not legacy:
            with db() as c:
                language_name = options(c, 'language').get(m.language.casefold())
            if language_name is None:
                fail(422, 'language', 'Unsupported language selection')
            m.language = language_name

        h = digest(raw)

        key = norm(m.artist) + '|' + norm(m.title)

        art = None
        art_ext = None

        if cover:

            art_ext = clean_filename(cover.filename)

            art = await cover.read(5 * 1024 * 1024 + 1)

            if len(art) > 5 * 1024 * 1024:

                fail(
                    413,
                    'cover_size',
                    'Cover is too large'
                )

            try:

                with Image.open(io.BytesIO(art)) as im:

                    expected_ext = {
                        'PNG': '.png',
                        'JPEG': '.jpg',
                        'WEBP': '.webp'
                    }

                    if (
                        im.format not in ('PNG', 'JPEG', 'WEBP')
                        or expected_ext[im.format] != (
                            '.jpg' if art_ext == '.jpeg'
                            else art_ext
                        )
                        or max(im.size) > 4096
                    ):
                        raise ValueError()

                    im.verify()

                with Image.open(io.BytesIO(art)) as im:
                    im.load()

            except Exception:

                fail(422, 'cover', 'Invalid cover image')

        estimated = 0

        if m.bpm is None:

            from intelligence import features

            try:

                m.bpm = features(raw)['tempo'] or 90
                estimated = 1

            except Exception:

                m.bpm = 90
                estimated = 1

        name = secrets.token_hex(20) + ext

        cover_name = (
            secrets.token_hex(20) + art_ext
            if art else None
        )

        written = []

        try:

            with db() as c:

                c.execute('BEGIN IMMEDIATE')

                old = check_key(c, key, h, u['id'])

                if old and not public:

                    return {
                        'id': old,
                        'duplicate': True
                    }

                now = time.time()

                c.execute(
                    'DELETE FROM catalogue_uploads WHERE ts<?',
                    (now - 3600,)
                )

                uploads_count = c.execute(
                    'SELECT count(*) FROM catalogue_uploads '
                    'WHERE uid=?',
                    (u['id'],)
                ).fetchone()[0]

                if uploads_count >= int(
                    os.getenv('SONIQ_UPLOADS_PER_HOUR', '20')
                ):

                    fail(
                        429,
                        'rate',
                        'Upload rate limit reached'
                    )

                used = c.execute(
                    'SELECT coalesce(sum(size),0) '
                    'FROM tracks WHERE created_by=?',
                    (u['id'],)
                ).fetchone()[0]

                used += sum(
                    json.loads(t[0]).get('size', 0) or 0
                    for t in c.execute(
                        'SELECT snapshot FROM catalogue_trash'
                    )
                    if json.loads(t[0]).get('created_by') == u['id']
                )

                if used + len(raw) + (
                    len(art) if art else 0
                ) > int(
                    os.getenv(
                        'SONIQ_QUOTA_BYTES',
                        str(500 * 1024 * 1024)
                    )
                ):

                    fail(
                        413,
                        'quota',
                        'Storage quota exceeded'
                    )

                tid = next_id(c)

                (folder / name).write_bytes(raw)

                written.append(folder / name)

                if art:

                    (folder / cover_name).write_bytes(art)

                    written.append(folder / cover_name)

                values = m.model_dump() | {
                    'id': tid,
                    'energy': min(1, m.bpm / 150),
                    'path': 'managed/' + name,
                    'owner': None if public else u['id'],
                    'created_by': u['id'],
                    'source': 'local',
                    'rights_declaration_at': now,
                    'sha256': h,
                    'cover': cover_name,
                    'media_type': TYPES[ext],
                    'size': len(raw) + (
                        len(art) if art else 0
                    ),
                    'duration': seconds,
                    'bpm_estimated': estimated,
                    'visibility': (
                        'public' if public else 'private'
                    ),
                    'name_key': key
                }

                c.execute(
                    'INSERT INTO tracks(' +
                    ','.join(values) +
                    ') VALUES(' +
                    ','.join('?' for _ in values) +
                    ')',
                    tuple(values.values())
                )

                c.execute(
                    'INSERT INTO catalogue_uploads VALUES(?,?)',
                    (u['id'], now)
                )

                audit(
                    c,
                    u['id'],
                    tid,
                    'publish' if public else 'upload',
                    'Rights declared'
                )

            return {'id': tid}

        except Exception:

            for p in written:
                p.unlink(missing_ok=True)

            raise

    @app.post('/api/tracks')
    async def insert(
        r: Request,
        file: UploadFile = File(...),
        title: str = Form(...),
        artist: str = Form(...),
        album: str = Form('Personal library'),
        language: str = Form('Other'),
        genre: str = Form('Other'),
        mood: str = Form('relaxed'),
        activity: str = Form('relax'),
        bpm: float | None = Form(None),
        lyrics: str = Form(''),
        rights: str = Form('no'),
        cover: UploadFile | None = File(None)
    ):

        return await upload(
            r, file, title, artist, album,
            language, genre, mood, activity,
            bpm, lyrics, rights, cover
        )

    @app.get('/api/tracks/{tid}')
    def get(r: Request, tid: int):

        u = current(r)

        with db() as c:

            t = permitted(c, u['id'], tid)

            return metadata(t) | {
                'has_cover': bool(t['cover'])
            }

    @app.get('/api/tracks/{tid}/cover')
    def cover(r: Request, tid: int):

        u = current(r)

        with db() as c:

            t = permitted(c, u['id'], tid)
            name = t['cover']

        if not name:
            fail(404, 'cover', 'No cover art')

        p = folder / pathlib.Path(name).name

        return FileResponse(
            p,
            media_type={
                '.png': 'image/png',
                '.jpeg': 'image/jpeg',
                '.jpg': 'image/jpeg',
                '.webp': 'image/webp'
            }[p.suffix],
            headers={
                'X-Content-Type-Options': 'nosniff'
            }
        )

    @app.get('/api/me/uploads')
    def uploads(r: Request):

        u = current(r)

        with db() as c:

            return [
                metadata(t) | {
                    'has_cover': bool(t['cover'])
                }
                for t in c.execute(
                    "SELECT * FROM tracks WHERE created_by=? "
                    "AND source='local' ORDER BY id DESC",
                    (u['id'],)
                )
            ]

    @app.patch('/api/tracks/{tid}')
    def edit(r: Request, tid: int, p: Patch):

        u = current(r)

        v = p.model_dump(exclude_none=True)

        if not v:
            fail(400, 'metadata', 'No metadata changes')

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            t = own(c, u, tid)

            if (
                any(k in v for k in ('licence', 'source_url'))
                and u['role'] != 'admin'
            ):

                fail(
                    403,
                    'permission',
                    'Administrator required for licence changes'
                )

            key = (
                norm(v.get('artist', t['artist'])) +
                '|' +
                norm(v.get('title', t['title']))
            )

            if any(
                not v[k].strip()
                for k in ('title', 'artist')
                if k in v
            ):

                fail(
                    422,
                    'metadata',
                    'Title and artist cannot be blank'
                )

            if c.execute(
                'SELECT 1 FROM tracks WHERE id<>? '
                'AND name_key=? AND (owner IS NULL OR owner=?)',
                (tid, key, t['owner'])
            ).fetchone():

                fail(409, 'duplicate', 'Duplicate metadata')

            v['name_key'] = key

            if 'bpm' in v:
                v['bpm_estimated'] = 0

            c.execute(
                'UPDATE tracks SET ' +
                ','.join(k + '=?' for k in v) +
                ' WHERE id=?',
                (*v.values(), tid)
            )

            audit(
                c, u['id'], tid,
                'edit', 'Metadata edited'
            )

        return {'ok': True}

    @app.post('/api/tracks/{tid}/submit-public')
    def submit(r: Request, tid: int):

        u = current(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            t = own(c, u, tid)

            if (
                t['owner'] != u['id']
                or not t['rights_declaration_at']
                or t['visibility'] == 'pending'
            ):

                fail(
                    409,
                    'status',
                    'Track is not eligible for submission'
                )

            c.execute(
                "UPDATE tracks SET visibility='pending',"
                "moderation_reason='' WHERE id=?",
                (tid,)
            )

            audit(
                c, u['id'], tid,
                'submit', 'Public approval requested'
            )

        return {'ok': True}

    @app.get('/api/admin/moderation')
    def moderation(r: Request):

        admin(r)

        with db() as c:

            return {
                'pending': [
                    metadata(t)
                    for t in c.execute(
                        "SELECT * FROM tracks "
                        "WHERE visibility='pending'"
                    )
                ],
                'reports': [
                    dict(t)
                    for t in c.execute(
                        'SELECT * FROM catalogue_reports '
                        'ORDER BY ts DESC'
                    )
                ]
            }

    @app.post('/api/admin/tracks/{tid}/approve')
    def approve(r: Request, tid: int, p: Reason):

        u = admin(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            t = lookup(c, tid)

            if t['visibility'] != 'pending':

                fail(
                    409, 'status',
                    'Track is not pending'
                )

            if c.execute(
                'SELECT 1 FROM tracks WHERE id<>? '
                'AND owner IS NULL '
                'AND (name_key=? OR sha256=?)',
                (tid, t['name_key'], t['sha256'])
            ).fetchone():

                fail(
                    409, 'duplicate',
                    'Public duplicate exists'
                )

            c.execute(
                "UPDATE tracks SET owner=NULL,"
                "visibility='public',"
                "moderation_reason=? WHERE id=?",
                (p.reason, tid)
            )

            c.execute(
                'INSERT OR REPLACE INTO releases VALUES(?,?)',
                (tid, time.time())
            )

            audit(
                c, u['id'], tid,
                'approve', p.reason
            )

        return {'ok': True}

    @app.post('/api/admin/tracks/{tid}/reject')
    def reject(r: Request, tid: int, p: Reason):

        u = admin(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            t = lookup(c, tid)

            if t['visibility'] != 'pending':
                fail(409, 'status', 'Track is not pending')

            c.execute(
                "UPDATE tracks SET visibility='rejected',"
                "moderation_reason=? WHERE id=?",
                (p.reason, tid)
            )

            audit(
                c, u['id'], tid,
                'reject', p.reason
            )

        return {'ok': True}

    def impact(c, tid):

        queries = {
            'playlists':
                'SELECT count(*) FROM playlist_items WHERE tid=?',
            'rooms':
                'SELECT count(*) FROM rooms WHERE tid=?',
            'likes':
                'SELECT count(*) FROM likes WHERE tid=?',
            'events':
                'SELECT count(*) FROM events WHERE tid=?'
        }

        return {
            k: c.execute(q, (tid,)).fetchone()[0]
            for k, q in queries.items()
        }

    @app.get('/api/tracks/{tid}/impact')
    def get_impact(r: Request, tid: int):

        u = current(r)

        with db() as c:

            t = lookup(c, tid)

            if (
                u['role'] != 'admin'
                and t['owner'] != u['id']
                and t['created_by'] != u['id']
            ):

                fail(404, 'not_found', 'Track not found')

            return impact(c, tid)

    def unlink(t):

        p = storage_path(t, ROOT, DATA)

        if p and p.is_relative_to(DATA.resolve()):
            p.unlink(missing_ok=True)

        if t.get('cover'):

            (
                folder / pathlib.Path(t['cover']).name
            ).unlink(missing_ok=True)

    def remove(c, t, u, reason, trash):

        tid = t['id']

        t = dict(t)

        c.execute(
            'INSERT INTO deleted_totals(uid,kind,n,seconds) '
            'SELECT uid,kind,count(*),sum(seconds) '
            'FROM events WHERE tid=? GROUP BY uid,kind '
            'ON CONFLICT(uid,kind) DO UPDATE SET '
            'n=n+excluded.n,seconds=seconds+excluded.seconds',
            (tid,)
        )

        c.execute(
            'UPDATE rooms SET tid=NULL,position=0,playing=0,'
            'updated=? WHERE tid=?',
            (time.time(), tid)
        )

        c.execute('DELETE FROM rec_log')

        if trash:

            c.execute(
                'INSERT INTO catalogue_trash VALUES(?,?,?,?)',
                (tid, json.dumps(t), reason, time.time())
            )

            c.execute(
                'INSERT OR REPLACE INTO catalogue_tombstone '
                'VALUES(?,?,?,?,?)',
                (
                    tid,
                    t['sha256'],
                    t['source'],
                    t['provider_id'],
                    t['name_key']
                )
            )

        c.execute(
            'DELETE FROM tracks WHERE id=?',
            (tid,)
        )

        audit(
            c,
            u['id'],
            tid,
            'takedown' if trash else 'delete',
            reason
        )

        return t

    @app.delete('/api/tracks/{tid}')
    def delete(r: Request, tid: int):

        u = current(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            t = lookup(c, tid)

            if (
                t['owner'] != u['id']
                and t['created_by'] != u['id']
            ):

                fail(
                    404,
                    'not_found',
                    'Track not found or requires admin takedown'
                )

            t = remove(
                c, t, u,
                'Owner permanent deletion',
                False
            )

        unlink(t)

        return {'ok': True}

    @app.post('/api/admin/tracks/{tid}/takedown')
    def takedown(r: Request, tid: int, p: Reason):

        u = admin(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            remove(
                c,
                lookup(c, tid),
                u,
                p.reason,
                True
            )

        return {'ok': True}

    @app.post('/api/admin/tracks/bulk-takedown')
    def bulk_delete(r: Request, p: BulkDelete):

        u = admin(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            for tid in set(p.ids):

                remove(
                    c,
                    lookup(c, tid),
                    u,
                    p.reason,
                    True
                )

        return {
            'count': len(set(p.ids))
        }

    @app.get('/api/admin/trash')
    def trash(r: Request):

        admin(r)

        with db() as c:

            return [
                metadata(json.loads(t['snapshot'])) | {
                    'reason': t['reason'],
                    'removed_at': t['removed_at']
                }
                for t in c.execute(
                    'SELECT * FROM catalogue_trash'
                )
            ]

    @app.post('/api/admin/tracks/{tid}/restore')
    def restore(r: Request, tid: int, p: Reason):

        u = admin(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            old = c.execute(
                'SELECT snapshot FROM catalogue_trash '
                'WHERE id=?',
                (tid,)
            ).fetchone()

            if not old:

                fail(
                    404,
                    'trash',
                    'Track not in trash'
                )

            t = json.loads(old[0])

            c.execute(
                'INSERT INTO tracks(' +
                ','.join(t) +
                ') VALUES(' +
                ','.join('?' for _ in t) +
                ')',
                tuple(t.values())
            )

            c.execute(
                'DELETE FROM catalogue_trash WHERE id=?',
                (tid,)
            )

            c.execute(
                'DELETE FROM catalogue_tombstone WHERE tid=?',
                (tid,)
            )

            audit(
                c, u['id'], tid,
                'restore', p.reason
            )

        return {'ok': True}

    @app.delete('/api/admin/tracks/{tid}/purge')
    def purge(r: Request, tid: int, p: Reason):

        u = admin(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            old = c.execute(
                'SELECT snapshot FROM catalogue_trash '
                'WHERE id=?',
                (tid,)
            ).fetchone()

            if not old:
                fail(404, 'trash', 'Track not in trash')

            t = json.loads(old[0])

            c.execute(
                'DELETE FROM catalogue_trash WHERE id=?',
                (tid,)
            )

            audit(
                c, u['id'], tid,
                'purge', p.reason
            )

        unlink(t)

        return {'ok': True}

    @app.post('/api/tracks/{tid}/report')
    def report(r: Request, tid: int, p: Reason):

        u = current(r)

        with db() as c:

            permitted(c, u['id'], tid)

            c.execute(
                'INSERT INTO catalogue_reports'
                '(uid,tid,reason,ts) VALUES(?,?,?,?)',
                (
                    u['id'],
                    tid,
                    p.reason,
                    time.time()
                )
            )

        return {'ok': True}

    @app.patch('/api/admin/reports/{rid}')
    def resolve(r: Request, rid: int, p: Reason):

        u = admin(r)

        with db() as c:

            t = c.execute(
                'SELECT tid FROM catalogue_reports '
                'WHERE id=?',
                (rid,)
            ).fetchone()

            if not t:
                fail(404, 'report', 'Report not found')

            c.execute(
                "UPDATE catalogue_reports "
                "SET status='resolved' WHERE id=?",
                (rid,)
            )

            audit(
                c, u['id'], t[0],
                'report_resolved', p.reason
            )

        return {'ok': True}

    @app.delete('/api/playlists/{pid}/items/{tid}')
    def remove_item(r: Request, pid: int, tid: int):

        u = current(r)

        with db() as c:

            if not c.execute(
                'SELECT 1 FROM playlists WHERE id=? AND uid=?',
                (pid, u['id'])
            ).fetchone():

                fail(
                    404,
                    'playlist',
                    'Playlist not found'
                )

            c.execute(
                'DELETE FROM playlist_items WHERE pid=? AND tid=?',
                (pid, tid)
            )

        return {'ok': True}

    @app.delete('/api/me/library/{tid}')
    def remove_library(r: Request, tid: int):

        u = current(r)

        with db() as c:

            c.execute(
                'DELETE FROM catalogue_library '
                'WHERE uid=? AND tid=?',
                (u['id'], tid)
            )

            c.execute(
                'DELETE FROM likes WHERE uid=? AND tid=?',
                (u['id'], tid)
            )

        return {'ok': True}

    @app.get('/api/me/library')
    def library(r: Request):

        u = current(r)

        with db() as c:

            return [
                metadata(t)
                for t in c.execute(
                    'SELECT t.* FROM tracks t '
                    'JOIN catalogue_library l ON l.tid=t.id '
                    'WHERE l.uid=?',
                    (u['id'],)
                )
            ]

    @app.get('/api/admin/catalogue-audit')
    def audit_list(r: Request):

        admin(r)

        with db() as c:

            return [
                dict(t)
                for t in c.execute(
                    'SELECT * FROM catalogue_audit '
                    'ORDER BY id DESC LIMIT 1000'
                )
            ]

    @app.post('/api/admin/tracks/import')
    def bulk_import(r: Request, p: Bulk):

        u = admin(r)

        errors = []
        valid = []

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            for n, row in enumerate(p.rows, 1):

                try:

                    tid = int(row['id'])

                    t = lookup(c, tid)

                    if t['owner'] is not None:

                        raise ValueError(
                            'Only public metadata may be edited'
                        )

                    v = Patch(
                        **{
                            k: v for k, v in row.items()
                            if k != 'id'
                        }
                    ).model_dump(exclude_none=True)

                    if not v:

                        raise ValueError(
                            'No metadata changes'
                        )

                    if any(
                        not v[k].strip()
                        for k in ('title', 'artist')
                        if k in v
                    ):

                        raise ValueError(
                            'Blank title/artist'
                        )

                    key = (
                        norm(v.get('artist', t['artist'])) +
                        '|' +
                        norm(v.get('title', t['title']))
                    )

                    if c.execute(
                        'SELECT 1 FROM tracks WHERE id<>? '
                        'AND owner IS NULL AND name_key=?',
                        (tid, key)
                    ).fetchone():

                        raise ValueError(
                            'Duplicate metadata'
                        )

                    if any(
                        x[0] != tid
                        and x[1].get('name_key') == key
                        for x in valid
                    ):

                        raise ValueError(
                            'Duplicate row metadata'
                        )

                    v['name_key'] = key

                    valid.append((tid, v))

                except Exception as e:

                    errors.append({
                        'row': n,
                        'message': str(e)[:300]
                    })

            if not p.dry_run and not (
                errors and p.all_or_nothing
            ):

                for tid, v in valid:

                    c.execute(
                        'UPDATE tracks SET ' +
                        ','.join(k + '=?' for k in v) +
                        ' WHERE id=?',
                        (*v.values(), tid)
                    )

                    audit(
                        c, u['id'], tid,
                        'bulk_edit', 'Metadata import'
                    )

            return {
                'dry_run': p.dry_run,
                'valid': len(valid),
                'errors': errors,
                'written': (
                    0 if p.dry_run
                    or errors and p.all_or_nothing
                    else len(valid)
                )
            }

    def account_cleanup(c, uid):

        removed = []

        for t in c.execute(
            'SELECT * FROM tracks WHERE created_by=? OR owner=?',
            (uid, uid)
        ).fetchall():

            removed.append(
                remove(
                    c,
                    t,
                    {'id': uid},
                    'Account deletion',
                    False
                )
            )

        for t in c.execute(
            'SELECT * FROM catalogue_trash'
        ).fetchall():

            x = json.loads(t['snapshot'])

            if (
                x.get('created_by') == uid
                or x.get('owner') == uid
            ):

                removed.append(x)

                c.execute(
                    'DELETE FROM catalogue_trash WHERE id=?',
                    (t['id'],)
                )

        return removed

    # ==========================================
    # SONIQ AI - Provider Search and Fallback
    # ==========================================

    # Provider results are fetched by the server.
    # Only metadata is stored.
    # Clients cannot inject their own audio URLs.

    from backend import providers

    with db() as c:

        c.execute('''
            CREATE TABLE IF NOT EXISTS provider_cache(
                source TEXT,
                provider_id TEXT,
                payload TEXT,
                expires REAL,
                PRIMARY KEY(source,provider_id)
            )
        ''')

    def expire_youtube_metadata():
        now = time.time()
        with db() as c:
            c.execute("DELETE FROM provider_cache WHERE source='youtube' AND expires<=?", (now,))
            c.execute(
                "UPDATE tracks SET title='Saved YouTube video', artist='YouTube', "
                "language='Other', name_key=NULL, provider_refreshed_at=NULL "
                "WHERE source='youtube' AND provider_refreshed_at<=?",
                (now - 29 * 86400,),
            )

    expire_youtube_metadata()
    next_youtube_cleanup = time.monotonic() + 3600

    @app.middleware('http')
    async def provider_metadata_retention(request, call_next):
        nonlocal next_youtube_cleanup
        now = time.monotonic()
        if now >= next_youtube_cleanup:
            from starlette.concurrency import run_in_threadpool
            next_youtube_cleanup = now + 3600
            await run_in_threadpool(expire_youtube_metadata)
        return await call_next(request)

    @app.get('/api/providers/options')
    def provider_options(r: Request):
        current(r)
        return {'youtube': bool(os.getenv('SONIQ_YOUTUBE_API_KEY'))}

    @app.get('/api/providers/search')
    def provider_search(
        r: Request,
        provider: str = 'itunes',
        q: str = '',
        language: str = 'Other'
    ):

        u = current(r)
        with db() as c:
            language_name = options(c, 'language').get(language.casefold())

        if (
            provider not in providers.SUPPORTED_PROVIDERS
            or not q.strip()
            or len(q) > 120
            or not language_name
        ):

            fail(
                400,
                'provider_query',
                'Invalid search'
            )

        language = language_name
        if provider == 'youtube':
            if not os.getenv('SONIQ_YOUTUBE_API_KEY'):
                fail(503, 'youtube_config', 'YouTube playback requires a server API key.')
            with db() as c:
                c.execute('BEGIN IMMEDIATE')
                cutoff = time.time() - 60
                key = f'youtube-search:{u["id"]}'
                c.execute('DELETE FROM auth_attempts WHERE k=? AND ts<=?', (key, cutoff))
                count = c.execute('SELECT count(*) FROM auth_attempts WHERE k=?', (key,)).fetchone()[0]
                if count >= 5:
                    fail(429, 'youtube_rate', 'Wait a minute before searching YouTube again.')
                c.execute('INSERT INTO auth_attempts VALUES(?,?)', (key, time.time()))

        try:

            # Automatic fallback is enabled for Deezer.
            # Other provider-specific searches remain unchanged.

            if provider == 'deezer':

                results = providers.search_with_fallback(
                    provider,
                    q,
                    language
                )

            else:

                results = providers.search(
                    provider,
                    q,
                    language
                )

        except Exception:

            fail(
                503,
                'provider_unavailable',
                'Provider unavailable or not configured'
            )

        # Cache each result using its actual provider.
        # A Deezer request may return iTunes or Jamendo tracks.

        with db() as c:

            expires = time.time() + 86400

            c.executemany(
                'INSERT OR REPLACE INTO provider_cache '
                'VALUES(?,?,?,?)',
                [
                    (
                        t['source'],
                        t['provider_id'],
                        json.dumps(t),
                        expires
                    )
                    for t in results
                ]
            )

            for track in results:
                if track['source'] == 'youtube':
                    c.execute(
                        "UPDATE tracks SET title=?, artist=?, language=?, name_key=?, provider_refreshed_at=? "
                        "WHERE source='youtube' AND provider_id=?",
                        (track['title'], track['artist'], track['language'],
                         norm(track['artist']) + '|' + norm(track['title']), time.time(), track['provider_id']),
                    )

        return results

    @app.post('/api/tracks/from-provider')
    def add_provider(r: Request, p: ProviderRef):

        u = current(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            # Prevent importing previously withdrawn tracks.

            if c.execute(
                'SELECT 1 FROM catalogue_tombstone '
                'WHERE source=? AND provider_id=?',
                (p.provider, p.provider_id)
            ).fetchone():

                fail(
                    409,
                    'tombstone',
                    'Track has been taken down'
                )

            # Reuse an existing public provider track.

            old = c.execute(
                'SELECT id FROM tracks '
                'WHERE source=? AND provider_id=? '
                'AND owner IS NULL',
                (p.provider, p.provider_id)
            ).fetchone()

            if old:

                tid = old[0]

            else:

                # Retrieve previously validated provider metadata.

                row = c.execute(
                    'SELECT payload FROM provider_cache '
                    'WHERE source=? AND provider_id=? AND expires>?',
                    (
                        p.provider,
                        p.provider_id,
                        time.time()
                    )
                ).fetchone()

                if not row:

                    fail(
                        404,
                        'provider_cache',
                        'Search the provider before adding this track'
                    )

                t = json.loads(row[0])

                # Verify that the cached provider identity matches
                # the requested provider reference.

                if (
                    t.get('source') != p.provider
                    or str(t.get('provider_id')) != p.provider_id
                ):

                    fail(
                        404,
                        'provider_cache',
                        'Provider reference mismatch. Search again.'
                    )

                key = (
                    norm(t['artist']) +
                    '|' +
                    norm(t['title'])
                )

                # Preserve existing takedown protections.

                if c.execute(
                    'SELECT 1 FROM catalogue_tombstone '
                    'WHERE name_key=?',
                    (key,)
                ).fetchone():

                    fail(
                        409,
                        'tombstone',
                        'Track has been taken down'
                    )

                # Prevent duplicates across providers.

                old = c.execute(
                    'SELECT id FROM tracks WHERE owner IS NULL '
                    "AND source <> 'youtube' AND ? <> 'youtube' "
                    'AND (name_key=? OR (isrc IS NOT NULL AND isrc=?))',
                    (p.provider, key, t.get('isrc'))
                ).fetchone()

                if old:

                    tid = old[0]

                else:

                    tid = next_id(c)

                    t.update(
                        id=tid,
                        name_key=key,
                        visibility='public',
                        path='',
                        owner=None,
                        mood_estimated=1
                    )

                    if p.provider == 'youtube':
                        t['provider_refreshed_at'] = time.time()

                    c.execute(
                        'INSERT INTO tracks(' +
                        ','.join(t) +
                        ') VALUES(' +
                        ','.join('?' for _ in t) +
                        ')',
                        tuple(t.values())
                    )

                    audit(
                        c,
                        u['id'],
                        tid,
                        'provider_reference',
                        'Provider metadata only'
                    )

            # Add the track to the user's library.

            c.execute(
                'INSERT OR IGNORE INTO catalogue_library '
                'VALUES(?,?)',
                (u['id'], tid)
            )

        return {'id': tid}

    # ==========================================
    # Playback Queue
    # ==========================================

    class QueueInput(BaseModel):

        tracks: list[int] = Field(
            default_factory=list,
            max_length=500
        )

    @app.get('/api/queue')
    def queue_read(r: Request):

        u = current(r)

        with db() as c:

            return [
                x['tid']
                for x in c.execute(
                    'SELECT tid FROM catalogue_queue '
                    'WHERE uid=? ORDER BY pos',
                    (u['id'],)
                )
            ]

    @app.put('/api/queue')
    def queue_write(r: Request, p: QueueInput):

        u = current(r)

        with db() as c:

            c.execute('BEGIN IMMEDIATE')

            for tid in p.tracks:

                permitted(c, u['id'], tid)

            c.execute(
                'DELETE FROM catalogue_queue WHERE uid=?',
                (u['id'],)
            )

            c.executemany(
                'INSERT INTO catalogue_queue VALUES(?,?,?)',
                [
                    (u['id'], tid, i)
                    for i, tid in enumerate(p.tracks)
                ]
            )

        return {'ok': True}

    @app.delete('/api/me/history/{tid}')
    def history_remove(r: Request, tid: int):

        u = current(r)

        with db() as c:

            c.execute(
                'DELETE FROM events WHERE uid=? AND tid=?',
                (u['id'], tid)
            )

        return {'ok': True}

    return {
        'upload': upload,
        'account_cleanup': account_cleanup,
        'unlink': unlink,
        'next_id': next_id,
        'audit': audit
    }


def storage_path(t, ROOT, DATA):

    p = t['path']

    if not p:
        return None

    base = (
        DATA
        if p.startswith(('public/', 'managed/'))
        else DATA / 'audio'
        if t['owner'] is not None
        else ROOT
    )

    result = (base / p).resolve()

    return (
        result
        if result.is_relative_to(base.resolve())
        else None
    )
