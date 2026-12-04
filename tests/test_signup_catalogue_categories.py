from conftest import PW, db


def signup(client, email, **fields):
    return client.post('/api/register', json={'email': email, 'password': PW, **fields})


def test_signup_conflicts_are_actionable_and_retryable(client):
    assert signup(client, 'existing@example.test', handle='ListenerOne').status_code == 200
    client.cookies.clear()
    email_conflict = signup(client, ' EXISTING@example.test ', handle='newhandle')
    assert email_conflict.status_code == 409
    assert 'already uses this email' in email_conflict.json()['detail']
    handle_conflict = signup(client, 'new@example.test', handle='LISTENERONE')
    assert handle_conflict.status_code == 409
    assert 'handle is taken' in handle_conflict.json()['detail']
    assert client.get('/api/me').status_code == 401
    assert signup(client, 'new@example.test').status_code == 200
    with db() as c:
        assert c.execute("SELECT COUNT(*) FROM users WHERE email='new@example.test'").fetchone()[0] == 1


def test_languages_survive_signup_login_and_unrelated_updates(client, admin_client):
    created = admin_client.post('/api/admin/catalogue/categories/language', json={'name': 'Korean'})
    assert created.status_code == 200
    selected = ['English', 'Hindi', 'Telugu', 'Korean']
    r = signup(client, 'multilingual@example.test', languages=[*selected, 'english'])
    assert r.status_code == 200, r.text
    assert r.json()['prefs']['languages'] == selected
    client.cookies.clear()
    assert client.post('/api/login', json={'email': 'multilingual@example.test', 'password': PW}).status_code == 200
    assert client.put('/api/preferences', json={'theme': 'dark'}).json()['languages'] == selected
    assert client.get('/api/me').json()['prefs']['languages'] == selected
    assert client.put('/api/preferences', json={'languages': []}).json()['languages'] == []


def test_invalid_language_does_not_create_account(client):
    assert signup(client, 'invalid@example.test', languages=['missing language']).status_code == 422
    assert signup(client, 'invalid@example.test', languages=['Hindi'] * 11).status_code == 422
    assert signup(client, 'invalid@example.test', languages=['Hindi']).status_code == 200


def test_admin_creates_categories_and_publishes_selected_metadata(admin_client, user_client, seeded_tracks):
    root = '/api/admin/catalogue/categories'
    assert user_client.get(root).status_code == 403
    assert user_client.post(root + '/language', json={'name': 'Korean'}).status_code == 403
    assert admin_client.post(root + '/invalid', json={'name': 'Korean'}).status_code == 404
    assert admin_client.post(root + '/language', json={'name': '   '}).status_code == 422
    assert admin_client.post(root + '/mood', json={'name': 'x' * 31}).status_code == 422
    choices = {
        'artist': 'BTS', 'album': 'Test album', 'language': 'Korean',
        'genre': 'K-pop', 'mood': 'Uplifting', 'activity': 'Dancing',
    }
    for key, name in choices.items():
        result = admin_client.post(f'{root}/{key}', json={'name': f' {name} '})
        assert result.json() == {'name': name}
        again = admin_client.post(f'{root}/{key}', json={'name': name.lower()})
        assert again.json() == {'name': name}
        assert name in admin_client.get(root).json()[key]
    assert 'Korean' in user_client.get('/api/catalogue/languages').json()
    assert 'Korean' in user_client.put('/api/preferences', json={'languages': ['Korean']}).json()['languages']
    upload = {'file': ('test.wav', (seeded_tracks / '1.wav').read_bytes())}
    form = choices | {'title': 'Category test track', 'rights': 'yes', 'bpm': '114'}
    invalid = admin_client.post('/api/studio/admin/publish', files=upload, data=form | {'artist': 'Unknown test artist'})
    assert invalid.status_code == 422
    assert 'listed artist' in invalid.json()['detail']
    result = admin_client.post('/api/studio/admin/publish', files=upload, data=form)
    assert result.status_code == 200, result.text
    tid = result.json()['id']
    track = user_client.get(f'/api/tracks/{tid}').json()
    assert {key: track[key] for key in choices} == choices
    assert track['bpm'] == 114
    result = user_client.get('/api/recommend').json()
    assert 'Matches language: Korean' in next(t for t in result if t['id'] == tid)['reason']
    assert user_client.get(f'/api/audio/{tid}').status_code == 200
