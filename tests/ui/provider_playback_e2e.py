"""Browser regression for YouTube search and library playback using a fixture."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import httpx
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = 'SignupTest123456'
HEADERS = {'X-Soniq-Request': '1'}
CHROMIUM = os.getenv('SONIQ_TEST_CHROMIUM')


SERVER = '''
from backend import providers
import uvicorn

def fetch_fixture(url, params):
    if url != "https://www.googleapis.com/youtube/v3/search":
        return {}
    return {"items":[{"id":{"videoId":"AbCdEfGhI_1"},"snippet":{
        "title":"Original Song","channelTitle":"Artist Official","liveBroadcastContent":"none"
    }}]}
providers.fetch = fetch_fixture
uvicorn.run("app:app", host="127.0.0.1", port=int(__import__("sys").argv[1]), log_level="warning")
'''


def check(base, browser):
    listener = browser.new_context()
    listener.route('https://www.youtube-nocookie.com/**', lambda route: route.fulfill(body='Fixture player'))
    response = listener.request.post(base+'/api/register', headers=HEADERS, data={
        'email':'provider@example.test','password':PASSWORD,'languages':['Hindi','Tamil','English'],
    })
    assert response.ok, response.text()
    page = listener.new_page()
    page.goto(base + '/app')
    page.locator('#nav [data-page="Search"]').click()
    page.get_by_role('button', name='Provider search', exact=True).click()
    for language in ('Hindi', 'Tamil', 'English'):
        expect(page.get_by_role('heading', name=language, exact=True)).to_be_visible()
    page.locator('#youtube-consent').check()
    page.get_by_role('button', name='Provider', exact=True).click()
    page.get_by_role('option', name='YouTube (full videos)', exact=True).click()
    with page.expect_request(lambda request: '/api/providers/search?' in request.url) as search:
        page.get_by_role('button', name='Browse Tamil online', exact=True).click()
    assert 'language=Tamil' in search.value.url
    expect(page.get_by_text('Original Song', exact=True)).to_be_visible()
    page.get_by_role('button', name='Play video', exact=True).click()
    expect(page.locator('dialog iframe')).to_have_attribute('src', 'https://www.youtube-nocookie.com/embed/AbCdEfGhI_1?autoplay=1')
    page.get_by_role('button', name='Cancel / close').click()
    page.get_by_role('button', name='Add to my library', exact=True).click()
    expect(page.get_by_role('button', name='Added to library', exact=True)).to_be_disabled()
    page.locator('#nav [data-page="Library"]').click()
    page.get_by_role('button', name='Play Original Song', exact=True).click()
    expect(page.locator('dialog iframe')).to_have_attribute('src', 'https://www.youtube-nocookie.com/embed/AbCdEfGhI_1?autoplay=1')
    page.get_by_role('button', name='Cancel / close').click()
    page.get_by_role('button', name='Remove from library', exact=True).click()
    expect(page.get_by_role('heading', name='Original Song', exact=True)).to_have_count(0)
    listener.close()


def main():
    with tempfile.TemporaryDirectory(prefix='soniq-browser-') as data:
        with socket.socket() as socket_:
            socket_.bind(('127.0.0.1', 0))
            port = socket_.getsockname()[1]
        env = {k:v for k,v in os.environ.items() if not k.startswith('SONIQ_') and k != 'DATABASE_URL'}
        env.update(SONIQ_DATA=data, SONIQ_YOUTUBE_API_KEY='fixture-key')
        base = f'http://127.0.0.1:{port}'
        server = subprocess.Popen([sys.executable, '-c', SERVER, str(port)], cwd=ROOT, env=env)
        try:
            for attempt in range(100):
                try:
                    if httpx.get(base + '/api/health', timeout=1).is_success:
                        break
                except httpx.HTTPError:
                    time.sleep(.2)
            else:
                raise RuntimeError('Server failed to start')
            with sync_playwright() as playwright:
                launch = {'executable_path': CHROMIUM} if CHROMIUM else {'channel': 'chromium'}
                browser = playwright.chromium.launch(headless=True, **launch)
                check(base, browser)
                browser.close()
            print('Browser provider search, language groups, player embedding, and library save, reopen and remove passed against a fixture.')
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == '__main__':
    main()
