# Anti-slop catalogue

Slop is the median: what every template and every model produces when nobody made a decision. Each item below is a symptom with a fix. Check the directions against this list before making anything, then check the output again afterwards. Don't paste this whole list into a generator prompt, because long ban lists backfire. Use it to judge the work.

## Everywhere

| Slop | Fix |
|---|---|
| No idea, just "clean and modern" | One sentence you can see in the work ("the lyrics are the interface") |
| Violet-to-blue gradients, purple glow, neon on black | Base colour pair + one accent taken from a real object in the brand's world |
| Pure #000 or #fff everywhere | Tinted near-black and paper white |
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
