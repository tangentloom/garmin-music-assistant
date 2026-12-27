# Architecture

Last verified: 2026-12-27.

## System diagram

```text
┌────────────────────────────┐        ┌──────────────────────────────┐
│ Garmin watch               │        │ Paired phone                 │
│                            │  BLE   │  Garmin Connect (HTTPS       │
│ Music Assistant watch app  │◀──────▶│  request proxy)              │
│ CIQ 3.3+, responsive UI    │        │  Music Assistant app/player  │
└──────────────┬─────────────┘        └──────────────┬───────────────┘
               │ HTTPS + Bearer token                │ LAN / VPN
               ▼                                     ▼
┌────────────────────────────────────────────────────────────────────┐
│ Host running Music Assistant + bridge                              │
│                                                                    │
│  Public HTTPS endpoint (Tailscale Funnel / reverse proxy)          │
│                          │                                         │
│                          ▼                                         │
│                  127.0.0.1:8787                                    │
│                  garmin-music-bridge (FastAPI, host network)       │
│                    │ official music-assistant-client               │
│                    │ WebSocket + long-lived token                  │
│                    ▼                                               │
│                  Music Assistant server (UI :8095, stream :8096)   │
│                    │                                               │
│        ┌───────────┼─────────────────┐                             │
│        ▼           ▼                 ▼                             │
│   Plex provider  YouTube Music   Players (Sendspin phone,          │
│   (local/remote) (Premium/cookie/ Chromecast, AirPlay, DLNA,       │
│                   PO-token)       Sonos, etc.)                     │
└────────────────────────────────────────────────────────────────────┘
```

The watch never talks to Music Assistant directly. It talks to the bridge over HTTPS through Garmin Connect's phone proxy; the bridge talks to Music Assistant with the official client library.

## Components

### 1. Garmin watch app (`garmin/`)

- **Platform:** Connect IQ SDK 9.3.1, `minSdkVersion 3.3.0`, view-based watch-app, `Communications` permission, manifest `version="0.1.0"`.
- **Products:** 107 color watch-app products listed in `garmin/manifest.xml`; launcher icons generated per product size (`garmin/resources-<device>` overrides for the 62 non-40 px products).
- **Files:**
  - `MusicAssistantApp.mc` — `AppBase`, creates controller/view/delegate, stops the timer on exit, forwards `onSettingsChanged()`.
  - `BridgeSettings.mc` — resolves bridge URL/token from Garmin App Settings (`Application.Properties`) with compile-time `Config.mc` fallback; validates HTTPS URL/token; trims whitespace and trailing slashes.
  - `BridgeClient.mc` — HTTPS client around `Communications.makeWebRequest`; query-parameter endpoints with `Authorization: Bearer`; `:context` distinguishes state vs. playlist/library responses.
  - `MusicController.mc` — state, error, busy/loading flags, 15 s visible-only timer, demo mode (local sample state, controls, and sample playlists/albums/tracks until configured), settings reload, bridge response routing.
  - `NowPlayingView.mc` — responsive UI drawn from display width/height fractions; built-in fonts stepped down only below 250 px height; two-line title wrapping via `substring` (avoiding `String.split`, which is missing at runtime on some older firmware); ellipsis; progress bar; state icon; demo/setup footer.
  - `NowPlayingDelegate.mc` — portable `BehaviorDelegate`: select → play/pause, next page → next, previous page → previous, menu → root menu, back → exit.
  - `Menus.mc` — root menu (players, Playlists, Albums, Tracks, Refresh), playlist/library item menu (select → `/play`, subtitle uses artist/album or provider), message menu.
  - `Config.mc` — **generated and gitignored** compile-time defaults; empty by default.
- **Resources:** `properties.xml` (`bridge_url`, `bridge_token`), `settings.xml` (Garmin App Settings: URL + password-style token), `strings.xml`, launcher icon drawables.
- **Network:** GET `/api/v1/state` on show and every 15 s while visible; POST `/command`, `/select_player`, `/play`; GET `/playlists`; one state/command request in flight at a time; polling pauses while a menu is open.
- **Resilience:** on error the last state stays on screen with an offline notice; errors with no state show the code and a connection checklist.

### 2. Bridge (`bridge/`, container `garmin-music-bridge`)

- **Stack:** Python 3.13-slim, FastAPI, Uvicorn, official `music-assistant-client`, `music_assistant_models`.
- **Run mode:** host network, Uvicorn bound to `127.0.0.1:8787` by the example compose file; non-root container user. Expose only through your TLS proxy/Funnel.
- **Config:** `MA_URL` (default `http://127.0.0.1:8095`), `BRIDGE_TOKEN` (required), `MA_TOKEN` (long-lived Music Assistant token), loaded from `.env`. Startup refuses an empty bridge token.
- **Connection lifecycle:** background task connects with the official client, waits briefly for the initial player fetch, sets `connected`, runs `start_listening()`, and reconnects every 3 s. `/healthz` exposes only booleans and version.
- **Player selection:** visible = enabled, available, and **not** `hide_in_ui`; sorting prefers playing > paused > idle > name. A `player_id` parameter overrides and becomes the in-memory selection. Un-hide mobile/Chrome Sendspin players in Music Assistant so the bridge can see them.
- **State formatting:** selected player, visible players (max 12), current track (title ≤80, artist ≤60, album ≤60, duration, clamped elapsed, URI, provider label), next track, and queue flags. Queue state overrides player state when available.
- **Command mapping:** play/pause/next/previous/volume via official player commands; `/play` uses `player_queues.play_media(..., option=replace)`; waits 0.15–0.4 s for Music Assistant events before returning state.
- **Errors:** `{"ok":false,"error":"...","code":"..."}` with 400 invalid request, 401 unauthorized, 404 no/unknown player, 502 command failed, 503 Music Assistant unavailable.
- **Tests:** 16 API contract tests + 11 Music Assistant service tests = 27 tests.

### 3. Music Assistant

- Tested with `ghcr.io/music-assistant/server:2.11.2`, host networking (needed for discovery/streaming).
- Data directory holds `library.db`, `settings.json`, logs, and provider credentials. Back it up.
- UI/WebSocket default port 8095; streaming port is configurable in `settings.json` (`core.streams.values.bind_port`). If port 8097 is already used by another service, set it to 8096 before starting.
- First-run `/setup` is available only for about 15 minutes after start; restart the container immediately before provisioning.

### 4. Ingress and TLS

| Path | Proxy | Exposure |
|---|---|---|
| `http://127.0.0.1:8787` | bridge | Host loopback only |
| `https://<public-host>/` | Tailscale Funnel (port 10000) or your reverse proxy | Public internet — only `/healthz` and bearer-token `/api/v1/*` |
| `http://<lan-host>:8095` | Music Assistant UI | LAN/VPN |

Keep the Music Assistant UI private. The public bridge endpoint only serves the token-protected API and a minimal health check.

## Data flow examples

**Open app / 15 s poll**
1. Watch → `GET https://<bridge>/api/v1/state` with bearer token (through Garmin Connect's proxy).
2. Bridge → selected player from client cache + active queue → compact JSON.
3. Watch updates title/artist/time/bar/icon; on failure it keeps the last state and shows offline.

**Press START**
1. Watch → `POST /api/v1/command?action=play_pause`.
2. Bridge calls `client.players.play_pause(player_id)`, waits ~0.15 s, returns fresh state.
3. Watch redraws playing/paused; errors show and the next poll retries.

**Play a playlist / album / track**
1. Hold UP → menu → Playlists / Albums / Tracks → `GET /api/v1/playlists?limit=20` or `GET /api/v1/library?kind=albums|tracks&limit=20`.
2. Bridge maps provider labels (Plex/YouTube Music/Library) and dedupes URIs; items include a display subtitle (artist/album or provider).
3. Selecting one → `POST /api/v1/play?option=replace&uri=...`; watch pops to Now Playing.

**Switch player**
1. Hold UP → select a player → `POST /api/v1/select_player?player_id=...`.
2. Bridge validates the player is visible/available, stores selection, returns its state.

**Demo mode**
1. No bridge URL/token in App Settings or Config.mc → controller creates local sample tracks/playlists.
2. Play/pause, next/previous, player menu, and playlist menu work locally; footer explains how to configure the bridge.
3. Entering settings calls `onSettingsChanged()`, which clears state and connects to the bridge (or returns to demo if cleared).

## Security and secrets

- **Watch → bridge:** one static high-entropy bearer token over HTTPS. Use a public TLS endpoint only for the bridge. `/healthz` returns status booleans and version, nothing sensitive.
- **Bridge → Music Assistant:** long-lived token stored only in the bridge `.env` (mode 600).
- **Music Assistant admin login:** keep it private; do not expose the UI publicly.
- **Garmin signing key:** `garmin/keys/developer_key.pem` and `.der` are gitignored; back them up securely.
- **Provider cookies/tokens:** Plex and YouTube Music credentials live only in Music Assistant's data store. Export YouTube cookies from a private window and never paste them into chat or commit them.
- **App Settings:** the bridge token is stored in Garmin's app properties for the app; use the password-style setting and rotate the token if it leaks.

## Failure modes

| Failure | Watch behaviour | Recovery |
|---|---|---|
| Phone Bluetooth off / out of range | Error (negative Garmin BLE code); last state retained + offline notice | Reconnect phone; next poll or Refresh |
| Garmin Connect proxy unavailable | Request error; last state retained | Open Garmin Connect, retry |
| Bridge down | HTTP error/timeout | Restart bridge container; check `/healthz` |
| Bridge up, Music Assistant token invalid/down | Bridge 503 `ma_unavailable` | Reissue token in Music Assistant and update bridge `.env` |
| Garmin proxy times out (`-300`) on LAN/tailnet-only URL | "Can't reach bridge / Request failed (-300)" | Use a publicly reachable HTTPS endpoint with a trusted cert |
| No visible/available players | "No players" guidance | Un-hide/enable a player in Music Assistant; wake the phone app |
| No track on selected player | "Nothing playing" + START hint | Start music in Music Assistant |
| Bridge restarted | Selection resets to best available player | Re-select from hold-UP menu |
| YouTube cookie expired | Provider errors in Music Assistant; empty/unavailable lists | Re-export cookie |
| Plexamp playing directly (not via Music Assistant) | Bridge does not see it | Play through Music Assistant/Plex Connect or add a separate controller later |

## Why not a companion phone app?

The stock Garmin Connect app already proxies HTTPS from Connect IQ apps. A custom companion app would add another app to maintain, background-execution constraints, and another auth flow. It becomes worthwhile only for control that cannot be reached through a server API (for example directly pausing another Android app's media session).
