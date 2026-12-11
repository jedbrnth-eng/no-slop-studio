# brand9 / groovy (2026-12-11)

| file | what |
|---|---|
| `PLAN.md` | landing plan: audience, idea, sections with copy, type, palette with jobs, imagery, motion, slop risks |
| `landing/index.html` | the page (HTML/CSS, OFL fonts beside it, no JS) |
| `landing/desktop_1440_full.png` | 1440 full page, 4465 px tall |
| `landing/mobile_390_hero.png` | 390x844 hero at 2x |
| `deck/deck.html` -> `deck/out/deck.pdf`, `slide_01..08.jpg` | 1920x1080: cover, idea, logo, palette+type, banner, landing (laptop + phone), applications, close |
| `deck/assets/device_laptop.jpg` | desktop hero warped into the NB3 laptop photo (`_pplib/device.py`, numpy/PIL) |
| `README_SNIPPET.md` | the README block |
| `qa/` | qa_gate (landing, deck), slop_score.json, hero and slides at 880/440 |

## Images: NB3 vs fallback
- `raw/groovy_laptop_teak.jpg`: **NB3** (this session, Gemini.app, prompt in `../NB3_QUEUE.md`). Screen composite is ours.
- `raw/sleeve_wall_comp.jpg`: **reused** brand8 composite (NB3 scene from brand6 + the real vector master).
- `raw/vinyl_sideboard_comp.jpg`: **reused** brand5 composite (NB3 scene + vector).
- Proof tiles: reused brand5 composites and the brand7 tarot card (made this session).
- Mark: `brand5/setA/masters/5_groovy.svg`, recoloured only. Not regenerated.

## QA
- qa_gate: landing WARN (typeset text found; desktop "upscale ~1.3x" on a 95% flat page), deck 8x WARN (text; palette
  slide "card-grid" = the four swatches). No FAIL.
- slop_score (one run): hero 0.04, mobile 0.43 borderline (median-ness 74%: big photo over big serif headline is
  a common phone layout), slides 0.01-0.32, laptop composite 0.29 distinct.
- Looked at: hero at 1440/880, mobile at 390, full page at 720, every slide at 960, slides 1 and 6 at 880/440.

## Honest weaknesses
- The gate block trims the long tails of the real status lines (e.g. "(5 counted), 4 families" and the FAIL hint).
  The PASS/FAIL values are real, from `studio.py status brand7/tarot`.
- The phone on slide 6 is a flat screenshot in a drawn bezel, not a photographed phone.
- The NB3 laptop photo is a wide-angle generated scene; the keyboard is plausible but not inspected key by key.
- Fraunces Soft is close to the Cooper Black family that retro templates overuse; the brown field and photo carry it.
- Mobile hero scored borderline on slop_score.
