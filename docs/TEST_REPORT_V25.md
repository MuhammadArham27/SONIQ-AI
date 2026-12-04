# SONIQ AI v2.5 validation report
Environment: Linux-6.18.64-x86_64-with-glibc2.41 / Python 3.13.5. SQLite only.
## Offline test command
`python -m pytest -q --maxfail=0 -ra --cov`
```text
.......s..........s..................................................... [ 74%]
.........................                                                [100%]
=============================== warnings summary ===============================
tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  /opt/pyvenv/lib/python3.13/site-packages/ddtrace/internal/module.py:313: DeprecationWarning: aifc was removed in Python 3.13. Please be aware that you are currently NOT using standard 'aifc', but instead a separately installed 'standard-aifc'.
    self.loader.exec_module(module)

tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  /opt/pyvenv/lib/python3.13/site-packages/ddtrace/internal/module.py:313: DeprecationWarning: sunau was removed in Python 3.13. Please be aware that you are currently NOT using standard 'sunau', but instead a separately installed 'standard-sunau'.
    self.loader.exec_module(module)

tests/test_security.py::test_header_and_unauthenticated
  /opt/pyvenv/lib/python3.13/site-packages/starlette/requests.py:203: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f4303274e50>
    def __init__(self, scope: Scope, receive: Receive = empty_receive, send: Send = empty_send):
  Enable tracemalloc to get traceback where the object was allocated.
  See https://docs.pytest.org/en/stable/how-to/capture-warnings.html#resource-warnings for more info.

tests/test_security.py::test_header_and_unauthenticated
  /opt/pyvenv/lib/python3.13/site-packages/starlette/requests.py:203: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f428e38e5c0>
    def __init__(self, scope: Scope, receive: Receive = empty_receive, send: Send = empty_send):
  Enable tracemalloc to get traceback where the object was allocated.
  See https://docs.pytest.org/en/stable/how-to/capture-warnings.html#resource-warnings for more info.

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.13.5-final-0 ________________

Name                                      Stmts   Miss  Cover   Missing
-----------------------------------------------------------------------
advanced.py                                 228     24    89%   29, 61-66, 92, 101, 106, 122, 130-141, 165
app.py                                      338     14    96%   121-130, 186-187, 226, 312
backend/__init__.py                           0      0   100%
backend/providers/__init__.py                30     14    53%   8-9, 14-19, 27-32
catalogue.py                                363     17    95%   81, 128, 190, 244-247, 275-280, 337, 377-379
expansion.py                                 99      5    95%   64, 75-78
intelligence.py                              39      0   100%
mood.py                                     111      1    99%   113
portals.py                                   47      2    96%   23, 45
seed.py                                      16      0   100%
social.py                                   275     40    85%   71-72, 83-84, 87-93, 107, 115, 132, 136-138, 192-195, 197-199, 202-203, 206-209, 212-213, 225-226, 293-298
soniq/__init__.py                             0      0   100%
soniq/db/__init__.py                          0      0   100%
soniq/db/export.py                            6      6     0%   1-6
soniq/db/import.py                            6      6     0%   1-6
soniq/db/neutral.py                          64      1    98%   19
soniq/db/theme_schema_v1.py                  19      0   100%
soniq/db/tools.py                            46      0   100%
soniq/db/transfer.py                          6      6     0%   1-6
theme_data.py                                42      1    98%   43
theme_migrations/env.py                       6      0   100%
theme_migrations/versions/theme_0001.py       8      0   100%
themes.py                                   112      0   100%
-----------------------------------------------------------------------
TOTAL                                      1861    137    93%
=========================== short test summary info ============================
SKIPPED [1] tests/test_ai_studio.py:23: DeepFace not installed
SKIPPED [1] tests/test_db_transfer_v24.py:28: PostgreSQL application adapter/Alembic migration not implemented; Docker and PostgreSQL driver not available in this environment
95 passed, 2 skipped, 15 deselected, 4 warnings in 25.84s

```
The outer command wrapper reported a timeout after pytest emitted the complete summary; a separate clean run is tracked below if available.
## Contrast
144 theme/scheme/mood token cases, 15 accent colours. Minimums: {'text': 10.702, 'muted': 5.741, 'focus': 3.823, 'accent_contrast': 5.153}
Not pixel/axe certification. See THEME_CONTRAST.json for every combination.
## Transfer
63 tables, 431 rows; source and destination manifests equal, zero FK violations, neutral export/import identical. See TRANSFER_VERIFICATION_V25.json.
## Browser attempt
```text
{
  "screenshots": [],
  "errors": [
    "Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:54493/dev/themes\nCall log:\n  - navigating to \"http://127.0.0.1:54493/dev/themes\", waiting until \"networkidle\"\n",
    "Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:54493/dev/themes\nCall log:\n  - navigating to \"http://127.0.0.1:54493/dev/themes\", waiting until \"networkidle\"\n"
  ],
  "fps": {},
  "axe": "not implemented"
}

```
No verified screenshots or FPS. Axe, RTL, all-page browser flows not run.
## Bugs found/fixed
Legacy angry/intense mood key retained rather than inserting invalid FK. Test role count corrected to exact 17-role set (test bug). Theme overlay no longer overwrites text/surface tokens in the shared appearance layer.
## Open issues
Whole-app relational migration, PostgreSQL and MySQL, cross-dialect transfer, full UI/token mapping and all-page browser verification, low power and artwork sampling, full accessibility tests remain incomplete. See THEME_DB_SCOPE.md and THEMES.md.
