# Research notes

Last verified: 2026-12-27.

## 1. Garmin Connect IQ platform

- **Watch app model:** `Application.AppBase` + `WatchUi.View` + `WatchUi.BehaviorDelegate`; one screen plus native `WatchUi.Menu2` menus. Built-in fonts and simple vector icons keep the binary small (~15–24 KB per product) and memory use around 18–20 KB.
- **Network:** `Communications.makeWebRequest` supports JSON responses and HTTPS, proxied through Garmin Connect on the paired phone. There is no arbitrary socket access; query parameters + bearer headers are enough for this bridge.
- **Real-device HTTPS constraint:** Garmin's proxy requires a publicly reachable HTTPS endpoint with a trusted certificate. LAN-only and tailnet-only URLs loaded in a phone browser but timed out (`-300`) from a physical watch with no request reaching the server. Tailscale Funnel (or another public TLS endpoint) solved this.
- **Portability:** `BehaviorDelegate` abstracts buttons vs. touch into behaviors (select, next/previous page, menu, back). `Menu2` handles its own scrolling/selection on both button and touch devices.
- **Screen diversity:** Garmin devices range from 163×156 one-bit Instincts to 466×466 AMOLED and rectangular Venu X1. Built-in font constants are device-scaled (not fixed pixel sizes), which is why the layout uses small constants and scales positions as fractions of width/height.
- **Launcher icons:** each product profile declares its own required icon size (30–70 px); resource folders qualified as `resources-<device>` override the drawable per product.
- **App Settings:** `properties.xml` + `settings.xml` expose user-editable settings in Garmin Connect, the Connect IQ Store app, and Garmin Express. `AppBase.onSettingsChanged()` lets a running app reload configuration.
- **Store packaging:** `monkeybrains -e` (VS Code "Monkey C: Export Project") builds an `.iq` containing signed binaries for every product in the manifest. `version` in the manifest drives app versioning; developer key signs builds.

Official references:

- SDK and API docs: <https://developer.garmin.com/connect-iq/>
- Submit an App: <https://developer.garmin.com/connect-iq/submit-an-app/>
- App Review Guidelines: <https://developer.garmin.com/connect-iq/app-review-guidelines/>
- Brand Guidelines: <https://developer.garmin.com/brand-guidelines/connect-iq/>
- Monetization: <https://developer.garmin.com/connect-iq/monetization/>

## 2. Music Assistant as backend

- **Provider → queue → player separation** fits a remote-control use case: the watch only needs the selected player, its queue's current track, and transport commands.
- **Official client:** `music-assistant-client` keeps a WebSocket connection, caches players, and exposes player commands, queue `play_media`, library playlists, and search. Running it in a small FastAPI bridge isolates the watch from Music Assistant's full model and keeps watch payloads tiny.
- **Hidden players:** Sendspin/mobile local players are hidden by default (`hide_in_ui`), so the bridge filters visible+available players and users must un-hide the phone player.
- **Queue state:** a player can report idle while its queue is playing/paused; the bridge prefers the queue state when available.
- **YouTube Music:** unofficial; needs Premium, a browser cookie containing `__Secure-3PAPISID`, and a PO-token provider. Expect cookie expiry and periodic breakage. Plex needs only normal sign-in.
- **Alternative considered:** direct Plexamp/Plex Companion control. Plex Connect exposes Music Assistant players to Plexamp, not the reverse; direct Plexamp control would be a separate bridge module.

## 3. Concepts borrowed from other watch ecosystems

- **Apple Watch / watchOS:** short, glanceable, single-screen interactions with targeted actions.
- **Wear OS:** explicit media state (playing/paused/stopped) and standard transport controls.
- **Pebble:** quick-action menus and battery frugality — poll only while visible, stop timers on hide.
- **Garmin conventions:** button-first behavior mapping, native `Menu2` menus, high-contrast MIP-friendly colors (white/gray + one accent blue), no animations.
- **Home automation hub model:** keep the watch dumb and put provider credentials, player selection, and formatting in the bridge.

## 4. Anti-patterns avoided

- Copying AMOLED animation-heavy designs onto low-color MIP displays.
- Sending full Music Assistant models or album art to a memory-constrained watch.
- Hardcoding a server URL/token for public distribution; App Settings + demo mode replace compile-time config for store builds.
- Polling in the background or during menus.

## 5. Possible future work

- More quick-pick surfaces (albums, recently played, search/voice via phone).
- A Garmin Glance/widget for at-a-glance state.
- Optional per-user configurable poll interval.
- Direct Plexamp control or Android media-session control via a companion app if needed.
- Additional languages and store listing localizations.
