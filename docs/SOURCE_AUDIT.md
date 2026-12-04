# Original v2.0 source audit

Reviewed app.py, advanced.py, intelligence.py, seed.py, both JS files, HTML, CSS, requirements, existing tests and documentation. All authenticated routes additionally read users/sessions; failed API calls and recommendation calls may write audit.

## Views

| View | Primary API family |
|---|---|
| Auth | register/login/logout/studio/recovery/reset |
| Discover | recommend/trending/tracks |
| Library | tracks |
| Favourites | tracks/likes |
| History | history |
| Playlists | playlists/shared |
| AI DJ | recommend |
| Listening rooms | rooms/studio/compatibility |
| Analytics | analytics |
| Import music | import |
| Settings | preferences/export/account/feedback |
| AI Studio | studio/assistant/weather/expression |
| Artists | studio/artists/follow |
| Music recognition | studio/audio/similar/match |
| Recap & insights | studio/recap/model |
| Release radar | studio/releases/dismiss |
| Privacy & customization | studio/settings/recovery |
| Admin | admin/studio/admin/* |
| Persistent player / immersive | audio/events/likes/recommend/rooms |
| Shared playlist | shared |

## Routes

| Method | Path | Access | Request → response | Tables |
|---|---|---|---|---|
| GET | `/` | Public | HTML | — |
| GET | `/api/health` | Public | status,version,catalogue,external_streaming | — |
| POST | `/api/register` | Public | Auth → user profile + cookie | users,sessions |
| POST | `/api/login` | Public | Auth → user profile + cookie | users,sessions |
| POST | `/api/logout` | Public | ok + cookie deletion | sessions |
| GET | `/api/me` | Signed in | id,name,email,role,prefs | users,sessions |
| PUT | `/api/preferences` | Signed in | preference object → filtered object | users |
| GET | `/api/tracks` | Signed in | q,genre,language → track list + liked | tracks,likes |
| GET | `/api/audio/{tid}` | Signed in | tid → file bytes | tracks |
| POST | `/api/import` | Signed in | multipart metadata,file,rights → id | tracks |
| POST | `/api/events` | Signed in | Event → ok | tracks,events |
| POST | `/api/likes/{tid}` | Signed in | tid → liked | tracks,likes |
| GET | `/api/recommend` | Signed in | context,q,exclude → ranked tracks,score,reason | users,tracks,likes,events |
| GET | `/api/similar/{tid}` | Signed in | tid → ranked tracks; studio: mode → audio/lyrics similarity | users,tracks,likes,events |
| GET | `/api/trending` | Signed in | track list + plays | tracks,events |
| GET | `/api/history` | Signed in | track list + last_played | tracks,events |
| GET | `/api/playlists` | Signed in | playlist list + tracks | playlists,playlist_items,tracks |
| POST | `/api/playlists` | Signed in | Playlist → id | playlists,playlist_items,tracks |
| PUT | `/api/playlists/{pid}` | Signed in | Playlist → ok | playlists,playlist_items,tracks |
| DELETE | `/api/playlists/{pid}` | Signed in | pid → ok | playlists,playlist_items |
| GET | `/api/shared/{code}` | Signed in | code → name,public tracks | playlists,playlist_items,tracks |
| GET | `/api/analytics` | Signed in | plays,seconds,artists,likes,genres,moods,top_songs,top_artists,daily,skips,completes | events,tracks,likes |
| GET | `/api/export` | Signed in | profile,events,likes,playlists,analytics | users,events,likes,playlists,playlist_items,tracks |
| DELETE | `/api/account` | Signed in | ok + cookie deletion | users and FK cascades |
| POST | `/api/feedback` | Signed in | message → ok | feedback |
| GET | `/api/admin` | Admin | counts,users,tracks,feedback | users,tracks,events,playlists,feedback |
| POST | `/api/rooms` | Signed in | code | rooms,room_members |
| POST | `/api/rooms/{code}/join` | Signed in | code | rooms,room_members |
| GET | `/api/rooms/{code}` | Signed in | room fields,members,recommendations | rooms,room_members,users,tracks,events,likes |
| PUT | `/api/rooms/{code}` | Member / host | tid,position,playing → ok | rooms,room_members,tracks |
| GET | `/api/studio/settings` | Signed in | settings object | settings |
| PUT | `/api/studio/settings` | Signed in | settings object → filtered settings | settings |
| POST | `/api/studio/recovery` | Signed in | password → code | users,recovery |
| POST | `/api/studio/reset` | Public | email,code,password → ok | users,recovery,sessions |
| GET | `/api/studio/artists` | Signed in | artist,tracks,albums,following list | tracks,follows |
| POST | `/api/studio/follow` | Signed in | artist → following | tracks,follows |
| GET | `/api/studio/releases` | Signed in | notification track list | releases,tracks,follows,dismissed |
| POST | `/api/studio/dismiss/{tid}` | Signed in | tid → ok | tracks,dismissed |
| GET | `/api/studio/audio/{tid}` | Signed in | tid → vector,tempo,duration,notes | tracks,audio_index |
| GET | `/api/studio/similar/{tid}` | Signed in | tid → ranked tracks; studio: mode → audio/lyrics similarity | users,tracks,likes,events |
| POST | `/api/studio/match` | Signed in | multipart file,mode → ranked tracks | tracks,audio_index |
| POST | `/api/studio/expression` | Signed in | multipart image → expression,suggested_mood,notice | settings |
| POST | `/api/studio/assistant` | Signed in | query,language → reply,source,tracks | settings,users,tracks,likes,events |
| GET | `/api/studio/weather` | Signed in | city → place,weather,code | settings |
| GET | `/api/studio/recap` | Signed in | year → year_plays,year_minutes,top_songs,top_artists,profile,period_seconds,evolution | events,tracks |
| GET | `/api/studio/compatibility/{code}` | Signed in | code → name,score,shared_likes list | room_members,settings,likes,tracks,users |
| GET | `/api/studio/model` | Signed in | method,train_plays,held_out,hit_at_5,request_status | events,audit |
| PATCH | `/api/studio/admin/user/{uid}` | Admin | role → ok | users,sessions |
| PATCH | `/api/studio/admin/track/{tid}` | Admin | metadata object → ok | tracks |
| PATCH | `/api/studio/admin/feedback/{fid}` | Admin | status → ok | feedback,resolved |
| GET | `/api/studio/admin/monitor` | Admin | requests,feedback,index_count | audit,feedback,resolved,audio_index |
| POST | `/api/studio/admin/publish` | Admin | multipart WAV,metadata,rights → id | tracks,audio_index,releases |

All mutating `/api/` requests require `X-Soniq-Request: 1`. Static files are mounted at `/static`; FastAPI also exposes its standard OpenAPI docs.

## Findings before edits
- Room recommendations can include host/guest private imports in their own room view.
- Import accepts invalid content with a supported suffix.
- Core analytics uses local dates while recap uses UTC.
- Concurrent read-then-toggle likes and read-then-reset recovery lack an immediate write lock.
- Releases timestamp trigger truncates seconds, potentially hiding a new release made just after following.
- Missing explicit city validation before external weather lookup.
- V1 schema migration needs column checks.
- Auth form displays validation arrays as raw JSON.
- Several views use prompt/confirm, raw JSON or lack loading/error/empty states.
- Local visual/recognition accuracy, device and external provider support remain unverified.
