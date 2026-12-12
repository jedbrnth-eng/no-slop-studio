# Presentation: range first, logofolio, readable at size, landing and deck

How brand and logo work gets shown to the owner. These rules come from a real round of owner reactions: what they
picked, what they called slop, and why. Each rule says why it exists and what it costs, so you can tell when to bend
it. Pair with `human-craft.md` (why folios read as human) and `critique.md` (the scores).

## 1. Range first, then refine

**Rule.** For a logo or brand job, the first thing the owner sees is range: 8-12 distinct style worlds, each one
committed fully, shown on one consistent card template. Only after the owner picks do you refine one world into
2-3 variants.

**Why.** In practice the owner picked from range, not from variants of one idea. Three colourways of one mark give
them nothing to react to; twelve different worlds (a woodcut seal, a Swiss grid wordmark, a neon sign script, a
risograph mascot, a brutalist stencil, a 70s supergraphic...) let them point and say "that one". Range also guards
against the agent's own median: the first idea is usually the house default.

**What "distinct" means.** Two worlds are the same world if they share the primitive, the type genre and the
palette family. Change at least two of the three. Each world gets one line: its name, the move it makes and the
real ref family it comes from (`aesthetics-atlas.md`). Commit fully: a half-hearted brutalist card reads worse than
a confident one the owner dislikes, because they can't tell whether they dislike the world or the execution.

**The template.** Same card size, same ground or a ground the world needs, mark at the same scale, caption in the
same corner (§2). The template is what makes twelve worlds read as one practice and makes them comparable.

**The trade-off.** Range costs time and image quota up front, and twelve weak cards are worse than four strong ones.
On an S job or a brand with a live system, skip range and work inside the system. If quota is tight, make the range
as vector marks on blank cards first and spend generated scenes only on the 2-3 the owner shortlists. Present range
as "pick a world", not as finished options: the 2-3 strong options rule (SKILL.md step 10) applies to the refined round.

## 2. Logofolio presentation recipe

What the owner liked in real Behance logofolios: restraint. A small mark on a plain card, legible captions, the same
template every slide, a real application photo below. Detail and sources: `human-craft.md` §1 and §6.

**Card template (one per folio).**
- Canvas: one ratio per folio. 1600x1200 or 2800x2200 for mark plus application; 3840x2160 for mark alone.
- Ground: one plain ground (near-black, warm paper or white); a second only for a reversed pair.
- Mark: optical centre of the top area, **22-33% of the card width** for a wordmark, 12-18% for a symbol alone.
  Why: lots of field is what reads as confident; a mark filling the card reads as a mockup pack.
- Captions in **fixed corners**, the same text form on every card (`03 / 12 · Name · Industry · Year`). Legible:
  at least 18 px at the 1280-wide display (§3), grey at 45-60% contrast, never microscopic.
- One application photo per card, below the mark or as the lower half (the mark plus proof module in
  `human-craft.md` §6).

**The application photo.** Made as a blank generated scene plus the composited real vector (`brand-craft.md` §5
step 8):
1. Prompt the user's generator (`generators.md` §0) for the scene with no text and no logo: "a blank enamel sign on
   a tiled wall, overcast morning light", "a plain kraft coffee cup on a steel counter, low window light". Name a
   different light for each card (overcast, tungsten night, hard noon, window side light, neon spill). Why: identical
   glossy light across every mockup is the clearest tell that a folio was batch-generated.
2. Composite the real SVG mark onto the surface: match perspective (a corner-pin transform), take the surface's
   light (multiply or overlay on paper and fabric, a slight inner shadow on embossed card, an emissive glow only for
   a real light source), and check edges at a 100% crop.
3. Show the brand in use, not the logo as a sculpture. The owner rejected literal "photograph the object" renders
   (the mark extruded into chrome, floating on a plinth) as slop.
4. Disclose generated scenes in the credits line.

**The trade-off.** A composite never looks as fused as a real photo; a real photo of a real application always
wins when you have one (`mockup.py` ladder). And a generated scene is cheaper than a shoot but must not depict a
real place, product or person as if it were real.

## 3. Readable at display size

**Rule.** Every banner, slide, card and landing section is checked at **880 px and 440 px wide** (the sizes it is
actually seen at: a GitHub README column, a chat preview, a phone feed). Minimums, scaled to a 1280-wide canvas:

| Element | Minimum at 1280 wide | Reads at 440 wide as |
|---|---|---|
| Headline | 64 px | ~22 px |
| Secondary line | 26 px | ~9 px (the floor) |
| Captions, labels | 18 px | ~6 px: if it must be read at 440, make it 26 |

Scale the numbers with the canvas (x1.5 on 1920, x0.75 on 960). Check it by downscaling the render to 880 and 440 wide (Pillow, or a browser window at that width) and reading it
yourself at 100% zoom; `qa_gate.py --display` covers resolution, not legibility.

**Why.** The owner's verdict on a round of banners was that the type was too small. Spec tables, footers and tiny
labels read as "credibility wallpaper" (`anti-slop.md`) and vanish at the size people really see them.

**The trade-off.** Big type eats room, so cut copy rather than shrink it. If a detail must stay small (a legal line,
a credit), accept that it is not read at 440 and keep it out of the message.

**Confident composition checks** (run with the size check):
- One dominant element, at least 3x the area or size of the next. Two equal elements are a parking lot.
- Big scale contrast: headline to body at least 3:1.
- A reading order you can name: primary, secondary, detail.
- Squint test at 440: the dominant element and the headline still separate from the ground.
- Nothing hedged: no drop shadow to rescue contrast, no third font, no "just in case" badge.

The trade-off: confidence is a bet. A dominant element that is the wrong one fails loudly; that is why range (§1)
comes before it.

## 4. Landing page and deck, one per style world

When a style world is chosen (or to show 2-3 shortlisted worlds properly), make each a landing page and a short deck.

**Landing page.**
1. Plan the sections with real copy first, in a markdown list: hero (one line plus one action), the problem, how it
   works (3 steps), proof (a real number or quote you can source, or none), the product shot, the call to action,
   footer. No lorem ipsum: placeholder copy hides layout problems.
2. Build it in HTML/CSS with real OFL fonts (`type-library.md`, licences in the folder) and the brand tokens.
3. Render at desktop 1440 wide and mobile 390 wide with one headless Chromium (Playwright), full-page screenshots.
   Check §3 at both, and `qa_gate.py --ui` on the screenshots.
4. Device shot: a generated blank device scene (a laptop or phone on a real surface, screen dark or blank), with the
   real screenshot composited onto the screen (corner-pin, slight glass reflection, matching light). Never let the
   generator draw the UI.

**Deck (8 slides, same template every slide).**
1. Cover: the mark on the ground, one line.
2. The idea in one sentence, big.
3. The mark at size with construction, only if there is a real build.
4. Colour and type: swatches with names and the named faces.
5. Application photo 1 (near: card, cup, app icon).
6. Application photo 2 (far: sign, vehicle, street).
7. The landing page device shot.
8. The system on one page, credits (roles, tools, AI use) and a contact line.

Slides are 1600x900 or 1920x1080; headline sizes follow §3. Render to PNG and view the eight as one contact sheet
(`studio.py sheet`): if a slide breaks the template, fix it.

**The trade-off.** A page and a deck per world is a lot of output; on S jobs do it for the chosen world only.

## 5. Product shots: the pack is the hero

The owner kept the old MOONSLOPE hero (pouch on a dark slate slab, near-black green void, a few red cherries) over a
warmer Blender redo (limewash wall, leaf shadows, teak shelf), even though the model judge preferred the redo. Why:
the leaf shadows fell across the printed art and muddied it, the pale background drained the pack's acid-lime
contrast, and the straight-on shelf read as CG.

- Keep shadows, props and reflections off the printed art. Light the pack evenly; put drama in the background.
- Choose a background that is low-key or tonally from the pack's own palette, so the design pops.
- "Warmer and more lifestyle" is not automatically better. Test both against the existing shot at 390 px wide.
- A redo has to beat the current image in the owner's eye, not only the judge's. If it doesn't, keep the original
  and say so.

The trade-off: a dark studio shot has less sense of place. Show the place in a supporting image instead.

**Change only what the owner pointed at.** "Make this better" about one image usually means one part of it. On
MOONSLOPE the owner meant the bag's print design; the redo changed the scene, light and props instead and lost
what he liked. Before a redo, name the part you will change and the parts you will keep, in one line, and ask if
it is unclear. Keep everything else pixel-identical where you can (same scene, camera and light), so the
comparison shows only the change. Cost: one line of scoping; skipping it can waste a whole render cycle.

**Tidy is not automatically better.** The owner kept the original MOONSLOPE bag design (contour map over the whole
pouch, small wordmark) over a redesign the model judge scored higher and marked shippable (calm sky, big
wordmark, clean hierarchy). The original had raw energy and a single bold texture; the redesign was cleaner but
safer and closer to category convention (moon over mountains). When a redesign fixes "busy" and "hierarchy", check
it hasn't also removed the thing that made people look. Keep the bold move and fix the specific flaw (e.g. enlarge
the wordmark inside the existing map) before rebuilding the layout. Judges reward tidiness; owners reward character.

## 6. Machine load while making all this

Rendering many pages, screenshots and generations on one laptop can freeze it. The rule and its why live in
`studio-scale.md` ("Machine load"): one local GPU job at a time, one headless browser at a time, a load brake, and
push after each milestone.
