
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

OUT = ROOT / "docs" / "test-artifacts" / "performance"
OUT.mkdir(parents=True, exist_ok=True)

HEADERS = {"X-Soniq-Request": "1"}

results = []
issues = []


def check(tag, name, condition):

    passed = bool(condition)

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
            "SONIQ_ADMIN_EMAIL": "performance-admin@example.test",
            "SONIQ_ADMIN_PASSWORD": "performance-admin-12345",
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
                    response = httpx.get(
                        base + "/api/health",
                        timeout=0.5
                    )

                    if response.status_code == 200:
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
                            reduced_motion="no-preference"
                        )

                        # Simulate battery events in the browser.
                        # Does not change the laptop battery.

                        context.add_init_script(
                            """(() => {
                                const battery = new EventTarget();

                                battery.level = 0.80;
                                battery.charging = true;

                                window.__testBattery = battery;

                                Object.defineProperty(
                                    navigator,
                                    'getBattery',
                                    {
                                        configurable: true,
                                        value: async () => battery
                                    }
                                );
                            })();"""
                        )

                        page = context.new_page()

                        page.on(
                            "pageerror",
                            lambda error, tag=tag: issues.append(
                                f"{tag}: JavaScript: {error}"
                            )
                        )

                        def dataset(key):

                            return page.evaluate(
                                """key =>
                                    document.documentElement.dataset[key]
                                """,
                                key
                            )

                        def wait_low(value):

                            page.wait_for_function(
                                """value =>
                                    document.documentElement
                                    .dataset.performanceLow === value
                                """,
                                arg=value
                            )

                        def animation():

                            return page.locator(
                                ".brand-motion"
                            ).evaluate(
                                """el => getComputedStyle(
                                    el, '::before'
                                ).animationName"""
                            )

                        def set_battery(level, charging):

                            page.evaluate(
                                """values => {
                                    const battery =
                                        window.__testBattery;

                                    battery.level = values.level;
                                    battery.charging = values.charging;

                                    battery.dispatchEvent(
                                        new Event('levelchange')
                                    );

                                    battery.dispatchEvent(
                                        new Event('chargingchange')
                                    );
                                }""",
                                {
                                    "level": level,
                                    "charging": charging
                                }
                            )

                        try:

                            response = context.request.post(
                                base + "/api/register",
                                headers=HEADERS,
                                data={
                                    "email": f"{tag}@power.example.test",
                                    "password": "power-test-12345",
                                    "name": "Performance Tester"
                                }
                            )

                            assert response.ok, response.text()

                            response = context.request.put(
                                base + "/api/me/theme-settings",
                                headers=HEADERS,
                                data={
                                    "theme": "glacier-aurora",
                                    "scheme": scheme,
                                    "intensity": "vivid",
                                    "follow_mood": True,
                                    "particles": True,
                                    "reduce_motion": False
                                }
                            )

                            assert response.ok, response.text()

                            response = context.request.put(
                                base + "/api/me/mood-settings",
                                headers=HEADERS,
                                data={
                                    "enabled": True,
                                    "dwell_seconds": 0,
                                    "particles": True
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
                                    const root =
                                        document.documentElement;

                                    return root.dataset.themeReady === 'true'
                                        && root.dataset.scheme === scheme
                                        && root.dataset.performanceMode === 'auto';
                                }""",
                                arg=scheme
                            )

                            check(
                                tag,
                                "Performance engine loaded",
                                dataset("performanceMode") == "auto"
                            )

                            page.locator(
                                "#mood-select"
                            ).select_option("happy")

                            page.wait_for_function(
                                """document.documentElement
                                    .dataset.themeParticles === 'true'
                                """
                            )

                            page.locator(
                                '#nav [data-page="Appearance"]'
                            ).click()

                            select = page.locator(
                                "#performance-mode"
                            )

                            select.wait_for(state="visible")

                            check(
                                tag,
                                "Performance settings available",
                                select.is_visible()
                            )

                            check(
                                tag,
                                "Automatic normal performance",
                                dataset("performanceLow") == "false"
                            )

                            check(
                                tag,
                                "Normal animation enabled",
                                "brand-drift" in animation()
                            )

                            set_battery(0.20, False)

                            wait_low("true")

                            check(
                                tag,
                                "Automatic low battery mode",
                                dataset("performanceReason") == "battery"
                            )

                            check(
                                tag,
                                "Gradient animation stopped",
                                animation() == "none"
                            )

                            particles = page.locator(
                                ".brand-motion"
                            ).evaluate(
                                """el => getComputedStyle(
                                    el, '::after'
                                ).display"""
                            )

                            check(
                                tag,
                                "Particles disabled in low power",
                                particles == "none"
                            )

                            check(
                                tag,
                                "FPS sampling paused on low battery",
                                dataset("performanceMonitoring") == "false"
                            )

                            page.screenshot(
                                path=str(OUT / f"{tag}-low-power.png"),
                                animations="disabled"
                            )

                            select.select_option("normal")

                            wait_low("false")

                            check(
                                tag,
                                "Manual normal override",
                                dataset("performanceReason") == "normal"
                                and "brand-drift" in animation()
                            )

                            select.select_option("low")

                            wait_low("true")

                            check(
                                tag,
                                "Manual low power",
                                dataset("performanceReason") == "manual"
                            )

                            page.reload(
                                wait_until="networkidle"
                            )

                            page.wait_for_function(
                                """document.documentElement
                                    .dataset.performanceMode === 'low'
                                """
                            )

                            check(
                                tag,
                                "Performance preference persisted",
                                dataset("performanceLow") == "true"
                            )

                            page.locator(
                                '#nav [data-page="Appearance"]'
                            ).click()

                            page.locator(
                                "#performance-mode"
                            ).select_option("auto")

                            set_battery(0.30, True)

                            wait_low("false")

                            check(
                                tag,
                                "Charging restores normal performance",
                                dataset("performanceReason") == "automatic"
                            )

                            page.emulate_media(
                                reduced_motion="reduce"
                            )

                            page.wait_for_function(
                                """document.documentElement
                                    .dataset.themeReduce === 'true'
                                """
                            )

                            check(
                                tag,
                                "Reduced motion respected",
                                animation() == "none"
                                and dataset(
                                    "performanceMonitoring"
                                ) == "false"
                            )

                            check(
                                tag,
                                "No horizontal overflow",
                                page.evaluate(
                                    """document.documentElement.scrollWidth
                                        <= window.innerWidth + 1
                                    """
                                )
                            )

                            page.screenshot(
                                path=str(OUT / f"{tag}-settings.png"),
                                animations="disabled"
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

        finally:

            server.terminate()

            try:
                server.wait(timeout=15)

            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()

    passed = sum(r["passed"] for r in results)

    summary = {
        "expected_checks": 56,
        "completed_checks": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "issues": issues
    }

    (OUT / "performance-report.json").write_text(
        json.dumps({
            "summary": summary,
            "results": results
        }, indent=2),
        encoding="utf-8"
    )

    print("\nPERFORMANCE AUDIT SUMMARY\n")
    print(json.dumps(summary, indent=2))
    print(f"\nReports saved to: {OUT}")

    return int(
        bool(issues) or len(results) != 56
    )


if __name__ == "__main__":
    sys.exit(run())
