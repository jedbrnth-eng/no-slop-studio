# liquid 60s psychedelic: notes (brand9, round 5)

## What's here
- `PLAN.md`; `landing/index.html` + `landing/banner.html` (built by `work/build.py`).
- `landing/shots/`: `desktop_1440_full.png`, `desktop_1440x900.png`, `mobile_390_hero.png` (@2x), `mobile_390_full.png`,
  `banner_1280.png` / `banner_2560.png`, `device_laptop.jpg`, `device_phone.jpg`.
- `deck/deck.pdf` + `deck/slide_01..08.jpg` (1920x1080).
- `qa/`: `gate/`, `slop_score.json` + `slop_sheet.jpg`, `views/` (880/440 px), `contact.jpg`.
- The older empty `html/`, `raw/`, `shots/` folders were already here and are unused.
- Rebuild: `python3 work/build.py all && python3 ../_lib5/shootall.py . all && bash ../_lib5/qa.sh .`

## How it was made
- Logo: `brand5/setB/masters/3_psych.svg` (+ `.reversed`), inlined unchanged. It is NB3 lettering traced with
  vtracer in round 5; nothing was regenerated.
- Type: Bowlby One (OFL) display, Instrument Sans (OFL) text, set in headless Chromium. Hero line 96 px at 1440,
  50 px at 390. The bill sets the six README jobs like a 1966 line-up, each line sized to fill the measure.
- Colour: plum ink #4A1048 on orange #EC6B2A. The first build used the card's #3B1470 violet and #F2661A orange;
  qa_gate flagged AI-default violet (14-91% of each frame) and neon orange (up to 74%). Both moved, and the WARNs
  cleared. That violet was the look the owner bans, so this was a real fix, not meter-dodging.
- Imagery: **fallback, no NB3 this round.** `brand5/setB/cards/3_psych.photo.jpg` (pole, NB3 round 5) and
  `brand6/setB/banners/b3_gigwall@2x.png` (gig wall, NB3 round 6), both with the real vector composited in earlier.
  Devices: CC0 laptop and phone photos, phone sweep retinted to the orange.
- No mflux, no Blender, no Gemini, no agy, no paid APIs.

## QA
- qa_gate `--ui --min-long 1280` on the final files, 16 files: **0 FAIL**, 12 WARN (OCR finds typeset type, q92
  JPEG blocks, the upscale estimate on flat fields, and banding in the CC0 laptop photo's wall).
- slop_score (clip-l14, threshold 0.52), one run, **on the first palette** (violet #3B1470, before the colour fix;
  layout identical): banner **0.02**, slide 1 **0.01**, slide 3 **0.01 distinct**, desktop hero 0.22, slide 6 0.41
  (all "unlike both banks" where not marked); mobile hero **0.48 generic**; laptop device shot **0.70 generic**.
  I did not re-run CLIP after the colour change (one run per style, to keep the machine's load down).
- Viewed at 880 and 440: the hero line and the bill read at 440. The OCR story in the gate section is 30 px.

## Honest weaknesses
- The mark still fails OCR and fails at 16 px. The page is built around that, but it is a real limit: at favicon
  size it is a purple blob, so the small sizes are the name in type.
- The laptop device shot scores generic (0.70): a flat orange page on a stock MacBook top-down is the most
  template-looking frame in the set. The pole photo is the strong image; a photo of the page on a real screen in
  a real room would beat the CC0 laptop.
- Bowlby One is a good 60s poster grotesque but not a 1966 face; a real Fillmore poster had no "body copy" at all.
- The slop scores above are for the pre-fix palette.

## NB3 device shot (2026-12-11, round 5b)
- device_laptop.jpg is now an NB3 gig-bar scene (torn abstract posters, beer, amber/magenta light); deck slide 6 re-shot. slop 0.63 -> 0.55 (still borderline: the orange page dominates). Phone is still CC0.
- Old CC0 shots, slides and slop json backed up in `work/_pre_nb3_backup/`. Scene provenance: `../_nb3/provenance.md`.
