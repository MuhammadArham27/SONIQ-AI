
"""Real Chromium mood and appearance integration tests."""

import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import traceback

import httpx
from playwright.sync_api import sync_playwright, expect

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'test-artifacts' / 'mood'

CONFIG = json.loads(
    (ROOT / 'config/moods.json').read_text(encoding='utf-8')
)

THEMES = json.loads(
    (ROOT / 'config/themes.json').read_text(encoding='utf-8')
)

HEADERS = {'X-Soniq-Request': '1'}


def mix(a, b, strength):
    return '#' + ''.join(
        f'{int(int(a[i:i+2], 16) * (1-strength) + int(b[i:i+2], 16) * strength + 0.5):02x}'
        for i in (1, 3, 5)
    )


def run():

    OUT.mkdir(parents=True, exist_ok=True)

    screens = []
    issues = []
    fps = {}

    with tempfile.TemporaryDirectory() as data:

        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]

        base = f'http://127.0.0.1:{port}'

        env = os.environ | {
            'SONIQ_DATA': data,
            'SONIQ_ADMIN_EMAIL': '',
            'SONIQ_ADMIN_PASSWORD': '',
            'SONIQ_OLLAMA_MODEL': ''
        }

        env.pop('DATABASE_URL', None)

        server = subprocess.Popen(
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

            with sync_playwright() as p:

                browser = p.chromium.launch(
    headless=True,
    channel="chromium",
    args=['--no-sandbox']
)

                for width, height in [(390, 844), (1440, 900)]:

                    for theme in ['dark', 'light']:

                        tag = f'{width}x{height}-{theme}'

                        print(f'\nTesting {tag}', flush=True)

                        ctx = browser.new_context(
                            viewport={
                                'width': width,
                                'height': height
                            },
                            color_scheme=theme,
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
    f'{tag}: {m.text} | Location: {m.location}'
) if m.type == 'error' else None
                        )

                        page.on(
                            'response',
                            lambda r: issues.append(
                                f'{tag}: HTTP {r.status} {r.url}'
                            ) if r.status >= 400 else None
                        )

                        try:

                            def shot(name, full=False):
                                path = OUT / f'{tag}-{name}.png'

                                page.screenshot(
                                    path=str(path),
                                    full_page=full,
                                    animations='disabled'
                                )

                                screens.append(path.name)

                            # 1. Mood showcase

                            page.goto(
                                base + '/dev/moods',
                                wait_until='networkidle'
                            )

                            expect(
                                page.locator('.mood-example')
                            ).to_have_count(24)

                            for name, d in CONFIG.items():

                                sample = page.locator(
                                    '.mood-example'
                                ).filter(
                                    has=page.get_by_role(
                                        'heading',
                                        name=f'{name} / {theme}',
                                        exact=True
                                    )
                                )

                                actual = sample.evaluate(
                                    """e => getComputedStyle(e)
                                    .getPropertyValue('--a').trim()"""
                                )

                                expected = d[theme]['gradient'][0]

                                assert actual.lower() == expected.lower(), (
                                    f'{name}: guide colour mismatch. '
                                    f'Expected {expected}, got {actual}'
                                )

                            shot('guide', full=True)

                            print('Mood showcase passed', flush=True)

                            # 2. Register isolated test user

                            res = ctx.request.post(
                                base + '/api/register',
                                headers=HEADERS,
                                data={
                                    'email': f'{tag}@mood.example.test',
                                    'password': 'mood-test-password-123',
                                    'name': 'Mood tester'
                                }
                            )

                            assert res.ok, res.text()

                            print('Registration passed', flush=True)

                            # 3. Configure mood preferences

                            res = ctx.request.put(
                                base + '/api/me/mood-settings',
                                headers=HEADERS,
                                data={
                                    'enabled': True,
                                    'intensity': 'vivid',
                                    'dwell_seconds': 0,
                                    'particles': True
                                }
                            )

                            assert res.ok, res.text()

                            # Configure the v2.5 appearance engine

                            res = ctx.request.put(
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

                            print('Appearance settings saved', flush=True)

                            # 4. Open listener portal

                            page.goto(
                                base + '/app',
                                wait_until='networkidle'
                            )

                            page.locator('#shell').wait_for(
                                state='visible'
                            )

                            page.locator('#mood-select').wait_for()

                            page.wait_for_function(
                                """scheme => {
                                    const root = document.documentElement;
                                    return root.dataset.themeReady === 'true'
                                        && root.dataset.scheme === scheme
                                        && root.dataset.theme === 'glacier-aurora';
                                }""",
                                arg=theme,
                                timeout=15000
                            )

                            roles = THEMES['themes'][
                                'glacier-aurora'
                            ]['schemes'][theme]

                            # 5. Check every manually selectable mood

                            for name in CONFIG:

                                if name == 'auto':
                                    continue

                                print(
                                    f'Checking mood: {name}',
                                    flush=True
                                )

                                page.locator(
                                    '#mood-select'
                                ).select_option(name)

                                page.wait_for_function(
                                    """m => document.documentElement
                                    .dataset.mood === m""",
                                    arg=name,
                                    timeout=10000
                                )

                                colours = THEMES['mood_colours'][name]

                                expected = {}

                                for i, letter in enumerate('abc'):

                                    role = f'merge-{letter}'

                                    if colours:
                                        colour = THEMES['base_colours'][
                                            colours[i % len(colours)]
                                        ]

                                        expected[
                                            f'--brand-{role}'
                                        ] = mix(
                                            roles['bg']['hex'],
                                            colour,
                                            0.14
                                        )

                                    else:
                                        expected[
                                            f'--brand-{role}'
                                        ] = roles[role]['hex']

                                # Mood must not change readable text
                                # or the main surface colour.

                                expected['--brand-text'] = (
                                    roles['text']['hex']
                                )

                                expected['--brand-surface'] = (
                                    roles['surface']['hex']
                                )

                                expected['--brand-text-muted'] = (
                                    roles['text-muted']['hex']
                                )

                                expected['--brand-merge-a'] = (
                                    expected['--brand-merge-a']
                                )

                                # Normalize RGB and hexadecimal colours.

                                page.wait_for_function(
                                    """expected => {
                                        const root = document.documentElement;
                                        const style = getComputedStyle(root);
                                        const canvas = document.createElement('canvas');
                                        const c = canvas.getContext('2d');

                                        function normalize(value) {
                                            c.fillStyle = '#000000';
                                            c.fillStyle = value.trim();
                                            return c.fillStyle.toLowerCase();
                                        }

                                        return Object.entries(expected)
                                            .every(([key, value]) =>
                                                normalize(
                                                    style.getPropertyValue(key)
                                                ) === normalize(value)
                                            );
                                    }""",
                                    arg=expected,
                                    timeout=10000
                                )

                                # Verify active background tokens.

                                actual = page.evaluate(
                                    """() => {
                                        const style = getComputedStyle(
                                            document.body
                                        );
                                        const c = document.createElement(
                                            'canvas'
                                        ).getContext('2d');

                                        return ['a','b','c'].map(k => {
                                            c.fillStyle = style
                                                .getPropertyValue('--merge-'+k)
                                                .trim();
                                            return c.fillStyle.toLowerCase();
                                        });
                                    }"""
                                )

                                wanted = [
                                    expected[f'--brand-merge-{k}'].lower()
                                    for k in 'abc'
                                ]

                                assert actual == wanted, (
                                    f'{name}: visible background tokens '
                                    f'expected {wanted}, got {actual}'
                                )

                                # Reduced-motion verification

                                animation = page.evaluate(
                                    """() => getComputedStyle(
                                        document.querySelector('.brand-motion'),
                                        '::before'
                                    ).animationName"""
                                )

                                assert animation == 'none', (
                                    f'{name}: reduced motion failed: '
                                    f'{animation}'
                                )

                                particles = page.evaluate(
                                    """() => getComputedStyle(
                                        document.querySelector('.brand-motion'),
                                        '::after'
                                    ).display"""
                                )

                                assert particles == 'none', (
                                    f'{name}: particles still visible'
                                )

                                # Responsive overflow check

                                assert not page.evaluate(
                                    """document.documentElement.scrollWidth
                                    > innerWidth + 1"""
                                ), f'Horizontal overflow in {name}'

                                # Verify settings are stored on server.

                                res = ctx.request.get(
                                    base + '/api/me/mood-settings'
                                )

                                assert res.ok, res.text()

                                assert res.json()['selected'] == name, (
                                    f'{name}: mood was not persisted'
                                )

                                shot(name.replace('/', '-'))

                                print(
                                    f'{name}: Passed',
                                    flush=True
                                )

                            # 6. Mood lock

                            page.locator('#mood-lock').click()

                            expect(
                                page.locator('#mood-lock')
                            ).to_have_attribute(
                                'aria-pressed', 'true'
                            )

                            print('Mood lock passed', flush=True)

                            # 7. Reload persistence

                            last_mood = page.locator(
                                '#mood-select'
                            ).input_value()

                            page.reload(wait_until='networkidle')

                            expect(
                                page.locator('#mood-lock')
                            ).to_have_attribute(
                                'aria-pressed',
                                'true',
                                timeout=15000
                            )

                            expect(
                                page.locator('#mood-select')
                            ).to_have_value(last_mood)

                            print(
                                'Mood persistence passed',
                                flush=True
                            )

                            shot('locked-mood')

                            # 8. Real animation frame-rate sample

                            page.emulate_media(
                                reduced_motion='no-preference'
                            )

                            page.wait_for_function(
                                """document.documentElement
                                .dataset.themeReduce === 'false'"""
                            )

                            page.wait_for_function(
                                """getComputedStyle(
                                    document.querySelector('.brand-motion'),
                                    '::before'
                                ).animationName === 'brand-drift'"""
                            )

                            fps[tag] = page.evaluate(
                                """() => new Promise(resolve => {
                                    const frames = [];
                                    const start = performance.now();

                                    function frame(t) {
                                        frames.push(t);

                                        if (t-start < 1000) {
                                            requestAnimationFrame(frame);
                                        } else {
                                            const gaps = frames.slice(1)
                                                .map((x,i)=>x-frames[i]);

                                            resolve({
                                                fps: (frames.length-1)*1000 /
                                                    (frames.at(-1)-frames[0]),
                                                worst_ms: Math.max(...gaps)
                                            });
                                        }
                                    }

                                    requestAnimationFrame(frame);
                                })"""
                            )

                            print(
                                f'FPS sample: {fps[tag]}',
                                flush=True
                            )

                            print(
                                f'{tag}: Workflow completed',
                                flush=True
                            )

                        except Exception as exc:

                            message = (
                                f'{tag}: '
                                f'{type(exc).__name__}: {exc}'
                            )

                            issues.append(message)

                            traceback.print_exc()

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

        except Exception as exc:
            issues.append(
                f'{type(exc).__name__}: {exc}'
            )

        finally:
            server.terminate()
            server.wait(timeout=15)

    result = {
        'screenshots': screens,
        'issues': issues,
        'fps_samples': fps,
        'axe': 'Not implemented',
        'rtl': 'Not implemented'
    }

    (OUT / 'run.json').write_text(
        json.dumps(result, indent=2),
        encoding='utf-8'
    )

    print(json.dumps(result, indent=2))

    return int(bool(issues))


if __name__ == '__main__':
    sys.exit(run())
