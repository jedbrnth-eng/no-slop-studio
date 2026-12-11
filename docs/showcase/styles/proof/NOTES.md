# proof sheet: notes (brand9, round 5)

## What's here
- `PLAN.md`; `landing/index.html` + `landing/banner.html` (built by `work/build.py`).
- `landing/shots/`: `desktop_1440_full.png`, `desktop_1440x900.png`, `mobile_390_hero.png` (390x844 @2x),
  `mobile_390_full.png`, `banner_1280.png` / `banner_2560.png`, `device_laptop.jpg`, `device_phone.jpg`.
- `deck/deck.pdf` + `deck/slide_01..08.jpg` (1920x1080).
- `qa/`: `gate/` (qa_gate report + stdout), `slop_score.json` + `slop_sheet.jpg`, `views/` (880 and 440 px views of
  the heroes, banner and every slide), `contact.jpg`.
- Rebuild: `python3 work/build.py all && python3 ../_lib5/shootall.py . all && bash ../_lib5/qa.sh .`

## How it was made
- Logo: `brand5/setA/masters/4_swiss.svg` and `4_swiss.reversed.svg`, inlined unchanged (fill set to currentColor).
  The red dotted "stet" line under it is a system element, not part of the mark.
- Red-pen marks (`_lib5/redpen.py`): every strike, tick, caret, circle and stet dot is a filled path drawn from a
  wobbly centre line with a pressure profile, seeded so rebuilds match. Not a font, not a filter.
- Type: Archivo (OFL) for display and text, one family (800 wdth 92 / 600 / 400); Nanum Pen Script (OFL) for the
  editor's notes, red only. Headline 136 px at 1440, 60 px at 390. All set in headless Chromium.
- Paper tooth: ambientCG Paper005 (CC0) high-passed and flattened to ±3 DN around #E5E7EA.
- Imagery: **fallback, no NB3.** `brand6/setB/banners/w2_proof@2x.png` and `brand8/contact_final@2x.png` (both flat
  lays built from CC0 scans with modelled light, not photographs; the page caption says so) and
  `brand5/setA/cards/4_swiss.photo.jpg` (round-5 NB3 scene). Devices: CC0 laptop and phone photos (see
  `../_devices/refs.json`), phone sweep retinted to the table-shadow token.
- No mflux, no Blender, no Gemini, no agy, no paid APIs.

## QA (final files)
- qa_gate `--ui --min-long 1280`, 16 files: **0 FAIL**. Every WARN is OCR finding typeset type, the q92 JPEG block
  grid, or the upscale estimate on flat graphics. No house-default, neon, pure-white or pure-black warnings. (The page
  claims "0 FAIL on this page"; that line is true for this run.)
- slop_score (clip-l14, threshold 0.52), one run: slide 1 **0.01 distinct**, slide 3 0.07, desktop hero **0.28
  distinct**, laptop shot 0.30 distinct, mobile hero 0.39 borderline, banner **0.38 generic** (margin +0.038),
  slide 6 (devices) **0.53 borderline**.
- Viewed at 880 and 440: the 136 px line and the red notes (44-64 px) read at 440. The struck line is meant to be
  secondary and is still legible at 880.

## Honest weaknesses
- The banner reads "generic" to the scorer: big black grotesk on pale paper is close to the type-poster median.
  The red marks carry the idea but they are small in a 1280 frame. A version with the w2 proof photo as the
  ground would likely score better.
- The proof images are code-built flat lays, not photographs, and the w2 sheet has small captions in it that
  vanish at 880. The NB3 flat-lay prompt (R1) is queued.
- Device slide 6 sits on the threshold, mostly because the phone photo is a stock-mockup white sweep.
- The red-pen letterforms are a font (Nanum Pen Script); a real editor's hand would be better. Only the strokes
  are drawn.
- "Proof" and "pixel" share the w2 photo history; this page uses the Swiss mark so the two read as different
  styles, but the w2 image still shows the pixel mark as the kept one.

## NB3 device shot (2026-12-11, round 5b)
- device_laptop.jpg is now an NB3 print-shop table scene (blank proofs, red pens, loupe, overcast window light); deck slide 6 re-shot. slop 0.30 -> 0.13; slide 6 0.53 -> 0.39. Phone is still the CC0 stock phone.
- Old CC0 shots, slides and slop json backed up in `work/_pre_nb3_backup/`. Scene provenance: `../_nb3/provenance.md`.
