"""SQLite snapshot and verification utilities. No portable runtime claim.
The URL parser uses SQLAlchemy; SQLite online backups retain triggers and indexes.
Audio paths are metadata only: copy the separate authorized media tree yourself.
"""
from contextlib import closing
import base64, hashlib, json, pathlib, sqlite3, tempfile, os
from sqlalchemy.engine import make_url


def sqlite_path(url):
    u=make_url(url)
    if u.drivername != 'sqlite' or not u.database or u.database == ':memory:' or u.query:
        raise ValueError('Only local SQLite file URLs are supported by this release')
    return pathlib.Path(u.database).resolve()


def connect_read(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True, timeout=15)


def ident(name):
    return '"'+name.replace('"','""')+'"'


def encode(v):
    if isinstance(v,bytes):return {'blob':base64.b64encode(v).decode('ascii')}
    return v


def manifest(c):
    tables=[x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    out={}
    for table in tables:
        # Sorted canonical row encodings preserve duplicates, NULL, Unicode, blobs and integer precision.
        rows=sorted(json.dumps([encode(v) for v in row],ensure_ascii=False,separators=(',',':'),allow_nan=False) for row in c.execute('SELECT * FROM '+ident(table)))
        digest=hashlib.sha256()
        for row in rows:digest.update((row+'\n').encode('utf-8'))
        out[table]={'rows':len(rows),'sha256':digest.hexdigest()}
    schema=[list(x) for x in c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name")]
    sequences=[list(x) for x in c.execute('SELECT name,seq FROM sqlite_sequence ORDER BY name')] if c.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone() else []
    return {'tables':out,'schema_sha256':hashlib.sha256(json.dumps(schema,ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest(),'sequences':sequences,'integrity':c.execute('PRAGMA integrity_check').fetchone()[0],'foreign_key_errors':[list(x) for x in c.execute('PRAGMA foreign_key_check')]}


def transfer(source,target,dry_run=False):
    src,dst=sqlite_path(source),sqlite_path(target)
    if src==dst:raise ValueError('Source and destination must differ')
    if dst.exists():raise FileExistsError('Refusing to overwrite destination')
    if not src.is_file():raise FileNotFoundError(src)
    # Use a consistent online snapshot, then compare a separate copy of that snapshot.
    with tempfile.TemporaryDirectory() as td:
        snap=pathlib.Path(td)/'snapshot.db'
        with closing(connect_read(src)) as a, closing(sqlite3.connect(snap)) as b:a.backup(b)
        with closing(connect_read(snap)) as c:expected=manifest(c)
        if expected['integrity']!='ok' or expected['foreign_key_errors']:raise ValueError('Source integrity check failed')
        if dry_run:return {'dry_run':True,'source':expected,'destination':None}
        dst.parent.mkdir(parents=True,exist_ok=True)
        fd,temp=tempfile.mkstemp(prefix='.soniq-transfer-',suffix='.db',dir=dst.parent);os.close(fd)
        try:
            with closing(connect_read(snap)) as a, closing(sqlite3.connect(temp)) as b:a.backup(b)
            with closing(connect_read(pathlib.Path(temp))) as c:actual=manifest(c)
            if actual!=expected:raise ValueError('Snapshot verification failed')
            # Atomic no-overwrite publishing (hard link on same filesystem).
            os.link(temp,dst)
        finally:pathlib.Path(temp).unlink(missing_ok=True)
        return {'dry_run':False,'source':expected,'destination':actual,'verified':True}
