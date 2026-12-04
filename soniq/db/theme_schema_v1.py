"""Frozen schema for the scoped appearance migration, revision theme_0001."""
import datetime
from sqlalchemy import MetaData,Table,Column,Integer,String,Text,Boolean,DateTime,ForeignKey,UniqueConstraint,CheckConstraint
META=MetaData()
# External dependencies created by the legacy bootstrap, excluded from theme migration.
users=Table('users',META,Column('id',Integer,primary_key=True));moods=Table('mood_catalog',META,Column('name',String(40),primary_key=True))
def fk(name,target,nullable=False,pk=False,delete='RESTRICT'):
    return Column(name,Integer,ForeignKey(target,ondelete=delete),nullable=nullable,primary_key=pk,index=not pk)
def idcol():return Column('id',Integer,primary_key=True)
def utc():return datetime.datetime.now(datetime.timezone.utc)
def ts(name='created_at'):return Column(name,DateTime(timezone=True),nullable=False,default=utc)
catalog=Table('theme_catalog',META,idcol(),Column('slug',String(40),unique=True,nullable=False),Column('name',String(80),nullable=False),Column('description',Text,nullable=False),Column('is_active',Boolean,nullable=False,default=True),ts())
colours=Table('palette_colours',META,idcol(),Column('name',String(40),unique=True,nullable=False),Column('hex',String(7),nullable=False),CheckConstraint("length(hex)=7 AND substr(hex,1,1)='#'",name='palette_hex_length'))
palettes=Table('theme_palettes',META,idcol(),fk('theme_id','theme_catalog.id',delete='CASCADE'),Column('scheme',String(5),nullable=False),Column('role',String(30),nullable=False),Column('hex',String(7),nullable=False),Column('is_derived',Boolean,nullable=False),Column('adjusted_from',String(40)),UniqueConstraint('theme_id','scheme','role'),CheckConstraint("scheme IN ('light','dark')"))
tints=Table('mood_theme_tints',META,idcol(),Column('mood',String(40),ForeignKey('mood_catalog.name',ondelete='RESTRICT'),nullable=False,index=True),fk('theme_id','theme_catalog.id',delete='CASCADE'),fk('palette_colour_id','palette_colours.id'),Column('position',Integer,nullable=False),UniqueConstraint('mood','theme_id','position'),CheckConstraint('position>=0'))
langmap=Table('language_theme_map',META,Column('language',String(20),primary_key=True),fk('theme_id','theme_catalog.id'),CheckConstraint("language IN ('K-pop','Hindi','Telugu','Arabic','English')"))
settings=Table('user_theme_settings',META,fk('user_id','users.id',pk=True,delete='CASCADE'),fk('theme_id','theme_catalog.id'),Column('scheme',String(6),nullable=False),Column('intensity',String(8),nullable=False),*[Column(k,Boolean,nullable=False) for k in ('follow_language','follow_mood','particles','reduce_motion','high_contrast','large_text')],fk('accent_colour_id','palette_colours.id',nullable=True),ts('updated_at'),CheckConstraint("scheme IN ('light','dark','system')"),CheckConstraint("intensity IN ('subtle','normal','vivid')"))
events=Table('theme_events',META,idcol(),fk('user_id','users.id',delete='CASCADE'),fk('theme_id','theme_catalog.id'),Column('mood',String(40),ForeignKey('mood_catalog.name',ondelete='RESTRICT'),index=True),Column('source',String(12),nullable=False),ts(),CheckConstraint("source IN ('manual','language','settings')"))
TABLES=[catalog,colours,palettes,tints,langmap,settings,events]

def schema_up(conn):META.create_all(conn,tables=TABLES)
def schema_down(conn):META.drop_all(conn,tables=TABLES)
