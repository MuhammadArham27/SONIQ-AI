import json,pytest
from app import db,DB,app
from themes import DATA,ThemeSettings,engine_for,schema_up,schema_down,seed,TABLES,migrate
from theme_data import BASE,build,measure,accent_text,contrast
from sqlalchemy import inspect
from fastapi.testclient import TestClient
from conftest import H,PW

EXPECTED=['#FFB3D1','#C9B6FF','#B8F2D8','#FFCBA4','#8A9A7B','#B5838D','#6F4E37','#7B4FB3','#D4A843','#E8899B','#1F6F78','#FFF0CC','#60A5FA','#A78BFA','#F0ABFC']
def test_palette_exact_and_contrast():
    assert list(DATA['base_colours'].values())==EXPECTED;assert DATA==build();assert len(DATA['themes'])==6
    assert set(DATA['language_map'])=={'K-pop','Hindi','Telugu','Arabic','English'}
    assert len(measure(DATA))==144
    for r in measure(DATA):
        assert min(r['text'],r['muted'],r['accent_contrast'])>=4.5,r
        assert r['focus']>=3,r
    for h in EXPECTED:assert contrast(h,accent_text(h))>=4.5
    for t in DATA['themes'].values():
        for r in t['schemes'].values():
            assert set(r)=={'bg','bg-alt','surface','surface-raised','border','text','text-muted','accent','accent-contrast','highlight','success','warning','danger','focus-ring','merge-a','merge-b','merge-c'}
            for v in r.values():assert v['adjusted_from'] in BASE if v['is_derived'] else v['hex'] in EXPECTED

def test_catalog_db_seed_and_indexes():
    with db() as c:
        assert dict(c.execute('SELECT name,hex FROM palette_colours'))==BASE
        actual={(x[0],x[1],x[2]):(x[3],bool(x[4]),x[5]) for x in c.execute('SELECT t.slug,p.scheme,p.role,p.hex,p.is_derived,p.adjusted_from FROM theme_palettes p JOIN theme_catalog t ON t.id=p.theme_id')}
        expect={(slug,s,k):(v['hex'],v['is_derived'],v['adjusted_from']) for slug,t in DATA['themes'].items() for s,r in t['schemes'].items() for k,v in r.items()};assert actual==expect
        assert dict(c.execute('SELECT m.language,t.slug FROM language_theme_map m JOIN theme_catalog t ON t.id=m.theme_id'))==DATA['language_map']
    i=inspect(engine_for(DB))
    for t in TABLES:
        assert i.get_pk_constraint(t.name)['constrained_columns']
        idx=[x['column_names'] for x in i.get_indexes(t.name)]+[i.get_pk_constraint(t.name)['constrained_columns']]
        for f in i.get_foreign_keys(t.name):assert any(x[:len(f['constrained_columns'])]==f['constrained_columns'] for x in idx),(t.name,f)

def test_theme_routes(client,user_client,second_user):
    a=user_client;b=second_user
    r=a.get('/api/themes');assert r.json()==DATA;assert a.get('/api/themes',headers={'If-None-Match':r.headers['etag']}).status_code==304
    assert a.get('/api/themes/candy-bloom').json()==DATA['themes']['candy-bloom'];assert a.get('/api/themes/unknown').status_code==404
    assert a.get('/api/palette').json()==BASE;assert a.get('/dev/themes').status_code==200
    with TestClient(app,headers=H) as guest:
        for method,path,payload in [('GET','/api/me/theme-settings',None),('PUT','/api/me/theme-settings',{}),('POST','/api/me/theme',{'theme':'candy-bloom'}),('GET','/api/me/theme/suggest',None)]:assert guest.request(method,path,json=payload).status_code==401
    s=ThemeSettings(theme='candy-bloom',scheme='light',accent='Bubblegum',large_text=True,follow_language=True).model_dump();assert a.put('/api/me/theme-settings',json=s).json()==s
    assert b.get('/api/me/theme-settings').json()==ThemeSettings().model_dump()
    assert a.post('/api/me/theme',json={'theme':'teal-oasis','preview':True}).json()['theme']=='teal-oasis';assert a.get('/api/me/theme-settings').json()==s
    assert a.put('/api/me/theme-settings',json=s|{'theme':"x' OR 1=1"}).json()['error']['code']=='invalid_theme'
    assert a.put('/api/me/theme-settings',json=s|{'accent':'#FFFFFF'}).json()['error']['code']=='invalid_accent'
    assert a.put('/api/me/theme-settings',json=s|{'scheme':'invalid'}).status_code==422
    assert a.get('/api/me/theme/suggest').json()['reason']=='Saved preference'
    assert a.post('/api/logout').status_code==200
    assert a.post('/api/login',json={'email':'alice@example.test','password':PW}).status_code==200
    assert a.get('/api/me/theme-settings').json()==s
    assert a.delete('/api/account').status_code==200
    with db() as c:
        assert c.execute('SELECT count(*) FROM user_theme_settings').fetchone()[0]==0;assert c.execute('SELECT count(*) FROM theme_events').fetchone()[0]==0

def test_language_switch_dwell(user_client):
    a=user_client
    with db() as c:c.execute("UPDATE tracks SET language='Arabic' WHERE id=1")
    a.put('/api/me/theme-settings',json={'follow_language':True});assert a.get('/api/me/theme/suggest?track_id=1').json()['theme']=='teal-oasis'
    p={'theme':'teal-oasis','source':'language','track_id':1};assert a.post('/api/me/theme',json=p).json()['theme']=='glacier-aurora'
    with db() as c:c.execute("UPDATE theme_events SET created_at='2000-01-01 00:00:00.000000'")
    assert a.post('/api/me/theme',json=p).json()['theme']=='teal-oasis'
    assert a.post('/api/me/theme',json=p|{'theme':'candy-bloom'}).status_code==422

def test_theme_schema_down_up(tmp_path):
    e=engine_for(tmp_path/'legacy.db')
    with e.begin() as c:
        c.exec_driver_sql('CREATE TABLE users(id INTEGER PRIMARY KEY)');c.exec_driver_sql('CREATE TABLE mood_catalog(name TEXT PRIMARY KEY)');c.exec_driver_sql('INSERT INTO users VALUES(123)');c.exec_driver_sql('INSERT INTO mood_catalog VALUES (?)',[ (m,) for m in DATA['mood_colours']]);migrate(c);seed(c);assert c.exec_driver_sql("SELECT version_num FROM theme_schema_revision").scalar()=="theme_0001";migrate(c,"base",True);assert c.exec_driver_sql('SELECT id FROM users').scalar()==123;migrate(c);seed(c);assert c.exec_driver_sql('SELECT count(*) FROM theme_catalog').scalar()==6
