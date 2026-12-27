# Privacy policy

Last updated: 2026-12-27

Music Assistant Remote for Garmin consists of a watch app and a self-hosted bridge. This policy describes the data they handle.

## What the developer collects

**Nothing.** The watch app and bridge do not send analytics, telemetry, crash reports, advertising identifiers, or usage data to the developer. There is no developer-operated backend; the bridge runs on infrastructure you control.

## What the app stores and sends

- **Bridge URL and bridge token** — entered by you in Garmin App Settings (or compiled into a local `Config.mc` for developer builds). They are stored in Garmin's app-properties store on your device/account and sent only to the bridge URL you configure, over HTTPS, as a bearer token.
- **Music state** — the app requests now-playing state, players, playlists, albums, and tracks from your bridge. Responses stay on the watch for display and are not sent anywhere else.
- **Commands** — play/pause, next/previous, player selection, and playlist/URI playback requests go only to your bridge.

## What the bridge stores and sends

- The bridge stores its configuration (`BRIDGE_TOKEN`, `MA_TOKEN`, `MA_URL`) in the `.env` file you create next to its Compose file. It is never sent anywhere except as the `Authorization` header to the Music Assistant server you configure.
- The bridge connects to your Music Assistant server to read player/queue/library state and to issue playback commands. Music Assistant and the music providers you configure (Plex, YouTube Music, local files, etc.) handle your accounts and content under their own terms and privacy policies.
- The bridge logs requests by default (method, path, status) unless access logging is disabled; it does not log tokens or response bodies.

## Third parties

- **Garmin** — the watch app runs on Garmin Connect IQ and its network requests are proxied through Garmin Connect; Garmin's own privacy policy applies to that platform.
- **Your bridge host / TLS provider** — if you expose the bridge through Tailscale Funnel, a reverse proxy, or another HTTPS endpoint, that provider processes the traffic under its own policy.

## Data retention and deletion

You control all data: remove the app from your watch and delete its settings in Garmin Connect/Connect IQ Store; delete the bridge `.env` and container; revoke the Music Assistant long-lived token in Music Assistant. No developer-side deletion is needed because no data is held by the developer.

## Contact

Questions or corrections: open an issue at <https://github.com/tangentloom/garmin-music-assistant/issues>.
