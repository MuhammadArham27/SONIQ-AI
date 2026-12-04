
"""Real-browser catalogue lifecycle, isolated server."""

import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import re

import httpx
from playwright.sync_api import sync_playwright, expect

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'test-artifacts'


def run():
    OUT.mkdir(parents=True, exist_ok=True)

    issues = []
    screens = []

    with tempfile.TemporaryDirectory() as data:

        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]

        base = f'http://127.0.0.1:{port}'

        env = os.environ | {
            'SONIQ_DATA': data,
            'SONIQ_ADMIN_EMAIL': 'cat-admin@example.test',
            'SONIQ_ADMIN_PASSWORD': 'cat-admin-password-123'
        }

        env.pop('DATABASE_URL', None)

        proc = subprocess.Popen(
            [
                sys.executable, '-m', 'uvicorn',
                'app:app', '--host', '127.0.0.1',
                '--port', str(port)
            ],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        try:
            for _ in range(80):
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
                raise RuntimeError('Server did not start')

            with sync_playwright() as pw:

                browser = pw.chromium.launch(
                    headless=True,
                    executable_path=(
                        os.getenv('SONIQ_CHROMIUM')
                        or shutil.which('chromium')
                        or None
                    ),
                    args=[
                        '--no-sandbox',
                        '--autoplay-policy=no-user-gesture-required'
                    ]
                )

                for width, height in [(390, 844), (1440, 900)]:

                    for theme in ['dark', 'light']:

                        tag = f'{width}x{height}-{theme}'

                        ctx = browser.new_context(
                            viewport={
                                'width': width,
                                'height': height
                            },
                            reduced_motion='reduce'
                        )

                        ctx.tracing.start(
                            screenshots=True,
                            snapshots=True
                        )

                        page = ctx.new_page()

                        page.on(
                            'pageerror',
                            lambda e: issues.append(f'{tag}: {e}')
                        )

                        page.on(
                            'requestfailed',
                            lambda r: issues.append(
                                f'{tag}: {r.url}: {r.failure}'
                            )
                        )

                        page.on(
                            'console',
                            lambda m: issues.append(
                                f'{tag}: {m.text}'
                            ) if m.type == 'error'
                            and '401' not in m.text else None
                        )

                        try:

                            def shot(name):
                                path = OUT / f'{tag}-{name}.png'

                                page.screenshot(
                                    path=str(path),
                                    animations='disabled'
                                )

                                screens.append(path.name)

                            print(f'Testing {tag}', flush=True)

                            # User registration

                            page.goto(
                                base,
                                wait_until='networkidle'
                            )

                            page.evaluate(
                                '(t)=>document.body.classList.toggle'
                                '("light",t==="light")',
                                theme
                            )

                            shot('landing')

                            page.locator('#name').fill(
                                'Catalogue tester'
                            )

                            page.locator('#email').fill(
                                f'{tag}@example.test'
                            )

                            page.locator('#password').fill(
                                'catalogue-password-123'
                            )

                            page.locator('#register').click()

                            page.locator('#passwordconfirm').fill(
                                'catalogue-password-123'
                            )

                            page.locator('#register').click()

                            page.locator('#shell').wait_for(
                                state='visible'
                            )

                            page.locator(
                                '#content .track'
                            ).first.wait_for()

                            if theme == 'light':
                                page.locator('#toptheme').click()

                            print('User registration passed', flush=True)

                            # Upload song

                            page.locator(
                                '#nav [data-page="My uploads"]'
                            ).click()

                            page.locator('#cat-add').click()

                            form = page.locator('#cat-upload')

                            form.locator(
                                '[name=file]'
                            ).set_input_files(
                                str(ROOT / 'demo' / '1.wav')
                            )

                            form.locator('[name=title]').fill(
                                'Automated upload'
                            )

                            form.locator('[name=artist]').fill(
                                'Automated artist'
                            )

                            form.locator('[name=rights]').check()

                            shot('upload-modal')

                            form.locator('button').click()

                            row = page.locator('.cat-row').filter(
                                has_text='Automated upload'
                            )

                            row.wait_for()

                            shot('my-uploads')

                            print('Song upload passed', flush=True)

                            # Audio playback

                            row.get_by_role(
                                'button',
                                name='Play',
                                exact=True
                            ).click()

                            page.wait_for_function(
                                'document.querySelector("#audio")'
                                '.currentTime > 0.1',
                                timeout=10000
                            )

                            print('Audio playback passed', flush=True)

                            # Delete uploaded song

                            row.get_by_role(
                                'button',
                                name='Delete song'
                            ).click()

                            shot('delete-modal')

                            page.locator('[data-confirm]').click()

                            page.get_by_text(
                                'No uploads yet.'
                            ).wait_for()

                            assert not page.get_by_text(
                                'Automated upload',
                                exact=True
                            ).count()

                            shot('after-delete')

                            print('Song deletion passed', flush=True)

                            # Separate administrator login

                            page.goto(
                                base + '/admin/login',
                                wait_until='domcontentloaded'
                            )

                            page.locator(
                                'input[type="email"], '
                                'input[name="email"], #email'
                            ).first.fill(
                                'cat-admin@example.test'
                            )

                            page.locator(
                                'input[type="password"]'
                            ).first.fill(
                                'cat-admin-password-123'
                            )

                            page.get_by_role(
                                'button',
                                name=re.compile(
                                    r'sign\s*in|log\s*in|login|authenticate',
                                    re.I
                                )
                            ).first.click()

                            page.wait_for_url(
                                base + '/admin',
                                timeout=15000
                            )

                            print('Admin login passed', flush=True)

                            shot('admin-dashboard')

                            # Open administrator catalogue

                            page.locator('#menu').get_by_role(
                                'button',
                                name='Catalogue',
                                exact=True
                            ).click()

                            expect(
                                page.locator('#heading')
                            ).to_have_text('Catalogue')

                            expect(
                                page.locator('#status')
                            ).to_have_text('Ready')

                            response = ctx.request.get(
                                base + '/api/admin'
                            )

                            assert response.ok, response.text()

                            track = next(
                                t for t in response.json()['tracks']
                                if str(t['id']) == '1'
                            )

                            title = track['title']

                            track_row = page.locator(
                                '.admin-row'
                            ).filter(has_text=title)

                            expect(track_row).to_have_count(1)

                            shot('admin-catalogue')

                            # Administrator takedown

                            track_row.get_by_role(
                                'button',
                                name='Takedown',
                                exact=True
                            ).click()

                            page.locator('dialog input').fill(
                                'Automated moderation check'
                            )

                            page.locator('dialog').get_by_role(
                                'button',
                                name='Confirm',
                                exact=True
                            ).click()

                            expect(
                                page.locator('dialog')
                            ).to_have_count(0)

                            expect(track_row).to_have_count(0)

                            print('Admin takedown passed', flush=True)

                            # Verify Trash

                            page.locator('#menu').get_by_role(
                                'button',
                                name='Trash',
                                exact=True
                            ).click()

                            expect(
                                page.locator('#heading')
                            ).to_have_text('Trash')

                            expect(
                                page.locator('#status')
                            ).to_have_text('Ready')

                            trash_row = page.locator(
                                '.admin-row'
                            ).filter(has_text=title)

                            expect(trash_row).to_be_visible()

                            shot('trash')

                            print('Trash verification passed', flush=True)

                            # Restore song

                            trash_row.get_by_role(
                                'button',
                                name='Restore',
                                exact=True
                            ).click()

                            page.locator('dialog input').fill(
                                'Restore automated demo'
                            )

                            page.locator('dialog').get_by_role(
                                'button',
                                name='Confirm',
                                exact=True
                            ).click()

                            expect(
                                page.locator('dialog')
                            ).to_have_count(0)

                            expect(trash_row).to_have_count(0)

                            expect(
                                page.locator('#view')
                            ).to_have_text('No items.')

                            # Confirm restored song

                            page.locator('#menu').get_by_role(
                                'button',
                                name='Catalogue',
                                exact=True
                            ).click()

                            expect(
                                page.locator('.admin-row').filter(
                                    has_text=title
                                )
                            ).to_be_visible()

                            shot('restored-catalogue')

                            print('Song restoration passed', flush=True)

                            print(
                                f'{tag}: Workflow completed',
                                flush=True
                            )

                        except Exception as e:

                            issues.append(
                                f'{tag}: {type(e).__name__}: {e}'
                            )

                            ctx.tracing.stop(
                                path=str(
                                    OUT / f'{tag}-failure.zip'
                                )
                            )

                            raise

                        else:
                            ctx.tracing.stop()

                        finally:
                            ctx.close()

                browser.close()

        except Exception as e:
            issues.append(f'{type(e).__name__}: {e}')

        finally:
            proc.terminate()
            proc.wait(timeout=15)

    result = {
        'screenshots': screens,
        'issues': issues,
        'axe': 'Not implemented in this runner'
    }

    (OUT / 'catalogue-run.json').write_text(
        json.dumps(result, indent=2),
        encoding='utf-8'
    )

    print(json.dumps(result, indent=2))

    return int(bool(issues))


if __name__ == '__main__':
    sys.exit(run())
