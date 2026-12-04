# SONIQ AI v2.6.1 — Account access and shell repair

## Defects found and corrected
- Preview and auth screens lacked a persistent, explicit administrator entry point. Added visible User login, Create account, and Admin login links, with real existing route URLs. The account links are inserted into HTML as a fallback before the shell enhancement runs.
- The previous adapter removed the Sleep Timer button from the document to create a detached menu, then looked it up by ID before mounting that menu. This raised a null-reference error and interrupted listener shell setup. The corrected code mounts the menu before finding its controls.
- The administrator submit handler selected the first button in the form. Adding an eye button before submit therefore disabled the wrong button. The selector now explicitly targets the submit control; API calls, authentication, and access rules are unchanged.
- The listener and administrator forms now have a visible 44px in-field eye toggle, accessible Show/Hide password labels, focus styling, and a separate confirmation toggle in signup. The signup wizard retains entered values when stepping back.
- Startup observers reconcile listener and administrator navigation when an existing session or legacy boot finishes before the frontend adapter attaches.
- The listener preview fills the available central panel; the empty playback sidebar is not opened automatically. The home greeting and shelf density are improved.
- The administrator overview contains existing counts, quick management actions, database integrity information from the existing database health API, and a public catalogue snapshot. No synthetic statistics are used.

## Entry points
- Preview: http://127.0.0.1:8000/
- User login: http://127.0.0.1:8000/app#login
- User signup: http://127.0.0.1:8000/app#signup
- Administrator login: http://127.0.0.1:8000/admin/login
- Approved artist: http://127.0.0.1:8000/artist (sign in through the listener portal first).

## Verification performed here
The original v2.5 Aesthetic Themes archive and earlier v2.6 overlay were available, not the user's final locally repaired Stable Edition. The installer is a presentation-only overlay: it verifies backend and requirements hashes and creates a rollback backup. Its existing HTML markers are checked. No source database is copied or edited.

Normal Chromium URL navigation is denied by this environment. A focused rendered fixture test loaded the actual HTML/CSS/JS with Chromium `set_content`; frontend API requests were forwarded to the real FastAPI application through TestClient and an isolated cookie jar. Storage/history primitives were adapted for the fixture's about:blank context. The fixture tested registration, returning user login, rejection of incorrect passwords, role protection, password visibility, signup back navigation, user shell initialization, administrator session authorization, and administrator overview navigation and database health. It ran successfully at 390×844 and 1440×900 in light/dark browser contexts. Screenshots were captured. These are rendered integration fixture checks, not end-to-end browser URL/cookie navigation or full design-matrix verification.

The separate local HTTP Playwright test `tests/ui/account_access_e2e.py` is included but has not been executed end-to-end here. It is also included in `python -m tests.run_redesign`. The larger prior redesign audit still has outstanding coverage and requirements. Do not interpret this focused repair as complete Spotify parity, full visual review, or production certification.
