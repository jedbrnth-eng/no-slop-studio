# collage / eye bead: notes (brand9, round 5)

## What's here
- `PLAN.md`; `landing/index.html` + `landing/banner.html` (built by `work/build.py`).
- `landing/shots/`: `desktop_1440_full.png`, `desktop_1440x900.png`, `mobile_390_hero.png` (@2x), `mobile_390_full.png`,
  `banner_1280.png` / `banner_2560.png`, `device_laptop.jpg`, `device_phone.jpg`.
- `deck/deck.pdf` + `deck/slide_01..08.jpg` (1920x1080).
- `qa/`: `gate/`, `slop_score.json` + `slop_sheet.jpg`, `views/` (880/440 px), `contact.jpg`.
- Rebuild: `python3 work/build.py all && python3 ../_lib5/shootall.py . all && bash ../_lib5/qa.sh .`

## How it was made
- Logo: `brand7/collage/logo/noslop_master.svg`, `emblem.svg`, `emblem_reversed.svg`, `noslop_onecolour.svg`, used as
  files, unchanged (the banner recolours the one-colour master with a CSS filter).
- Scraps: CC0 cut-outs already made in brand7 (`make/cut/`): Met glass eye beads 250032 and 250031, CMA Head of a
  Kore 1924.538. One head only, cropped hard off the edge, as the brand7 crit asked. No new cut-outs were made
  (that would need rembg, a local model).
- Torn label strips: CSS clip-path polygons from a seeded jitter. Shadows are navy-tinted. Courier Prime (OFL)
  for typed strips, Special Elite (Apache-2.0) for the struck vocabulary, Archivo (OFL) for body and heads.
- Palette from `brand7/collage/DIRECTIONS.md` (each token cites a Met bead or marble ref). Marble is paper only;
  the first deck build used it as the logo slide's field and qa_gate flagged house-default (59%), so that field
  is now foam.
- Imagery: **fallback, no NB3** (and none needed for the hero: it's all museum objects). Devices: CC0 laptop and
  phone photos.
- No mflux, no Blender, no Gemini, no agy, no paid APIs, no rembg.

## QA
- qa_gate `--ui --min-long 1280`, 16 files: **0 FAIL**, 15 WARN (OCR finds typeset type, JPEG blocks, upscale
  estimate on flat fields, banding in the CC0 laptop photo, and a "dead centre" WARN on the two very tall full-page
  captures).
- slop_score (clip-l14, threshold 0.52), one run (before the logo-slide field fix; that slide changed colour
  only): slide 1 **0.01 distinct**, banner **0.03**, slide 3 0.05, desktop hero **0.15 distinct**; slide 6 0.55
  borderline; mobile hero **0.62 generic** (median-ness 84%); laptop device shot **0.80 generic**.
- Viewed at 880 and 440: the 96 px typed line reads at 440; the struck words (34-40 px) are meant to be secondary
  and still read at 880.

## Honest weaknesses
- The head cut-out is a 478 x 656 px museum crop shown at 780 px tall, so it is upscaled ~1.2x and soft at 100%.
  A higher-resolution CMA download, cut by hand, is the fix.
- The emblem's one-colour form is still close to a bullseye at 16 px (brand7's own note). The page doesn't fix that.
- Mobile hero scores generic: stacked strips over a big round emblem is the common "zine" phone layout.
- The lockup scores 0.86 generic in brand7 and the page says so; the emblem carries the brand, not the wordmark.
- Device shots (stock laptop top-down, white-sweep phone) are the weakest frames in every style; NB3 C1/C2 queued.

## NB3 device shot (2026-12-11, round 5b)
- device_phone.jpg is now an NB3 hand-held phone over teal felt with museum postcards, notch restored over the page; deck slide 6 re-shot. slop 0.63 -> 0.47 (verdict now 'generic' under the poster discipline). device_laptop.jpg (CC0 overhead MacBook, 0.80) not replaced; slide 6 0.55 -> 0.56. Note the page footer says 'No generated pixels': true of the page, not of this device scene.
- Old CC0 shots, slides and slop json backed up in `work/_pre_nb3_backup/`. Scene provenance: `../_nb3/provenance.md`.

## NB3 laptop (2026-12-11, round 5c)
- device_laptop.jpg is now an NB3 laptop on the same teal felt with museum postcards and eye beads (Gemini.app,
  "Real 50mm photo, an open silver laptop centered on a dark teal felt cloth...", sha256
  e6b124d9a244eb9afa90d0fcbbd5a33fe17640a507bc2c50e1e188f562bf9384), the real desktop render composited onto the
  blank screen with `_lib5/nb3_devices.py collage_laptop`. The CC0 top-down laptop is backed up in
  `work/_pre_nb3_backup/device_laptop_cc0.jpg`. slop_score not re-run (machine load).
