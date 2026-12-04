
"""Automated SONIQ AI accessibility audit using Playwright and axe-core."""

import os
import sys
import json
import time
import socket
import pathlib
import tempfile
import subprocess
import traceback
from collections import Counter

import httpx
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]

OUT = ROOT / 'docs' / 'test-artifacts' / 'accessibility'

AXE = ROOT / 'node_modules' / 'axe-core' / 'axe.min.js'

HEADERS = {'X-Soniq-Request': '1'}

ADMIN_EMAIL = 'accessibility-admin@example.test'
ADMIN_PW = 'accessibility-admin-12345'
USER_PW = 'accessibility-user-12345'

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


def run():

    OUT.mkdir(parents=True, exist_ok=True)

    if not AXE.is_file():

        print('axe-core not installed.')
        print('Run: npm install --save-dev --save-exact axe-core')

        return 1

    reports = []
    issues = []

    def audit(page, tag, name):

        print(f'{tag}: Auditing {name}', flush=True)

        page.add_script_tag(path=str(AXE))

        result = page.evaluate(
            """async () => {
                return await axe.run(document, {
                    runOnly: {
                        type: 'tag',
                        values: [
                            'wcag2a',
                            'wcag2aa',
                            'wcag21a',
                            'wcag21aa',
                            'best-practice'
                        ]
                    }
                });
            }"""
        )

        violations = []

        for violation in result['violations']:

            nodes = []

            for node in violation['nodes']:

                nodes.append({
                    'target': node['target'],
                    'html': node['html'],
                    'failure_summary': node.get(
                        'failureSummary', ''
                    ),
                    'impact': node.get('impact')
                })

            violations.append({
                'id': violation['id'],
                'impact': violation['impact'],
                'description': violation['description'],
                'help': violation['help'],
                'help_url': violation['helpUrl'],
                'tags': violation['tags'],
                'nodes': nodes
            })

        reports.append({
            'configuration': tag,
            'page': name,
            'url': page.url,
            'passed_rules': len(result['passes']),
            'incomplete_rules': len(result['incomplete']),
            'incomplete': result['incomplete'],
            'violations': violations
        })

        if violations:

            print(
                f'  FOUND: {len(violations)} violated rules',
                flush=True
            )

            for violation in violations:

                print(
                    f"  [{violation['impact']}] "
                    f"{violation['id']} "
                    f"({len(violation['nodes'])} elements)",
                    flush=True
                )

        else:

            print('  No automated violations detected', flush=True)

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

        server = subprocess.Popen(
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

                browser = p.chromium.launch(
                    headless=True,
                    channel='chromium',
                    args=['--no-sandbox']
                )

                for width, height in [
                    (390, 844),
                    (1440, 900)
                ]:

                    for scheme in ['dark', 'light']:

                        tag = f'{width}x{height}-{scheme}'

                        print(
                            f'\nTesting {tag}',
                            flush=True
                        )

                        context = browser.new_context(
                            viewport={
                                'width': width,
                                'height': height
                            },
                            color_scheme=scheme,
                            reduced_motion='reduce'
                        )

                        page = context.new_page()

                        page.on(
                            'pageerror',
                            lambda error: issues.append(
                                f'{tag}: JavaScript error: {error}'
                            )
                        )

                        try:

                            # 1. Authentication screen

                            page.goto(
                                base,
                                wait_until='networkidle'
                            )

                            page.locator('#register').wait_for()

                            audit(
                                page,
                                tag,
                                'Authentication'
                            )

                            # 2. Register listener

                            response = context.request.post(
                                base + '/api/register',
                                headers=HEADERS,
                                data={
                                    'email': (
                                        f'{tag}@accessibility.example.test'
                                    ),
                                    'password': USER_PW,
                                    'name': 'Accessibility tester'
                                }
                            )

                            assert response.ok, response.text()

                            # 3. Configure appearance

                            response = context.request.put(
                                base + '/api/me/theme-settings',
                                headers=HEADERS,
                                data={
                                    'theme': 'glacier-aurora',
                                    'scheme': scheme,
                                    'intensity': 'vivid',
                                    'follow_mood': True,
                                    'particles': True,
                                    'reduce_motion': False
                                }
                            )

                            assert response.ok, response.text()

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
                                arg=scheme,
                                timeout=15000
                            )

                            # 4. Audit every listener page

                            for name in PAGES:

                                page.locator(
                                    f'#nav [data-page="{name}"]'
                                ).click()

                                page.wait_for_load_state(
                                    'networkidle'
                                )

                                page.wait_for_function(
                                    """!document.querySelector(
                                        '#content [aria-busy=true]'
                                    )""",
                                    timeout=15000
                                )

                                if page.locator('#retryview').count():

                                    raise RuntimeError(
                                        f'{name}: retry state detected'
                                    )

                                audit(page, tag, name)

                            # 5. Administrator login

                            page.goto(
                                base + '/admin/login',
                                wait_until='networkidle'
                            )

                            audit(
                                page,
                                tag,
                                'Administrator login'
                            )

                            response = context.request.post(
                                base + '/api/portal/admin/login',
                                headers=HEADERS,
                                data={
                                    'email': ADMIN_EMAIL,
                                    'password': ADMIN_PW
                                }
                            )

                            assert response.ok, response.text()

                            page.goto(
                                base + '/admin',
                                wait_until='networkidle'
                            )

                            page.locator(
                                '#menu button'
                            ).first.wait_for()

                            # 6. Administrator pages

                            for name in [
                                'Dashboard',
                                'Catalogue',
                                'Add songs',
                                'Trash',
                                'Users',
                                'Social reports',
                                'Artist applications',
                                'Sign-in audit'
                            ]:

                                page.locator('#menu').get_by_role(
                                    'button',
                                    name=name,
                                    exact=True
                                ).click()

                                page.wait_for_function(
                                    """() => {
                                        const status =
                                            document.querySelector('#status');

                                        return status &&
                                            status.textContent.trim() === 'Ready';
                                    }""",
                                    timeout=15000
                                )

                                audit(
                                    page,
                                    tag,
                                    'Admin - ' + name
                                )

                            # 7. Developer guides

                            page.goto(
                                base + '/dev/styleguide',
                                wait_until='networkidle'
                            )

                            audit(page, tag, 'Styleguide')

                            page.goto(
                                base + '/dev/moods',
                                wait_until='networkidle'
                            )

                            page.locator(
                                '.mood-example'
                            ).first.wait_for()

                            audit(page, tag, 'Mood guide')

                            page.goto(
                                base + '/dev/themes',
                                wait_until='networkidle'
                            )

                            page.locator(
                                '.theme-demo'
                            ).first.wait_for()

                            audit(page, tag, 'Theme guide')

                            print(
                                f'{tag}: Audit completed',
                                flush=True
                            )

                        except Exception as exc:

                            issues.append(
                                f'{tag}: '
                                f'{type(exc).__name__}: {exc}'
                            )

                            traceback.print_exc()

                        finally:

                            context.close()

                browser.close()

        except Exception as exc:

            issues.append(
                f'{type(exc).__name__}: {exc}'
            )

            traceback.print_exc()

        finally:

            server.terminate()
            server.wait(timeout=15)

    # Aggregate audit findings

    severity = Counter()
    rules = Counter()

    affected_elements = 0
    failed_scans = 0

    for report in reports:

        if report['violations']:
            failed_scans += 1

        for violation in report['violations']:

            impact = violation['impact'] or 'unknown'

            severity[impact] += 1
            rules[violation['id']] += 1

            affected_elements += len(
                violation['nodes']
            )

    expected = (len(PAGES) + 13) * 4

    if len(reports) != expected:

        issues.append(
            f'Expected {expected} audits, '
            f'completed {len(reports)}'
        )

    summary = {
        'expected_audits': expected,
        'completed_audits': len(reports),
        'audits_without_violations': (
            len(reports) - failed_scans
        ),
        'audits_with_violations': failed_scans,
        'total_violations': sum(severity.values()),
        'affected_element_occurrences': affected_elements,
        'severity': dict(severity),
        'unique_violation_rules': len(rules),
        'violation_rules': dict(rules.most_common()),
        'incomplete_rule_occurrences': sum(
            report['incomplete_rules']
            for report in reports
        ),
        'issues': issues
    }

    full_report = {
        'summary': summary,
        'reports': reports
    }

    (OUT / 'accessibility-report.json').write_text(
        json.dumps(
            full_report,
            indent=2,
            ensure_ascii=False
        ),
        encoding='utf-8'
    )

    (OUT / 'summary.json').write_text(
        json.dumps(summary, indent=2),
        encoding='utf-8'
    )

    print('\nACCESSIBILITY AUDIT SUMMARY\n')

    print(json.dumps(summary, indent=2))

    print(f'\nReports saved to: {OUT}')

    return int(
        bool(issues)
        or summary['total_violations'] > 0
    )


if __name__ == '__main__':

    sys.exit(run())
