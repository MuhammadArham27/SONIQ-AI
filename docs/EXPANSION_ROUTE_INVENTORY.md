# v2.3 route and schema inventory

Existing v2.2 contracts: see CATALOGUE_AUDIT.md and SOURCE_AUDIT.md. This inventory is generated from current registered routes, not a complete auth/shape audit.

| Method | Route | Handler |
|---|---|---|
| GET, HEAD | /openapi.json | openapi |
| GET, HEAD | /docs | swagger_ui_html |
| GET, HEAD | /docs/oauth2-redirect | swagger_ui_redirect |
| GET, HEAD | /redoc | redoc_html |
| GET | / | home |
| GET | /api/health | health |
| POST | /api/register | register |
| POST | /api/login | login |
| POST | /api/logout | logout |
| GET | /api/me | me |
| PUT | /api/preferences | prefs |
| GET | /api/tracks | tracks |
| GET | /api/audio/{tid} | audio |
| POST | /api/import | import_track |
| POST | /api/events | event |
| POST | /api/likes/{tid} | like |
| GET | /api/recommend | rec |
| GET | /api/similar/{tid} | similar |
| GET | /api/trending | trending |
| GET | /api/history | history |
| GET | /api/playlists | playlists |
| POST | /api/playlists | create_playlist |
| PUT | /api/playlists/{pid} | update_playlist |
| DELETE | /api/playlists/{pid} | delete_playlist |
| GET | /api/shared/{code} | shared |
| GET | /api/analytics | analytics |
| GET | /api/export | export |
| DELETE | /api/account | delete_account |
| POST | /api/feedback | feedback |
| GET | /api/admin | admin_stats |
| POST | /api/rooms | room_create |
| POST | /api/rooms/{code}/join | room_join |
| GET | /api/rooms/{code} | room_get |
| PUT | /api/rooms/{code} | room_update |
| GET | /api/studio/settings | get_settings |
| PUT | /api/studio/settings | put_settings |
| POST | /api/studio/recovery | recovery |
| POST | /api/studio/reset | reset |
| GET | /api/studio/artists | artists |
| POST | /api/studio/follow | follow |
| GET | /api/studio/releases | releases |
| POST | /api/studio/dismiss/{tid} | dismiss |
| GET | /api/studio/audio/{tid} | analyze |
| GET | /api/studio/similar/{tid} | similar |
| POST | /api/studio/match | match |
| POST | /api/studio/expression | expression |
| POST | /api/studio/assistant | assistant |
| GET | /api/studio/weather | weather |
| GET | /api/studio/recap | recap |
| GET | /api/studio/compatibility/{code} | compatibility |
| GET | /api/studio/model | model |
| PATCH | /api/studio/admin/user/{uid} | user_edit |
| PATCH | /api/studio/admin/track/{tid} | track_edit |
| PATCH | /api/studio/admin/feedback/{fid} | resolve |
| GET | /api/studio/admin/monitor | monitor_stats |
| POST | /api/studio/admin/publish | publish |
| POST | /api/tracks | insert |
| GET | /api/tracks/{tid} | get |
| GET | /api/tracks/{tid}/cover | cover |
| GET | /api/me/uploads | uploads |
| PATCH | /api/tracks/{tid} | edit |
| POST | /api/tracks/{tid}/submit-public | submit |
| GET | /api/admin/moderation | moderation |
| POST | /api/admin/tracks/{tid}/approve | approve |
| POST | /api/admin/tracks/{tid}/reject | reject |
| GET | /api/tracks/{tid}/impact | get_impact |
| DELETE | /api/tracks/{tid} | delete |
| POST | /api/admin/tracks/{tid}/takedown | takedown |
| POST | /api/admin/tracks/bulk-takedown | bulk_delete |
| GET | /api/admin/trash | trash |
| POST | /api/admin/tracks/{tid}/restore | restore |
| DELETE | /api/admin/tracks/{tid}/purge | purge |
| POST | /api/tracks/{tid}/report | report |
| PATCH | /api/admin/reports/{rid} | resolve |
| DELETE | /api/playlists/{pid}/items/{tid} | remove_item |
| DELETE | /api/me/library/{tid} | remove_library |
| GET | /api/me/library | library |
| GET | /api/admin/catalogue-audit | audit_list |
| POST | /api/admin/tracks/import | bulk_import |
| GET | /api/providers/search | provider_search |
| POST | /api/tracks/from-provider | add_provider |
| GET | /api/queue | queue_read |
| PUT | /api/queue | queue_write |
| DELETE | /api/me/history/{tid} | history_remove |
| GET | /api/landing | public_landing |
| GET | /api/home | home_feed |
| GET | /api/radio/{tid} | radio |
| GET | /api/friends/settings | settings |
| PUT | /api/friends/settings | set_settings |
| GET | /api/users/search | search |
| GET | /api/users/{handle} | get_profile |
| POST | /api/friends/requests | send |
| POST | /api/friends/requests/{rid}/{action} | decide |
| GET | /api/friends | list_friends |
| DELETE | /api/friends/{b} | remove |
| POST | /api/blocks/{b} | block |
| DELETE | /api/blocks/{b} | unblock |
| GET | /api/friends/activity | activity |
| POST | /api/shares | share |
| GET | /api/shares/inbox | inbox |
| POST | /api/shares/{sid}/read | read |
| POST | /api/invites | invite |
| POST | /api/invites/{code}/redeem | redeem |
| GET | /api/friends/{b}/compatibility | compatibility |
| POST | /api/reports/user | report |
| GET | /api/admin/social-reports | reports |
| POST | /api/admin/social-reports/{rid}/resolve | resolve |
| GET | /api/friends/export | export |
| POST | /api/playlists/{pid}/collaborators | collab |
| GET | /api/friends/collaborations | collaborations |
| GET | /api/friends/collaborations/{pid} | collaboration |
| POST | /api/friends/collaborations/{pid}/tracks | add_collab |
| POST | /api/blends | blend |
| POST | /api/jams | jam |
| POST | /api/jams/{j}/join | join |
| GET | /api/jams/{j} | jam_info |
| POST | /api/jams/{j}/queue | jam_add |
| PUT | /api/jams/{j} | jam_state |
| POST | /api/jams/{j}/leave | leave |
| GET | /app | listener |
| GET | /admin/login | page_login |
| POST | /api/portal/admin/login | login |
| GET | /admin | page_admin |
| GET | /api/portal/admin/session | info |
| GET | /api/portal/admin/signins | signins |
| GET | /api/lyrics/{tid} | lyrics |
| PUT | /api/lyrics/{tid} | write_lyrics |
| GET | /api/eq | eq |
| PUT | /api/eq | set_eq |
| POST | /api/ai/playlist | ai_playlist |
| POST | /api/artist/apply | apply |
| GET | /api/admin/artist-applications | applications |
| POST | /api/admin/artist-applications/{uid}/approve | approve |
| GET | /api/artist/profile | artist_profile |
| POST | /api/connect/devices | device |
| GET | /api/connect/devices | devices |
| POST | /api/connect/transfer | transfer |
| GET | /artist | artist_portal |
| GET | /dev/styleguide | styleguide |

## Tables

- artist_applications
- artist_profiles
- audio_index
- audit
- auth_attempts
- blocks
- catalogue_audit
- catalogue_library
- catalogue_queue
- catalogue_reports
- catalogue_sequence
- catalogue_tombstone
- catalogue_trash
- catalogue_uploads
- collaborators
- deleted_totals
- device_active
- devices
- dismissed
- eq_settings
- events
- feedback
- follows
- friend_invites
- friendships
- invite_redemptions
- jam_members
- jam_queue
- likes
- playlist_items
- playlists
- portal_attempts
- portal_sessions
- portal_signins
- provider_cache
- rec_log
- recovery
- releases
- resolved
- room_members
- rooms
- sessions
- settings
- social_activity
- social_jams
- social_limits
- social_profiles
- social_reports
- social_shares
- timed_lyrics
- tracks
- users
