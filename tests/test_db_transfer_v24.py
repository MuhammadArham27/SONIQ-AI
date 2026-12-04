import sqlite3, pathlib, pytest
from contextlib import closing
from app import DB,db
from soniq.db.tools import transfer,sqlite_path,manifest

def url(p):return 'sqlite:///'+str(p)
def test_snapshot_transfer_full_schema(user_client,tmp_path):
    with db() as c:
        c.execute("UPDATE users SET name=? WHERE email=?",('हिन्दी తెలుగు العربية 한국어 🎵','alice@example.test'))
        c.execute('CREATE TABLE transfer_probe(id INTEGER PRIMARY KEY AUTOINCREMENT,value TEXT,large INTEGER,payload TEXT,blob BLOB)')
        c.execute('INSERT INTO transfer_probe(value,large,payload,blob) VALUES(?,?,?,?)',(None,9223372036854775807,'{"key":"🎵"}',b'\x00\xff'))
        c.execute('INSERT INTO transfer_probe(value,large,payload,blob) VALUES(?,?,?,?)',('',-9223372036854775808,'{}',None))
    dest=tmp_path/'target.db';dry=transfer(url(DB),url(dest),True);assert not dest.exists()
    result=transfer(url(DB),url(dest));assert result['verified'];assert result['source']==result['destination']==dry['source']
    assert len(result['source']['tables'])>=55
    with closing(sqlite3.connect(dest)) as c:
        assert c.execute('SELECT value FROM transfer_probe ORDER BY id').fetchall()==[(None,),('',)]
        assert c.execute('INSERT INTO transfer_probe(value) VALUES(?)',('fresh',)).lastrowid==3
    with pytest.raises(FileExistsError):transfer(url(DB),url(dest))
    with pytest.raises(ValueError):transfer(url(DB),url(DB))
    # Ensure actual source did not change.
    with db() as c:assert c.execute('SELECT count(*) FROM transfer_probe').fetchone()[0]==2

def test_reject_unimplemented_dialects():
    with pytest.raises(ValueError,match='Only local SQLite'):sqlite_path('postgresql+psycopg://localhost/soniq')

def test_postgresql_matrix_unavailable():
    pytest.skip('PostgreSQL application adapter/Alembic migration not implemented; Docker and PostgreSQL driver not available in this environment')

def test_neutral_roundtrip_and_tamper(user_client,tmp_path):
    from soniq.db.neutral import export_db,import_db
    with db() as c:
        c.execute('CREATE TABLE transfer_probe(id INTEGER PRIMARY KEY AUTOINCREMENT,v TEXT,n INTEGER,j TEXT,b BLOB)')
        c.execute('INSERT INTO transfer_probe(v,n,j,b) VALUES(?,?,?,?)',('हिन्दी తెలుగు العربية 한국어 🎵',9223372036854775807,'{"time":"2026-12-04T11:20:00+05:30"}',b'\x00\xff'))
        c.execute('INSERT INTO transfer_probe(v,n,j,b) VALUES(?,?,?,?)',(None,None,'{}',None))
        c.execute('INSERT INTO transfer_probe(v) VALUES(?)',('',));c.execute('DELETE FROM transfer_probe WHERE id=3')
    directory=tmp_path/'dump';target=tmp_path/'restored.db'
    expected=export_db(url(DB),directory);assert import_db(directory,url(target))==expected
    with closing(sqlite3.connect(target)) as c:
        assert c.execute('INSERT INTO transfer_probe(v) VALUES(?)',('',)).lastrowid==4
        assert c.execute('SELECT count(*) FROM sqlite_master WHERE type="trigger"').fetchone()[0]>=7
    file=next(directory.glob('table-*.csv'));file.write_bytes(file.read_bytes()+b'tamper')
    with pytest.raises(ValueError,match='checksum'):import_db(directory,url(tmp_path/'bad.db'))
    assert not (tmp_path/'bad.db').exists()
