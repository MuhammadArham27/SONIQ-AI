"""SQLAlchemy Core repository for the appearance subsystem; legacy application is SQLite."""
import json, pathlib, hashlib, time, datetime
from typing import Literal
from sqlalchemy import (MetaData,Table,Column,Integer,String,Text,Boolean,DateTime,ForeignKey,UniqueConstraint,CheckConstraint,create_engine,event,select,insert,update,func)
from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from pydantic import BaseModel,Field
from fastapi import Request,HTTPException
from fastapi.responses import JSONResponse,Response,FileResponse
from theme_data import accent_text,contrast
ROOT=pathlib.Path(__file__).parent;DATA=json.loads((ROOT/'config/themes.json').read_text());META=MetaData()
from soniq.db.theme_schema_v1 import META,TABLES,catalog,colours,palettes,tints,langmap,settings,events,utc,schema_up,schema_down
def engine_for(path):
    e=create_engine(URL.create('sqlite',database=str(path)),poolclass=NullPool,connect_args={'timeout':15})
    @event.listens_for(e,'connect')
    def enforce(conn,_):conn.execute('PRAGMA foreign_keys=ON')
    return e

def seed(conn):
    def upsert(table,values,keys):
        stmt=sqlite_insert(table).values(**values);conn.execute(stmt.on_conflict_do_update(index_elements=keys,set_={k:getattr(stmt.excluded,k) for k in values if k not in keys}))
    for name,h in DATA['base_colours'].items():upsert(colours,{'name':name,'hex':h},['name'])
    ids=dict(conn.execute(select(colours.c.name,colours.c.id)).all())
    for slug,t in DATA['themes'].items():
        # Do not change catalogue creation timestamp on restart.
        if conn.execute(select(catalog.c.id).where(catalog.c.slug==slug)).first() is None:conn.execute(insert(catalog).values(slug=slug,name=t['name'],description=t['description']))
        tid=conn.scalar(select(catalog.c.id).where(catalog.c.slug==slug))
        for scheme,r in t['schemes'].items():
            for role,v in r.items():upsert(palettes,dict(theme_id=tid,scheme=scheme,role=role,**v),['theme_id','scheme','role'])
        for m,names in DATA['mood_colours'].items():
            for i,n in enumerate(names):upsert(tints,dict(theme_id=tid,mood=m,palette_colour_id=ids[n],position=i),['mood','theme_id','position'])
    for language,slug in DATA['language_map'].items():upsert(langmap,dict(language=language,theme_id=conn.scalar(select(catalog.c.id).where(catalog.c.slug==slug))),['language'])
def migrate(conn,revision="head",down=False):
    from alembic import command
    from alembic.config import Config
    cfg=Config();cfg.set_main_option("script_location",str(ROOT/"theme_migrations"));cfg.attributes["connection"]=conn
    (command.downgrade if down else command.upgrade)(cfg,revision)

class ThemeSettings(BaseModel):
    theme:str=Field(default='glacier-aurora',max_length=40)
    scheme:Literal['light','dark','system']='system'
    intensity:Literal['subtle','normal','vivid']='normal'
    follow_language:bool=False;follow_mood:bool=True;particles:bool=False;reduce_motion:bool=False;high_contrast:bool=False;large_text:bool=False
    accent:str|None=Field(default=None,max_length=40)
class Change(BaseModel):
    theme:str=Field(max_length=40);preview:bool=False;source:Literal['manual','language']='manual';track_id:int|None=None
class ThemeError(Exception):
    def __init__(self,status,code,message):self.status=status;self.code=code;self.message=message

def install(app,path,current,permitted,db):
    e=engine_for(path)
    with e.begin() as c:
        migrate(c);seed(c)
    @app.exception_handler(ThemeError)
    def error(r,ex):return JSONResponse({'error':{'code':ex.code,'message':ex.message}},ex.status)
    def uid(r):
        try:return current(r)['id']
        except HTTPException as ex:raise ThemeError(ex.status_code,'authentication_required','Please sign in')
    def read(c,u):
        row=c.execute(select(settings,catalog.c.slug,colours.c.name.label('accent_name')).join(catalog,settings.c.theme_id==catalog.c.id).outerjoin(colours,settings.c.accent_colour_id==colours.c.id).where(settings.c.user_id==u)).mappings().first()
        if not row:return ThemeSettings().model_dump()
        return {k:row[k] for k in ThemeSettings.model_fields if k not in ('theme','accent')}|{'theme':row['slug'],'accent':row['accent_name']}
    def validate(p):
        if p['theme'] not in DATA['themes']:raise ThemeError(422,'invalid_theme','Unknown theme')
        if p['accent'] is not None and p['accent'] not in DATA['base_colours']:raise ThemeError(422,'invalid_accent','Choose a palette colour')
    def write(c,u,p,source):
        validate(p);recent=c.scalar(select(func.count()).select_from(events).where(events.c.user_id==u,events.c.created_at>utc()-datetime.timedelta(minutes=1)))
        if recent>=60:raise ThemeError(429,"rate_limit","Too many appearance updates; retry in a minute")
        tid=c.scalar(select(catalog.c.id).where(catalog.c.slug==p['theme']));aid=c.scalar(select(colours.c.id).where(colours.c.name==p['accent'])) if p['accent'] else None
        v={k:x for k,x in p.items() if k not in ('theme','accent')}|dict(user_id=u,theme_id=tid,accent_colour_id=aid,updated_at=utc());stmt=sqlite_insert(settings).values(**v);c.execute(stmt.on_conflict_do_update(index_elements=['user_id'],set_={k:x for k,x in v.items() if k!='user_id'}));c.execute(insert(events).values(user_id=u,theme_id=tid,source=source))
    def cached(r,payload):
        tag='"'+hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()+'"';h={'ETag':tag,'Cache-Control':'public, max-age=300'}
        return Response(status_code=304,headers=h) if r.headers.get('if-none-match')==tag else JSONResponse(payload,headers=h)
    @app.get('/api/themes')
    def all_themes(r:Request):return cached(r,DATA)
    @app.get('/api/themes/{slug}')
    def one(r:Request,slug:str):
        if slug not in DATA['themes']:raise ThemeError(404,'invalid_theme','Unknown theme')
        return cached(r,DATA['themes'][slug])
    @app.get('/api/palette')
    def palette(r:Request):return cached(r,DATA['base_colours'])
    @app.get('/api/me/theme-settings')
    def get(r:Request):
        u=uid(r)
        with e.connect() as c:return read(c,u)
    @app.put('/api/me/theme-settings')
    def put(r:Request,p:ThemeSettings):
        u=uid(r);v=p.model_dump()
        with e.begin() as c:write(c,u,v,'settings')
        return v
    @app.post('/api/me/theme')
    def set_theme(r:Request,p:Change):
        u=uid(r)
        if p.theme not in DATA['themes']:raise ThemeError(422,'invalid_theme','Unknown theme')
        if p.source=='language':
            if p.track_id is None:raise ThemeError(422,'track_required','Track required')
            with db() as c:t=permitted(c,u,p.track_id);candidate=DATA['language_map'].get(t['language'])
            if candidate!=p.theme:raise ThemeError(422,'invalid_language_theme','Theme must match track language')
        with e.begin() as c:
            v=read(c,u)
            if p.source=='language':
                last=c.scalar(select(func.max(events.c.created_at)).where(events.c.user_id==u))
                if not v['follow_language'] or (last and (utc()-last.replace(tzinfo=datetime.timezone.utc)).total_seconds()<20):return v|{'reason':'Language following disabled or dwell time active'}
            v['theme']=p.theme
            if not p.preview:write(c,u,v,p.source)
        return v|{'preview':p.preview}
    @app.get('/api/me/theme/suggest')
    def suggest(r:Request,track_id:int|None=None):
        u=uid(r)
        with e.connect() as c:v=read(c,u)
        if track_id is not None and v['follow_language']:
            with db() as c:t=permitted(c,u,track_id);slug=DATA['language_map'].get(t['language'])
            if slug:return {'theme':slug,'reason':'Playing track language'}
        return {'theme':v['theme'],'reason':'Saved preference'}
    @app.get('/dev/themes')
    def guide():return FileResponse(ROOT/'static/themes.html')
