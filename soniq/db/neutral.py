"""Trusted local SQLite data exports. CSV cells contain typed JSON.
Do not import dumps from untrusted sources: schema.sql is executable SQL.
Exports include private account/session data; store securely and never publish.
"""
import base64,csv,hashlib,json,os,pathlib,sqlite3,tempfile
from contextlib import closing
from .tools import sqlite_path,connect_read,manifest,ident,encode

def file_hash(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def decode(v):
    o=json.loads(v)
    if isinstance(o,dict) and set(o)=={'blob'}:return base64.b64decode(o['blob'],validate=True)
    if o is None or isinstance(o,(str,int,float)):return o
    raise ValueError('Invalid typed cell')

def export_db(source,directory):
    path=sqlite_path(source);dest=pathlib.Path(directory).resolve()
    if not path.is_file():raise FileNotFoundError(path)
    dest.mkdir(mode=0o700,parents=False,exist_ok=False)
    # Publish manifest only after complete export; interrupted exports are rejected.
    with closing(connect_read(path)) as c:
        c.execute('BEGIN');expected=manifest(c)
        if expected['integrity']!='ok' or expected['foreign_key_errors']:raise ValueError('Database integrity check failed')
        schema=[{'type':t,'name':n,'sql':s} for t,n,s in c.execute("SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 WHEN 'view' THEN 2 ELSE 3 END,name")]
        (dest/'schema.sql').write_text('\n\n'.join(x['sql']+';' for x in schema)+'\n',encoding='utf-8')
        tables=[]
        for i,name in enumerate(expected['tables']):
            file=f'table-{i:03d}.csv';cur=c.execute('SELECT * FROM '+ident(name));cols=[x[0] for x in cur.description]
            with (dest/file).open('w',encoding='utf-8',newline='') as f:
                w=csv.writer(f);w.writerow(cols)
                for row in cur:w.writerow([json.dumps(encode(v),ensure_ascii=False,allow_nan=False) for v in row])
            tables.append({'name':name,'columns':cols,'file':file,'sha256':file_hash(dest/file)})
        sequences=c.execute('SELECT name,seq FROM sqlite_sequence ORDER BY name').fetchall() if c.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone() else []
        info={'format':'soniq-sqlite-neutral-v1','schema_sha256':file_hash(dest/'schema.sql'),'schema':schema,'tables':tables,'sequences':sequences,'verification':expected}
        (dest/'manifest.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
        c.rollback()
    return expected

def import_db(directory,target):
    root=pathlib.Path(directory).resolve();dest=sqlite_path(target)
    if dest.exists():raise FileExistsError('Refusing to overwrite database')
    m=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    if m.get('format')!='soniq-sqlite-neutral-v1' or file_hash(root/'schema.sql')!=m['schema_sha256']:raise ValueError('Invalid dump or schema hash mismatch')
    if (root/'schema.sql').read_text(encoding='utf-8')!='\n\n'.join(x['sql']+';' for x in m['schema'])+'\n':raise ValueError('Schema manifest mismatch')
    for i,t in enumerate(m['tables']):
        if t['file']!=f'table-{i:03d}.csv' or file_hash(root/t['file'])!=t['sha256']:raise ValueError('Table file checksum mismatch')
    dest.parent.mkdir(parents=True,exist_ok=True);fd,temp=tempfile.mkstemp(prefix='.soniq-import-',suffix='.db',dir=dest.parent);os.close(fd)
    try:
        with closing(sqlite3.connect(temp)) as c:
            # All data loaded before triggers, to preserve exact historical rows.
            c.execute('PRAGMA foreign_keys=OFF');c.execute('BEGIN IMMEDIATE')
            for item in m['schema']:
                if item['type']=='table':c.execute(item['sql'])
            for t in m['tables']:
                with (root/t['file']).open(encoding='utf-8',newline='') as f:
                    rows=csv.reader(f);header=next(rows)
                    if header!=t['columns']:raise ValueError('Column mismatch')
                    sql='INSERT INTO '+ident(t['name'])+'('+','.join(map(ident,header))+') VALUES('+','.join('?' for _ in header)+')'
                    c.executemany(sql,([decode(x) for x in row] for row in rows))
            if m['sequences']:
                c.execute('DELETE FROM sqlite_sequence');c.executemany('INSERT INTO sqlite_sequence(name,seq) VALUES(?,?)',m['sequences'])
            for item in m['schema']:
                if item['type']!='table':c.execute(item['sql'])
            actual=manifest(c)
            if actual!=m['verification']:raise ValueError('Restored data verification failed')
            c.commit();c.execute('PRAGMA foreign_keys=ON')
        os.link(temp,dest)
    finally:pathlib.Path(temp).unlink(missing_ok=True)
    return actual
