# SONIQ AI v2.2 catalogue engineering audit

## Source inspected before modifications
Base: supplied SONIQ_AI_v2.1_TAILWIND_STUDIO.zip. Existing `docs/SOURCE_AUDIT.md` contains the earlier route/DB inventory; this document records changes to that inventory. Base includes vanilla JS, precompiled Tailwind, FastAPI, SQLite and 16 original instrumental tracks. Views: authentication, Discover, Library, Favourites, History, Playlists, AI DJ, Listening rooms, Analytics, Import music, Settings, AI Studio, Artists, Music recognition, Recap & insights, Release radar, Privacy & customization, Search, Now playing, Feedback, Admin, persistent player and shared playlist. Existing paths and header retained. New password minimum is 10 for registration/reset; login accepts legacy passwords. Duplicate registration message made generic but status 409 remains for compatibility. The old API error shape `detail` is retained; managed errors additionally carry `error:{code,message}`. FastAPI's native validation responses retain their original shape.

## Findings and changes by file
| File | Change |
|---|---|
| app.py | Route legacy import to managed validator, resolve storage safely, verified content type, no audio proxy, lock events/playlist/room writes against deletion, prevent demo reseed after admin withdrawal, owner account file cleanup, aggregate anonymous deleted plays/listening seconds, login attempt limits and dummy hash, public landing metadata, home and radio. |
| advanced.py | Resolve managed audio for analysis, route existing authorized admin WAV publication to the managed upload pipeline; reset minimum 10. |
| catalogue.py | New managed CRUD/approval/report/trash/restore/purge, hash/name dedupe, file checks, quota/rate limits, upload audit, metadata-only provider insertion, persisted queue API, library/history unlink, JSON bulk metadata edits. |
| backend/providers/__init__.py | Deezer/iTunes/Jamendo metadata search adapters; HTTPS links only, no server audio download. |
| config/catalogue_seeds.json | Curated query seeds (not executed by a background sync job). |
| static/index.html, catalogue.css, catalogue.js, app.js | Landing language chips and animated CSS, remember-me, My uploads, modal upload with metadata/cover and progress/cancel, delete impact confirmation, provider search, moderation, trash, direct external preview URLs, stale-track polling/skip. |
| tests/test_managed_catalogue.py | Added 23 collected cases, includes four generated codecs, validation, approvals, permissions, cascade, disk checks, queue/radio/home, race and authentication. |
| tests/conftest.py | Reset managed folder for each test; PRAGMA foreign_key_check after every offline test. |
| tests/test_live_providers.py, tests/fixtures/providers/itunes.json | Separate live probes; synthetic iTunes schema fixture, not a recorded real provider result. |
| tests/ui/catalogue_e2e.py, tests/ui/screenshot_all.py | Automated browser cases and screenshot attempts. |
| tests/run_all.py, pytest.ini, RUN_TESTS_WINDOWS.bat | One unattended command; live marker separation; automatic Windows Chromium install; report generator. |
| requirements.txt | SoundFile and Pillow. |
| FEATURE_STATUS_V2.md, README.md, docs/* | New status and real run evidence. |

## Newly introduced API contracts
All mutations require X-Soniq-Request: 1. User/admin authentication uses existing cookie. `tid` is the stable track ID; playlist item ID in DELETE is the track ID because the original join table has composite key (pid,tid).
| Method & path | Role | Input → output | Tables |
|---|---|---|---|
| POST /api/tracks | User | multipart file/title/artist/album/language/genre/mood/activity/BPM/lyrics/rights/cover → id, optional duplicate | tracks, catalogue_uploads, sequence, audit, releases |
| GET /api/tracks/{tid} | User, visible | ID → track metadata | tracks |
| GET /api/tracks/{tid}/cover | User, visible | ID → verified image | tracks |
| PATCH /api/tracks/{tid} | owner of private track/admin | typed partial metadata → ok | tracks, audit |
| GET /api/me/uploads | User | → owned uploads including approved submissions | tracks |
| POST /api/tracks/{tid}/submit-public | owner | → ok | tracks,audit |
| GET /api/tracks/{tid}/impact | creator/admin | → playlists,rooms,likes,events counts | tracks and link tables |
| DELETE /api/tracks/{tid} | creator/owner | → ok, permanent | tracks, link tables, deleted_totals, audit |
| POST /api/admin/tracks/{tid}/approve or reject | admin | reason → ok | tracks,releases,audit |
| GET /api/admin/moderation | admin | → pending,reports | tracks,reports |
| POST /api/admin/tracks/{tid}/takedown | admin | reason → ok | trash,tombstone,tracks,links,audit |
| POST /api/admin/tracks/bulk-takedown | admin | IDs,reason → count | same |
| POST /api/admin/tracks/{tid}/restore | admin | reason → ok | trash,tombstone,tracks,audit |
| DELETE /api/admin/tracks/{tid}/purge | admin | JSON reason → ok | trash,audit; tombstone remains |
| GET /api/admin/trash | admin | → withdrawn track snapshots, reason and time | trash |
| POST /api/tracks/{tid}/report | user,visible | reason → ok | reports |
| PATCH /api/admin/reports/{rid} | admin | reason → ok | reports,audit |
| GET /api/admin/catalogue-audit | admin | → immutable app-level audit list | audit |
| POST /api/admin/tracks/import | admin | rows,dry_run,all_or_nothing → errors,valid,written | tracks,audit |
| DELETE /api/playlists/{pid}/items/{tid} | playlist owner | → ok | playlist_items |
| DELETE /api/me/library/{tid} | user | → ok | catalogue_library,likes |
| GET /api/me/library | user | → saved provider references | catalogue_library,tracks |
| DELETE /api/me/history/{tid} | user | → ok | events |
| GET /api/providers/search | user | provider,q,language → normalized metadata | provider_cache |
| POST /api/tracks/from-provider | user | provider,provider_id → id | provider_cache,tracks,catalogue_library,tombstone,audit |
| GET /api/queue | user | → ordered track IDs | catalogue_queue |
| PUT /api/queue | user | tracks[] → ok | tracks,catalogue_queue |
| GET /api/home | user | → made_for_you,jump_back_in,trending,daily_mixes | tracks,events,likes,users |
| GET /api/radio/{tid} | user | → ranked similar tracks | tracks,events,likes |
| GET /api/landing | public | → available public provider metadata only | tracks |

New tables use FK cascades for current links: catalogue_uploads, catalogue_library, catalogue_queue, deleted_totals. catalogue_trash stores withdrawn metadata; catalogue_tombstone blocks provider IDs, normalized names and hashes; catalogue_audit append-only triggers prevent UPDATE/DELETE; catalogue_sequence allocates stable track IDs; provider_cache stores only metadata for 24 hours; catalogue_reports retains historical IDs for moderation. auth_attempts stores hashed IP/email/action keys with timestamps. DB administrators with filesystem access can modify SQLite itself; audit is immutable through normal app/SQL operations, not externally tamper-proof.

## Cascade semantics and safety
Within an immediate write transaction: move admin-withdrawn rows to trash and tombstone; preserve anonymized per-user total event counts/seconds; delete playlist, like, event, queue, release, dismissal, audio index and saved library links through FK cascade; clear room track/position/play state, invalidate recommendation logs, then remove active row. Derived artist/album counts recalculate on read. Restore reinserts the original ID, not old links or events. Permanent user deletion and admin purge unlink managed audio and cover after commit; DB/filesystem are not jointly atomic. Account deletion removes both active and trashed uploads including approved uploads by the account. Tests verify disk deletion of managed files and no foreign-key orphans, including concurrent likes/playlist writes. Original immutable demo assets are not physically erased from the distributed ZIP when a catalogue entry is purged; tombstones prevent re-seeding. Deleted aggregate counts are not retained by date or genre. Owner deletion has no undo and is explicitly permanent. Cross-client playback checks availability every ten seconds; buffered audio cannot be retroactively revoked. Windows file-lock handling, crash-safe deletion journal and orphaned physical files after process interruption are open issues.

## Fixed in code, evidence and open scope
- Extension-only/partial decoder checks, unchecked legacy MIME, unsafe original filename usage, no managed lifecycle, no quota, no owner deletion, no trash/tombstones, no explicit public moderation and account deletion only deleting legacy private audio: addressed in managed paths; API tests cover the listed positive/negative cases.
- Database races between deletion and playlist/like operations: immediate transactions and FK assertions. Test verifies 12 concurrent operations, not a load certification.
- Legacy minimum length 8 and no authentication attempt limits: new registration/reset minimum 10; tested login rate limiting. Existing users may still sign in. Duplicate email status leaks existence; generic text does not solve status-based enumeration. Signup terms/consent form, strength meter, language onboarding, full account/settings redesign, complete settings persistence and crossfade/gapless/normalization playback are unfinished.
- Cover art validation: Pillow verifies accepted PNG/JPEG/WebP and size. WAV/MP3/FLAC/OGG generated fixtures decoded. M4A signature supported but libsndfile cannot generally decode M4A; such files are rejected, not silently accepted. Optional compatible decoder still needed. Existing demo audio may be privately imported deliberately; dedupe is per owner on uploaded hashes/names; public provider references dedupe against public tracks; legacy admin publication allows demo audio reuse. No global uniqueness constraint across every path; legacy admin metadata edits and bulk paths need further hardening. Rate limit counts successful uploads, not rejected attempts; reverse proxy body limits not provided. Existing migrated upload sizes/rights timestamps are not retroactively invented.
- Provider references: no copyrighted audio bundled or fetched server-side. iTunes/Deezer/Jamendo search code exists; only synthetic iTunes fixture tested, live calls blocked, no licence/legal verification outside APIs. Usage of promotional previews must comply with provider terms; real multilingual catalogue remains empty. No chart sync/background refresh, provider bulk import, true ISRC for all providers, full contract abstraction or live artwork verification. JSON bulk import edits existing public metadata only, not CSV or arbitrary track creation. No auto public approval. Tombstone admin override via restore only; no override of purged entries. No actual provider preview playback verified.
- UI: new views use prior Tailwind CSS, modal native focus trapping, layout adaptation. Browser blocked at first navigation; no AA/axe verification, no screenshots, no audio timing verification. Provider landing language chips show cached metadata when present, not real curated results by default. No preview controls on landing, no separate login/signup routes, no rotating artwork collage, no performance metrics. Catalogue page does not cover all requested library unlink/report/queue/bulk import UI controls. API queue persisted but existing frontend queue not fully synced. Existing admin publish and metadata controls retained; no new comprehensive admin metadata form. No undo. UI E2E script attempts upload/play/delete/trash/restore, does not yet cover all requested browser flows/axe.
- No automated commit history or clean git-checkout full rerun produced. One-command runner was attempted, offline stage completed, environment stopped it during live stage; individual live and browser runs collected separately. Final offline rerun after final hardening is the authoritative offline result. No human test requested or required for this report.
