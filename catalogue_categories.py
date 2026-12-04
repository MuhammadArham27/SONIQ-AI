"""Shared options for listening preferences and administrator publishing."""
import unicodedata

from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

LIMITS = {'artist': 100, 'album': 100, 'language': 50, 'genre': 50, 'mood': 30, 'activity': 30}
DEFAULTS = {
    'album': ('Local releases',),
    'language': ('K-pop', 'Hindi', 'Telugu', 'English', 'Arabic', 'Tamil', 'Instrumental', 'Other', 'Unknown'),
    'genre': ('Other',),
    'mood': ('relaxed',),
    'activity': ('relax',),
}


def normalized(value):
    return ' '.join(unicodedata.normalize('NFKC', value).split())


def options(c, category):
    values = {}
    for row in c.execute('SELECT name FROM catalogue_categories WHERE category=?', (category,)):
        values[row[0].casefold()] = row[0]
    for name in DEFAULTS.get(category, ()):
        values.setdefault(name.casefold(), name)
    # Existing public catalogue metadata remains selectable after upgrading.
    for row in c.execute(f'SELECT DISTINCT {category} FROM tracks WHERE owner IS NULL'):
        if row[0]:
            name = normalized(row[0])
            if name and len(name) <= LIMITS[category]:
                values.setdefault(name.casefold(), name)
    return values


def resolve(c, category, value):
    name = options(c, category).get(normalized(value).casefold())
    if name is None:
        raise HTTPException(422, f'Choose a listed {category}.')
    return name


def listening_languages(c, selections):
    if not isinstance(selections, list) or len(selections) > 10:
        raise HTTPException(422, 'Choose up to 10 listening languages.')
    if any(not isinstance(value, str) or len(value) > LIMITS['language'] for value in selections):
        raise HTTPException(422, 'Choose only listed listening languages.')
    available = options(c, 'language')
    names = []
    for value in selections:
        name = available.get(normalized(value).casefold())
        if name is None:
            raise HTTPException(422, 'Choose only listed listening languages.')
        if name not in names:
            names.append(name)
    return names


class CategoryName(BaseModel):
    name: str = Field(max_length=100)


def install(app, db, admin):
    with db() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS catalogue_categories(
            category TEXT NOT NULL, name_key TEXT NOT NULL, name TEXT NOT NULL,
            PRIMARY KEY(category, name_key)
        )''')

    @app.get('/api/catalogue/languages')
    def languages():
        with db() as c:
            return sorted(options(c, 'language').values(), key=str.casefold)

    @app.get('/api/admin/catalogue/categories')
    def categories(r: Request):
        admin(r)
        with db() as c:
            return {key: sorted(options(c, key).values(), key=str.casefold) for key in LIMITS}

    @app.post('/api/admin/catalogue/categories/{category}')
    def create_category(category: str, payload: CategoryName, r: Request):
        admin(r)
        if category not in LIMITS:
            raise HTTPException(404, 'Unknown catalogue category.')
        name = normalized(payload.name)
        if (not name or len(name) > LIMITS[category]
                or any(unicodedata.category(char) in ('Cc', 'Cs') for char in name)):
            raise HTTPException(422, f'Enter a {category} name of 1–{LIMITS[category]} characters.')
        key = name.casefold()
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            existing = options(c, category).get(key)
            name = existing or name
            c.execute('INSERT OR IGNORE INTO catalogue_categories VALUES(?,?,?)', (category, key, name))
        return {'name': name}
