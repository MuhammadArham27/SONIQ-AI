
"""Metadata only. Audio bytes are never fetched or stored by the server."""

import html
import logging
import os
import re

import httpx

from urllib.parse import urlparse


logger = logging.getLogger(__name__)

SUPPORTED_PROVIDERS = (
    'itunes',
    'deezer',
    'jamendo',
    'youtube',
)

COUNTRIES = {
    'K-pop': 'IN',
    'Hindi': 'IN',
    'Telugu': 'IN',
    'Arabic': 'AE',
    'English': 'US'
}


YOUTUBE_LANGUAGE_CODES = {
    'Arabic': 'ar', 'English': 'en', 'Hindi': 'hi', 'Japanese': 'ja',
    'K-pop': 'ko', 'Korean': 'ko', 'Punjabi': 'pa', 'Spanish': 'es',
    'Tamil': 'ta', 'Telugu': 'te', 'Urdu': 'ur',
}
YOUTUBE_LANGUAGE_NAMES = {
    code: name for name, code in YOUTUBE_LANGUAGE_CODES.items() if name != 'K-pop'
}


class ProviderResponseError(ValueError):
    pass


def https(v):
    if not isinstance(v, str):
        return ''

    try:
        parsed = urlparse(v)

        if parsed.scheme == 'https' and parsed.hostname:
            return v

    except ValueError:
        pass

    return ''


def fetch(url, params):
    with httpx.Client(
        timeout=8,
        follow_redirects=False
    ) as client:

        response = client.get(
            url,
            params=params
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise ProviderResponseError(
                'Invalid provider response'
            )

        return data


def normalize(provider, row, language='Other'):

    if not isinstance(row, dict):
        return None

    if provider == 'itunes':

        if row.get('kind') != 'song':
            return None

        d = {
            'provider_id': str(row.get('trackId') or ''),
            'title': row.get('trackName'),
            'artist': row.get('artistName'),
            'album': row.get('collectionName', ''),
            'genre': row.get('primaryGenreName', 'Other'),
            'preview_url': row.get('previewUrl'),
            'artwork_url': row.get('artworkUrl100'),
            'source_url': row.get('trackViewUrl'),
            'isrc': row.get('isrc'),
            'licence': 'iTunes promotional preview only'
        }

    elif provider == 'deezer':

        artist = row.get('artist') or {}
        album = row.get('album') or {}

        if not isinstance(artist, dict):
            return None

        if not isinstance(album, dict):
            return None

        d = {
            'provider_id': str(row.get('id') or ''),
            'title': row.get('title'),
            'artist': artist.get('name'),
            'album': album.get('title', ''),
            'genre': 'Other',
            'preview_url': row.get('preview'),
            'artwork_url': album.get('cover_medium'),
            'source_url': row.get('link'),
            'isrc': row.get('isrc'),
            'licence': 'Deezer preview only'
        }

    elif provider == 'youtube':
        identity = row.get('id')
        snippet = row.get('snippet')
        if not isinstance(identity, dict) or not isinstance(snippet, dict):
            return None
        video_id = identity.get('videoId')
        if not isinstance(video_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
            return None
        title, channel = snippet.get('title'), snippet.get('channelTitle')
        if not isinstance(title, str) or not isinstance(channel, str):
            return None
        if snippet.get('liveBroadcastContent', 'none') != 'none':
            return None
        code = snippet.get('defaultAudioLanguage') or ''
        detected = YOUTUBE_LANGUAGE_NAMES.get(code.lower().split('-')[0]) if isinstance(code, str) else None
        language = detected or 'Other'
        d = {
            'provider_id': video_id,
            'title': html.unescape(title).strip()[:100],
            'artist': html.unescape(channel).strip()[:100],
            'album': '',
            'genre': 'Other',
            'preview_url': '',
            'artwork_url': '',
            'source_url': f'https://www.youtube.com/watch?v={video_id}',
            'isrc': None,
            'licence': 'YouTube embedded playback',
        }

    elif provider == 'jamendo':

        licence = row.get('license_ccurl') or ''

        if not isinstance(licence, str):
            return None

        if not licence.startswith(
            'https://creativecommons.org/licenses/'
        ):
            return None

        d = {
            'provider_id': str(row.get('id') or ''),
            'title': row.get('name'),
            'artist': row.get('artist_name'),
            'album': row.get('album_name', ''),
            'genre': 'Other',
            'preview_url': row.get('audio'),
            'artwork_url': row.get('image'),
            'source_url': row.get('shareurl'),
            'isrc': None,
            'licence': licence
        }

    else:
        return None

    for key in (
        'preview_url',
        'artwork_url',
        'source_url'
    ):
        d[key] = https(d[key])

    required = (
        'provider_id',
        'title',
        'artist',
        'source_url'
    )
    if provider != 'youtube':
        required += ('preview_url',)

    if not all(
        isinstance(d.get(key), str)
        and d[key].strip()
        for key in required
    ):
        return None

    return d | {
        'source': provider,
        'language': language,
        'mood': 'relaxed',
        'activity': 'relax',
        'bpm': 90,
        'energy': 0.5,
        'lyrics': '',
        'bpm_estimated': 1
    }


def search(provider, q, language='Other', limit=10):
    """Search one provider without silently substituting another."""

    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError('Unknown provider')

    limit = min(25, max(1, limit))

    fetch_limit = min(
        100,
        max(20, limit * 4)
    )

    if provider == 'itunes':

        response = fetch(
            'https://itunes.apple.com/search',
            {
                'term': q,
                'media': 'music',
                'entity': 'song',
                'limit': fetch_limit,
                'country': COUNTRIES.get(language, 'US')
            }
        )

        raw = response.get('results', [])

    elif provider == 'deezer':

        response = fetch(
            'https://api.deezer.com/search',
            {
                'q': q,
                'limit': fetch_limit
            }
        )

        if response.get('error'):

            logger.warning(
                'Deezer returned an API error'
            )

            return []

        raw = response.get('data', [])

        if not raw:
            logger.warning(
                'Deezer returned no tracks; reported total=%s',
                response.get('total')
            )

    elif provider == 'youtube':
        key = os.getenv('SONIQ_YOUTUBE_API_KEY')
        if not key:
            raise ValueError('YouTube API key not configured')
        code = YOUTUBE_LANGUAGE_CODES.get(language)
        query = q.strip()
        if language not in ('Other', 'Unknown'):
            query += ' ' + language
        params = {
            'key': key,
            'part': 'snippet',
            'type': 'video',
            'videoCategoryId': '10',
            'videoEmbeddable': 'true',
            'videoSyndicated': 'true',
            'maxResults': fetch_limit if fetch_limit <= 50 else 50,
            'q': query + ' official audio',
        }
        if code:
            params['relevanceLanguage'] = code
        response = fetch('https://www.googleapis.com/youtube/v3/search', params)
        raw = response.get('items', [])

    elif provider == 'jamendo':

        key = os.getenv(
            'SONIQ_JAMENDO_CLIENT_ID'
        )

        if not key:
            raise ValueError(
                'Jamendo client ID not configured'
            )

        response = fetch(
            'https://api.jamendo.com/v3.0/tracks/',
            {
                'client_id': key,
                'search': q,
                'limit': fetch_limit,
                'format': 'json'
            }
        )

        raw = response.get('results', [])

    if not isinstance(raw, list):
        raise ProviderResponseError(
            f'{provider}: invalid track list'
        )

    results = []
    seen = set()

    for row in raw:

        track = normalize(
            provider,
            row,
            language
        )

        if track is None:
            continue

        identity = (
            track['source'],
            track['provider_id']
        )

        if identity in seen:
            continue

        seen.add(identity)

        results.append(track)

        if len(results) >= limit:
            break

    logger.info(
        '%s/%s: received=%s, accepted=%s',
        provider,
        language,
        len(raw),
        len(results)
    )

    return results


def search_with_fallback(
    provider,
    q,
    language='Other',
    limit=10
):
    """
    Search the requested provider first.

    If it is unavailable or returns no usable tracks,
    try alternative configured providers.

    Returned tracks retain their actual provider identity.
    """

    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError('Unknown provider')

    candidates = [provider]

    if provider != 'itunes':
        candidates.append('itunes')

    if (
        provider != 'jamendo'
        and os.getenv('SONIQ_JAMENDO_CLIENT_ID')
    ):
        candidates.append('jamendo')

    for candidate in candidates:

        if (
            candidate == 'jamendo'
            and not os.getenv('SONIQ_JAMENDO_CLIENT_ID')
        ):
            continue

        try:

            results = search(
                candidate,
                q,
                language,
                limit
            )

        except (httpx.HTTPError, ValueError) as error:

            logger.warning(
                'Provider %s unavailable: %s',
                candidate,
                type(error).__name__
            )

            continue

        if results:

            if candidate != provider:
                logger.info(
                    'Provider fallback: %s -> %s',
                    provider,
                    candidate
                )

            return results

        logger.info(
            'Provider %s returned no usable tracks',
            candidate
        )

    logger.warning(
        'No usable tracks from configured providers'
    )

    return []
