# pixel / bitmap: notes (brand9, round 5)

## What's here
- `PLAN.md`: audience, idea, sections with real copy, type, palette with jobs, imagery, motion, slop risks.
- `landing/index.html` (built by `work/build.py`), `landing/banner.html`.
- `landing/shots/`: `desktop_1440_full.png` (full page), `desktop_1440x900.png`, `mobile_390_hero.png` (390x844 @2x),
  `mobile_390_full.png`, `banner_1280.png` + `banner_2560.png`, device shots `device_crt.jpg`, `device_laptop.jpg`,
  `device_phone.jpg`.
- `deck/deck.pdf` + `deck/slide_01..08.jpg` (1920x1080): cover, idea, logo (master / reversed / real sizes 9-54 px),
  palette and type, banner, landing on devices, applications, install.
- `qa/`: `gate/qa_report.json` (+ .md), `slop_score.json` + `slop_sheet.jpg`, `views/` (every slide and hero at 880 and
  440 px wide), `contact.jpg`.
- Rebuild: `python3 work/build.py all && python3 ../_lib5/shootall.py . all --crt` (one headless Chromium at a time).

## How it was made
- Logo: `brand5/setB/masters/2_pixel.svg`, inlined with its path data untouched. Only the viewBox is cropped to the
  ink (`0 0 1120 360`, 28 x 9 cells) and the fill set to `currentColor`, so one-colour and reversed are CSS.
  `shape-rendering="crispEdges"`; the hero uses a 36 px cell, so every pixel lands on whole screen pixels.
- Type: Departure Mono (OFL) at 22/33/44/66/88/132/176 px only (multiples of its 11 px grid) and Hanken Grotesk (OFL)
  for text. Set in headless Chromium.
- Imagery: **fallback, no NB3 this round.** `brand5/setB/photos/mac.jpg` (an NB3 blank scene from round 5, not new)
  with our own rendered screen composited onto the CRT (`_lib5/devices.py`: perspective warp, rounded tube corners,
  the photo's own glass falloff), then Atkinson-dithered to one bit (`_lib5/dither.py`). Laptop and phone shots
  are CC0 photos from Openverse (`../_devices/refs.json`: rawpixel overhead MacBook; personalgraphic.official hand
  with phone). The phone's white sweep is retinted to the "screen" token.
- No mflux, no Blender, no Gemini, no agy, no paid APIs.

## QA (run on the final files)
- qa_gate `--ui --min-long 1280`, 17 files: **0 FAIL**, 16 WARN. The WARNs are OCR finding typeset type (expected),
  JPEG 8x8 blocks on the q92 slide JPGs (shared `_pplib/shoot.py` export setting), the unreliable upscale estimate on
  flat graphics, and banding on the laptop photo's own smooth wall (it's in the CC0 photo).
  The phone shot's 57% pure-white sweep (a real WARN) was fixed by retinting it.
- slop_score (clip-l14, threshold 0.52), one run: banner **0.18 distinct**; slide 1 **0.01 distinct**; slide 3 0.04,
  CRT device shot 0.07, slide 6 0.25 (all "unclear, unlike both banks"); mobile hero **0.40 borderline**
  (median-ness 72%); desktop hero **0.52 unclear**, right on the threshold.
- Viewed at full size, 880 and 440: the hero headline (88 px) and the deck's 132 px lines read at 440. The deck's
  34-36 px captions read at 880 and get small at 440.

## Honest weaknesses
- It is still the expected answer for a tool for coding agents (a pixel logo). The 1984-Mac framing is the twist,
  and slop_score puts the desktop hero right on the threshold, so the twist is only half landing.
- The phone photo is a white-sweep stock mockup (probably rendered, despite the CC0 tag). The laptop photo is a
  1024 px CC0 image, so the device shots are soft at 100%.
- The CRT composite is clean but too even: no scanlines, no curvature on the content. That's on purpose (no CRT
  glow), but a real photo of the screen would beat it. The NB3 prompt for that is queued.
- The "applications" slide reuses round-5/6 pieces (CRT banner, amber card) instead of new applications.
- Deck JPGs show JPEG blocks at q92; the PDF is vector and clean.

## NB3 device shot (2026-12-11, round 5b)
- device_laptop.jpg is now an NB3 night scene (beige 1984 all-in-one, brass lamp) with the 1440 page (4:3 top crop) on its CRT; shown on deck slide 7. slop 0.89 -> 0.05. device_phone.jpg is still the CC0 stock phone (slide 6).
- Old CC0 shots, slides and slop json backed up in `work/_pre_nb3_backup/`. Scene provenance: `../_nb3/provenance.md`.
