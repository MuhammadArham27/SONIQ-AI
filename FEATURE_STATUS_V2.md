# Studio redesign scope and verification

All feature areas from v1 are carried forward. A code path is not a verification result. Below describes what was added or improved and the scope limits. See FEATURE_STATUS.md for the original v1 baseline.

| Feature numbers | v2 implementation / limitation | Verification |
|---|---|---|
| 1 | Single-use recovery codes, password confirmation, reset and session revocation; no email reset | Verified — backend recovery, hashes, revocation |
| 5 | Shared public catalogue, private imports excluded from shared view | Verified — backend shared public tracks and isolation |
| 10 | Artist/album page and following | Verified — follow/release backend; page unverified |
| 15 | Optional DeepFace local expression estimate with consent and manual confirmation; dependencies/model/device unverified | Verified — consent rejection only; model unverified (skipped) |
| 16, 28 | Browser speech with consent, playback/volume/like commands | Unverified — real speech/browser controls |
| 17, 21, 26, 38, 59 | Local intent rules and optional Ollama explanations; limited Hindi/Telugu/Tamil vocabulary and localized response, not fluent fallback | Verified — backend rules and mocked Ollama; real LLM/voice unverified |
| 19 | Spectral and temporal audio features, cosine similarity; optional decoding | Verified — synthetic PCM features and similarity endpoint; other codecs unverified |
| 22 | Authorized lyrics token similarity, not semantic language model | Verified — text similarity unit and endpoint response; real lyrics relevance unverified |
| 29 | Local approximate spectrum sequence sample matching | Verified — synthetic demo clips; noise lowers top-1 |
| 30 | Local approximate relative-note interval matching | Verified — transposed note arrays only; microphone humming unverified |
| 31, 39 | Artist follows and new local catalogue notifications, not worldwide feed | Verified — local follow/release/dismiss backend |
| 32 | Opt-in adaptive reranking for next track outside rooms | Verified — preference persistence; playback queue unverified |
| 34 | Existing shared public playback polling, device sync unverified | Verified — backend membership/host state; device sync unverified |
| 35 | Opt-in room taste comparison using shared public likes | Verified — consent and compatibility calculation |
| 40 | Music profile based on top played genre | Verified — backend report; visual display unverified |
| 43, 45, 46 | Period reports, year recap and monthly genre evolution | Verified — UTC period aggregation and recap backend |
| 47 | Honest temporal popularity baseline hit@5, hybrid accuracy still not evaluated | Verified — known-answer baseline; hybrid accuracy unverified |
| 49, 51, 54 | Glass surfaces, animated background and page entrance animations, reduced motion support | Unverified — JS syntax only; browser blocked |
| 53 | Dynamic generated track palette; no actual album image analysis | Unverified — browser rendering |
| 55, 60 | Persisted accent and trending visibility; not drag-and-drop widgets | Unverified — browser display; settings backend tested |
| 62 | Admin role changes and session revocation; no broad account deletion workflow | Verified — role changes and session revocation |
| 63, 64 | Admin authorized WAV publication and public artist/genre metadata edits; no dedicated artist table | Verified — WAV rights/content and metadata edits |
| 66, 72 | Bounded API status/error counts, index counts; no distributed tracing | Verified — bounded API audit/error counters |
| 67 | Open/resolved feedback workflow | Verified — feedback status transition |
| 70 | Explicit settings for camera, mic, local LLM, weather and compatibility | Verified — consent persistence and selected access checks |
| Context | User-selected weather, optional actual weather via city, local time-aware mix | Verified — context ranking and mocked weather; live provider/time UI unverified |

The remaining original features are preserved from v1. No claim of feature-complete release. The above limitations remain relevant; full-song commercial streaming is not integrated. See docs/TEST_RESULTS.txt and docs/VALIDATION_REPORT.md. Browser, hardware and live provider checks remain open.

## v2.2 catalogue addendum — verification (supersedes earlier v2 test results)
| Capability | Verification |
|---|---|
| WAV/MP3/FLAC/OGG managed upload, content validation, limits, cover validation, duplicate per-owner detection | Verified in generated fixture tests |
| M4A full decode | Unverified / unsupported by available decoder |
| Owner edit/delete, approved upload withdrawal, public moderation, trash restore/purge, tombstones | Verified selected API cases |
| Bulk metadata import | Verified JSON dry-run and all-or-nothing tests; CSV and new-track metadata creation unimplemented |
| Private visibility, account deletion, disk cleanup and DB FK integrity | Verified selected API cases |
| Provider reference insertion | Verified synthetic iTunes fixture; actual catalogue unavailable, live probes skipped |
| Home/radio/queue and unlink APIs | Verified selected API cases; full frontend sync unverified |
| Password length, login attempt limits | Verified selected cases; full auth redesign incomplete |
| Landing, My uploads, modal, moderation, Trash | Unverified browser rendering; both browser attempts blocked |
| Undo, chart sync, provider bulk import, full settings, axe and performance | Unimplemented or incomplete |
| Offline backend test run | 64 passed, 1 skipped (DeepFace absent), 93% statement coverage, 15 live deselected |
| Live providers | 15 skipped (10 connection error, 5 missing Jamendo client ID) |


## v2.3 expansion verification

# SONIQ AI v2.3 — implementation and verification inventory

Verification refers only to automated tests actually executed. Backend verification is not a visual or hardware pass.

| Scope | Implementation | Verification |
|---|---|---|
| Part 10: /app, /admin/login, /admin and short-lived portal cookie | Partial: separate entry and management UI, legacy admin APIs still role-only | API cases verified; visual unverified |
| Admin listen, publish, metadata title edit, takedown/restore/purge | Partial UI; prior managed APIs retained | Legacy backend regression passed; new UI unverified |
| Moderator role | Partial: social-report read/resolve; not full moderation matrix | Unverified targeted role tests |
| TOTP 2FA, complete admin navigation, waveform editor, provider sync management | Missing | Unverified |
| Part 11: handles, request/accept/decline/cancel, remove, blocks, mutual suggestions | Implemented foundations | Selected request, duplicate, self, handle, blocking and concurrency cases verified; decline/cancel/suggestions unverified |
| Friend activity and private session | Implemented opt-in snapshot, no pre-consent plays | Verified API cases |
| Profile privacy, search, invites | Partial, no avatar/QR or full profile UI | Invite single-use verified; remaining cases unverified |
| Track shares and inbox | Public tracks only, unread/read, deletion tombstone display | Selected API cases verified; XSS browser rendering unverified |
| Album/artist/playlist shares, private friend-share ACL, reactions, deep links | Missing | Unverified |
| Collaboration | Viewer/editor, public-track insertion, unfriend removes access | Selected API cases verified; attribution/removal UI missing |
| Blend | On-demand hybrid mix with compatibility consent | Verified selected API cases; daily refresh and persistence missing |
| Jam | Friend-only join, queue, host playback state, leave endpoint | Selected API cases verified; physical sync, kick and Jam UI missing |
| Compatibility | Public liked-track Jaccard, both consent | Verified selected API cases; weighted artists/genres missing |
| Abuse reports and social export | Basic endpoints | Unverified; comprehensive export and moderation controls missing |
| Social notifications, per-friend mute, remove all friends, QR | Missing | Unverified |
| Part 12: tests | Partial; 12 new test functions and existing suite | 76 total passes, 1 skip; browser blocked |
| Part 13: merging CSS / styleguide | Partial; 6 CSS examples; gradient fallbacks for artwork/language; shared styles for new portal pages | JS syntax only, no browser/AA/RTL verification |
| Class merge helper, full component library, universal tokens, artwork sampling | Missing | Unverified |
| Part 14: timed lyrics | LRC validation, rights check, edit/seek/highlight UI | API selected cases verified, browser unverified |
| EQ | Ten-band settings persistence; **no actual EQ processing**, crossfade or normalization | Settings API verified |
| Podcasts/audiobooks, PWA offline cache, alarms, new audio engine | Missing; existing sleep timer retained | Unverified |
| Part 15: AI playlist | Local multilingual rules and catalogue ranking; save UI | Selected API case verified, UI unverified |
| Artist bio/story, lyric translation, external alerts | Missing | Unverified |
| Mood-from-day | Existing context recommendations retained; new orchestration missing | Existing regression only |
| Part 16: streaks, badges, games/challenges, cards, comments, chat | Missing | Unverified |
| Part 17: artist portal and application | Partial; admin approval, guarded portal, own-track list, existing uploads/moderation | Approval and role guard API verified |
| Artist albums, scheduling, analytics, embedding, cover generator | Missing | Unverified |
| Part 18: device registry and transfer marker | Partial; account-isolated API, no automatic remote playback | Selected API cases verified |
| Notifications email/push, admin metrics, backups, reversible migrations, five-language i18n, Stripe test mode | Missing | Unverified |
| Part 19: backend quality | Partial: bounded Pydantic models and scoped transactions; not full pagination, uniform errors, audit, security suite | Selected offline cases only |
| Part 20: unattended run | Offline stage completed; combined run interrupted in live stage; screenshot run blocked | Offline 76 pass; browser, axe, FPS, load, live and clean checkout unverified |

## Spotify-style feature comparison (functional categories, not an assertion of current Spotify parity)
| Category | SONIQ |
|---|---|
| Listening library and playlists | Existing local and provider-reference functions |
| Friend connections | Partial |
| Friend activity | Opt-in recent snapshot |
| Sharing | Public tracks only |
| Collaborative playlists | Partial backend |
| Blend | On-demand backend |
| Jam | Approximate server state backend |
| Device Connect | Device registry and transfer marker, not remote playback |
| Podcasts, offline, social games | Missing |

## Retention
Social tables are on the local SQLite server. Account deletion cascades through new foreign keys; historical portal sign-in audit retains numeric user IDs and timestamps. Invite tokens are stored hashed. Rate-limit records expire when new actions are attempted. Comprehensive retention jobs and social data export are still missing.

## v2.4 addendum verification matrix

| Requirement | Implementation | Verification |
|---|---|---|
| 12 shared mood definitions | Implemented | Unit/API verified |
| Mood setting isolation, lock, consent and dwell | Implemented | Unit/API verified |
| Mood event retention and account cascade | Implemented | API verified |
| Mood recap counts | Implemented | API verified, browser unverified |
| Dark/light sample contrast | Implemented | Token-level verification only |
| Listener/player, auth, admin and artist mood theme resources | Implemented | JavaScript syntax checked; browser unverified |
| Intensity, particle toggle, reduced motion, visibility pause | Partial (shared effect; CSS) | Browser unverified |
| /dev/moods examples | Implemented | Route verified, browser unverified |
| Full WCAG, per-page responsive, low-power, FPS, RTL | Partial/missing | Unverified |
| Runtime database URL | SQLite only | SQLite URL and rejection tests |
| Online SQLite snapshot transfer/backup | Implemented | SQLite verified |
| Neutral CSV export and import | SQLite schema only | SQLite round-trip verified |
| Row counts, checksums, schema, sequences, FK checks | Implemented | SQLite verified |
| Exact schema/ER dictionary | Generated | Fresh SQLite inspection |
| Admin database health | SQLite only | API verified |
| Full SQLAlchemy ORM/repositories and Alembic migrations | Missing | Unverified |
| PostgreSQL/MySQL runtime and cross-dialect data migration | Missing | Unverified / PostgreSQL matrix skipped |
| Portable normalization and portability lint | Missing | Unverified |
| 50k/5k load, EXPLAIN, scheduled backups, admin restore | Missing | Unverified |
| Existing requested expansions from Parts 1–20 | Unchanged unless listed here | Previous reports only; regression run does not establish all requirements |

## v2.5 Appearance
| Feature | Implementation | Verification |
|---|---|---|
| Exact 15 base colours, 6 light/dark themes | Implemented | API/config tests |
| Sampled token contrast | Implemented | 144 combinations and all 15 accents |
| Theme settings, preview API, language dwell | Implemented | Selected API tests |
| Appearance settings isolation and account cascade | Implemented | API tests |
| Theme-only SQLAlchemy Core and Alembic revision | Implemented | Scoped up/down/up and FK index tests |
| Existing SQLite snapshot/neutral transfer | Retained | Synthetic round trip |
| Appearance UI and mood tint overlay | Implemented | Browser unverified |
| Full legacy migration and PostgreSQL | Missing | Unverified |
| Rendered WCAG, RTL, FPS, artwork sampling | Partial/missing | Unverified |
