# SONIQ v2.6 — navigation map
Source audit: original v2.5 Aesthetic Themes archive; Windows Stable Edition may contain later fixes. Frontend overlay deliberately does not replace existing JS renderers, API clients, Python, config, database or dependencies.

| Existing view / capability | New location |
|---|---|
| Discover, recommendations, trending, context filters | Home; context controls in expandable mix panel |
| AI DJ, AI Studio (voice, time, weather, expression snapshot) | Home DJ card and top-bar AI menu |
| Release radar | Home shortcut and notification menu |
| Search, provider search, Music recognition (sample, hum, lyrics, audio), AI playlist | Search hub and sub-tabs |
| Library, Favourites, History, Playlists, Import music, My uploads, Artists | Your Library tabs and library shortcuts |
| Friends (find people, requests, activity, blocked, privacy), Shared with you, Listening rooms | Friends hub tabs; friend activity right panel |
| Analytics, Recap & insights | Your stats tabs |
| Now playing, queue, Lyrics, Audio preferences, volume, shuffle, repeat, sleep | Player controls and player menu |
| Settings, Privacy & customization, Feedback, Appearance, Mood themes, artist application | Avatar > Settings group tabs |
| Admin role / moderator role | Avatar > Admin login |
| Artist role | Avatar > Artist portal |
| Admin Dashboard | Overview |
| Admin Catalogue, Add songs, Trash | Catalogue tabs |
| Admin Social reports, Artist applications | Moderation tabs |
| Admin Users, Sign-in audit | People tabs |
| Existing admin health and monitoring endpoints | Insights / System: read-only existing health and monitor where available |
| Artist profile and own tracks | Artist Home / Music / Profile; audience data not fabricated |
| Existing guides | Direct guide links in account menu |

## Scope and conflicts
- Five primary user groups; mobile Profile replaces Stats on the bottom bar, Stats remains reachable through Profile. Six administrator groups as explicitly requested, four artist groups. Moderator permissions remain limited to social reports.
- Existing `/` and `/app` serve one HTML file. Login and signup use `#login` and `#signup`; adding server routes is prohibited. Existing recovery-code dialog remains the recovery flow; email delivery is not fabricated.
- Public landing endpoint returns cached provider metadata, not guaranteed playable previews. No promise of unlimited copyrighted songs. No new podcast, Blend, Jam-specific, charts, downloads, audience, notifications or backup functionality is fabricated; existing rooms, release radar and sharing remain available. Extra backend-only capabilities without existing UI are outside this overlay.
- Existing native select values are preserved in hidden native controls behind keyboard-accessible custom choice menus. Existing frontend renderers and auth handlers remain authoritative. Browser interaction checks cover selected functional flows; exhaustive two-click route crawling and five visual review iterations are not claimed.

## Existing backend route inventory (unchanged)

**advanced.py**

- `MIDDLEWARE http`
- `GET /api/studio/settings`
- `PUT /api/studio/settings`
- `POST /api/studio/recovery`
- `POST /api/studio/reset`
- `GET /api/studio/artists`
- `POST /api/studio/follow`
- `GET /api/studio/releases`
- `POST /api/studio/dismiss/{tid}`
- `GET /api/studio/audio/{tid}`
- `GET /api/studio/similar/{tid}`
- `POST /api/studio/match`
- `POST /api/studio/expression`
- `POST /api/studio/assistant`
- `GET /api/studio/weather`
- `GET /api/studio/recap`
- `GET /api/studio/compatibility/{code}`
- `GET /api/studio/model`
- `PATCH /api/studio/admin/user/{uid}`
- `PATCH /api/studio/admin/track/{tid}`
- `PATCH /api/studio/admin/feedback/{fid}`
- `GET /api/studio/admin/monitor`
- `POST /api/studio/admin/publish`

**app.py**

- `MIDDLEWARE http`
- `GET /`
- `GET /api/health`
- `POST /api/register`
- `POST /api/login`
- `POST /api/logout`
- `GET /api/me`
- `PUT /api/preferences`
- `GET /api/tracks`
- `GET /api/audio/{tid}`
- `POST /api/import`
- `POST /api/events`
- `POST /api/likes/{tid}`
- `GET /api/recommend`
- `GET /api/similar/{tid}`
- `GET /api/trending`
- `GET /api/history`
- `GET /api/playlists`
- `POST /api/playlists`
- `PUT /api/playlists/{pid}`
- `DELETE /api/playlists/{pid}`
- `GET /api/shared/{code}`
- `GET /api/analytics`
- `GET /api/export`
- `DELETE /api/account`
- `POST /api/feedback`
- `GET /api/admin`
- `POST /api/rooms`
- `POST /api/rooms/{code}/join`
- `GET /api/rooms/{code}`
- `PUT /api/rooms/{code}`
- `GET /api/landing`
- `GET /api/home`
- `GET /api/radio/{tid}`
- `GET /artist`
- `GET /dev/styleguide`
- `GET /dev/moods`
- `GET /api/admin/db/health`

**catalogue.py**

- `POST /api/tracks`
- `GET /api/tracks/{tid}`
- `GET /api/tracks/{tid}/cover`
- `GET /api/me/uploads`
- `PATCH /api/tracks/{tid}`
- `POST /api/tracks/{tid}/submit-public`
- `GET /api/admin/moderation`
- `POST /api/admin/tracks/{tid}/approve`
- `POST /api/admin/tracks/{tid}/reject`
- `GET /api/tracks/{tid}/impact`
- `DELETE /api/tracks/{tid}`
- `POST /api/admin/tracks/{tid}/takedown`
- `POST /api/admin/tracks/bulk-takedown`
- `GET /api/admin/trash`
- `POST /api/admin/tracks/{tid}/restore`
- `DELETE /api/admin/tracks/{tid}/purge`
- `POST /api/tracks/{tid}/report`
- `PATCH /api/admin/reports/{rid}`
- `DELETE /api/playlists/{pid}/items/{tid}`
- `DELETE /api/me/library/{tid}`
- `GET /api/me/library`
- `GET /api/admin/catalogue-audit`
- `POST /api/admin/tracks/import`
- `GET /api/providers/search`
- `POST /api/tracks/from-provider`
- `GET /api/queue`
- `PUT /api/queue`
- `DELETE /api/me/history/{tid}`

**expansion.py**

- `GET /api/lyrics/{tid}`
- `PUT /api/lyrics/{tid}`
- `GET /api/eq`
- `PUT /api/eq`
- `POST /api/ai/playlist`
- `POST /api/artist/apply`
- `GET /api/admin/artist-applications`
- `POST /api/admin/artist-applications/{uid}/approve`
- `GET /api/artist/profile`
- `POST /api/connect/devices`
- `GET /api/connect/devices`
- `POST /api/connect/transfer`

**mood.py**

- `GET /api/moods`
- `GET /api/me/mood-settings`
- `PUT /api/me/mood-settings`
- `POST /api/me/mood`
- `GET /api/me/mood/suggest`
- `GET /api/me/mood/history`

**portals.py**

- `GET /app`
- `GET /admin/login`
- `POST /api/portal/admin/login`
- `GET /admin`
- `GET /api/portal/admin/session`
- `GET /api/portal/admin/signins`

**social.py**

- `GET /api/friends/settings`
- `PUT /api/friends/settings`
- `GET /api/users/search`
- `GET /api/users/{handle}`
- `POST /api/friends/requests`
- `POST /api/friends/requests/{rid}/{action}`
- `GET /api/friends`
- `DELETE /api/friends/{b}`
- `POST /api/blocks/{b}`
- `DELETE /api/blocks/{b}`
- `GET /api/friends/activity`
- `POST /api/shares`
- `GET /api/shares/inbox`
- `POST /api/shares/{sid}/read`
- `POST /api/invites`
- `POST /api/invites/{code}/redeem`
- `GET /api/friends/{b}/compatibility`
- `POST /api/reports/user`
- `GET /api/admin/social-reports`
- `POST /api/admin/social-reports/{rid}/resolve`
- `GET /api/friends/export`
- `POST /api/playlists/{pid}/collaborators`
- `GET /api/friends/collaborations`
- `GET /api/friends/collaborations/{pid}`
- `POST /api/friends/collaborations/{pid}/tracks`
- `POST /api/blends`
- `POST /api/jams`
- `POST /api/jams/{j}/join`
- `GET /api/jams/{j}`
- `POST /api/jams/{j}/queue`
- `PUT /api/jams/{j}`
- `POST /api/jams/{j}/leave`

**themes.py**

- `GET /api/themes`
- `GET /api/themes/{slug}`
- `GET /api/palette`
- `GET /api/me/theme-settings`
- `PUT /api/me/theme-settings`
- `POST /api/me/theme`
- `GET /api/me/theme/suggest`
- `GET /dev/themes`

