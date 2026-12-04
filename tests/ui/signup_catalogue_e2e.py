"""Browser regression for signup retry and administrator category publishing."""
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


def check(base, browser):
    admin = browser.new_context()
    page = admin.new_page()
    page.goto(base + '/admin/login')
    page.locator('input[name=email]').fill('admin@example.test')
    page.locator('input[name=password]').fill(PASSWORD)
    page.locator('#sq-admin-passwordvisibility').click()
    expect(page.locator('input[name=password]')).to_have_attribute('type', 'text')
    page.locator('#sq-admin-passwordvisibility').click()
    page.get_by_role('button', name='Log in as administrator').click()
    page.get_by_role('button', name='Add a song', exact=True).click()
    for key, value in {'artist': 'BTS', 'language': 'Korean'}.items():
        page.get_by_role('button', name='Create ' + key, exact=True).click()
        dialog = page.get_by_role('dialog')
        dialog.locator('input').fill(value)
        dialog.get_by_role('button', name='Create and select').click()
        expect(page.locator(f'select[name={key}]')).to_have_value(value)
    page.locator('input[name=file]').set_input_files(ROOT / 'demo' / '1.wav')
    page.locator('input[name=title]').fill('Browser catalogue test')
    page.locator('input[name=rights]').check()
    page.get_by_role('button', name='Publish', exact=True).click()
    expect(page.get_by_text('Browser catalogue test · BTS')).to_be_visible()
    admin.close()

    listener = browser.new_context(viewport={'width':390,'height':844})
    response = listener.request.post(base+'/api/register', headers=HEADERS, data={
        'email':'other@example.test','password':PASSWORD,'handle':'usedhandle',
    })
    assert response.ok, response.text()
    listener.clear_cookies()
    page = listener.new_page()
    page.goto(base + '/app#signup')
    page.locator('#email').fill('listener@example.test')
    next_step = page.locator('#sq-auth-next')
    next_step.click()
    page.locator('#password').fill(PASSWORD)
    page.locator('#passwordconfirm').fill(PASSWORD)
    page.locator('#sq-confirm-eye').click()
    expect(page.locator('#passwordconfirm')).to_have_attribute('type', 'text')
    page.locator('#sq-confirm-eye').click()
    next_step.click()
    page.locator('#name').fill('Test listener')
    page.locator('#socialhandle').fill('usedhandle')
    next_step.click()
    for language in ('English', 'Hindi', 'Korean'):
        page.get_by_role('button', name=language, exact=True).click()
    page.locator('#register').click()
    expect(page.locator('#autherror')).to_contain_text('handle is taken')
    expect(page.locator('#socialhandle')).to_be_focused()
    page.locator('#socialhandle').fill('fixedhandle')
    next_step.click()
    expect(page.locator('.sq-chips [aria-pressed=true]')).to_have_count(3)
    page.locator('#register').click()
    expect(page.locator('#shell')).to_be_visible()
    page.reload()
    expect(page.locator('#shell')).to_be_visible()
    assert listener.request.get(base + '/api/me').json()['prefs']['languages'] == ['English', 'Hindi', 'Korean']
    assert listener.request.get(base + '/admin').status == 403
    listener.close()


def main():
    with tempfile.TemporaryDirectory(prefix='soniq-browser-') as data:
        with socket.socket() as socket_:
            socket_.bind(('127.0.0.1', 0))
            port = socket_.getsockname()[1]
        env = {k:v for k,v in os.environ.items() if not k.startswith('SONIQ_') and k != 'DATABASE_URL'}
        env.update(SONIQ_DATA=data, SONIQ_ADMIN_EMAIL='admin@example.test', SONIQ_ADMIN_PASSWORD=PASSWORD)
        base = f'http://127.0.0.1:{port}'
        server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app:app', '--host', '127.0.0.1', '--port', str(port), '--log-level', 'warning'], cwd=ROOT, env=env)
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
            print('Browser signup retry, three-language persistence, account access, and admin create/select/publish passed.')
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == '__main__':
    main()
