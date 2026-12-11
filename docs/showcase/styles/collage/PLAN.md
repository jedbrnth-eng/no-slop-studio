# COLLAGE / EYE BEAD: landing page plan

## Audience
Designers and developers who run coding agents and have seen a hundred AI "zine collage" posters: sacred
geometry, statues with glitter, a glowing third eye. README readers at ~880 px, phones at ~440.

## The one idea
**The eye that wards off slop.** The o in "no" is a glass eye bead (a nazar), drawn from three Met beads. The
page is a museum back room, not a shrine: every scrap is a CC0 object with its accession number, every label is
typed, and the AI vocabulary ("delve", "tapestry", "seamless") is typed out and struck through. Tension: this is
the collage style AI imitates most, built with zero generated pixels.

## Sections and real copy
1. **Hero.** Bead-teal field. The eye-bead emblem, 560 px, is the one dominant element, right of centre, with one
   marble head cut-out cropped hard off the right edge behind it and two real glass beads at its feet. Left, on
   torn cream label strips, Courier Prime Bold 100 px: **"Wards off / the average."** Under it, a row of small
   typed strips, struck through in navy: delve · tapestry · seamless · elevate · unlock. Body (Archivo, 25 px):
   "No-Slop Studio is a skill that makes your coding agent work like a small design studio. Real references with
   their licences, real type, and a gate it has to pass before it shows you anything." Actions: navy block
   "Install the skill"; link "See the drawer".
2. **Proof: the drawer.** Navy field. The six README jobs as typed accession cards (No. 01-06, name, medium),
   pinned in a loose grid, each card a slightly different rotation. Line: "Each folder holds the brief, the
   refs, the crit log and the QA report."
3. **How it works.** Four typed index cards on teal: Refs, Idea, Make, Gate, one plain sentence each.
4. **The gate: struck from the record.** Cream paper scrap across the full width. Headline: **"Struck from the
   record."** The real numbers from this mark's QA, including the bad ones: emblem logo_check PASS (0.80 / 0.91
   at 16 / 32 px); banner slop_score 0.02; lockup slop_score 0.86 generic; outside crit "concept 4, everything
   else 2-3: not shippable by our own rule yet." Line: "We publish the scores that don't flatter us. That's the
   point of a gate."
5. **Install.** Ink block, two commands, typed.
6. **Footer.** Navy field, the cream reversed emblem, "MIT licence. Every scrap on this page is CC0 museum open
   access: The Met, Cleveland Museum of Art. Accession numbers in the credits."

## Type
- **Courier Prime** (Alan Dague-Greene, OFL): every typed label and the hero line, set on torn strips. 100 px hero.
- **Special Elite** (Astigmatic, Apache-2.0): the struck slop vocabulary only (a worn typewriter).
- **Archivo** (OFL) 400/700: body copy and section heads, so long text stays easy to read.
- No serif. The wordmark itself is Archivo re-cut with a scissor pass (brand7), not a font.

## Palette (brand7/collage/DIRECTIONS.md, each sampled from a cited Met bead or marble ref)
| token | hex | job |
|---|---|---|
| bead teal | #17677D | page field (ref 01, turquoise body in shadow) |
| navy | #0B2662 | the eye, the action block, the drawer field; the only dark disc (ref 01 cobalt ring) |
| foam | #90ABB2 | secondary text on navy, quiet rules (ref 01 highlight) |
| ochre-cream | #D0C288 | the one warm accent: tape and the eye ring (ref 02) |
| marble | #F1E7D5 | paper strips and scraps only, never a field (ref 06 lit marble) |
| ink | #262E41 | text on paper (ref 01 darkest glass) |

## Imagery
- CC0 cut-outs from brand7 `make/cut/` (rembg, local, already made): glass eye beads (Met, refs 01-03), the
  votive eye relief (ref 12), one marble head (ref 15, CMA head of a kore), the marble hand with a scroll (ref 38).
- The brand7 collage banner and presentation in the deck.
- Torn paper edges are CSS clip-paths generated from a seeded jitter; shadows are navy-tinted, not grey.
- Device shots on CC0 laptop and phone photos.
- No NB3 needed for the hero (it's all real objects). An NB3 prompt for a real-photo flat lay of printed scraps is
  queued in `../NB3_QUEUE_r5.md`.

## Motion notes
- None on scroll. On hover a card lifts 4 px and straightens its rotation (150 ms), like picking a card out of the
  drawer. Reduced motion: no lift.

## Why it fits
The skill's first rule is "nothing starts on a blank page": real, licensed references. A collage made only of
credited museum objects is that rule as a picture, and the struck vocabulary is the anti-slop list as a picture.

## What would make it slop
- Deities, chakras, a glowing third eye, gold glitter, holographic foil: the sacred-mystic AI collage.
- Three classical heads in a row (the stock zine swap; the brand7 crit flagged it). One head, cropped hard.
- Fake torn edges as a PNG overlay on everything, or a "grunge" filter.
- Hiding the lockup's generic score.
