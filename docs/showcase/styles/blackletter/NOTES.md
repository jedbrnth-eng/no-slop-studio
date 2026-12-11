# brand9 / blackletter (2026-12-11)

| file | what |
|---|---|
| `PLAN.md` | landing plan with copy, type, palette (each token sampled from a shop scene), imagery, motion, slop risks |
| `landing/index.html` + fonts | the page |
| `landing/desktop_1440_full.png`, `landing/mobile_390_hero.png` | 1440 full page; 390x844 hero at 2x |
| `deck/deck.html` -> `deck/out/deck.pdf` + `slide_01..08.jpg` | cover, idea, logo, palette+type, banner, landing (laptop + phone), applications, close |
| `deck/assets/banner-1280x640.png`, `banner-2560x1280.png` | new type banner (HTML, Chromium): "Wear the rule." + the mark |
| `deck/assets/device_laptop.jpg` | desktop hero warped into the NB3 flash laptop photo (corners measured on a 50 px grid) |
| `README_SNIPPET.md`, `qa/` | README block; qa_gate, slop_score.json, views at 880/440 |

## Images: NB3 vs fallback
- `raw/blackletter_laptop_flash.jpg`: **NB3**, this session (prompt in `../NB3_QUEUE.md`).
- `raw/rack_comp.jpg` (hero): **reused** brand6 composite (NB3 scene + the real vector, print follows the folds).
- `raw/hoodie_wall_comp.jpg`, `raw/folio_card.jpg`: **reused** brand5.
- `raw/pole_comp.jpg` (lookbook): **reused** brand6 tag composite. It is the tag mark, not blackletter; captioned as such.
- Mark: `brand5/setA/masters/3_blackletter.svg`, recoloured only.

## QA
- qa_gate: no FAIL. Landing WARN (typeset text; "upscale" on flat UI), deck WARN (text; palette swatches read as a
  card grid; slide 5 JPEG block grid 1.69x), banner WARN (filename `@`, fixed by copies named banner-WxH.png).
- slop_score (one run): desktop hero 0.52 borderline, mobile hero 0.46 generic (median-ness 70%), banner 0.46
  generic (vote 80%), slides 0.01-0.40, laptop composite 0.43 distinct.

## Honest weaknesses
- The type banner reads generic to CLIP, and I agree it is plain: black field, grotesk line, white mark. The photo
  banner from brand6 (A3) is stronger, but it still has the small captions the owner disliked.
- Mobile hero is the common "big headline, then photo" phone layout.
- Blackletter on a black hoodie is still the genre's median move (noted in brand5 too).
- The gate block trims the long tails of the real status lines; the PASS/FAIL values are real.
