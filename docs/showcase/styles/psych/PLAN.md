# LIQUID 60s PSYCHEDELIC: landing page plan

## Audience
Developers and designers who run coding agents and are bored of polite grey SaaS pages. The README reader at
~880 px who needs one second to see that this repo has taste, and a reason to scroll.

## The one idea
**Loud is fine. Unreadable isn't.** The mark is NOSLOP warped until six letters fill a circle with no air left,
the way Wes Wilson drew the 1966 Fillmore posters. The page takes his rule, fill the frame, and pairs it with the
skill's rule: it still has to pass the gate. Our own gate failed this mark on OCR, so the page never shows it
alone. The name is always set in plain type next to it, and the page says why. Tension: the loudest style in
the set, governed by the strictest checklist.

## Sections and real copy
1. **Hero.** Fillmore-orange field. The mark in violet, 640 px across, on the left; on the right in Bowlby One,
   violet, 112 px: **"Loud is fine. Unreadable isn't."** Body (26 px): "No-Slop Studio is a skill that makes your
   coding agent work like a small design studio. It can go as loud as a 1966 gig poster. It still has to pass
   the gate." Action: violet block "Install the skill"; link "Why the logo needs a caption".
2. **Proof.** Full-bleed photo: the mark wheatpasted on a Haight telephone pole at golden hour
   (`brand5/setB/cards/3_psych.photo.jpg`). Caption: "The mark, pasted where it came from."
3. **The bill.** Violet field, orange type, set like a concert bill that fills its block: the six README jobs as
   the line-up, "SAMCHAN · HOTLINE · OO NOI MOTO · MOONSLOPE · SAOFON · SOUR SOI", each with its "with" line
   ("a launch poster", "a delivery app"...). Under it: "Six jobs, start to finish. Each folder has the brief, the
   refs, the crit log and the QA report."
4. **How it works.** Four lines in Bowlby at 72 px with plain text after each:
   Refs: "Real, licensed references, each with the lesson it teaches."
   Idea: "One sentence you can see in the work."
   Make: "Real type, real light, the real vector master."
   Gate: "Scripts and a scored crit. Then a second opinion from another model."
5. **The gate.** Orange field. Headline: **"The gate said no."** The honest story with the real numbers:
   "Tesseract read this mark as '(CO', 'Gi' and 'gh)'. logo_check failed it at 16 px. So it never goes out
   alone: the name is set in real type beside it, every time." The mark at 16, 32 and 64 px shown next to the
   word noslop in Instrument Sans.
6. **Install.** Violet block with the two commands in orange.
7. **Footer.** Redwood-brown field, "MIT licence. The mark was drawn by an image model, traced to a vector,
   and checked by the skill it advertises."

## Type (all OFL)
- Display: **Bowlby One** (Vernon Adams, OFL): a fat 60s poster grotesque that sits under the hand lettering
  without competing with it. 72-112 px.
- Text: **Instrument Sans** 400/600 (OFL), 24-26 px. Plain, so the only liquid thing is the mark.
- No warped headline type: the warp belongs to the mark only.

## Palette
| token | hex | job | source |
|---|---|---|---|
| Fillmore orange | #EC6B2A | hero and gate fields | brand5/setB card #F2661A, saturation eased 0.89 → 0.82 so it reads as ink, not neon |
| plum ink | #4A1048 | the mark, display type, the bill field | brand5/setB card violet #3D156E, turned toward red-violet printing ink (hue 267° → 303°) |
| poster sun | #FBA647 | the one highlight: button text, rules on violet | poster.jpg, paper in golden-hour light |
| redwood | #402F19 | footer and photo surround | poster.jpg, pole in shadow |
Orange and plum still vibrate (Wilson's trick). Kept to two fields; no third loud colour. The first build used the
card's #3B1470 and qa_gate flagged it as AI-default violet on every frame (hue 245-295°), plus 74% neon orange. That
violet is exactly the look the owner bans, so the ink moved to plum and the orange eased off; both WARNs cleared.

## Imagery
- `brand5/setB/cards/3_psych.photo.jpg` (pole, NB3 round 5 scene, mark composited) and
  `brand6/setB/banners/b3_gigwall.png` (gig wall, NB3 round 6 scene).
- Device shots on CC0 laptop and phone photos.
- NB3 prompts for a new hero photo are in `../NB3_QUEUE_r5.md` (not run).

## Motion notes
- None on scroll. The mark turns slowly once on hover (a full turn, 6 s, linear), like a record label: a nod to
  the poster and the room it hung in. Reduced motion: off.

## Why it fits
The skill claims it can go anywhere stylistically and still ship something checked. The loudest, least legible
genre is the hardest test, and the page turns its own failed OCR check into the proof.

## What would make it slop
- Rainbow gradients, "trippy" swirl backgrounds, warped headline type everywhere, tie-dye.
- Psychedelic as a filter (hue-rotate, chromatic aberration, glow).
- Hiding the OCR fail, or using the mark alone at small sizes.
