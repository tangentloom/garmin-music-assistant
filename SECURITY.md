# Security policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |

## Reporting a vulnerability

Please use GitHub's **private vulnerability reporting** (Security → Report a vulnerability) on this repository. Do not open a public issue for security problems, and never paste bridge tokens, Music Assistant tokens, provider cookies, or signing keys into an issue, pull request, or screenshot.

## Secrets in this project

- `garmin/source/Config.mc`, `garmin/keys/`, `.env`, and `docs/access.local.md` are gitignored. Never commit them.
- The bridge token is a bearer secret shared by the watch app and bridge. Use a long random value (for example `openssl rand -hex 32`) and treat any public bridge URL as untrusted until a request presents that token.
- The Music Assistant long-lived token belongs only in the bridge `.env` (mode 600). The watch never sees it.
- Garmin App Settings store the bridge URL and token in Garmin's app-properties store; the app only sends the token to the configured bridge URL over HTTPS.
- If a secret is exposed, rotate it immediately: change `BRIDGE_TOKEN` in the bridge `.env` and in Garmin App Settings (or rebuild `Config.mc`), and revoke/reissue the Music Assistant token in its profile settings.
