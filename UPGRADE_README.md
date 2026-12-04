# Current upgrade: SONIQ AI v2.1 — Studio UI and validation

**Read `docs/VALIDATION_REPORT.md` first.** This release contains precompiled Tailwind, a shared UI refresh and new focused views, backend fixes and a real isolated test run. The sections below describe the historical build; any historical test status is superseded by the new validation report. The browser and hardware remain unverified. Back up your existing data before migrating.

# SONIQ AI v2.0 — Studio Edition (implementation build)

This is an extension of v1, not a rewrite. It keeps the lightweight HTML/CSS/JS, FastAPI, SQLite and NumPy stack and the 16 original demo audio files. All previous feature areas are retained; this version adds code paths for all previously missing feature areas, with scoped implementations, not commercial parity. **No new automated, Windows, browser, hardware, external integration, accuracy or end-to-end tests have been run at the user's request.** Keep a backup of v1 and its data; this is an unverified development build, not a production release.

## Start on Windows later
1. Extract into a new directory (do not overwrite v1). Install Python 3.11 or 3.12.
2. Run START_WINDOWS.bat. Visit http://127.0.0.1:8000 after the server starts.
3. Sign up; use Privacy & customization to enable optional capabilities as needed. The app uses a new empty DB unless SONIQ_DATA is set. To migrate, stop v1, back up its entire data folder, then copy the backup into the new project directory under `data`. Existing tables are preserved; new tables and a release trigger are created at startup.
4. PCM WAV analysis works with NumPy; to add other codecs, install `requirements-audio.txt` into the virtual environment. For expression analysis, install `requirements-camera.txt` separately (large ML dependencies, first run may need model weight downloads); Python 3.11 recommended. INSTALL_OPTIONAL_AI_WINDOWS.bat attempts both. Dependency compatibility and model availability have not been tested.
5. Optional Ollama: install Ollama separately, obtain a model, run Ollama locally, set `SONIQ_OLLAMA_MODEL` to your installed model name in the same terminal before starting the server. The actual recommendation list is calculated locally; model generates explanatory text. If no model or service, assistant reports its rule-based fallback. No API keys required for the local core.
6. Weather uses Open-Meteo with an explicitly entered city, only after opt-in. Browser speech support depends on browser/OS and can use a third-party speech service. Camera captures one frame with explicit consent. Facial expressions do not establish emotions; confirm the suggested mood yourself.
7. Admin: before launch set SONIQ_ADMIN_EMAIL and SONIQ_ADMIN_PASSWORD (at least 12 characters), then sign in with these. Admin publish accepts WAV with explicit redistribution permission; do not publish commercial audio without authorization.

## New pages
- AI Studio: multilingual intent vocabulary and optional Ollama, voice commands, explicit city weather, time context, opt-in expression snapshot.
- Artists: local artist/album profiles, follow/unfollow.
- Music recognition: approximate audio descriptors, spectrum sequence clip matching, relative-pitch humming matching, authorized lyrics token similarity, microphone WAV recorder. Search is against the accessible local catalogue only; 300-track match cap, 90-second analysis cap, no professional fingerprint service. Scores are similarities, not confidence. Mixed/polyphonic audio and noisy clips can fail.
- Recap & insights: year recap, daily/weekly/monthly UTC seconds, preference evolution, most-played profile, temporal popularity baseline hit@5; does not claim hybrid model accuracy.
- Release radar: in-app notifications for new local catalogue items by followed artists. No global release feed or background push.
- Privacy & customization: persisted optional permissions, accent, artwork palette, hide trending, language, adaptive queue. Recovery codes are single-use, require current password to enroll, and are not email recovery.
- Listening rooms: opt-in Jaccard similarity on shared-track likes; existing polling-based sync preserved, not guaranteed sample-accurate.
- Admin: role changes, public metadata edits (artist/genre), authorized WAV publishing, feedback status, bounded API error and recommendation request counts.

## Limitations
No Spotify/Apple Music full-track streaming, copyrighted lyrics fetching, global song recognition database, commercial release feed, production-grade abuse protection, calibrated emotion recognition, or trained multilingual language model bundled. Artwork is generated colour treatment, not licensed album covers. The code is designed for local development; secure network deployment requires HTTPS, rate limiting, backups and independent security review. Existing tests are included but are not evidence of the v2 build working. Run RUN_TESTS_WINDOWS.bat only when ready for the final testing stage.
