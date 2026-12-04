from backend import providers
from conftest import db

VIDEO_ID = 'AbCdEfGhI_1'


def video(video_id=VIDEO_ID, title='Original &amp; Official'):
    return {'id': {'videoId': video_id}, 'snippet': {
        'title': title, 'channelTitle': 'Artist Official', 'liveBroadcastContent': 'none',
    }}


def test_youtube_search_save_and_reopen(user_client, second_user, admin_client, monkeypatch):
    c = user_client
    monkeypatch.delenv('SONIQ_YOUTUBE_API_KEY', raising=False)
    assert c.get('/api/providers/options').json() == {'youtube': False}
    assert c.get('/api/providers/search', params={'provider': 'youtube', 'q': 'Original'}).status_code == 503
    monkeypatch.setenv('SONIQ_YOUTUBE_API_KEY', 'test-key')
    assert c.get('/api/providers/options').json() == {'youtube': True}
    response = admin_client.post('/api/admin/catalogue/categories/language', json={'name': 'Korean'})
    assert response.status_code == 200
    assert c.put('/api/preferences', json={'languages': ['Korean', 'Hindi', 'Tamil']}).status_code == 200
    queries = []

    def mock_fetch(url, params):
        assert url == 'https://www.googleapis.com/youtube/v3/search'
        queries.append(params)
        return {'items': [video(), video('invalid/path'), video('AbCdEfGhI_2')]}

    monkeypatch.setattr(providers, 'fetch', mock_fetch)
    ref = {'provider': 'youtube', 'provider_id': VIDEO_ID}
    assert c.post('/api/tracks/from-provider', json=ref).status_code == 404
    response = c.get('/api/providers/search', params={'provider': 'youtube', 'q': 'Original', 'language': 'Korean'})
    assert response.status_code == 200, response.text
    first, second = response.json()
    assert queries[0]['videoEmbeddable'] == 'true'
    assert queries[0]['relevanceLanguage'] == 'ko'
    assert first['source_url'] == 'https://www.youtube.com/watch?v=' + VIDEO_ID
    assert first['preview_url'] == ''
    assert first['title'] == 'Original & Official'
    assert first['language'] == 'Other'
    assert 'test-key' not in response.text
    r = c.post('/api/tracks/from-provider', json=ref)
    assert r.status_code == 200, r.text
    tid = r.json()['id']
    assert c.post('/api/tracks/from-provider', json=ref).json()['id'] == tid
    r = c.post('/api/tracks/from-provider', json=ref | {'provider_id': second['provider_id']})
    assert r.status_code == 200 and r.json()['id'] != tid
    assert c.get('/api/audio/' + str(tid)).status_code == 404
    assert second_user.get('/api/me/library').json() == []
    assert {t['provider_id'] for t in c.get('/api/me/library').json()} == {VIDEO_ID, second['provider_id']}
    with db() as conn:
        paths = conn.execute("SELECT path FROM tracks WHERE source='youtube'").fetchall()
        assert all(row[0] == '' for row in paths)
    assert c.delete('/api/me/library/' + str(tid)).status_code == 200
    assert admin_client.post('/api/admin/tracks/' + str(tid) + '/takedown',
                             json={'reason': 'Provider withdrew this video'}).status_code == 200
    assert c.post('/api/tracks/from-provider', json=ref).status_code == 409
