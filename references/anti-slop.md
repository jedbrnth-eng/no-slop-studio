# Anti-slop catalogue

Slop is the median: what every template and every model produces when nobody made a decision. Each item below is a symptom with a fix. Check the directions against this list before making anything, then check the output again afterwards. Don't paste this whole list into a generator prompt, because long ban lists backfire. Use it to judge the work.

## The house default (the slop that looks like taste)

Violet gradients are easy to spot now. The newer default is harder, because it looks considered: a warm
oatmeal or parchment field (#F4F3EE, #F0EEE6, #EFE8D8, #F7F5F0), a clay or terracotta accent (#D97757,
#C15F3C, #CC785C), an editorial serif headline, monospaced micro-caps labels and thin hairline rules. It is
Claude's own brand palette (#F4F3EE and #D97757 per prefetch.io/brands/claude), and models reach for it
whenever a brief says "premium", "editorial" or "tasteful" without saying anything else. Our own first
showcase poster fell into it, and the owner spotted it in one look.

- `slop_signals.py` WARNs `house-default` when a warm oatmeal field covers 35%+ of a frame (0 of 15 human
  calibration images fired). `palette.py` WARNs `house clay` when a seed sits on the clay family.
- The fix is not "use a different beige". Pull the field and the accent out of the subject's own world
  (`palette.py --image <steal ref>`): the enamel of the real object, the paint of the real street, the ink of
  the real print. Write the source ref next to every token in `DIRECTIONS.md`.
- Paper is right when the atlas entry was printed on paper (Constructivist newsprint, Victorian labels,
  varsity felt). Then name the entry and match the actual paper in a ref, not the house cream.
- Serif + mono is a pairing, not a personality. Use it only when a ref shows that pairing doing a job.

## Everywhere

| Slop | Fix |
|---|---|
| No idea, just "clean and modern" | One sentence you can see in the work ("the lyrics are the interface") |
| Violet-to-blue gradients, purple glow, neon on black | Base colour pair + one accent taken from a real object in the brand's world |
| Pure #000 or #fff everywhere | Light and dark ends tinted toward the brand's own hue |
| The "tasteful AI" house look: oatmeal or parchment field, clay or terracotta accent, editorial serif headline, mono micro-caps labels, hairline rules | Field and accent sampled from a Steal ref of the subject's world, each token citing its ref. See "The house default" below |
| Everything centred and symmetric | A named grid; asymmetry with a reason |
| Decorative sparkles, blobs, orbs, floating 3D shapes | Remove them, or replace with a real object or photograph |
| Same weight and size for everything | A real type scale (at least 3 steps, ratio stated); one hero moment |
| Icons from 3 sets at mixed weights | One set, one weight |
| Grey drop shadows | Layered shadows tinted in the background's hue |
| Mismatched corner radii | Concentric radii: inner = outer - padding |
| Stock-photo smiling people, generic "team" shots | Real photos of the real people, product or place, or none |
| Words like "seamless", "elevate", "unlock", "revolutionize" | Plain, specific copy in the brand's voice |

## UI and web

- Hero = big headline + subhead + two pill buttons + a floating mockup → lead with the product's real output or a context-specific scene (a flight tracker gets a sky).
- Card grid of 3 features with emoji icons → show the feature working, with a real screenshot or a short loop.
- Inter at one weight on everything → a deliberate pairing, or one family used with real contrast in weight and size.
- Glassmorphism on everything → one material with a reason.
- Missing empty, loading and error states → design all three.
- Breaks at 360 px → check 360, 390, 768 and 1440 widths.

## Generated images

- Fake lettering, pseudo-logos, warped hands, melted jewellery, extra teeth → regenerate, or crop and composite.
- Plastic skin, airbrushed symmetric faces, the "AI stare" → use real photos of the subject, or ask for film grain, natural skin texture and an off-axis gaze.
- Everything lit from the front with an orange-and-teal grade → name the light source and time of day.
- A heavy bokeh/blur background to hide a weak composition → a real place, with depth you designed on purpose.
- Upscaled output passed off as native → generate at size, or shoot it. `qa_gate.py` flags upscaling.

## Social, reels and motion

- Text on frame 0 that nobody can read in 1 s → one hook line of 5 words or fewer, in designed type, never covering a face.
- Captions in the default font, centred on the face → brand type, placed per shot off faces.
- Random zooms, whooshes and transitions on every cut → a cap on moves per 10 s; each move tied to a beat or a word.
- Borders, watermarks, frames that are mostly text → full-bleed images, platform-safe zones respected.
- Fake UI furniture (pill badges, widget boxes, floating dots) over photography → pure editorial type, or a feature the product really has.

## Identity and logos

- A monogram in a circle, a gradient swoosh, a generic tech wordmark → a mark drawn from the product's real world, tested at 16 px and in one colour.
- A logo made by an image model → sketch with the model if you like, but redraw as vector and test it in one colour.

## Packaging, print and merch

- Mockup-template look (the same tote, mug and box on grey) → photographed or 3D-rendered with real materials and lighting.
- RGB neon that can't print → check the CMYK or Pantone gamut, and specify the stock and the finish.
- Type below 6 pt, or set too close to the trim → respect the bleed (3 mm), the safe zone and minimum sizes.
