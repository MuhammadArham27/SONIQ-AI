import os, tempfile, pathlib, sys, shutil, atexit
import pytest
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.modules.setdefault('conftest',sys.modules[__name__])
RUN=tempfile.TemporaryDirectory(prefix='soniq-tests-');atexit.register(RUN.cleanup)
os.environ.pop('DATABASE_URL',None)  # Never let test fixtures touch a configured real database.
os.environ['SONIQ_DATA']=RUN.name;os.environ['SONIQ_ADMIN_EMAIL']='admin@example.com';os.environ['SONIQ_ADMIN_PASSWORD']='test-admin-1234';os.environ.pop('SONIQ_OLLAMA_MODEL',None)
from app import app, DB, db
from fastapi.testclient import TestClient
from seed import generate
H={'X-Soniq-Request':'1'};PW='strongpass123';INITIAL=pathlib.Path(RUN.name)/'initial.db';shutil.copyfile(DB,INITIAL)
@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    shutil.copyfile(INITIAL,DB)
    for folder in ['audio','public','managed']:
        path=pathlib.Path(RUN.name)/folder
        if path.exists():shutil.rmtree(path)
        path.mkdir()
    def no_network(*args,**kwargs):raise AssertionError('Real network forbidden in tests')
    monkeypatch.setattr('urllib.request.urlopen',no_network)
    yield
    with db() as c:assert c.execute('PRAGMA foreign_key_check').fetchall()==[], 'Foreign key orphan detected'
@pytest.fixture
def client():
    with TestClient(app,headers=H) as c:yield c
@pytest.fixture
def user_client(client):
    r=client.post('/api/register',json={'email':'alice@example.test','password':PW,'name':'Alice'});assert r.status_code==200,r.text;return client
@pytest.fixture
def second_user():
    with TestClient(app,headers=H) as c:
        assert c.post('/api/register',json={'email':'bob@example.test','password':PW,'name':'Bob'}).status_code==200;yield c
@pytest.fixture
def admin_client():
    with TestClient(app,headers=H) as c:
        assert c.post('/api/login',json={'email':'admin@example.com','password':'test-admin-1234'}).status_code==200;yield c
@pytest.fixture(scope='session')
def seeded_tracks(tmp_path_factory):
    p=tmp_path_factory.mktemp('seed-audio');generate(p);return p
