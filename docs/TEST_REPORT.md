# SONIQ AI v2.5 automated test report

Environment: Windows-10-10.0.26200-SP0, Python 3.11.9. Each API test uses isolated temporary data.

Command: `python -m tests.run_all`

## Layer results

### offline — exit 0
```text
..................s..................................................... [ 74%]
.........................                                                [100%]
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\Muhammad Arham\OneDrive\Documents\Soniq_AI\SONIQ_AI_v2.5\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  C:\Users\Muhammad Arham\OneDrive\Documents\Soniq_AI\SONIQ_AI_v2.5\.venv\Lib\site-packages\audioread\rawread.py:16: DeprecationWarning: 'aifc' is deprecated and slated for removal in Python 3.13
    import aifc

tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  C:\Users\Muhammad Arham\OneDrive\Documents\Soniq_AI\SONIQ_AI_v2.5\.venv\Lib\site-packages\audioread\rawread.py:17: DeprecationWarning: 'audioop' is deprecated and slated for removal in Python 3.13
    import audioop

tests/test_managed_catalogue.py::test_formats[FLAC-flac]
  C:\Users\Muhammad Arham\OneDrive\Documents\Soniq_AI\SONIQ_AI_v2.5\.venv\Lib\site-packages\audioread\rawread.py:19: DeprecationWarning: 'sunau' is deprecated and slated for removal in Python 3.13
    import sunau

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.11.9-final-0 _______________

Name                                      Stmts   Miss  Cover   Missing
-----------------------------------------------------------------------
advanced.py                                 228     17    93%   29, 61-66, 92, 101, 106, 122, 133, 137-139, 141, 165
app.py                                      338     14    96%   121-130, 186-187, 226, 312
backend\__init__.py                           0      0   100%
backend\providers\__init__.py                30     14    53%   8-9, 14-19, 27-32
catalogue.py                                363     17    95%   81, 128, 190, 244-247, 275-280, 337, 377-379
expansion.py                                 99      5    95%   64, 75-78
intelligence.py                              39      0   100%
mood.py                                     111      1    99%   113
portals.py                                   47      2    96%   23, 45
seed.py                                      16      0   100%
social.py                                   275     40    85%   71-72, 83-84, 87-93, 107, 115, 132, 136-138, 192-195, 197-199, 202-203, 206-209, 212-213, 225-226, 293-298
soniq\__init__.py                             0      0   100%
soniq\db\__init__.py                          0      0   100%
soniq\db\export.py                            6      6     0%   1-6
soniq\db\import.py                            6      6     0%   1-6
soniq\db\neutral.py                          64      1    98%   19
soniq\db\theme_schema_v1.py                  19      0   100%
soniq\db\tools.py                            46      0   100%
soniq\db\transfer.py                          6      6     0%   1-6
theme_data.py                                42      1    98%   43
theme_migrations\env.py                       6      0   100%
theme_migrations\versions\theme_0001.py       8      0   100%
themes.py                                   112      0   100%
-----------------------------------------------------------------------
TOTAL                                      1861    130    93%
=========================== short test summary info ===========================
SKIPPED [1] tests\test_db_transfer_v24.py:28: PostgreSQL application adapter/Alembic migration not implemented; Docker and PostgreSQL driver not available in this environment
96 passed, 1 skipped, 15 deselected, 4 warnings in 167.84s (0:02:47)
```

### live — exit 1
```text
FFsitunes/Hindi: tracks=2 reachable_previews=2
.Fsitunes/Telugu: tracks=2 reachable_previews=2
.Fsitunes/English: tracks=2 reachable_previews=2
.Fsitunes/Arabic: tracks=2 reachable_previews=2
.Fs
================================== FAILURES ===================================
____________________ test_live_provider[K-pop-BTS-itunes] _____________________

provider = 'itunes', language = 'K-pop', query = 'BTS'

    @pytest.mark.live
    @pytest.mark.parametrize('provider',['itunes','deezer','jamendo'])
    @pytest.mark.parametrize('language,query',[('K-pop','BTS'),('Hindi','Arijit Singh'),('Telugu','Devi Sri Prasad'),('English','pop'),('Arabic','Amr Diab')])
    def test_live_provider(provider,language,query):
        if provider=='jamendo' and not os.getenv('SONIQ_JAMENDO_CLIENT_ID'):pytest.skip('Jamendo client ID absent')
        try:rows=providers.search(provider,query,language,limit=2)
        except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ProxyError,httpx.ReadTimeout) as exc:pytest.skip(f'Network unavailable: {type(exc).__name__}')
>       assert rows, f'{provider} returned no legal preview metadata for {language}'
E       AssertionError: itunes returned no legal preview metadata for K-pop
E       assert []

tests\test_live_providers.py:10: AssertionError
____________________ test_live_provider[K-pop-BTS-deezer] _____________________

provider = 'deezer', language = 'K-pop', query = 'BTS'

    @pytest.mark.live
    @pytest.mark.parametrize('provider',['itunes','deezer','jamendo'])
    @pytest.mark.parametrize('language,query',[('K-pop','BTS'),('Hindi','Arijit Singh'),('Telugu','Devi Sri Prasad'),('English','pop'),('Arabic','Amr Diab')])
    def test_live_provider(provider,language,query):
        if provider=='jamendo' and not os.getenv('SONIQ_JAMENDO_CLIENT_ID'):pytest.skip('Jamendo client ID absent')
        try:rows=providers.search(provider,query,language,limit=2)
        except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ProxyError,httpx.ReadTimeout) as exc:pytest.skip(f'Network unavailable: {type(exc).__name__}')
>       assert rows, f'{provider} returned no legal preview metadata for {language}'
E       AssertionError: deezer returned no legal preview metadata for K-pop
E       assert []

tests\test_live_providers.py:10: AssertionError
________________ test_live_provider[Hindi-Arijit Singh-deezer] ________________

provider = 'deezer', language = 'Hindi', query = 'Arijit Singh'

    @pytest.mark.live
    @pytest.mark.parametrize('provider',['itunes','deezer','jamendo'])
    @pytest.mark.parametrize('language,query',[('K-pop','BTS'),('Hindi','Arijit Singh'),('Telugu','Devi Sri Prasad'),('English','pop'),('Arabic','Amr Diab')])
    def test_live_provider(provider,language,query):
        if provider=='jamendo' and not os.getenv('SONIQ_JAMENDO_CLIENT_ID'):pytest.skip('Jamendo client ID absent')
        try:rows=providers.search(provider,query,language,limit=2)
        except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ProxyError,httpx.ReadTimeout) as exc:pytest.skip(f'Network unavailable: {type(exc).__name__}')
>       assert rows, f'{provider} returned no legal preview metadata for {language}'
E       AssertionError: deezer returned no legal preview metadata for Hindi
E       assert []

tests\test_live_providers.py:10: AssertionError
______________ test_live_provider[Telugu-Devi Sri Prasad-deezer] ______________

provider = 'deezer', language = 'Telugu', query = 'Devi Sri Prasad'

    @pytest.mark.live
    @pytest.mark.parametrize('provider',['itunes','deezer','jamendo'])
    @pytest.mark.parametrize('language,query',[('K-pop','BTS'),('Hindi','Arijit Singh'),('Telugu','Devi Sri Prasad'),('English','pop'),('Arabic','Amr Diab')])
    def test_live_provider(provider,language,query):
        if provider=='jamendo' and not os.getenv('SONIQ_JAMENDO_CLIENT_ID'):pytest.skip('Jamendo client ID absent')
        try:rows=providers.search(provider,query,language,limit=2)
        except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ProxyError,httpx.ReadTimeout) as exc:pytest.skip(f'Network unavailable: {type(exc).__name__}')
>       assert rows, f'{provider} returned no legal preview metadata for {language}'
E       AssertionError: deezer returned no legal preview metadata for Telugu
E       assert []

tests\test_live_providers.py:10: AssertionError
___________________ test_live_provider[English-pop-deezer] ____________________

provider = 'deezer', language = 'English', query = 'pop'

    @pytest.mark.live
    @pytest.mark.parametrize('provider',['itunes','deezer','jamendo'])
    @pytest.mark.parametrize('language,query',[('K-pop','BTS'),('Hindi','Arijit Singh'),('Telugu','Devi Sri Prasad'),('English','pop'),('Arabic','Amr Diab')])
    def test_live_provider(provider,language,query):
        if provider=='jamendo' and not os.getenv('SONIQ_JAMENDO_CLIENT_ID'):pytest.skip('Jamendo client ID absent')
        try:rows=providers.search(provider,query,language,limit=2)
        except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ProxyError,httpx.ReadTimeout) as exc:pytest.skip(f'Network unavailable: {type(exc).__name__}')
>       assert rows, f'{provider} returned no legal preview metadata for {language}'
E       AssertionError: deezer returned no legal preview metadata for English
E       assert []

tests\test_live_providers.py:10: AssertionError
_________________ test_live_provider[Arabic-Amr Diab-deezer] __________________

provider = 'deezer', language = 'Arabic', query = 'Amr Diab'

    @pytest.mark.live
    @pytest.mark.parametrize('provider',['itunes','deezer','jamendo'])
    @pytest.mark.parametrize('language,query',[('K-pop','BTS'),('Hindi','Arijit Singh'),('Telugu','Devi Sri Prasad'),('English','pop'),('Arabic','Amr Diab')])
    def test_live_provider(provider,language,query):
        if provider=='jamendo' and not os.getenv('SONIQ_JAMENDO_CLIENT_ID'):pytest.skip('Jamendo client ID absent')
        try:rows=providers.search(provider,query,language,limit=2)
        except (httpx.ConnectError,httpx.ConnectTimeout,httpx.ProxyError,httpx.ReadTimeout) as exc:pytest.skip(f'Network unavailable: {type(exc).__name__}')
>       assert rows, f'{provider} returned no legal preview metadata for {language}'
E       AssertionError: deezer returned no legal preview metadata for Arabic
E       assert []

tests\test_live_providers.py:10: AssertionError
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\Muhammad Arham\OneDrive\Documents\Soniq_AI\SONIQ_AI_v2.5\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
SKIPPED [5] tests\test_live_providers.py:7: Jamendo client ID absent
FAILED tests/test_live_providers.py::test_live_provider[K-pop-BTS-itunes] - A...
FAILED tests/test_live_providers.py::test_live_provider[K-pop-BTS-deezer] - A...
FAILED tests/test_live_providers.py::test_live_provider[Hindi-Arijit Singh-deezer]
FAILED tests/test_live_providers.py::test_live_provider[Telugu-Devi Sri Prasad-deezer]
FAILED tests/test_live_providers.py::test_live_provider[English-pop-deezer]
FAILED tests/test_live_providers.py::test_live_provider[Arabic-Amr Diab-deezer]
6 failed, 4 passed, 5 skipped, 97 deselected, 1 warning in 18.26s
```

### screenshots — exit 1
```text
{
  "rendered": 34,
  "issues": [
    "Runner stopped: Page.wait_for_function: Timeout 30000ms exceeded."
  ]
}
```

### catalogue_browser — exit 1
```text
{
  "screenshots": [
    "390x844-dark-landing.png",
    "390x844-dark-upload-modal.png",
    "390x844-dark-my-uploads.png",
    "390x844-dark-delete-modal.png",
    "390x844-dark-after-delete.png"
  ],
  "issues": [
    "390x844-dark: Locator.click: Timeout 30000ms exceeded.\nCall log:\n  - waiting for locator(\"#nav [data-page=\\\"Moderation\\\"]\")\n",
    "Locator.click: Timeout 30000ms exceeded.\nCall log:\n  - waiting for locator(\"#nav [data-page=\\\"Moderation\\\"]\")\n"
  ],
  "axe": "Not implemented in this runner"
}
```

### mood_browser — exit 1
```text
{
  "screenshots": [
    "390x844-dark-guide.png"
  ],
  "issues": [
    "390x844-dark: ",
    ""
  ],
  "fps_samples": {},
  "axe": "Not implemented",
  "rtl": "Not implemented"
}
```

### theme_browser — exit 0
```text
{
  "screenshots": [
    "390x844-light-guide.png",
    "390x844-dark-guide.png",
    "1440x900-light-guide.png",
    "1440x900-dark-guide.png"
  ],
  "errors": [],
  "fps": {},
  "axe": "not implemented"
}
```

## Clean bundled catalogue (not live provider counts)
```json
{"Instrumental": 16}
```

See CATALOGUE_AUDIT.md for changes and open implementation gaps. Browser and real-provider verification must not be inferred from offline tests. Offline tests include foreign-key checks after each test and explicit disk cleanup assertions.

## v2.5 verification scope
SQLite only. New theme tables use SQLAlchemy Core and a scoped Alembic revision; legacy SQLite business logic and PostgreSQL runtime migration remain unfinished. See DATABASE.md, MOOD_THEMES.md, FEATURE_STATUS_V2.md. The separate build-time synthetic transfer and contrast reports are retained in TRANSFER_VERIFICATION.json and MOOD_CONTRAST.json; they are not new measurements from this runner. Browser FPS/screenshot data, if produced, are in test-artifacts/mood/run.json.
