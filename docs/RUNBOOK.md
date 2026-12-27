# Runbook

Last verified: 2026-12-27.

This guide covers a self-hosted deployment: Music Assistant + the bridge + a public HTTPS endpoint + the watch app. Commands assume a Linux/Docker host for the server pieces and a workstation with the Connect IQ SDK for the watch.

## 0. Quick health check

```bash
# On the server host
docker ps --filter name=music-assistant --filter name=garmin-music-bridge
curl -s http://127.0.0.1:8787/healthz
# {"ok":true,"service":"garmin-music-bridge","version":"0.1.0","ma_configured":true,"ma_connected":true}

# From anywhere through your public HTTPS endpoint
curl -s https://<your-bridge-host>/healthz
```

If `ma_connected` is false, check `docker logs garmin-music-bridge --tail 30`. The bridge never prints token values.

## 1. Music Assistant

Reference compose: `deploy/music-assistant-compose.yml`. Music Assistant needs **host networking** for player discovery and streaming.

```bash
mkdir -p music-assistant && cd music-assistant
cp ../deploy/music-assistant-compose.yml compose.yml
docker compose up -d
```

- **UI/WebSocket:** port 8095 by default.
- **Streaming port:** configurable in `<data>/settings.json` under `core.streams.values.bind_port`. If port 8097 is taken by another service, stop the container, set it to 8096, and start it again.
- **First-run setup:** `/setup` is only available for about 15 minutes after the server starts. Restart the container immediately before creating the first admin.
- **Backups:** back up the data directory (`library.db`, `settings.json`, provider credentials).

Create a long-lived token: **Music Assistant UI → Profile → Long-lived access tokens** (name it `garmin-bridge`). Keep it for the bridge `.env`.

### Add Plex

1. Music Assistant UI → Settings → Music → Add music source → **Plex**.
2. Enter your Plex server URL (e.g. `http://<plex-host>:32400`) and sign in.
3. Select the `Music` library and wait for the first sync.

No Plex token needs to be copied to the watch.

### Add YouTube Music (optional, unofficial)

Music Assistant supports YouTube Music only with **YouTube Music Premium**, a browser cookie, and a PO-token server. Google can break this at any time.

1. **PO-token server** (optional Compose file `deploy/ytmusic-pot-compose.yml`):

   ```bash
   mkdir -p ytmusic-pot && cd ytmusic-pot
   cp ../deploy/ytmusic-pot-compose.yml compose.yml
   docker compose up -d
   curl -s http://127.0.0.1:4416/ping
   ```

   In the Music Assistant YouTube Music source, set **PO Token Server URL** to `http://127.0.0.1:4416` (Music Assistant is host-networked). Upstream: <https://github.com/Brainicism/bgutil-ytdlp-pot-provider>.

2. **Export the cookie** from an authenticated `music.youtube.com` request in a private/incognito window that you close afterwards without logging out. DevTools → Network → select a `browse` request → Copy → Copy as cURL, then extract the `cookie`/`-b` value. It must include `__Secure-3PAPISID`. Never commit it or paste it into chat/issues.

3. Music Assistant → Settings → Music → Add music source → **YouTube Music**:
   - Username: your Google/Gmail account (or brand account ID)
   - Login Cookie: the exact cookie string
   - PO Token Server URL: `http://127.0.0.1:4416`

Expect AAC up to 256 kbps, up to 3 concurrent streams, no official API, and periodic cookie expiry (401/PO-token errors in logs → re-export the cookie). The cookie stays only in Music Assistant's data store.

### Phone and other players

- **Android phone:** install the official **Music Assistant** app, connect it to your server, enable **Settings → Sendspin Player**, name it, and save. In the Music Assistant Web UI → Settings → Players, **un-hide** the phone player (local players are hidden/private by default). Keep the app running for playback; Android may stop background apps.
- **Speakers:** AirPlay, Chromecast, DLNA, Sendspin, Sonos, etc. are provided by Music Assistant; add/configure them under Settings → Players. The watch lists visible, available players (max 12) and can switch between them.
- **Plexamp / Plex Connect:** Plex Connect exposes Music Assistant players to Plexamp as cast targets. Do **not** enable Plex Connect on the same host as Plex without remapping GDM port 32412 (both bind it by default). Plexamp's own direct playback is not controllable by Music Assistant.

## 2. Deploy the bridge

```bash
mkdir -p garmin-music-bridge && cd garmin-music-bridge
cp -r /path/to/repo/bridge ./bridge
cp /path/to/repo/deploy/bridge-compose.yml ./compose.yml
# Point the compose build context at ./bridge instead of ../bridge if you copied it:
#   build: ./bridge
cp /path/to/repo/examples/bridge.env.example .env
chmod 600 .env
# edit .env:
#   BRIDGE_TOKEN=<openssl rand -hex 32>
#   MA_TOKEN=<Music Assistant long-lived token>
#   MA_URL=http://127.0.0.1:8095
docker compose up -d --build
curl -s http://127.0.0.1:8787/healthz
```

The example compose binds Uvicorn to `127.0.0.1:8787` and uses host networking so the bridge can reach Music Assistant on loopback. Keep `.env` out of git.

## 3. Public HTTPS endpoint

Garmin's real-device proxy requires a **publicly reachable HTTPS URL with a trusted certificate**. LAN-only URLs and tailnet-only URLs can load in a phone browser yet time out (`-300`) from the watch.

**Tailscale Funnel example (same host as bridge):**

```bash
tailscale funnel --bg --https=10000 http://127.0.0.1:8787
tailscale funnel status   # Funnel on, available on the internet
# Public URL: https://<node>.<tailnet>.ts.net:10000/
# Disable: tailscale funnel --https=10000 off
```

Tailscale Funnel allows only ports 443, 8443, and 10000. Enabling it requires a one-time node approval in the Tailscale admin console. Funnel exposes only the bridge (`/healthz` + token-protected `/api/v1/*`); keep Music Assistant's UI private.

**Alternative:** put the bridge behind your own reverse proxy with a valid TLS certificate (e.g. Caddy/nginx + Let's Encrypt) and forward only to `127.0.0.1:8787`. Do not expose the Music Assistant UI publicly.

## 4. Build and install the watch app

Requirements: Connect IQ SDK (9.3.1 tested), Java 11+ (Temurin 17), and the Monkey C VS Code extension or SDK CLI. Set the active SDK in `%APPDATA%\Garmin\ConnectIQ\current-sdk.cfg` (Windows) or use the SDK manager.

Generate a signing key once (keep it safe; gitignored under `garmin/keys/`):

```bash
mkdir -p garmin/keys
openssl genrsa -out garmin/keys/developer_key.pem 4096
openssl pkcs8 -topk8 -inform PEM -outform DER -in garmin/keys/developer_key.pem -out garmin/keys/developer_key.der -nocrypt
```

Build:

```bash
python scripts/build_garmin.py --release --device fenix7x
# -> garmin/bin/music-assistant-fenix7x-release.prg
```

The script creates `garmin/source/Config.mc` from `examples/Config.example.mc` if missing (empty defaults; configure via Garmin App Settings). To bake defaults into a sideloaded build:

```bash
python scripts/generate_garmin_config.py --url https://<your-bridge-host> --env-file deploy/.env
python scripts/build_garmin.py --release --device fenix7x
```

`Config.mc` is gitignored. App Settings override it when set.

### Sideload over USB/MTP

1. Connect the watch by USB. It appears as an MTP device (no drive letter), and normal watch controls are suspended while plugged in.
2. Copy the `.prg` into `Internal Storage/GARMIN/Apps` (create the folder if needed).
3. Unplug USB and launch **Music Assistant** from the watch app list (START).
4. Keep the paired phone nearby with Garmin Connect online. The watch reaches the bridge through Garmin Connect's proxy; phone-side Tailscale is not required for the HTTPS request.

Windows may report MTP file sizes as 0 bytes while connected; the watch's install confirmation and the bridge access log are the reliable checks. To update, overwrite the `.prg` (same app ID/filename) and relaunch.

### Configure in Garmin Connect / Connect IQ Store

Device → Apps → Music Assistant → Settings:

- **Bridge URL:** `https://<your-bridge-host>` (no trailing slash)
- **Bridge token:** the `BRIDGE_TOKEN` value

With no URL/token configured the app shows **demo mode** (interactive sample tracks/playlists). Entering settings applies immediately; clearing them returns to demo mode.

### Watch controls

| Input | Action |
|---|---|
| START / top action button / tap | Play/pause |
| DOWN | Next track |
| UP | Previous track |
| Hold UP (~1 s) / menu behavior | Menu: players, Playlists, Albums, Tracks, Refresh |
| BACK | Exit app |

Playlists, albums, and tracks are fetched on demand from the Music Assistant library; selecting one replaces the selected player's queue and starts playback. This works even when Plex has no traditional playlists (the Music Assistant library may report provider `library`; the bridge labels it `Library`).

## 5. Rollback / removal

```bash
# Bridge
cd garmin-music-bridge && docker compose down
# Music Assistant
cd music-assistant && docker compose down
# Public endpoint
tailscale funnel --https=10000 off
```

Delete the installed `.prg` from `GARMIN\Apps` on the watch to remove the app. Removing Music Assistant's data directory deletes its admin account, long-lived token, library cache, and provider credentials.

## 6. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Watch says "Can't reach bridge" with `-300` | URL is not publicly reachable HTTPS with a trusted cert, or Funnel/reverse proxy is down. Test `/healthz` from a phone on mobile data. |
| Request failed `-104` | Phone Bluetooth/Garmin Connect offline or out of range. |
| `401` / Unauthorized | Bridge token in Garmin App Settings or `Config.mc` does not match bridge `.env`. |
| `503 ma_unavailable` | Bridge cannot connect to Music Assistant or `MA_TOKEN` is invalid; check bridge logs and Music Assistant. |
| "No players" | No visible/available player in Music Assistant. Un-hide the phone/Sendspin player; wake the phone app. |
| "Nothing playing" | Selected player has no queue; start music in Music Assistant. |
| `play_pause` returns 502 | Selected player is idle with no queue; start something or select a playing player. |
| Playlists/Albums/Tracks empty | Music Assistant library has no items of that kind, or the provider is not synced. Add music/playlists and wait for the library sync. |
| YouTube Music fails/empty | Cookie expired or PO-token service down; re-export cookie, check `ytmusic-pot` `/ping`. |
| App shows demo mode after install | No bridge URL/token in App Settings or `Config.mc`; configure them. |
| Watch app stuck after update | Overwrite same `.prg` in `GARMIN\Apps`, unplug USB, relaunch. |

## 7. Known sharp edges

- **Music Assistant first-run window:** `/setup` works only within ~15 minutes of start; restart immediately before provisioning.
- **Stream port conflicts:** Music Assistant's default stream port 8097 may conflict with other services; set `bind_port` to 8096 while the container is stopped.
- **Host networking:** Music Assistant needs host networking for discovery/streaming; the bridge reaches it via loopback.
- **Garmin proxy needs public HTTPS:** tailnet-only/LAN-only URLs may work in the phone browser but time out from the watch.
- **USB/MTP mode:** the watch is not interactive while plugged into a computer; unplug before launching apps. Windows may show 0-byte MTP files.
- **Plex Connect + Plex on one host:** GDM port 32412 conflict; leave Plex Connect off unless remapped.
- **Mobile Sendspin player:** hidden by default and can be stopped by Android/Chrome in the background; prefer the official Music Assistant Android app for background playback.
- **YouTube Music:** unofficial, Premium/cookie/PO-token dependent; can break without notice.
- **Signing key:** back up `garmin/keys/developer_key.*`; losing it prevents updates under the same signing identity.
- **Store submission:** see [PUBLISHING.md](PUBLISHING.md) — the public store build needs your own developer account, app ID decision for forks, hosted privacy policy URL, and review.
