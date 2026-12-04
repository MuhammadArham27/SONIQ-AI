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
