# Publishing to the Garmin Connect IQ Store

Last verified: 2026-12-27. Garmin's developer portal and terms can change; confirm details on the upload page when you submit.

Use this guide for the process overview and requirements. For the hands-on step-by-step submission checklist, use [STORE_RUNBOOK.md](STORE_RUNBOOK.md).

## 0. Current readiness

What is already in this repo for a store submission:

- `garmin/manifest.xml` lists **107 color watch products**, `minSdkVersion="3.3.0"`, `version="0.1.0"`, and the `Communications` permission.
- Launcher icons match every product's declared size (30–70 px); 62 products have `garmin/resources-<device>` overrides.
- **Garmin App Settings** (`garmin/resources/properties.xml` + `settings.xml`) let users enter the bridge URL and token in Garmin Connect / the Connect IQ Store app.
- **Demo mode** gives reviewers and new users an interactive UI before any bridge is configured.
- `store-assets/` contains a 500×500 cover icon, 1440×720 hero image, optional 128×128 on-device icon, and 500×500 screen images.
- `docs/PRIVACY.md` is a privacy policy you can host (GitHub blob URL or GitHub Pages).
- `python scripts/build_garmin.py --export --release` produces the signed `.iq` package containing binaries for all manifest products.

What still needs you (cannot be done from the repo alone):

1. A **Garmin Developer account** (Garmin account + developer registration).
2. Real-device testing on at least your own watch (fēnix 7X is verified); more physical devices improve confidence for the other profiles.
3. A **hosted privacy policy URL** and support URL (e.g. your GitHub repo issues page).
4. The actual upload, listing text, and review response.
5. Decide the production **app ID**: the repo uses `C7E6A2B1F4D94B8E8C3D5F6A7B8C9D0E`. Keep it for this app; **forks publishing their own app must generate a new UUID** (Connect IQ "UUID creator") or Garmin will treat it as the same app ID.

## 1. Developer account and fees

- Create/sign in with a Garmin account and complete Garmin Developer registration (must be 18+; agree to the Connect IQ Developer Agreement).
- **Free apps:** no merchant onboarding or program fee is required to publish a free app.
- **Paid apps / monetization:** requires Garmin merchant onboarding, an annual non-refundable program fee (reported as **US$100/year**), and Garmin's revenue share/terms. Details: <https://developer.garmin.com/connect-iq/monetization/>. Free apps can still be published without becoming a merchant.
- Upload portal: <https://apps.garmin.com/en-US/developer/upload>

## 2. Build the `.iq` package

You need the Connect IQ SDK, Java 11+ (Temurin 17), and your signing key at `garmin/keys/developer_key.der` (see RUNBOOK §4).

**Command line (recommended, uses `monkeybrains -e` / `--package-app`):**

```bash
python scripts/build_garmin.py --export --release
# -> garmin/bin/music-assistant.iq
```

**VS Code:** open the project with the Monkey C extension, run **Monkey C: Export Project**, choose an output folder, keep all manifest products, and finish the wizard.

Notes:

- The `.iq` bundles a signed binary for every product in the manifest, so it is large and the export can take a while for 107 products.
- Keep the same signing key and app ID for every update; bump `version="..."` in `garmin/manifest.xml` (e.g. `0.1.1`, `0.2.0`) for each submission.
- The compiler occasionally reports a "critical error" when several builds run in parallel; rebuild sequentially. `scripts/build_matrix.py` retries failures once.

## 3. Store assets

Garmin's brand guidelines specify:

| Asset | Spec | In this repo |
|---|---|---|
| Cover / app icon | **500×500 px**, sRGB, solid (non-black, non-transparent) background, ~10 px padding, no Garmin branding, no clip art | `store-assets/icon-500.png` |
| Hero image | **1440×720 px** | `store-assets/hero-1440x720.png` |
| Screen images | JPG/GIF/PNG; commonly ~150 KB per-image limit in the upload form | `store-assets/screenshots/01-demo-mode.png`, `02-now-playing.png`, `03-device-sizes.png` (each ~50–85 KB, 500×500) |
| On-device icon (optional) | **128×128 px**, sRGB | `store-assets/on-device-icon-128.png` |

Always check the current upload form for exact limits. If you want localized hero images, upload separate hero variants per language.

## 4. Store listing

The upload form asks for:

- **App name** — e.g. *Music Assistant Remote* (manifest label is `Music Assistant`; avoid using Garmin trademarks in the app name/icon; do not imply endorsement).
- **Description** — be specific about requirements. Draft:

  > Control Music Assistant from your Garmin watch. See what's playing, play/pause, skip tracks, switch players, and launch playlists, albums, or tracks from Plex, YouTube Music, and other Music Assistant sources.
  >
  > Requires a self-hosted Music Assistant server and the companion open-source HTTPS bridge (free, on GitHub). Enter your bridge URL and token in Garmin Connect → Devices → Apps → Music Assistant → Settings. Without a bridge, the app runs in interactive demo mode so you can explore the screen.
  >
  > Supports 107 color Garmin watches (Connect IQ API 3.3+). Not affiliated with Garmin or the Music Assistant project.

- **Category** — Music (or Utilities).
- **Supported devices / languages** — derived automatically from the `.iq`; the app ships English only.
- **Privacy policy URL** — host `docs/PRIVACY.md` (GitHub file URL or GitHub Pages). The app collects no data; it connects only to the user's configured bridge.
- **Support / contact URL** — e.g. your GitHub issues page.
- **Pricing** — Free (no merchant onboarding needed).
- **Review notes** — explain how to test without a bridge: launch the app; it shows demo mode with interactive play/pause/next/previous and sample playlists. To test live mode, enter any HTTPS URL/token in Garmin Connect app settings; no developer server is provided because the bridge is user-hosted. The app sends only `/api/v1/*` requests with a bearer token to the configured URL.

## 5. Upload and review

1. Open <https://apps.garmin.com/en-US/developer/upload> and upload the `.iq`.
2. Garmin validates the package (binaries, manifest products, signing). Fix any validation errors and re-export.
3. Fill in the listing details, screenshots, icon/hero, privacy policy, support, pricing, and review notes.
4. Submit. While pending, the app is not public; you can preview it and download it to your own devices for testing.
5. Review guidelines (summary of <https://developer.garmin.com/connect-iq/app-review-guidelines/>):
   - Appropriate content; no unlawful/offensive material.
   - Performance: no battery drain or interference with other apps/features. This app polls only while visible (15 s timer) and stops on hide.
   - Test before submitting; no broken functionality. Demo mode covers the no-bridge case.
   - Respect IP/trademarks/privacy; provide an accurate privacy policy and support policy.
6. Review time varies; recent developer reports mention days up to roughly two weeks. Respond to any feedback, rebuild with a bumped version if code changes, and resubmit.

## 6. Beta testing (recommended before public release)

Garmin supports staging a **Beta App** in production without a public listing:

1. Generate an alternate app ID (UUID) and use it in `garmin/manifest.xml` for the beta build (separate from the production ID).
2. Build a `.iq` with that beta ID and upload it with the **Beta App** checkbox enabled.
3. Install the beta on your devices from your uploaded apps; test App Settings editing in Garmin Connect, Garmin Express integration, real-device network behavior, and watch UI on multiple watches.
4. Update the beta as often as needed.
5. For public release, switch the manifest back to the production app ID, bump the version, export a new `.iq`, and upload **without** the Beta App checkbox.

The beta has a separate store identifier and URLs are not visible outside your account.

## 7. Updating an app

1. Change code/assets; bump `version` in `garmin/manifest.xml`.
2. `python scripts/build_garmin.py --export --release`.
3. Upload the new `.iq` to the same app listing, add version notes, submit for review.
4. Keep the same app ID and signing key; never lose `garmin/keys/developer_key.*`.

## 8. Pre-submission checklist

- [ ] Developer account registered and in good standing
- [ ] Production app ID confirmed (forks: new UUID generated)
- [ ] `version` bumped in `garmin/manifest.xml`
- [ ] `python scripts/build_matrix.py --jobs 1 --release` passes all products (or export `.iq` succeeds)
- [ ] `python scripts/build_garmin.py --export --release` produces `.iq`
- [ ] Bridge tests pass: `python -m pytest bridge/tests -q`
- [ ] App tested on a physical watch: state, play/pause, next/previous, menu, playlists, App Settings changes, demo mode
- [ ] Privacy policy hosted at a public URL
- [ ] Support URL/contact ready
- [ ] `store-assets/` icon (500×500), hero (1440×720), screenshots under current upload limits
- [ ] Description mentions self-hosted bridge requirement and demo mode; disclaimer for Garmin/Music Assistant trademarks
- [ ] Review notes explain demo mode and that no developer backend exists
- [ ] Beta build tested with Garmin Connect settings integration
- [ ] No secrets/keys/`Config.mc` in the uploaded repo or assets

## 9. Risks and tips

- **External service dependency:** reviewers cannot connect to your bridge. Demo mode + clear review notes are essential; describe exactly what the app does with no configuration.
- **Privacy:** no analytics; bridge URL/token stored in Garmin app properties. Keep the privacy policy accurate.
- **Trademarks:** don't use Garmin logos/branding in the icon or app name; mention compatibility descriptively. "Music Assistant" is an open-source project name; describe it as a companion, not official.
- **YouTube Music/Plex:** the watch app itself does not integrate with those services directly; it only talks to the user's Music Assistant bridge. Say so in the description to avoid review questions about third-party account handling.
- **Battery/network:** keep the 15 s visible-only polling; do not add background services without checking guidelines.
- **Keep assets updated:** if the UI changes, recapture screenshots and hero image.
