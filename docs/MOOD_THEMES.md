# Mood themes

`config/moods.json` is the source of truth for happy, sad, relaxed, energetic, romantic, focus, sleep, party, angry/intense, nostalgic, melancholic-rain and auto. Each entry includes three colours, surface, text, muted and accent per theme, plus motion, shape, optional particle and tempo/EQ hints. Hints are not automatic audio processing. Particle types currently use a common ambient dot pattern, not distinct rain/confetti simulations.

`GET /api/moods` exposes the catalogue. `mood.py` seeds `mood_catalog` and stores authenticated user settings in `user_mood_settings` and actual active changes in `mood_events`. The settings and events cascade on account deletion. These records describe theme choices, not a person's mental health. They are not shared with friends. `GET /api/me/mood/history` shows annual counts (UTC); the listener recap UI requests them separately so existing recap JSON is unchanged.

The listener top bar includes mood selection, current mood and lock. The **Mood themes** view offers enable/disable, subtle/normal/vivid intensity, track following, context opt-in, particle toggle, lock and dwell duration. Manual selection takes precedence; auto follows the track tag. Suggestion resolution uses a visible track first, then opted-in activity/weather/time; a UTC fallback is used when no context is provided. Camera/AI changes need confirmation; camera additionally requires the existing Studio camera consent. The actual camera confirmation in `studio.js` emits an event consumed by `mood.js`. Manual choices/locks override later automatic changes. The minimum dwell time defaults to 20 seconds. Returning to auto retains the current palette until the next eligible change; auto lock retains the current palette. Context suggestions in the settings UI require confirmation. The backend does not automatically infer weather or fetch any service in these routes.

API paths:
- `GET /api/moods` (public catalogue)
- `GET/PUT /api/me/mood-settings` (authenticated; settings scoped to caller)
- `POST /api/me/mood` (authenticated, validates source, current permission, mood and lock)
- `GET /api/me/mood/suggest` (authenticated; reason and source returned)
- `GET /api/me/mood/history?year=2026` (authenticated; annual aggregate)

`static/mood.js` applies data attributes and CSS custom properties to `<html>` and hooks the existing player and render functions. `static/mood.css` adds transition rules, merge surfaces, responsive controls, reduced motion and visibility pause. Admin uses a calm tint without the ambient layer. All existing app styles and the precompiled Tailwind utilities remain in place. While mood theming is enabled, its palette wins over the old accent picker; disable mood theming to use the legacy accent. The default intensity blends the palette with auto, so exact config colours appear in vivid mode. `/dev/moods` renders all 24 mood/theme combinations with loading, empty and error examples. Auth and artist/admin pages load the same mood resources.

## Add a mood
1. Add a key to `config/moods.json`, with both light/dark palettes and the same required keys as an existing entry.
2. Choose text, muted and accent values with adequate contrast against all three stops and surface. Re-run `python -m pytest -q tests/test_mood_v24.py`; update the explicit expected catalogue size if intentionally adding a new mood. Do not alter contrast thresholds.
3. Restart SONIQ so the DB catalogue is updated. The switcher and guide read this catalogue automatically.
4. The bot browser runner is `python tests/ui/mood_e2e.py`. It must actually render before calling a visual result verified.

## Verification limitations
Sampled-token contrast is computed across the 3 intensity levels and pairwise gradient mixes, not actual browser pixels, artwork, all buttons or every page. WCAG conformance has not been verified. The CSS transition uses registered properties, not View Transitions API. Artwork palette blending, distinct particle effects, full Tailwind token recompilation, automatic low-power detection, measured all-mood FPS, Arabic RTL full run, complete per-page mood E2E and axe scans remain open. The existing legacy layout and theme implementation are preserved, not rewritten.
