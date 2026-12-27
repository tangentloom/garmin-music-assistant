# Music Assistant Remote for Garmin

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Garmin Connect IQ](https://img.shields.io/badge/Connect%20IQ-3.3%2B-109AD7.svg)](docs/COMPATIBILITY.md)
[![Bridge tests](https://img.shields.io/badge/bridge%20tests-27%20passing-brightgreen.svg)](bridge/tests)
[![Watch profiles](https://img.shields.io/badge/watch%20profiles-107%20builds-informational.svg)](docs/COMPATIBILITY.md)

![Music Assistant Remote hero](docs/screenshots/hero.png)

A **Garmin Connect IQ watch app** plus a small self-hosted **HTTPS bridge** that lets you control [Music Assistant](https://www.music-assistant.io/) from your wrist. See what is playing, play/pause, skip tracks, switch players, and launch playlists from Plex, YouTube Music, or any other Music Assistant source.

> **Not affiliated with Garmin or the Music Assistant project.** Garmin, Connect IQ, fēnix, Forerunner, Venu, and other device names are trademarks of Garmin Ltd. Music Assistant is an open-source project. Plex and YouTube Music are trademarks of their respective owners.

## Features

- **Now Playing screen** — player name, title (up to two lines), artist, elapsed/total time, progress bar, play/pause state icon, and button hints.
- **Controls** — START play/pause, DOWN next, UP previous, hold UP for the menu (players, playlists, refresh), BACK exits.
- **Players menu** — switch between visible, available Music Assistant players (phones, speakers, Chromecast, AirPlay, Sendspin, etc.).
- **Playlists, Albums, and Tracks quick picks** — fetch library items on demand and start one with replace-and-play; works even when Plex has no traditional playlists.
- **Garmin App Settings** — enter the bridge URL and token in the Garmin Connect or Connect IQ Store app; no rebuild needed to change servers.
- **Demo mode** — with no bridge configured, the app shows an interactive sample screen so you can try the UI (play/pause and next/previous work locally).
- **Broad watch support** — one responsive layout from 208×208 to 466×466, round and rectangular, with per-device launcher icons for **107 color watch products** (Connect IQ API 3.3+). See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).
- **Small, token-protected bridge** — FastAPI service using the official `music-assistant-client`; the watch only ever sees a compact state document over HTTPS.

## Architecture

```text
┌──────────────────────────┐
│ Garmin watch             │
│ Connect IQ watch app     │  HTTPS GET/POST with Bearer token
│ (state, commands, menus) │──────────────────────────────────┐
└────────────┬─────────────┘                                  │
             │ BLE                                            ▼
┌────────────▼─────────────┐                    ┌─────────────────────────────┐
│ Garmin Connect proxy     │  public HTTPS      │ Reverse proxy / Tailscale   │
│ (on paired phone)        │───────────────────▶│ Funnel or other TLS endpoint│
└──────────────────────────┘                    └──────────────┬──────────────┘
                                                               │ localhost:8787
                                                ┌──────────────▼──────────────┐
                                                │ garmin-music-bridge         │
                                                │ FastAPI + official client   │
                                                └──────────────┬──────────────┘
                                                               │ WebSocket + long-lived token
                                                ┌──────────────▼──────────────┐
                                                │ Music Assistant server      │
                                                │ Plex / YouTube Music / etc. │
                                                │ Players (Sendspin, AirPlay, │
                                                │ Chromecast, Sonos, ...)     │
                                                └─────────────────────────────┘
```

Garmin's real-device proxy requires a **publicly reachable HTTPS endpoint** with a trusted certificate. A LAN-only or tailnet-only URL can work in a phone browser but may time out from the watch. The recommended setup is a public TLS endpoint (for example Tailscale Funnel) that forwards only to the token-protected bridge; see [docs/RUNBOOK.md](docs/RUNBOOK.md).

## Quick start

### 1. Music Assistant

Run Music Assistant (2.11.2 was used for development) and add your music sources and players. Create a long-lived access token: **Music Assistant UI → Profile → Long-lived access tokens** (for example named `garmin-bridge`).

### 2. Bridge

```bash
cd deploy
cp ../examples/bridge.env.example .env
# edit .env: BRIDGE_TOKEN=<long random secret>, MA_TOKEN=<Music Assistant token>
docker compose -f bridge-compose.yml up -d --build
curl -s http://127.0.0.1:8787/healthz
# {"ok":true,"service":"garmin-music-bridge","version":"0.1.0","ma_configured":true,"ma_connected":true}
```

Expose `http://127.0.0.1:8787` through a public HTTPS endpoint. With Tailscale on the same host:

```bash
tailscale funnel --bg --https=10000 http://127.0.0.1:8787
# Public URL: https://<node>.<tailnet>.ts.net:10000/
```

Keep the bridge token secret; anyone with the URL and token can control your Music Assistant players.

### 3. Watch app

Requirements: Connect IQ SDK (9.3.1 used here), Java 11+ (Temurin 17), and the Monkey C VS Code extension or the command-line SDK.

```bash
python scripts/build_garmin.py --release --device fenix7x
# -> garmin/bin/music-assistant-fenix7x-release.prg
```

The build script uses the active SDK from `current-sdk.cfg`, creates `garmin/source/Config.mc` from `examples/Config.example.mc` if missing, and signs with `garmin/keys/developer_key.der`.

Install on a watch over USB/MTP: copy the `.prg` into `Internal Storage/GARMIN/Apps` (the watch appears as an MTP device), unplug USB, then launch **Music Assistant** from the watch app list. The watch needs the paired phone online with Garmin Connect; no phone-side Tailscale is required for the HTTPS request.

### 4. Configure the bridge in the watch app

In the **Garmin Connect** or **Connect IQ Store** app: device → Apps → Music Assistant → Settings, then enter:

- **Bridge URL** — your public HTTPS bridge URL (for example `https://bridge.example.com`, no trailing slash).
- **Bridge token** — the same value as `BRIDGE_TOKEN` in the bridge `.env`.

Changes apply immediately while the app is running. Until both are set, the app runs in demo mode.

For sideloaded developer builds you can also bake defaults into the gitignored `garmin/source/Config.mc`:

```bash
python scripts/generate_garmin_config.py --url https://bridge.example.com --env-file deploy/.env
python scripts/build_garmin.py --release --device fenix7x
```

Garmin App Settings override compile-time `Config.mc` values when present.

## Watch controls

| Input | Action |
|---|---|
| START / top action button / tap | Play/pause |
| DOWN | Next track |
| UP | Previous track |
| Hold UP (~1 s) / menu behavior | Menu: players, Playlists, Albums, Tracks, Refresh |
| BACK | Exit app |

Input uses Garmin's portable `BehaviorDelegate` behaviors, so watches with two buttons or touchscreens map the same actions through their platform gestures (swipe for pages, tap to select, long-press for menu).

## Compatibility

- **107 color watch products** at API 3.3+, covering fēnix 5 Plus through fēnix 9, epix, Enduro, MARQ, Descent, Approach, Forerunner 245 through 970, Venu, Vivoactive, Instinct 3 AMOLED, and Legacy watches.
- Excludes one-bit monochrome Instinct/Descent models, pre-API-3.3 watches, and Edge/handheld devices.
- Verified on a physical fēnix 7X Solar Sapphire; visually checked in the simulator at 218, 240, 260, 320×360, 390, 448×486, and 454 px; release-compiled for every listed product.

![Compatibility strip](docs/screenshots/compat-strip.png)

Full product list and layout notes: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

## Repository layout

```text
garmin/                 Connect IQ watch app (Monkey C), manifest, resources, per-device icons
bridge/                 FastAPI bridge + official Music Assistant client wrapper + tests
deploy/                 Example Docker Compose files for Music Assistant, bridge, optional PO-token server
scripts/                Build, build-matrix, icon generation, config generation, bridge packaging, stub bridge
docs/                   Architecture, runbook, publishing guide, compatibility, privacy, research
examples/               Config.example.mc and bridge.env.example
store-assets/           Garmin Connect IQ Store listing assets (icon, hero, screenshots)
```

## Bridge API

All `/api/v1/*` endpoints require `Authorization: Bearer <BRIDGE_TOKEN>`; `/healthz` is public and returns only status booleans and version.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/healthz` | Bridge/MA connection status |
| GET | `/api/v1/state?player_id=` | Compact state for the watch |
| POST | `/api/v1/command?action=play_pause\|next\|previous\|...` | Transport command |
| POST | `/api/v1/select_player?player_id=` | Select the active player |
| GET | `/api/v1/playlists?provider=&limit=` | Library playlists |
| GET | `/api/v1/library?kind=tracks\|albums\|playlists&limit=` | Quick-pick library items (name, subtitle, provider, URI) |
| GET | `/api/v1/search?q=&limit=` | Search tracks/albums/playlists |
| POST | `/api/v1/play?uri=&option=replace` | Play a URI on the selected player |

## Development and tests

```bash
# Bridge unit/contract tests (27 tests)
python -m pytest bridge/tests -q

# Build one watch
python scripts/build_garmin.py --release --device fenix7x

# Compile-check every product in the manifest (retries transient compiler crashes once)
python scripts/build_matrix.py --jobs 2 --release

# Build a store .iq package containing all products
python scripts/build_garmin.py --export --release

# Regenerate launcher icons for every manifest product (needs Connect IQ SDK device profiles)
python scripts/make_icon.py
```

Signing keys live in `garmin/keys/` and are gitignored. Back them up securely: losing the key means future updates need a new signing identity.

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — components, data flow, state schema, settings/demo mode, security, failure modes.
- [Runbook](docs/RUNBOOK.md) — self-hosting guide: Music Assistant sources, bridge deploy, public HTTPS, watch install, YouTube Music notes, troubleshooting.
- [Publishing to the Garmin Connect IQ Store](docs/PUBLISHING.md) — process overview, requirements, assets, review, beta apps.
- [Store submission runbook](docs/STORE_RUNBOOK.md) — step-by-step operational runbook with checkboxes, commands, listing copy, and review notes for when you are ready to submit.
- [Compatibility](docs/COMPATIBILITY.md) — all 107 products and layout notes.
- [Privacy policy](docs/PRIVACY.md) — what data the app and bridge handle.
- [Research notes](docs/RESEARCH.md) — platform constraints and design choices.

## License

[MIT](LICENSE) © 2026 tangentloom
