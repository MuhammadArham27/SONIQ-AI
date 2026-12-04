# SONIQ AI v2.3 — automated validation report

Base: SONIQ AI v2.2 Managed Catalogue. Environment: Linux, Python 3.13.5. Windows Python 3.10/3.11/3.12 and physical audio are not verified in this run.

## Actual runs
- Initial social-layer regression: 64 passed, 1 skipped, 15 deselected.
- First expansion run: 75 passed, 1 failed, 1 skipped, 15 deselected. LRC parser preserved leading whitespace; fixed by trimming lyric text. Original assertion retained.
- Final unattended runner (`python -m tests.run_all`), offline stage: **76 passed, 1 skipped, 15 deselected, 4 warnings in 19.14s**. Statement coverage 92% (1422 statements, 116 missed). DeepFace unavailable. Foreign-key checks are performed after each offline test by the existing fixture.
- The combined runner was interrupted by the execution timeout during the live stage. No new live provider result is claimed. The previous v2.2 report is historical, not current evidence.
- Fresh Playwright screenshot attempt: 0 images, Chromium rejected loopback navigation (`ERR_BLOCKED_BY_ADMINISTRATOR`). No axe scans, FPS measurements, multi-browser/device audio checks or visual verification.
- JavaScript syntax: all static JavaScript files passed `node --check`. This does not establish runtime correctness.

## Fixes and security review
- LRC whitespace normalization.
- Social activity uses a dedicated opt-in snapshot trigger. No retrospective sharing of earlier/private-session plays; opting out or activating private session clears the snapshot. The privacy test was strengthened accordingly.
- Block/unfriend clears pairwise shares, collaboration access and host/guest Jam membership; blocking users in a third-party shared Jam removes the blocking user's membership. Comprehensive multi-user race coverage is missing.
- Kept legacy administrator API login behavior to preserve existing v2.2 clients; separate admin HTML pages require a 15-minute portal session. This is NOT strict portal isolation across every legacy admin API.
- Private audio is never shared by the new share API. Explicit revocable friend-only private audio sharing is not implemented.
- Existing session, cookie, header and route behavior retained. Existing admin endpoints permit role-based legacy access; new moderator permissions cover social reports only.

## Coverage (actual final offline output)

```text
.......s................................................................ [ 93%]
.....                                                                    [100%]
=============================== warnings summary ===============================
tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  /opt/pyvenv/lib/python3.13/site-packages/ddtrace/internal/module.py:313: DeprecationWarning: aifc was removed in Python 3.13. Please be aware that you are currently NOT using standard 'aifc', but instead a separately installed 'standard-aifc'.
    self.loader.exec_module(module)

tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  /opt/pyvenv/lib/python3.13/site-packages/ddtrace/internal/module.py:313: DeprecationWarning: sunau was removed in Python 3.13. Please be aware that you are currently NOT using standard 'sunau', but instead a separately installed 'standard-sunau'.
    self.loader.exec_module(module)

tests/test_security.py::test_header_and_unauthenticated
  /opt/pyvenv/lib/python3.13/site-packages/starlette/_utils.py:90: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f5b083c7790>
    root_path = scope.get("root_path", "")
  Enable tracemalloc to get traceback where the object was allocated.
  See https://docs.pytest.org/en/stable/how-to/capture-warnings.html#resource-warnings for more info.

tests/test_security.py::test_header_and_unauthenticated
  /opt/pyvenv/lib/python3.13/site-packages/starlette/_utils.py:90: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f5b083c4040>
    root_path = scope.get("root_path", "")
  Enable tracemalloc to get traceback where the object was allocated.
  See https://docs.pytest.org/en/stable/how-to/capture-warnings.html#resource-warnings for more info.

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.13.5-final-0 ________________

Name                            Stmts   Miss  Cover   Missing
-------------------------------------------------------------
advanced.py                       228     24    89%   29, 61-66, 92, 101, 106, 122, 130-141, 165
app.py                            325     14    96%   118-127, 183-184, 223, 309
backend/__init__.py                 0      0   100%
backend/providers/__init__.py      30     14    53%   8-9, 14-19, 27-32
catalogue.py                      363     17    95%   81, 128, 190, 244-247, 275-280, 337, 377-379
expansion.py                       99      5    95%   64, 75-78
intelligence.py                    39      0   100%
portals.py                         47      2    96%   23, 45
seed.py                            16      0   100%
social.py                         275     40    85%   71-72, 83-84, 87-93, 107, 115, 132, 136-138, 192-195, 197-199, 202-203, 206-209, 212-213, 225-226, 293-298
-------------------------------------------------------------
TOTAL                            1422    116    92%
=========================== short test summary info ============================
SKIPPED [1] tests/test_ai_studio.py:23: DeepFace not installed
76 passed, 1 skipped, 15 deselected, 4 warnings in 19.14s

```

## Browser output
```text
{
  "rendered": 0,
  "issues": [
    "Runner stopped: Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:40013/\nCall log:\n  - navigating to \"http://127.0.0.1:40013/\", waiting until \"networkidle\"\n"
  ]
}

```

## Unfinished scope
See EXPANSION_STATUS.md. The current suite is not exhaustive for all new routes and negative cases. No new clean Git checkout or per-part commits were made.
