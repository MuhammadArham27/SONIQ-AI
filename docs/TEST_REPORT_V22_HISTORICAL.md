# SONIQ AI v2.2 — Test report

Environment: Linux, Python 3.13.5.
The final offline suite was run after the last storage hardening. The single-command attempt was interrupted during the live stage; the separately completed probes are included below. No user data was used.

## Final offline run
Command: `python -m pytest -q --maxfail=0 -ra --cov`
```text
.......s.........................................................        [100%]
=============================== warnings summary ===============================
tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  /opt/pyvenv/lib/python3.13/site-packages/ddtrace/internal/module.py:313: DeprecationWarning: aifc was removed in Python 3.13. Please be aware that you are currently NOT using standard 'aifc', but instead a separately installed 'standard-aifc'.
    self.loader.exec_module(module)

tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  /opt/pyvenv/lib/python3.13/site-packages/ddtrace/internal/module.py:313: DeprecationWarning: sunau was removed in Python 3.13. Please be aware that you are currently NOT using standard 'sunau', but instead a separately installed 'standard-sunau'.
    self.loader.exec_module(module)

tests/test_security.py::test_header_and_unauthenticated
  /usr/lib/python3.13/contextlib.py:486: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f4bd03ad6c0>
    self._exit_callbacks = deque()
  Enable tracemalloc to get traceback where the object was allocated.
  See https://docs.pytest.org/en/stable/how-to/capture-warnings.html#resource-warnings for more info.

tests/test_security.py::test_header_and_unauthenticated
  /usr/lib/python3.13/contextlib.py:486: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f4bbfda9e40>
    self._exit_callbacks = deque()
  Enable tracemalloc to get traceback where the object was allocated.
  See https://docs.pytest.org/en/stable/how-to/capture-warnings.html#resource-warnings for more info.

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.13.5-final-0 ________________

Name                            Stmts   Miss  Cover   Missing
-------------------------------------------------------------
advanced.py                       228     24    89%   29, 61-66, 92, 101, 106, 122, 130-141, 165
app.py                            310     14    95%   115-124, 180-181, 220, 306
backend/__init__.py                 0      0   100%
backend/providers/__init__.py      30     14    53%   8-9, 14-19, 27-32
catalogue.py                      363     17    95%   81, 128, 190, 244-247, 275-280, 337, 377-379
intelligence.py                    39      0   100%
seed.py                            16      0   100%
-------------------------------------------------------------
TOTAL                             986     69    93%
=========================== short test summary info ============================
SKIPPED [1] tests/test_ai_studio.py:23: DeepFace not installed
64 passed, 1 skipped, 15 deselected, 4 warnings in 15.81s
```

## Live provider run
Command: `python -m pytest -q -m live -ra -s`
```text
sssssssssssssss
=========================== short test summary info ============================
SKIPPED [10] tests/test_live_providers.py:9: Network unavailable: ConnectError
SKIPPED [5] tests/test_live_providers.py:7: Jamendo client ID absent
15 skipped, 64 deselected in 25.29s
```

## Browser screenshot and E2E runs
```text
{
  "rendered": 0,
  "issues": [
    "Runner stopped: Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:35133/\nCall log:\n  - navigating to \"http://127.0.0.1:35133/\", waiting until \"networkidle\"\n"
  ]
}
{
  "screenshots": [],
  "issues": [
    "390x844-dark: Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:39491/\nCall log:\n  - navigating to \"http://127.0.0.1:39491/\", waiting until \"networkidle\"\n",
    "Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:39491/\nCall log:\n  - navigating to \"http://127.0.0.1:39491/\", waiting until \"networkidle\"\n"
  ],
  "axe": "Not implemented in this runner"
}
```

## Catalogue stats
Clean bundled database: `{"Instrumental": 16}`. Requested five languages each have zero bundled real provider tracks. Live counts and reachable previews unknown because all live cases skipped. Synthetic fixtures excluded.

## Orphan and disk checks
All 64 passing offline tests completed teardown with PRAGMA foreign_key_check empty. Explicit tests verify that owner deletion removes audio and cover from disk, admin purge removes both, account deletion removes active and trashed audio and cover, and race deletion yields no FK orphans. No physical-device playback or filesystem-crash verification.

## Changes and gaps
See CATALOGUE_AUDIT.md for full change list, known defects/limitations, route additions and cascade rules. Screenshot index: SCREENSHOT_INDEX_V22.md.
