# SONIQ AI v2.1 — Studio UI and validation

## Start here (Windows, existing Python 3.10.11 environment)

1. Stop the old SONIQ server. Extract this archive into a new directory; do not overwrite the previous project. Back up the previous `data` folder and copy the backup into the new project only if you want to migrate your accounts/music. If using `SONIQ_DATA`, back up that location instead. Do not copy `.venv` between folders; use the existing interpreter from its original location or create a new virtual environment in this folder.
2. Open the new folder in VS Code. Activate an existing virtual environment by its original absolute path or create `python -m venv .venv` and run `.\.venv\Scripts\Activate.ps1`.
3. `python -m pip install -r requirements.txt -r requirements-dev.txt` (and optional audio/camera requirements if desired). No Node/npm or Tailwind CDN needed. Set `SONIQ_OLLAMA_MODEL` to an installed model if wanted, as in UPGRADE_README.md.
4. `python -m uvicorn app:app --host 127.0.0.1 --port 8000` and open http://127.0.0.1:8000. Register or sign in with migrated credentials. Registration asks for password confirmation.
5. In a second terminal, run `python -m pytest -q --maxfail=0 -ra --cov` or use RUN_TESTS_WINDOWS.bat. Test data is isolated from the real application DB.
6. `python -m playwright install chromium` then `python tests/ui/screenshot_all.py`. This starts a separate local server and uses a temporary test DB. View docs/screenshots and docs/SCREENSHOT_INDEX.md. It does not require your real account or admin credentials.

## Source audit and changes

`SOURCE_AUDIT.md`: pre-edit view inventory, 52 declared route definitions including root HTML, request/response summaries, access and database table mapping. Standard FastAPI docs/static mount are noted separately. Source route contracts and header/cookie behavior retained.

| File | Changes |
|---|---|
| static/index.html | Auth confirmation, top controls, status landmarks, persistent spectrum canvas |
| static/tailwind.css | Locally precompiled Tailwind 4.1.10 utilities, no runtime compiler |
| static/redesign.css | Shared visual tokens, focus/reduced motion, responsive navigation, charts/tables/dialogs |
| static/redesign.js | Dynamic utility composition, skeleton/retry/empty, search, queue, feedback, recovery modal, typed deletion, upload progress, recap, library tabs, speech command mapping, persistent spectrum |
| static/app.js | Human-readable validation errors and typed deletion hook |
| static/studio.js | Original advanced frontend retained; enhancement hooks wrapped in redesign.js |
| app.py | WAV/container validation, group privacy, UTC dates, concurrent like locking, additive legacy columns, release trigger timestamp precision |
| advanced.py | Blank-city rejection, explicit fallback label, recovery/follow locking, WAV publish signature check |
| tests/ | Original integration assertions preserved, shared isolated fixtures, named backend modules and Playwright capture script |
| requirements-dev.txt / RUN_TESTS_WINDOWS.bat | Test-only dependencies and coverage runner |
| FEATURE_STATUS_V2.md | Evidence-scoped Verified / Unverified column |

## Actual backend run

`python -m pytest -q --maxfail=0 -ra --cov` (Linux, Python 3.13.5, OPENBLAS_NUM_THREADS=1). See verbatim output in TEST_RESULTS.txt. Final run: 41 passed, 1 skipped, 0 failed; 94% statement coverage. DeepFace missing, so optional model test skipped. Warnings are in log (optional decoder deprecations and test SQLite resource warnings). Original run: 34 passed, 4 failed, 1 skipped; see TEST_BASELINE.txt. Coverage is line/statement coverage, not percentage of features complete. Windows/Python 3.10.11 has not been rerun here.

| Confirmed failure | Fix |
|---|---|
| Empty city accepted and provider called | Reject invalid city before network request |
| HTML with WAV extension accepted | Validate WAV container and length; basic magic checks for other formats |
| Concurrent likes could violate unique constraint | Serialize toggle with BEGIN IMMEDIATE |
| Release published within same second as follow missed | Fractional timestamps in recreated trigger |

Additional audit issues addressed: private tracks excluded from group ranking (strengthened test), UTC analytics dates, recovery/follow write serialization, legacy track column migration, WAV publish signature validation, raw validation message formatting, and smart-queue button binding. Additional tests cover old database migration and recognition catalogue cap (mock descriptors). These fixes are grouped in commits, rather than one commit per page/module; history summary in GIT_HISTORY.txt. No original failing assertion was removed or relaxed. A privacy test was strengthened to ensure a private track would otherwise rank near the top.

## Audio benchmark

See AUDIO_BENCHMARK.txt. 16 original generated tracks, 4-second excerpts: clean top-1 16/16, 20 dB SNR top-1 10/16, transposed note arrays top-1 16/16. The latter is not an audio humming or tempo-shift test. BPM expected/measured: 132/129.2, 90/92.3, 60/58.7 (15 BPM tolerance for coarse autocorrelation). Minimum clean match score margin 0.0527. This small synthetic catalogue does not establish real-world accuracy.

## UI evidence and open gaps

No screenshots captured: Chromium rejects local server navigation with ERR_BLOCKED_BY_ADMINISTRATOR. The capture script failed as designed, and UI_RUN.txt records the actual error. JS syntax checks succeeded for all three files. No formal WCAG audit, real layout measurements at breakpoints, browser console pass, screenshot evidence, playback timing, multi-device rooms, microphone, DeepFace, real Ollama, or real weather calls were verified. UI component integration is code-level only. The 6-second recorder remains bounded below 90 seconds; adjustable capture duration/recording meter, complete standalone error-route handling, all bespoke loading states, full session-expiry workflows, full per-control accessibility, and additional workflow-level modals remain open. Leaving a listening room stops local polling but does not yet remove server membership. Export retains the original response shape and is not a complete dump of every advanced user-owned table. Compressed audio checks are container signatures only, not full decoding/validation. No commercial streaming or global catalogue services added. Backend tests do not establish actual multilingual voice playback; the JS mappings are syntax-checked only. Actual tempo-shifted humming, robust noisy recognition, broader lyric ranking evaluation and full UI automation remain future verification work. This is a development upgrade, not a production readiness certification.
