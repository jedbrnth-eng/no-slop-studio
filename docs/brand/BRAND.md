# No-Slop Studio: brand

![No-Slop Studio banner: a deadpan hooded fool in a periwinkle robe pours a bowl of slop out of a red tarot frame, palm up to refuse it, next to a mustard title box reading XXII NO SLOP and the lines Upright: taste. Reversed: slop.](banner.png)

## The idea

**The card that isn't in the deck.** The major arcana stop at XXI. No-Slop Studio is XXII: a deadpan fool holds the
bowl of slop at arm's length, palm up to refuse it, and pours it out of the card.

- **Tension:** a 500-year-old hand-cut, hand-inked picture language selling an AI tool, with the fool (the one
  character allowed to tell the king his food is bad) as the brand.
- **World:** the owner's screen-printed tarot (look-only reference, credited, not in this repo) crossed with
  Brant's *Ship of Fools* woodcuts (Dürer, Schäufelein; CC0 museum scans).
- **Signature:** the slop leaving the card. The drips cross the red frame and the card edge. In the banner the whole
  field is the red frame and the fool is cut off by the bottom edge.
- **Line:** "Upright: taste. Reversed: slop."
- **Mirror test:** the reference's fool juggles skulls in delight; ours refuses with a flat palm, deadpan.
- **Rut it avoids:** mystical tarot (gold foil, moons, purple galaxy, glow). This is the satirical woodcut kind.

## How it was made

1. **Figure:** generated as a linocut-style drawing with Nano Banana 3 (the Gemini app, on a consumer subscription). Earlier
   local drafts were thrown away (their faces came out as skulls).
2. **Plates:** posterised to five spot inks sampled for the job (below). The hood was moved from the red plate to
   the periwinkle plate so the fool reads as one colour against the red frame.
3. **Layout and type:** frame, title box and words laid out in code. Words are Young Serif (OFL), shaped in headless
   Chromium and printed on the key-ink plate so they get the same ink texture as the drawing.
4. **Print:** each ink re-printed with a fixed per-ink offset (misregistration) and a real CC0 paper scan
   (ambientCG Paper005) driving ink starvation. No filters, no noise generators.
5. **Vectors:** each plate traced (`vectorize.py --engine builtin --smooth`). Traced, not redrawn on a grid.

## Palette

| Ink | Hex | Share on the card |
|---|---|---|
| Frame red | `#F4383A` | ~22% |
| Robe periwinkle | `#8596DE` | ~15% |
| Title mustard | `#F4D46D` | ~5% (title box and sparkles only) |
| Key ink | `#2D2B2C` | ~13% |
| Bone paper | `#F0EADC` | ~45% |

The five inks were sampled from the owner's reference print at his request. The skill normally forbids sampling
tokens from a look-only ref; here it was a written decision (colours are not copyrightable, and the ref is credited).

## Files

| File | Use |
|---|---|
| `banner.png`, `banner@2x.png` | README / social banner, 1280 × 640 and 2560 × 1280 (256-colour PNG, visually lossless) |
| `mark.svg` | master colour card: four ink layers on bone, 1700 × 2040 |
| `mark-one-colour.svg` | key-ink plate only (figure, frame keyline, title box, words) |
| `icon.svg`, `icon-1024.png`, `icon-512.png`, `icon-128.png` | the fool's hooded head, one colour, face knocked out, transparent ground |
| `icon-small.svg`, `favicon-32.png`, `favicon-16.png` | small-size cut: bold features, no ear hatching. Use only at 16-32 px |
| `card.jpg` | the printed card at 1200 px |
| `presentation.jpg` | folio: card, banner, one colour, icon 512 to 16, inks |
| `CRIT.md`, `CREDITS.md`, `provenance.json` | crit log, credits, hashes and how each file was made |
| `alt-collage/` | the runner-up identity (eye-bead collage), with its own credits |
| `build_brand.py` | re-copies and compresses these files from the work dir |
| `archive/snap-gauge/` | the previous identity (snap gauge), kept with its board, crit and studies |

## Status, honestly

- **Outside crit: not shippable yet.** Round 3 in `CRIT.md` is a cold external crit (Gemini 4 Neon via agy):
  concept 4, scroll-stop 4, hierarchy/type/colour/originality/fit/reach 3, space 2, craft 2. The banner seam it found
  is fixed; card centring, one alignment axis on the banner, the missing product hook and the small icon are open.
- **House-default warning on the card.** The image gate flags the card at 58% bone paper field, the cream-paper look
  models fall back on. Here the bone is the reference print's own paper, sampled, but the warning stands. The banner
  avoids it by being the red frame (banner 1x gate PASS).
- The fool is a generated drawing that was traced, not drawn by a person. Up close the line is a model's linocut
  imitation with our print texture on top.
- The XXII between the ears is small (118 px on a 2040 px card).
- The icon fails `min_stroke_32` at full detail (0.5 px face lines), hence the small cut; the small cut looks crude
  above 32 px. As a lockup the card is not meant to go below ~200 px.
- slop_score (run once): banner 0.00 (distinct), presentation 0.13, card 0.75 (unclear), icon-512 0.59 (generic).
