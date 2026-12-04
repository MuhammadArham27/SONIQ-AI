from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app import app,db
from conftest import H

def test_concurrent_likes_and_plays(user_client):
    token=user_client.cookies.get('soniq_session');uid=user_client.get('/api/me').json()['id']
    def work(_):
        with TestClient(app,headers=H,cookies={'soniq_session':token}) as c:return c.post('/api/likes/1').status_code,c.post('/api/events',json={'tid':1,'kind':'play'}).status_code
    with ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(work,range(8)))
    assert all(x==(200,200) for x in out),out
    with db() as c:assert c.execute('select count(*) from likes where uid=?',(uid,)).fetchone()[0]==0;assert c.execute('select count(*) from events where uid=?',(uid,)).fetchone()[0]==8

def test_v1_migration(tmp_path):
    import sqlite3,subprocess,sys,os,pathlib,re
    root=pathlib.Path(__file__).resolve().parents[1];folder=tmp_path/'old';folder.mkdir();path=folder/'soniq.db'
    # Pre-Studio core tables, including legacy tracks without album/lyrics.
    source=(root/'app.py').read_text();schema=re.search(r"c\.executescript\('''(CREATE TABLE IF NOT EXISTS users.*?)'''\)",source,re.S).group(1)
    schema=schema.replace(",album TEXT DEFAULT 'Original demos',lyrics TEXT DEFAULT ''",'')
    with sqlite3.connect(path) as c:
        c.executescript(schema);c.execute("insert into users(id,email,name,pw) values(99,'old@example.test','Old user','legacy-hash')");c.execute("insert into tracks(id,title,artist,genre,language,mood,activity,bpm,energy,path) values(99,'Old track','Old artist','Jazz','Instrumental','relaxed','study',90,.5,'demo/1.wav')");c.execute("insert into likes values(99,99)")
    env=os.environ|{'SONIQ_DATA':str(folder),'SONIQ_ADMIN_EMAIL':'','SONIQ_ADMIN_PASSWORD':''};result=subprocess.run([sys.executable,'-c','import app'],cwd=root,env=env,capture_output=True,text=True,timeout=30);assert result.returncode==0,result.stderr
    with sqlite3.connect(path) as c:
        assert c.execute('select name from users where id=99').fetchone()[0]=='Old user';assert c.execute('select title,album,lyrics from tracks where id=99').fetchone()==('Old track','Original demos','');assert c.execute('select * from likes where uid=99').fetchone()==(99,99)
        tables={r[0] for r in c.execute("select name from sqlite_master where type='table'")};assert {'releases','settings','audit','audio_index','follows','recovery','dismissed','resolved','rec_log'}<=tables;assert c.execute("select name from sqlite_master where type='trigger' and name='track_release'").fetchone()
