# NEWTYPE 1993 MAGAZINE: landing page plan

## Audience
People who run coding agents and grew up on (or collect) 90s anime magazines, plus the wider README reader who
just needs to see, in one screen, that this repo was art-directed. They read at ~880 px on GitHub and ~440 on a
phone.

## The one idea
**Every frame sent back until it's right.** In a 1993 anime studio the animation director corrected every drawing
with a red pencil (akapen, sakkan shūsei). The masthead's red IS that pencil: the "l" of "noslop" is a sharpened
red pencil, and the robot on the cover (the AI agent) carries it like a sword. The page is built as the cover and
contents of that magazine. Tension: a loud, dense 90s cover where every cover line still has a rank.

## Sections and real copy
1. **Cover (hero).** Paper field. The drawn masthead in process red across ~62% of the width, top left. Under it:
   "THE RED PENCIL PICTURES MAGAZINE" (Jost 500, 30 px) and 月刊ノースロップ・スタジオ (Zen Kaku, cobalt).
   The robot cel art cropped hard off the right edge. Cover lines, ranked:
   - kicker, Dela Gothic One 60 px: 全カット**赤ペン**修正！ (red on 赤ペン)
   - headline, Jost 800, 92 px: **"Every frame sent back until it's right."**
   - body, 25 px: "No-Slop Studio is a skill that makes your coding agent work like a small design studio. Real
     references, real type, and a red pencil that sends the work back until it passes."
   - action: red block "Install the skill", link "Read the contents".
2. **Contents (proof).** Title "In this issue" (Jost 800, 88 px), then the six README jobs as a contents page,
   numbered 01-06 in Dela Gothic at 96 px with the title and medium beside each. Line: "Every job comes with
   its brief, refs, crit log and QA report."
3. **How it works.** "The correction pass" as four numbered panels on a cobalt band, each a sentence:
   Refs, Idea, Make, Gate.
4. **The gate.** Paper field with a red pencil rule. Headline: **"Retake until it passes."** The real numbers
   from this mark's QA: icon logo_check PASS (0.90 / 0.96 / 0.97 at 16 / 24 / 32 px); masthead WARN at 16 px,
   "so the icon covers small sizes"; slop_score banner 0.00 distinct, and the honest note: "The masthead scores
   0.80 generic. So does the real 1993 Newtype masthead (0.75). Heavy one-colour mastheads sit there."
5. **Install.** Ink block, two commands.
6. **Footer.** Process-red field, paper masthead, "MIT licence. Japanese copy OCR-checked; a native reader has not
   signed it off yet."

## Type (all OFL)
- Masthead: drawn (construction geometry, traced), not a font.
- **Jost** (Indestructible Type) 500/800: the Futura-like magazine grotesk of the era, for English cover lines.
- **Dela Gothic One** (artakana): ultra-heavy Japanese display for kickers.
- **Zen Kaku Gothic New** (Yoshimichi Ohira): Japanese text and the cobalt sub-masthead.
- Scale: 25 / 30 / 60 / 92 / masthead.

## Palette (brand7/newtype/tokens.json, each sampled from a cited ref there)
| token | hex | job |
|---|---|---|
| process red | #E5231B | masthead, the pencil, the one action, footer field |
| paper | #F5F6F3 | page field (cool magazine stock, not cream) |
| ink | #18161A | all text, install block |
| cobalt | #1F4FA3 | Japanese sub-masthead and the "correction pass" band (robot armour) |
| gold | #C9A34A | numbers on cobalt only (the badge gold) |
Badge purple is left out on the web page: purple is the AI-default trap and the page doesn't need it.

## Imagery
- `brand7/newtype/banner/art-robot-cel.svg`: an original diving-helmet robot holding a red pencil. **Provenance:**
  drafted by local mflux z-image-turbo in the brand7 round (before the owner's no-local-model rule), posterized and
  traced to vector there. Reused as is; nothing was generated in this round.
- The existing brand7 banner and presentation in the deck.
- Device shots on CC0 laptop and phone photos.
- NB3 prompt for a hand-painted cel replacement is queued in `../NB3_QUEUE_r5.md`.

## Motion notes
- One move: on load the pencil "l" in the masthead slides down 12 px into place, like a pencil set on the desk
  (200 ms, ease-out). Reduced motion: none.

## Why it fits
The skill's job is the correction pass. The akapen is the most specific real-world picture of that job, and the
90s cover gives the page density and hierarchy at the same time.

## What would make it slop
- Generic "anime aesthetic": pastel gradients, sparkles, katakana as decoration with no meaning, a fake
  Gundam. Four drafts were rejected in brand7 for exactly that trade dress.
- Japanese strings nobody can read or check (every string here is OCR round-tripped; native check pending).
- Cover lines all at one weight: a cover works because the lines are ranked.
