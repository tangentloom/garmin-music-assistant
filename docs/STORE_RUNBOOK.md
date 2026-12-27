# Garmin Connect IQ Store submission runbook

Use this when you are ready to publish. It is the step-by-step operational companion to [PUBLISHING.md](PUBLISHING.md). Work from the public repo (`garmin-music-assistant-public` locally, `tangentloom/garmin-music-assistant` on GitHub). Garmin's portal and fees can change — confirm on the upload page.

## 0. Pre-flight checklist

- [ ] Garmin account ready; developer registration completed at <https://apps.garmin.com/en-US/developer/upload> (18+, Connect IQ Developer Agreement)
- [ ] Public repo pulled and clean: `git pull` and `git status -sb`
- [ ] Signing key present locally: `garmin/keys/developer_key.der` (+ `.pem` backed up securely; **never** commit)
- [ ] Production app ID confirmed in `garmin/manifest.xml`: `C7E6A2B1F4D94B8E8C3D5F6A7B8C9D0E` (forks must generate a new UUID)
- [ ] `version` in `garmin/manifest.xml` is the intended release version (currently `0.1.0`)
- [ ] Hosted privacy policy URL ready (see §3)
- [ ] Support/contact URL and email ready
- [ ] Watch tested with demo mode and with a real bridge + Garmin App Settings (ideally on more than one physical model)
- [ ] Store assets reviewed against current brand guidelines (see §2)
- [ ] No secrets tracked: `git ls-files | grep -Ei 'keys/|Config\.mc|\.env$'` prints nothing

## 1. Final verification and package build

```bash
cd garmin-music-assistant-public

# Bridge unit/contract tests (27 tests)
python -m pytest bridge/tests -q --disable-warnings

# Optional: compile every manifest product sequentially
python scripts/build_matrix.py --jobs 1 --release

# Store package: builds all products and signs with garmin/keys/developer_key.der
python scripts/build_garmin.py --export --release
# -> garmin/bin/music-assistant.iq (~2.9 MB, 174/174 device builds)
```

Confirm:

- [ ] Export ends with `BUILD SUCCESSFUL` and `174 OUT OF 174 DEVICES BUILT`
- [ ] `garmin/bin/music-assistant.iq` exists and is recent
- [ ] `garmin/manifest.xml` lists 107 products, `minSdkVersion="3.3.0"`, and `version="..."`
- [ ] If updating an existing listing: version was bumped (e.g. `0.1.1`) and the app ID + signing key are unchanged
- [ ] Note the exact `.iq` path and size for the upload record

If the compiler reports a transient "critical error", re-run the build (the matrix script retries once automatically). Do not commit `garmin/bin/` or `Config.mc`.

## 2. Store assets

Garmin brand guidelines: <https://developer.garmin.com/brand-guidelines/connect-iq/>

| Asset | Requirement | File |
|---|---|---|
| Cover / app icon | 500×500 px, sRGB, solid non-black/non-transparent background, ~10 px padding, no Garmin branding | `store-assets/icon-500.png` |
| Hero image | 1440×720 px | `store-assets/hero-1440x720.png` |
| Screen images | JPG/GIF/PNG, commonly ~150 KB each in the upload form | `store-assets/screenshots/01-demo-mode.png`, `02-now-playing.png`, `03-device-sizes.png` |
| On-device icon (optional) | 128×128 px, sRGB | `store-assets/on-device-icon-128.png` |

- [ ] Assets match the current UI (if menus/UI changed, recapture and regenerate)
- [ ] Screenshots show real app screens (demo mode + now playing + device sizes)
- [ ] Icon has no Garmin logos/trademarks and no text
- [ ] File sizes fit the upload form limits

## 3. Host the privacy policy

`docs/PRIVACY.md` is ready to publish. Pick one:

- **GitHub blob URL (simplest):** `https://github.com/tangentloom/garmin-music-assistant/blob/main/docs/PRIVACY.md`
- **GitHub Pages:** enable Pages from `main` `/docs`, then use `https://<user>.github.io/garmin-music-assistant/PRIVACY.html` or similar (Pages renders `.md` files; verify the URL loads publicly).
- **Your own site:** copy the content there and use that URL.

- [ ] Open the privacy policy URL in a private browser window to confirm it is public
- [ ] Confirm the contact/support URL works: `https://github.com/tangentloom/garmin-music-assistant/issues`

## 4. Register / sign in and upload

1. Go to <https://apps.garmin.com/en-US/developer/upload>.
2. Sign in with your Garmin account and complete developer registration if prompted (legal name/address/contact; 18+).
3. Decide pricing: **Free** (no merchant onboarding required). Paid apps require Garmin merchant onboarding (annual program fee, reported US$100/year, plus revenue share).
4. Upload `garmin/bin/music-assistant.iq`.
5. Wait for Garmin's package validation to finish. Fix any validation error and re-export if needed.
6. When the preview page appears, install the build on your own watch from the preview (or via Connect IQ Store preview) and do a final live check:
   - demo mode shows sample tracks and local controls
   - Garmin Connect → device → Apps → Music Assistant → Settings accepts URL/token
   - configured mode connects to your bridge and controls playback

## 5. Fill in the listing

Use this copy as a starting point (adjust as needed):

- **App name:** `Music Assistant Remote`
- **Category:** `Music` (or `Utilities`)
- **Description:**

  > Control Music Assistant from your Garmin watch. See what's playing, play/pause, skip tracks, switch players, and launch playlists, albums, or tracks from Plex, YouTube Music, and other Music Assistant sources.
  >
  > Requires a self-hosted Music Assistant server and the companion open-source HTTPS bridge (free on GitHub: https://github.com/tangentloom/garmin-music-assistant). Enter your bridge URL and token in Garmin Connect → Devices → Apps → Music Assistant → Settings. Without a bridge, the app runs in interactive demo mode so you can explore the screen.
  >
  > Supports 107 color Garmin watches (Connect IQ API 3.3+). Not affiliated with Garmin or the Music Assistant project.

- **Privacy policy URL:** the hosted URL from §3
- **Support / contact URL:** `https://github.com/tangentloom/garmin-music-assistant/issues` (plus a contact email if the form requires one)
- **Supported devices / languages:** auto-derived from the `.iq`; English only
- **Pricing:** Free
- **Cover image / hero / screenshots:** upload from `store-assets/` in the order above
- **Review notes (important):**

  > This app has no developer-operated backend and collects no analytics. On launch with no configuration it runs an interactive local demo mode (sample tracks/playlists; play/pause/next/previous and menus work locally). Live mode requires the user to run the open-source bridge on their own server and enter the bridge URL + bearer token in Garmin App Settings (Garmin Connect → device → Apps → Music Assistant → Settings). The app then polls GET /api/v1/state every 15 seconds only while visible and sends transport/playlist commands over HTTPS to the user's bridge. Privacy policy: <URL>. The YouTube Music/Plex integration is in the user's Music Assistant server; the watch app only talks to the user's bridge.

- [ ] Name/description avoid implying official Garmin or Music Assistant endorsement
- [ ] Description clearly states the self-hosted bridge requirement and demo mode
- [ ] Review notes explain how to test without a bridge
- [ ] Listing saved

## 6. Submit and review

1. Submit for review.
2. While pending the app is not public; you can still preview and download your own build.
3. Monitor the developer portal and email. Recent developer reports put reviews from days up to roughly two weeks.
4. If Garmin requests changes or rejects:
   - read the exact reason
   - update code/listing/assets as needed
   - bump `version` if the `.iq` changed, re-export, upload a new build, and resubmit
   - common issues: unclear functionality/requirements, missing privacy policy, trademark/branding concerns, screenshots not matching the app, settings not testable.

## 7. Beta app (recommended)

Do a staged beta before public release:

1. Generate an alternate app ID (UUID) using the Connect IQ VS Code "UUID creator" or any UUID generator (32 hex characters).
2. Temporarily set `<iq:application id="...">` in `garmin/manifest.xml` to the beta ID.
3. Export: `python scripts/build_garmin.py --export --release` → `garmin/bin/music-assistant.iq`.
4. Upload with the **Beta App** checkbox enabled. Beta apps are visible only to you; update them as often as you like.
5. Install the beta on your watch(s) and test Garmin Connect app settings, Garmin Express, demo/configured modes, and playback controls.
6. When ready for production, restore the production app ID in `garmin/manifest.xml`, export again, and upload **without** the Beta App checkbox.

## 8. After approval

- Install from the Connect IQ Store on your watch and confirm the listing loads.
- Tag the release in git and push to both remotes:

  ```bash
  git tag v0.1.0
  git push origin v0.1.0
  git push server v0.1.0
  ```

- Record the store URL, approval date, and version in `server-config/docs/runbooks/garmin-music-assistant.md` and the session journal.
- **Future updates:** bump `version` in `garmin/manifest.xml`, re-export `.iq`, upload to the same listing, add version notes, submit for review. Keep the same app ID and signing key.

## 9. Quick command reference

```bash
# Tests
python -m pytest bridge/tests -q --disable-warnings

# Single watch build
python scripts/build_garmin.py --release --device fenix7x

# All manifest products
python scripts/build_matrix.py --jobs 1 --release

# Store .iq package
python scripts/build_garmin.py --export --release

# Regenerate launcher icons (SDK device profiles required)
python scripts/make_icon.py

# Verify no secrets are tracked
git ls-files | grep -Ei 'keys/|Config\.mc|\.env$' || echo "no secrets tracked"
```

## 10. Common pitfalls

- **App ID:** never change the production app ID between updates; forks publishing separately must use their own new UUID.
- **Signing key:** back up `garmin/keys/developer_key.pem` and `.der`; losing them prevents updates under the same identity.
- **`version` attribute:** bump it in `garmin/manifest.xml` for every store update.
- **Compiler crash:** parallel Monkey C builds occasionally report a critical error; rebuild sequentially (`build_matrix.py` retries).
- **174 vs 107:** the manifest lists 107 products; the compiler expands aliases/variants to 174 device builds in the `.iq`. Both numbers are expected.
- **Settings:** App Settings override `Config.mc`; a store build must not rely on a hardcoded `Config.mc`.
- **Demo mode:** reviewers cannot reach your bridge; keep demo mode working and explain it in review notes.
- **Trademarks:** no Garmin branding in icon/name; describe compatibility, don't imply endorsement.
- **Provider labels:** Music Assistant may report library items with provider `library`; the bridge labels them `Library` while Plex/YouTube labels are kept where present.
