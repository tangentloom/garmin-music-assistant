# Contributing

Thanks for considering a contribution!

## Development setup

1. Install the Garmin Connect IQ SDK (9.3.1 used for development), Java 11+ (Temurin 17 recommended), and Python 3.13 for the bridge.
2. Create a signing key at `garmin/keys/developer_key.der` (see `docs/RUNBOOK.md` §4). Keys and `garmin/source/Config.mc` are gitignored.
3. Bridge tests: `python -m pytest bridge/tests -q` (install `bridge/requirements.txt` and `pytest` in a venv if needed).
4. Build one watch: `python scripts/build_garmin.py --release --device fenix7x`.
5. Compile all products: `python scripts/build_matrix.py --jobs 1 --release` (sequential is slower but avoids occasional compiler crashes under parallel load).

## Guidelines

- Keep the watch UI responsive across 208×208 to 466×466; test in the simulator on a small and a large profile when changing layout.
- Do not add background polling; the timer runs only while the view is visible.
- Never commit secrets, tokens, cookies, signing keys, or `Config.mc`.
- Keep bridge responses compact; the watch parses a small JSON state document.
- Add or update tests for bridge behavior changes.
- Update `docs/COMPATIBILITY.md` if you add/remove products in `garmin/manifest.xml` and regenerate icons with `python scripts/make_icon.py`.
- Update docs (`README.md`, `docs/RUNBOOK.md`, `docs/PUBLISHING.md`) when behavior or setup steps change.

## Reporting issues

Open a GitHub issue with the watch model, Connect IQ version, bridge version, and relevant non-secret logs. Use private vulnerability reporting for security issues (see `SECURITY.md`).
