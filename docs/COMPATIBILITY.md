# Compatibility

Last verified: 2026-12-27.

This release targets **107 Garmin Connect IQ color watch-app products** at **API level 3.3 or newer**.

## Support tiers

| Tier | Products | Status |
|---|---|---|
| Garmin fēnix 7X Solar Sapphire (280×280 MIP) | Physical watch | Verified on hardware: state polling, play/pause, next/previous, playlist/menu navigation |
| Simulator spot checks | 218×218, 240×240 round, 240×240 square, 260×260, 320×360, 390×390, 448×486, 454×454 | Visually verified layout |
| All listed products | 107 color watch profiles | Release build verified across every profile in the compile matrix |
| Excluded | 8 one-bit monochrome Instinct/Descent models, pre-API-3.3 devices, Edge/handhelds | Not targeted (memory/contrast/input constraints) |

## Layout notes

- Positions scale as fractions of the display width/height; the same screen works from 208×208 to 466×466 and on rectangular Venu displays.
- Built-in Garmin fonts are device-scaled, so the app steps down to smaller constants only on screens under 250 px tall.
- Launcher icons are generated per device profile (30×30 through 70×70); the 62 products whose icon differs from the 40×40 default have a `garmin/resources-<device>` override.
- Input uses Garmin's portable `BehaviorDelegate` behaviors (`onSelect`, `onNextPage`, `onPreviousPage`, `onMenu`), so five-button watches use START/UP/DOWN/hold-UP and two-button/touch watches use their platform equivalents.
- Memory use is about 18–20 KB of app memory; the 128 KB watches (Forerunner 245, fēnix 6, Enduro, Venu Sq, etc.) fit comfortably.

## Supported products by display

### 208×208 MIP (Round) — 1 products

- `fr55` — Forerunner® 55 (API 3.4, icon 35×35)

### 218×218 MIP (Round) — 5 products

- `fr255s` — Forerunner® 255s (API 5.2, icon 40×40)
- `fr255sm` — Forerunner® 255s Music (API 5.2, icon 40×40)
- `legacyherocaptainmarvel` — Captain Marvel (API 3.3, icon 30×30)
- `legacysagarey` — Rey™ (API 3.3, icon 30×30)
- `vivoactive4s` — vívoactive® 4S (API 3.3, icon 30×30)

### 240×240 LCD (Square/Rectangular) — 2 products

- `venusq` — Venu® Sq (API 3.3, icon 36×36)
- `venusqm` — Venu® Sq. Music Edition (API 3.3, icon 36×36)

### 240×240 MIP (Round) — 21 products

- `descentmk2s` — Descent™ Mk2 S (API 3.4, icon 40×40)
- `fenix5plus` — fēnix® 5 Plus (API 3.3, icon 40×40)
- `fenix5splus` — fēnix® 5S Plus (API 3.3, icon 40×40)
- `fenix5xplus` — fēnix® 5X Plus (API 3.3, icon 40×40)
- `fenix6s` — fēnix® 6S / 6S Solar / 6S Dual Power (API 3.4, icon 40×40)
- `fenix6spro` — fēnix® 6S Pro / 6S Sapphire / 6S Pro Solar / 6S Pro Dual Power (API 3.4, icon 40×40)
- `fenix7s` — fēnix® 7S (API 5.2, icon 40×40)
- `fenix7spro` — fēnix® 7S Pro (API 5.2, icon 40×40)
- `fr245` — Forerunner® 245 (API 3.3, icon 40×40)
- `fr245m` — Forerunner® 245 Music (API 3.3, icon 40×40)
- `fr745` — Forerunner® 745 (API 3.3, icon 40×40)
- `fr945` — Forerunner® 945 (API 3.3, icon 40×40)
- `fr945lte` — Forerunner® 945 LTE (API 3.4, icon 40×40)
- `marqadventurer` — MARQ® Adventurer (API 3.4, icon 40×40)
- `marqathlete` — MARQ® Athlete (API 3.4, icon 40×40)
- `marqaviator` — MARQ® Aviator (API 3.4, icon 40×40)
- `marqcaptain` — MARQ® Captain / MARQ® Captain: American Magic Edition (API 3.4, icon 40×40)
- `marqcommander` — MARQ® Commander (API 3.4, icon 40×40)
- `marqdriver` — MARQ® Driver (API 3.4, icon 40×40)
- `marqexpedition` — MARQ® Expedition (API 3.4, icon 40×40)
- `marqgolfer` — MARQ® Golfer (API 3.4, icon 40×40)

### 260×260 MIP (Round) — 13 products

- `fenix6` — fēnix® 6 / 6 Solar / 6 Dual Power (API 3.4, icon 40×40)
- `fenix6pro` — fēnix® 6 Pro / 6 Sapphire / 6 Pro Solar / 6 Pro Dual Power / quatix® 6 (API 3.4, icon 40×40)
- `fenix7` — fēnix® 7 / quatix® 7 (API 5.2, icon 40×40)
- `fenix7pro` — fēnix® 7 Pro (API 5.2, icon 40×40)
- `fenix7pronowifi` — fēnix® 7 Pro - Solar Edition (no Wi-Fi) (API 5.2, icon 40×40)
- `fenix8solar47mm` — fēnix® 8 Solar 47mm (API 6.0, icon 40×40)
- `fenix9prosolar47mm` — fēnix® 9 Pro Solar 47mm (API 6.0, icon 40×40)
- `fr255` — Forerunner® 255 (API 5.2, icon 40×40)
- `fr255m` — Forerunner® 255 Music (API 5.2, icon 40×40)
- `fr955` — Forerunner® 955 / Solar (API 5.2, icon 40×40)
- `legacyherofirstavenger` — First Avenger (API 3.3, icon 35×35)
- `legacysagadarthvader` — Darth Vader™ (API 3.3, icon 35×35)
- `vivoactive4` — vívoactive® 4 (API 3.3, icon 35×35)

### 280×280 MIP (Round) — 10 products

- `descentmk2` — Descent™ Mk2 / Mk2i (API 3.4, icon 40×40)
- `enduro` — Enduro™ (API 3.4, icon 40×40)
- `enduro3` — Enduro™ 3 (API 6.0, icon 40×40)
- `enduro4` — Enduro™ 4 (API 6.0, icon 40×40)
- `fenix6xpro` — fēnix® 6X Pro / 6X Sapphire / 6X Pro Solar / tactix® Delta Sapphire / Delta Solar / Delta Solar - Ballistics Edition / quatix® 6X / 6X Solar / 6X Dual Power (API 3.4, icon 40×40)
- `fenix7x` — fēnix® 7X / tactix® 7 / quatix® 7X Solar / Enduro™ 2 (API 5.2, icon 40×40)
- `fenix7xpro` — fēnix® 7X Pro (API 5.2, icon 40×40)
- `fenix7xpronowifi` — fēnix® 7X Pro - Solar Edition (no Wi-Fi) (API 5.2, icon 40×40)
- `fenix8solar51mm` — fēnix® 8 Solar 51mm / tactix® 8 Solar 51mm (API 6.0, icon 40×40)
- `fenix9prosolar51mm` — fēnix® 9 Pro Solar 51mm (API 6.0, icon 40×40)

### 320×360 AMOLED (Other) — 2 products

- `venusq2` — Venu® Sq 2 (API 5.0, icon 40×40)
- `venusq2m` — Venu® Sq 2 Music (API 5.0, icon 40×40)

### 360×360 AMOLED (Round) — 2 products

- `fr265s` — Forerunner® 265s (API 5.2, icon 60×60)
- `venu2s` — Venu® 2S (API 5.0, icon 61×61)

### 390×390 AMOLED (Round) — 20 products

- `approachs50` — Approach® S50 (API 5.1, icon 56×56)
- `approachs7042mm` — Approach® S70 42mm (API 5.1, icon 60×60)
- `descentg2` — Descent™ G2 (API 5.1, icon 60×60)
- `descentmk343mm` — Descent™ Mk3 43mm / Mk3i 43mm (API 5.1, icon 60×60)
- `epix2pro42mm` — epix™ Pro (Gen 2) 42mm (API 5.2, icon 60×60)
- `fr165` — Forerunner® 165 (API 5.2, icon 54×54)
- `fr165m` — Forerunner® 165 Music (API 5.2, icon 54×54)
- `fr170` — Forerunner® 170 (API 6.0, icon 54×54)
- `fr170m` — Forerunner® 170 Music (API 6.0, icon 54×54)
- `fr57042mm` — Forerunner® 570 42mm (API 6.0, icon 54×54)
- `fr70` — Forerunner® 70 (API 6.0, icon 54×54)
- `instinct3amoled45mm` — Instinct® 3 AMOLED 45mm (API 6.0, icon 60×60)
- `instinctcrossoveramoled` — Instinct® Crossover AMOLED (API 6.0, icon 38×38)
- `marq2` — MARQ® (Gen 2) Athlete / Adventurer / Captain / Golfer / Carbon Edition / Commander - Carbon Edition (API 5.2, icon 60×60)
- `marq2aviator` — MARQ® (Gen 2) Aviator (API 5.2, icon 60×60)
- `venu` — Venu® (API 3.3, icon 60×60)
- `venu3s` — Venu® 3S (API 5.2, icon 70×70)
- `venu441mm` — Venu® 4 41mm (API 6.0, icon 54×54)
- `vivoactive5` — vívoactive® 5 (API 5.2, icon 56×56)
- `vivoactive6` — vívoactive® 6 (API 6.0, icon 54×54)

### 416×416 AMOLED (Round) — 13 products

- `approachs7243mm` — Approach® S72 43mm (API 6.0, icon 60×60)
- `d2airx10` — D2™ Air X10 (API 5.0, icon 70×70)
- `d2mach1` — D2™ Mach 1 (API 5.2, icon 60×60)
- `epix2` — epix™ (Gen 2) / quatix® 7 Sapphire (API 5.2, icon 60×60)
- `epix2pro47mm` — epix™ Pro (Gen 2) 47mm / quatix® 7 Pro (API 5.2, icon 60×60)
- `fenix843mm` — fēnix® 8 43mm (API 6.0, icon 60×60)
- `fenix943mm` — fēnix® 9 43mm (API 6.0, icon 60×60)
- `fenix9pro43mm` — fēnix® 9 Pro 43mm (API 6.0, icon 60×60)
- `fenixe` — fēnix® E (API 6.0, icon 60×60)
- `fr265` — Forerunner® 265 (API 5.2, icon 60×60)
- `instinct3amoled50mm` — Instinct® 3 AMOLED 50mm (API 6.0, icon 60×60)
- `venu2` — Venu® 2 (API 5.0, icon 70×70)
- `venu2plus` — Venu® 2 Plus (API 5.0, icon 70×70)

### 448×486 AMOLED (Other) — 1 products

- `venux1` — Venu® X1 (API 6.0, icon 65×65)

### 454×454 AMOLED (Round) — 16 products

- `approachs7047mm` — Approach® S70 47mm (API 5.1, icon 70×70)
- `approachs7247mm` — Approach® S72 47mm (API 6.0, icon 65×65)
- `d2mach2` — D2™ Mach 2 (API 5.2, icon 65×65)
- `d2mach2pro` — D2™ Mach 2 Pro (API 6.0, icon 65×65)
- `descentmk351mm` — Descent™ Mk3i 51mm (API 5.1, icon 60×60)
- `epix2pro51mm` — epix™ Pro (Gen 2) 51mm / D2™ Mach 1 Pro / tactix® 7 – AMOLED Edition (API 5.2, icon 60×60)
- `fenix847mm` — fēnix® 8 47mm / 51mm / tactix® 8 47mm / 51mm / quatix® 8 47mm / 51mm (API 6.0, icon 65×65)
- `fenix8pro47mm` — fēnix® 8 Pro 47mm / 51mm / MicroLED / quatix® 8 Pro 47mm / 51mm (API 6.0, icon 65×65)
- `fenix947mm` — fēnix® 9 47mm / 51mm (API 6.0, icon 65×65)
- `fenix9pro47mm` — fēnix® 9 Pro 47mm (API 6.0, icon 65×65)
- `fr57047mm` — Forerunner® 570 47mm (API 6.0, icon 65×65)
- `fr965` — Forerunner® 965 (API 5.2, icon 65×65)
- `fr970` — Forerunner® 970 (API 6.0, icon 65×65)
- `marq3` — MARQ® (Gen 3) Athlete / Adventurer / Aviator / Commander / Golfer / Diver (API 6.0, icon 65×65)
- `venu3` — Venu® 3 (API 5.2, icon 70×70)
- `venu445mm` — Venu® 4 45mm / D2™ Air X15 (API 6.0, icon 65×65)

### 466×466 AMOLED (Round) — 1 products

- `fenix9pro51mm` — fēnix® 9 Pro 51mm (API 6.0, icon 65×65)

