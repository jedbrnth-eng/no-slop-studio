# brand9 / tag (2026-12-11)

| file | what |
|---|---|
| `PLAN.md` | landing plan with copy, type, palette (sampled from the night pole photo), imagery, motion, slop risks |
| `landing/index.html` + fonts | the page |
| `landing/desktop_1440_full.png`, `landing/mobile_390_hero.png` | 1440 full page; 390x844 hero at 2x |
| `deck/deck.html` -> `deck/out/deck.pdf` + `slide_01..08.jpg` | cover, idea, logo, palette+type, banner, landing (desktop + phone), applications, close |
| `deck/assets/banner-1280x640.png`, `banner-2560x1280.png` | new photo banner: the line on the dark street, the slap on the pole |
| `deck/assets/device_phone.jpg` | mobile hero warped into the NB3 phone-in-hand photo, rounded screen mask (corners measured on a grid) |
| `README_SNIPPET.md`, `qa/` | README block; qa_gate, slop_score.json, views at 880/440 |

## Images: NB3 vs fallback
- `raw/tag_phone_shutter.jpg`: **NB3**, this session (prompt in `../NB3_QUEUE.md`).
- `raw/pole_comp.jpg`, `raw/pole_close_comp.jpg`: **reused** brand6/brand5 composites (NB3 scenes + the real vector).
- Sticker tiles: reused composites plus the brand7 tarot card.
- Mark: `brand5/setA/masters/2_tag.svg`, recoloured only.

## QA
- qa_gate: banner PASS; landing and deck WARN only (typeset text, "upscale" on flat graphics, palette swatches as a
  card grid). No FAIL.
- slop_score (one run): banner 0.00 distinct, desktop hero 0.12 distinct, slides 0.01-0.08, mobile hero 0.40
  borderline (median-ness 74%), **phone composite 0.76 generic**.

## Honest weaknesses
- The hand-holding-a-phone shot is the stock mockup pose, and slop_score calls it generic. On slide 6 it is cropped
  next to a flat desktop screenshot, which helps a little. A real photo of a phone on a real street would beat it.
- The tag still fails OCR ("net"/"nei" in brand5) and has ~0.5 px hairs at 32 px: it needs a fat small-size cut.
- A generated tag has no writer behind it; a writer would clock that.
- The gate block trims the long tails of the real status lines; the PASS/FAIL values are real.
