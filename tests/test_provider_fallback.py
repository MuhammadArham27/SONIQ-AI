
import httpx
import pytest

from backend import providers


def itunes_track():

    return {
        'kind': 'song',
        'trackId': 1001,
        'trackName': 'Demo Song',
        'artistName': 'Demo Artist',
        'collectionName': 'Demo Album',
        'primaryGenreName': 'Pop',
        'previewUrl': 'https://example.test/preview.mp3',
        'artworkUrl100': 'https://example.test/art.jpg',
        'trackViewUrl': 'https://example.test/track'
    }


def deezer_track():

    return {
        'id': 2001,
        'title': 'Demo Song',
        'artist': {
            'name': 'Demo Artist'
        },
        'album': {
            'title': 'Demo Album',
            'cover_medium': 'https://example.test/art.jpg'
        },
        'preview': 'https://example.test/preview.mp3',
        'link': 'https://example.test/track'
    }


def test_empty_deezer_falls_back_to_itunes(monkeypatch):

    def fake_fetch(url, params):

        if 'deezer' in url:
            return {'data': [], 'total': 285}

        return {'results': [itunes_track()]}

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'deezer', 'Demo'
    )

    assert len(tracks) == 1
    assert tracks[0]['source'] == 'itunes'


def test_deezer_timeout_fallback(monkeypatch):

    def fake_fetch(url, params):

        if 'deezer' in url:
            raise httpx.ReadTimeout('Timeout')

        return {'results': [itunes_track()]}

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'deezer', 'Demo'
    )

    assert len(tracks) == 1
    assert tracks[0]['source'] == 'itunes'


def test_deezer_api_error_fallback(monkeypatch):

    def fake_fetch(url, params):

        if 'deezer' in url:
            return {
                'error': {'message': 'Unavailable'}
            }

        return {'results': [itunes_track()]}

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'deezer', 'Demo'
    )

    assert tracks[0]['source'] == 'itunes'


def test_valid_deezer_prevents_fallback(monkeypatch):

    calls = []

    def fake_fetch(url, params):

        calls.append(url)

        return {'data': [deezer_track()]}

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'deezer', 'Demo'
    )

    assert len(tracks) == 1
    assert tracks[0]['source'] == 'deezer'
    assert len(calls) == 1


def test_duplicate_tracks_removed(monkeypatch):

    monkeypatch.setattr(
        providers,
        'fetch',
        lambda url, params: {
            'results': [
                itunes_track(),
                itunes_track()
            ]
        }
    )

    tracks = providers.search(
        'itunes', 'Demo'
    )

    assert len(tracks) == 1


def test_missing_preview_rejected():

    track = itunes_track()

    track['previewUrl'] = None

    assert providers.normalize(
        'itunes', track
    ) is None


def test_insecure_preview_rejected():

    track = itunes_track()

    track['previewUrl'] = (
        'http://example.test/preview.mp3'
    )

    assert providers.normalize(
        'itunes', track
    ) is None


def test_all_providers_unavailable(monkeypatch):

    monkeypatch.delenv(
        'SONIQ_JAMENDO_CLIENT_ID',
        raising=False
    )

    def fake_fetch(url, params):
        raise httpx.ConnectError('Unavailable')

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'deezer', 'Demo'
    )

    assert tracks == []


def test_jamendo_without_client_id_skipped(monkeypatch):

    monkeypatch.delenv(
        'SONIQ_JAMENDO_CLIENT_ID',
        raising=False
    )

    calls = []

    def fake_fetch(url, params):

        calls.append(url)

        return {'results': [itunes_track()]}

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'jamendo', 'Demo'
    )

    assert len(tracks) == 1
    assert tracks[0]['source'] == 'itunes'
    assert len(calls) == 1


def test_invalid_deezer_response_fallback(monkeypatch):

    def fake_fetch(url, params):

        if 'deezer' in url:
            return {'data': 'Invalid response'}

        return {'results': [itunes_track()]}

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'deezer', 'Demo'
    )

    assert tracks[0]['source'] == 'itunes'


def test_unknown_provider_rejected():

    with pytest.raises(ValueError):

        providers.search_with_fallback(
            'unknown', 'Demo'
        )


def test_provider_specific_search_preserved(monkeypatch):

    calls = []

    def fake_fetch(url, params):

        calls.append(url)

        return {'data': [], 'total': 285}

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search(
        'deezer', 'Demo'
    )

    assert tracks == []
    assert len(calls) == 1


def test_configured_jamendo_fallback(monkeypatch):

    monkeypatch.setenv(
        'SONIQ_JAMENDO_CLIENT_ID',
        'test-client-id'
    )

    def fake_fetch(url, params):

        if 'deezer' in url:
            return {'data': []}

        if 'itunes' in url:
            return {'results': []}

        return {
            'results': [{
                'id': 3001,
                'name': 'Demo Song',
                'artist_name': 'Demo Artist',
                'audio': 'https://example.test/audio.mp3',
                'shareurl': 'https://example.test/track',
                'license_ccurl':
                    'https://creativecommons.org/licenses/by/4.0/'
            }]
        }

    monkeypatch.setattr(
        providers, 'fetch', fake_fetch
    )

    tracks = providers.search_with_fallback(
        'deezer', 'Demo'
    )

    assert len(tracks) == 1
    assert tracks[0]['source'] == 'jamendo'


def test_malformed_track_rows_ignored(monkeypatch):

    monkeypatch.setattr(
        providers,
        'fetch',
        lambda url, params: {
            'data': [
                None,
                'invalid',
                {'artist': 'invalid'},
                deezer_track()
            ]
        }
    )

    tracks = providers.search(
        'deezer', 'Demo'
    )

    assert len(tracks) == 1
    assert tracks[0]['source'] == 'deezer'
