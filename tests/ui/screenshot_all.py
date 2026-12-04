
"""Render local pages in two themes and sizes using temporary data."""

import os
import sys
import pathlib
import subprocess
import tempfile
import time
import socket
import json
import traceback

from playwright.sync_api import sync_playwright
import httpx

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'screenshots'

OUT.mkdir(parents=True, exist_ok=True)

PAGES = [
    'Discover',
    'Library',
    'Favourites',
    'History',
    'Playlists',
    'AI DJ',
    'Listening rooms',
    'Analytics',
    'Import music',
    'Settings',
    'AI Studio',
    'Artists',
    'Music recognition',
    'Recap & insights',
    'Release radar',
    'Privacy & customization',
    'Search',
    'Now playing',
    'Feedback',
    'My uploads',
    'Provider search',
    'Friends',
    'Shared with you',
    'Lyrics',
    'AI playlist',
    'Artist application',
    'Audio preferences',
    'Mood themes'
]

ADMIN_EMAIL = 'ui-admin@example.test'
ADMIN_PW = 'ui-test-admin-12345'
USER_PW = 'ui-test-user-12345'

HEADERS = {'X-Soniq-Request': '1'}


def run():

    issues = []
    rendered = []

    with tempfile.TemporaryDirectory() as data:

        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]

        base = f'http://127.0.0.1:{port}'

        env = os.environ | {
            'SONIQ_DATA': data,
            'SONIQ_ADMIN_EMAIL': ADMIN_EMAIL,
            'SONIQ_ADMIN_PASSWORD': ADMIN_PW,
            'SONIQ_OLLAMA_MODEL': ''
        }

        env.pop('DATABASE_URL', None)

        proc = subprocess.Popen(
            [
                sys.executable,
                '-m',
                'uvicorn',
                'app:app',
                '--host',
                '127.0.0.1',
                '--port',
                str(port)
            ],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        try:

            # Wait for server startup

            for _ in range(100):

                try:

                    if httpx.get(
                        base + '/api/health',
                        timeout=0.5
                    ).status_code == 200:

                        break

                except httpx.HTTPError:
                    pass

                time.sleep(0.1)

            else:
                raise RuntimeError('Server startup failed')

            print('Server started successfully', flush=True)

            with sync_playwright() as p:

                # GPU-enabled Chromium

                browser = p.chromium.launch(
                    headless=True,
                    channel="chromium",
                    args=['--no-sandbox']
                )

                for width, height in [(390, 844), (1440, 900)]:

                    for theme in ['dark', 'light']:

                        tag = f'{width}x{height}-{theme}'

                        print(
                            f'\nTesting {tag}',
                            flush=True
                        )

                        context = browser.new_context(
                            viewport={
                                'width': width,
                                'height': height
                            },
                            color_scheme=theme,
                            reduced_motion='reduce'
                        )

                        context.tracing.start(
                            screenshots=True,
                            snapshots=True
                        )

                        page = context.new_page()

                        expected_auth_probe = True

                        # Error monitoring

                        page.on(
                            'pageerror',
                            lambda err: issues.append(
                                f'{tag} JS: {err}'
                            )
                        )

                        page.on(
                            'requestfailed',
                            lambda req: issues.append(
                                f'{tag} failed request: '
                                f'{req.url} {req.failure}'
                            )
                        )

                        def response(res):

                            if (
                                res.status >= 400
                                and not (
                                    res.status == 401
                                    and res.url.endswith('/api/me')
                                    and expected_auth_probe
                                )
                            ):

                                issues.append(
                                    f'{tag} HTTP '
                                    f'{res.status} {res.url}'
                                )

                        page.on('response', response)

                        def console(msg):

                            expected = (
                                expected_auth_probe
                                and '401' in msg.text
                                and msg.location.get(
                                    'url', ''
                                ).endswith('/api/me')
                            )

                            if msg.type == 'error' and not expected:

                                issues.append(
                                    f'{tag} console: {msg.text}'
                                    f' | Location: {msg.location}'
                                )

                        page.on('console', console)

                        def shot(name):

                            print(
                                f'{tag}: Capturing {name}',
                                flush=True
                            )

                            page.wait_for_timeout(60)

                            if page.evaluate(
                                'document.documentElement.scrollWidth '
                                '> innerWidth + 1'
                            ):

                                issues.append(
                                    f'{tag}/{name}: '
                                    'horizontal overflow'
                                )

                            filename = (
                                f'{tag}-'
                                f'{name.lower().replace(" & ", "-").replace(" ", "-")}'
                                '.png'
                            )

                            page.screenshot(
                                path=str(OUT / filename),
                                animations='disabled'
                            )

                            rendered.append(filename)

                        try:

                            # 1. Authentication screen

                            page.goto(
                                base,
                                wait_until='networkidle',
                                timeout=15000
                            )

                            page.evaluate(
                                """t => {
                                    document.body.classList.toggle(
                                        "light", t === "light"
                                    );
                                    document.body.classList.toggle(
                                        "dark", t === "dark"
                                    );
                                }""",
                                theme
                            )

                            shot('Auth')

                            expected_auth_probe = False

                            # 2. Register listener

                            email = (
                                f'ui-{width}-{theme}@example.test'
                            )

                            page.locator('#name').fill(
                                'Studio listener'
                            )

                            page.locator('#email').fill(email)

                            page.locator('#password').fill(
                                USER_PW
                            )

                            page.locator('#register').click()

                            page.locator('#passwordconfirm').fill(
                                USER_PW
                            )

                            page.locator('#register').click()

                            page.locator('#shell').wait_for(
                                state='visible'
                            )

                            page.locator(
                                '#content .track'
                            ).first.wait_for()

                            print(
                                'Listener registration passed',
                                flush=True
                            )

                            # 3. Configure v2.5 appearance engine

                            res = context.request.put(
                                base + '/api/me/theme-settings',
                                headers=HEADERS,
                                data={
                                    'theme': 'glacier-aurora',
                                    'scheme': theme,
                                    'intensity': 'vivid',
                                    'follow_mood': True,
                                    'particles': True,
                                    'reduce_motion': False
                                }
                            )

                            assert res.ok, res.text()

                            page.goto(
                                base + '/app',
                                wait_until='networkidle'
                            )

                            page.locator('#shell').wait_for(
                                state='visible'
                            )

                            page.wait_for_function(
                                """scheme => {
                                    const root =
                                        document.documentElement;

                                    return (
                                        root.dataset.themeReady === 'true'
                                        && root.dataset.scheme === scheme
                                        && root.dataset.theme === 'glacier-aurora'
                                    );
                                }""",
                                arg=theme,
                                timeout=15000
                            )

                            print(
                                f'{theme} appearance verified',
                                flush=True
                            )

                            # 4. Capture all listener pages

                            for name in PAGES:

                                print(
                                    f'Opening {name}',
                                    flush=True
                                )

                                page.locator(
                                    f'#nav [data-page="{name}"]'
                                ).click()

                                page.wait_for_function(
                                    """!document.querySelector(
                                        '#content [aria-busy=true]'
                                    )""",
                                    timeout=15000
                                )

                                page.wait_for_load_state(
                                    'networkidle'
                                )

                                if page.locator('#retryview').count():

                                    issues.append(
                                        f'{tag}/{name}: retry state: '
                                        + page.locator(
                                            '#content'
                                        ).inner_text()
                                    )

                                shot(name)

                            print(
                                'All listener pages captured',
                                flush=True
                            )

                            # 5. Administrator authentication

                            r = context.request.post(
                                base + '/api/portal/admin/login',
                                headers=HEADERS,
                                data={
                                    'email': ADMIN_EMAIL,
                                    'password': ADMIN_PW
                                }
                            )

                            assert r.status == 200, r.text()

                            page.goto(
                                base + '/admin',
                                wait_until='networkidle'
                            )

                            page.locator('#menu button').first.wait_for()

                            page.evaluate(
                                """t => document.body.classList.toggle(
                                    "light", t === "light"
                                )""",
                                theme
                            )

                            shot('Admin')

                            # 6. Styleguide

                            page.goto(
                                base + '/dev/styleguide',
                                wait_until='networkidle'
                            )

                            page.evaluate(
                                """t => document.body.classList.toggle(
                                    "light", t === "light"
                                )""",
                                theme
                            )

                            shot('Styleguide')

                            # 7. Mood guide

                            page.goto(
                                base + '/dev/moods',
                                wait_until='networkidle'
                            )

                            page.locator(
                                '.mood-example'
                            ).first.wait_for()

                            count = page.locator(
                                '.mood-example'
                            ).count()

                            assert count == 24, (
                                f'Expected 24 mood examples, got {count}'
                            )

                            shot('Mood guide')

                            # 8. Administrator login screen

                            page.goto(
                                base + '/admin/login',
                                wait_until='networkidle'
                            )

                            page.evaluate(
                                """t => document.body.classList.toggle(
                                    "light", t === "light"
                                )""",
                                theme
                            )

                            shot('Admin login')

                            print(
                                f'{tag}: Workflow completed',
                                flush=True
                            )

                        except Exception as exc:

                            issues.append(
                                f'{tag}: '
                                f'{type(exc).__name__}: {exc}'
                            )

                            context.tracing.stop(
                                path=str(
                                    OUT / f'{tag}-failure.zip'
                                )
                            )

                            raise

                        else:

                            context.tracing.stop()

                        finally:

                            context.close()

                browser.close()

        except Exception as exc:

            traceback.print_exc()

            issues.append(
                f'Runner stopped: '
                f'{type(exc).__name__}: {exc}'
            )

        finally:

            proc.terminate()
            proc.wait(timeout=15)

    # Verify screenshot count

    expected_count = (len(PAGES) + 5) * 4

    if len(rendered) != expected_count:

        issues.append(
            f'Expected {expected_count} screenshots, '
            f'captured {len(rendered)}'
        )

    # Generate screenshot report

    report = (
        '# Browser screenshot index\n\n'
        + '\n'.join(
            f'- `screenshots/{f}`'
            for f in rendered
        )
        + '\n\n## Issues\n'
        + (
            '\n'.join('- ' + x for x in issues)
            or 'None detected by this script.'
        )
        + '\n\nExpected initial unauthenticated '
        '/api/me 401 is exempted.\n'
    )

    (OUT.parent / 'SCREENSHOT_INDEX.md').write_text(
        report,
        encoding='utf-8'
    )

    result = {
        'expected': expected_count,
        'rendered': len(rendered),
        'issues': issues
    }

    (OUT / 'run.json').write_text(
        json.dumps(result, indent=2),
        encoding='utf-8'
    )

    print(
        json.dumps(result, indent=2)
    )

    return int(bool(issues))


if __name__ == '__main__':
    sys.exit(run())
