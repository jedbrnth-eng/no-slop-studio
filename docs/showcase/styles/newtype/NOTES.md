# newtype 1993 magazine: notes (brand9, round 5)

## What's here
- `PLAN.md`; `landing/index.html` + `landing/banner.html` (built by `work/build.py`).
- `landing/shots/`: `desktop_1440_full.png`, `desktop_1440x900.png`, `mobile_390_hero.png` (@2x), `mobile_390_full.png`,
  `banner_1280.png` / `banner_2560.png`, `device_laptop.jpg`, `device_phone.jpg`.
- `deck/deck.pdf` + `deck/slide_01..08.jpg` (1920x1080).
- `qa/`: `gate/`, `slop_score.json` + `slop_sheet.jpg`, `views/` (880/440 px), `contact.jpg`.
- Rebuild: `python3 work/build.py all && python3 ../_lib5/shootall.py . all && bash ../_lib5/qa.sh .`

## How it was made
- Logo: `brand7/newtype/logo/noslop-masthead.svg` inlined unchanged (fill set to currentColor); reversed masthead
  and the "no" icons (`noslop-icon.svg`, `noslop-icon-small.svg`) used as files. Nothing redrawn.
- Art: `brand7/newtype/banner/art-robot-cel.svg`. **Provenance: a local mflux z-image-turbo draft from the brand7
  round**, posterized and traced to vector there. It was not run again here (no local models this round). It is
  the one generated image on the page; label it if this goes public.
- Type: Jost (OFL) for English cover lines, Dela Gothic One (OFL) for Japanese kickers, Zen Kaku Gothic New (OFL)
  for the sub-masthead. Hero line 80 px uppercase at 1440, 44 px at 390. Set in headless Chromium.
- Japanese: only strings that were already on the brand7 banner and OCR round-tripped there
  (全カット赤ペン修正！, 月刊ノースロップ・スタジオ, the issue line). **Native reader still pending.**
- Palette from `brand7/newtype/tokens.json`; badge purple left out of the web page on purpose.
- Imagery: **fallback, no NB3.** Devices: CC0 laptop and phone photos.
- No mflux run, no Blender, no Gemini, no agy, no paid APIs.

## QA
- qa_gate `--ui --min-long 1280`, 16 files: **0 FAIL**, 16 WARN (OCR finds typeset type, q92 JPEG blocks, upscale
  estimate on flat fields; banding in the CC0 laptop photo).
- slop_score (clip-l14, threshold 0.52), one run: slide 1 **0.04**, slide 3 0.07, desktop hero 0.20, banner 0.47,
  slide 6 0.49 (all "unclear, unlike both banks"); mobile hero **0.54 generic** (median-ness 84%); laptop shot
  **0.90** (unclear, but the highest number in the set).
- Viewed at 880 and 440: masthead and the 80 px line read at 440; contents numbers and gate verdicts are 84 / 38 px.

## Honest weaknesses
- The robot art is the strongest picture on the page and it is generated (local mflux, earlier round), then traced.
  The skill's own rule prefers real or hand-made art; NB3 or a commissioned cel would be the fix (prompt queued).
- The mobile hero reads generic to the scorer: on a phone it becomes red wordmark + caps headline, the common
  poster layout. The robot sits between them, which helps, but the crop is tight.
- The laptop device shot scores 0.90: the dense cover shrinks to mush on a 1024 px CC0 laptop photo.
- The masthead itself scores 0.80 generic in brand7 (the real Newtype masthead scores 0.75 on the same bank).
  The page says so in the gate section.
- Japanese is OCR-checked, not native-checked.

## NB3 device shot (2026-12-11, round 5b)
- device_laptop.jpg is now an NB3 1990s anime-studio desk (blank-cover magazines, pencil mug, fluorescent + lamp), page at 4:3; deck slide 6 re-shot. slop 0.90 -> 0.29; slide 6 0.49 -> 0.10. Phone still CC0. IP FLAG: the traced robot cel (art-robot-cel.svg, from an mflux draft) reads close to Gundam (white/blue/red armour, face mask, head fin); not quick-fixable by recolour, needs new art (N1 prompt in NB3_QUEUE_r5.md or a commissioned cel) before public use.
- Old CC0 shots, slides and slop json backed up in `work/_pre_nb3_backup/`. Scene provenance: `../_nb3/provenance.md`.
