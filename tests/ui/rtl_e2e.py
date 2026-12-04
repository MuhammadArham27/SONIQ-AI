
import os
import sys
import json
import time
import socket
import pathlib
import tempfile
import subprocess

import httpx
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]

OUT = ROOT / "docs" / "test-artifacts" / "rtl"
OUT.mkdir(parents=True, exist_ok=True)

HEADERS = {"X-Soniq-Request": "1"}

results = []
issues = []


def check(tag, name, passed):

    passed = bool(passed)

    results.append({
        "configuration": tag,
        "test": name,
        "passed": passed
    })

    status = "PASS" if passed else "FAIL"

    print(f"{tag} | {name}: {status}", flush=True)

    if not passed:
        issues.append(f"{tag}: {name}")


def run():

    results.clear()
    issues.clear()

    with tempfile.TemporaryDirectory() as data:

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]

        base = f"http://127.0.0.1:{port}"

        env = os.environ | {
            "SONIQ_DATA": data,
            "SONIQ_ADMIN_EMAIL": "rtl-admin@example.test",
            "SONIQ_ADMIN_PASSWORD": "rtl-admin-12345",
            "SONIQ_OLLAMA_MODEL": ""
        }

        env.pop("DATABASE_URL", None)

        server = subprocess.Popen(
            [
                sys.executable,
                "-m", "uvicorn",
                "app:app",
                "--host", "127.0.0.1",
                "--port", str(port)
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
                        base + "/api/health",
                        timeout=0.5
                    ).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass

                time.sleep(0.1)

            else:
                raise RuntimeError("Server startup failed")

            print("Server started successfully", flush=True)

            with sync_playwright() as p:

                browser = p.chromium.launch(
                    headless=True,
                    channel="chromium",
                    args=["--no-sandbox"]
                )

                for width, height in [
                    (390, 844),
                    (1440, 900)
                ]:

                    for scheme in ["dark", "light"]:

                        tag = f"{width}x{height}-{scheme}"

                        context = browser.new_context(
                            viewport={
                                "width": width,
                                "height": height
                            },
                            color_scheme=scheme,
                            reduced_motion="reduce"
                        )

                        page = context.new_page()

                        page.on(
                            "pageerror",
                            lambda error, tag=tag: issues.append(
                                f"{tag}: JavaScript: {error}"
                            )
                        )

                        try:

                            response = context.request.post(
                                base + "/api/register",
                                headers=HEADERS,
                                data={
                                    "email": f"{tag}@rtl.example.test",
                                    "password": "rtl-test-12345",
                                    "name": "RTL Tester"
                                }
                            )

                            assert response.ok, response.text()

                            response = context.request.put(
                                base + "/api/me/theme-settings",
                                headers=HEADERS,
                                data={
                                    "theme": "teal-oasis",
                                    "scheme": scheme,
                                    "intensity": "normal",
                                    "follow_mood": False,
                                    "particles": False,
                                    "reduce_motion": True
                                }
                            )

                            assert response.ok, response.text()

                            page.goto(
                                base + "/app",
                                wait_until="networkidle"
                            )

                            page.locator("#shell").wait_for(
                                state="visible"
                            )

                            page.wait_for_function(
                                """scheme => {
                                    const root = document.documentElement;

                                    return root.dataset.themeReady === 'true'
                                        && root.dataset.theme === 'teal-oasis'
                                        && root.dataset.scheme === scheme;
                                }""",
                                arg=scheme
                            )

                            check(tag, "Teal Oasis loaded", True)

                            page.locator(
                                '#nav [data-page="Library"]'
                            ).click()

                            page.wait_for_load_state("networkidle")

                            page.locator(
                                "#content .track"
                            ).first.wait_for()

                            # Synthetic Arabic and English metadata
                            # rendered using the actual cards function.

                            page.evaluate(
                                """() => {
                                    const tracks = [
                                        {
                                            id: 999001,
                                            title: 'أغنية عربية',
                                            artist: 'محمد',
                                            genre: 'Pop',
                                            mood: 'relaxed',
                                            bpm: 90
                                        },
                                        {
                                            id: 999002,
                                            title: 'English Song',
                                            artist: 'فنان عربي',
                                            genre: 'Jazz',
                                            mood: 'happy',
                                            bpm: 110
                                        }
                                    ];

                                    const fixture =
                                        document.createElement('section');

                                    fixture.id = 'rtl-test-fixture';
                                    fixture.innerHTML = cards(tracks);

                                    document.querySelector('#content')
                                        .prepend(fixture);
                                }"""
                            )

                            fixture = page.locator(
                                "#rtl-test-fixture"
                            )

                            headings = fixture.locator(
                                "article.track h3"
                            )

                            # Test 2: Arabic title direction

                            check(
                                tag,
                                "Arabic title direction",
                                headings.nth(0).evaluate(
                                    "(el) => getComputedStyle(el).direction"
                                ) == "rtl"
                            )

                            # Test 3: English title direction

                            check(
                                tag,
                                "English title direction",
                                headings.nth(1).evaluate(
                                    "(el) => getComputedStyle(el).direction"
                                ) == "ltr"
                            )

                            # Test 4: Arabic Unicode preservation

                            check(
                                tag,
                                "Arabic Unicode preserved",
                                headings.nth(0).inner_text()
                                == "أغنية عربية"
                            )

                            # Test 5: Artist and genre isolation
                            # Inspect actual metadata instead of counting
                            # every BDI element inside the fixture.

                            metadata = fixture.locator(
                                "article.track > small:first-of-type"
                            ).evaluate_all(
                                """elements => elements.map(el =>
                                    Array.from(
                                        el.querySelectorAll('bdi')
                                    ).map(bdi => ({
                                        text: bdi.textContent.trim(),
                                        direction: getComputedStyle(bdi).direction
                                    }))
                                )"""
                            )

                            print(
                                "Metadata:",
                                json.dumps(
                                    metadata,
                                    ensure_ascii=False
                                ),
                                flush=True
                            )

                            expected_metadata = [
                                [
                                    {
                                        "text": "محمد",
                                        "direction": "rtl"
                                    },
                                    {
                                        "text": "Pop",
                                        "direction": "ltr"
                                    }
                                ],
                                [
                                    {
                                        "text": "فنان عربي",
                                        "direction": "rtl"
                                    },
                                    {
                                        "text": "Jazz",
                                        "direction": "ltr"
                                    }
                                ]
                            ]

                            check(
                                tag,
                                "Artist and genre isolation",
                                metadata == expected_metadata
                            )

                            # Test 6: Arabic artist direction

                            arabic_artists_ok = (
                                len(metadata) == 2
                                and len(metadata[0]) > 0
                                and len(metadata[1]) > 0
                                and metadata[0][0]["direction"] == "rtl"
                                and metadata[1][0]["direction"] == "rtl"
                            )

                            check(
                                tag,
                                "Arabic artist direction",
                                arabic_artists_ok
                            )

                            # Test 7: English interface remains LTR

                            check(
                                tag,
                                "English interface remains LTR",
                                page.evaluate(
                                    """getComputedStyle(
                                        document.documentElement
                                    ).direction"""
                                ) == "ltr"
                            )

                            page.screenshot(
                                path=str(OUT / f"{tag}-mixed.png"),
                                animations="disabled"
                            )

                            # Force RTL for layout diagnostics.

                            page.evaluate(
                                """() => {
                                    document.documentElement.dir = 'rtl';
                                }"""
                            )

                            # Test 8: Forced RTL direction

                            check(
                                tag,
                                "Forced RTL direction",
                                page.evaluate(
                                    """getComputedStyle(
                                        document.documentElement
                                    ).direction"""
                                ) == "rtl"
                            )

                            # Test 9: Navigation visibility

                            check(
                                tag,
                                "RTL navigation visible",
                                page.locator("#nav").is_visible()
                            )

                            # Test 10: Music player visibility

                            check(
                                tag,
                                "RTL player visible",
                                page.locator("footer").is_visible()
                            )

                            # Test 11: Horizontal overflow

                            check(
                                tag,
                                "RTL horizontal overflow",
                                page.evaluate(
                                    """() =>
                                        document.documentElement.scrollWidth
                                        <= window.innerWidth + 1"""
                                )
                            )

                            # Test 12: Track direction preservation

                            check(
                                tag,
                                "RTL track titles retain direction",
                                headings.nth(0).evaluate(
                                    "(el) => getComputedStyle(el).direction"
                                ) == "rtl"
                                and
                                headings.nth(1).evaluate(
                                    "(el) => getComputedStyle(el).direction"
                                ) == "ltr"
                            )

                            page.screenshot(
                                path=str(OUT / f"{tag}-rtl.png"),
                                animations="disabled"
                            )

                            # Restore the English interface.

                            page.evaluate(
                                """() => {
                                    document.documentElement.dir = 'ltr';

                                    document.querySelector(
                                        '#rtl-test-fixture'
                                    ).remove();
                                }"""
                            )

                            # Test 13: LTR restoration

                            check(
                                tag,
                                "LTR direction restored",
                                page.evaluate(
                                    """getComputedStyle(
                                        document.documentElement
                                    ).direction"""
                                ) == "ltr"
                            )

                        except Exception as exc:

                            issues.append(
                                f"{tag}: {type(exc).__name__}: {exc}"
                            )

                            print(issues[-1], flush=True)

                        finally:

                            context.close()

                browser.close()

        except Exception as exc:

            issues.append(
                f"{type(exc).__name__}: {exc}"
            )

            print(issues[-1], flush=True)

        finally:

            server.terminate()

            try:
                server.wait(timeout=15)

            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()

    passed = sum(r["passed"] for r in results)

    summary = {
        "expected_checks": 52,
        "completed_checks": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "issues": issues
    }

    (OUT / "rtl-report.json").write_text(
        json.dumps(
            {
                "summary": summary,
                "results": results
            },
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\nRTL AUDIT SUMMARY\n")
    print(json.dumps(summary, indent=2))
    print(f"\nReports saved to: {OUT}")

    return int(
        bool(issues) or len(results) != 52
    )


if __name__ == "__main__":
    sys.exit(run())
