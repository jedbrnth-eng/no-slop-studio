# Anti-slop catalogue

Slop is the median: what every template and every model produces when nobody made a decision. Each item below is a
symptom with a fix, plus the "pro tells" that show a person decided. Check the directions against this list before
making anything, then check the output again afterwards. Don't paste this whole list into a generator prompt,
because long ban lists backfire. Use it to judge the work.

No single tell makes a piece slop; they come in packs. A 2026 scan of 509 websites found sites scored as "pure slop"
had a median of 12 tells and handmade ones a median of 2 (antiwebslop.com). So count tells, and fix the cause, not
each symptom.

## Diagnose, then treat

Score first, fix second. Auditing and fixing in one pass fails: the model's prior wins and you recolour a layout
problem or polish type on a composition problem (claude-design's slop diagnostic).

1. List every tell you see in the rendered work, with where it is. Count them.
2. Sort them by the kind of repair they need:
   - **Composition** (centred stack, wrong surface for the job, identical card grid, no dominant element): re-layout.
     Don't recolour.
   - **Palette and type** (house default, violet ramp, default face): recolour or re-type.
   - **Decoration** (glow, blobs, icon tiles, accent rails, eyebrows, badges): remove, and let scale, weight and
     space carry the hierarchy.
3. Fix composition first; the others are often symptoms of it. Re-count after. Don't call it done while a
   composition tell is still there.

**The removal test** (from MengTo/Skills, `audit-ai-design-slop`), for every element you doubt: name it, say what job
it does (information, state, action, hierarchy, brand), then picture the screen without it. If nothing is lost,
delete it and put nothing in its place. If something is lost, make the smallest fix inside the existing system. Why:
the usual reaction to a slop tell is to swap one decoration for another, which leaves the count where it was.

**How much to change** (unslop): many tells across colour, type and layout means a full rethink from
`art-direction.md`. A few tells on a mostly designed piece means polish: fix only what the list found and keep the
existing brand. No tells: say so, suggest at most three small refinements, and stop. Never change a good piece just
to make it different.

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
- The other calibration looks to watch for (Anthropic's frontend-design skill; impeccable): near-black with one
  acid-green or vermilion accent and glowing edges; broadsheet hairlines with italic display serif and tracked mono
  labels; flat saturated ink with black boxes, hard offset shadows and heavy condensed caps. Each is fine when a
  brief asks for it. Landing in one when the brief left the axis free means the first-palette-spent test failed
  (`art-direction.md`).

## Everywhere

| Slop | Fix |
|---|---|
| No idea, just "clean and modern" | One sentence you can see in the work (`art-direction.md`) |
| Violet-to-blue gradients, purple glow, neon on black | Base colour pair + one accent taken from a real object in the brand's world |
| Pure #000 or #fff everywhere | Light and dark ends tinted toward the brand's own hue |
| The "tasteful AI" house look: oatmeal or parchment field, clay or terracotta accent, editorial serif headline, mono micro-caps labels, hairline rules | Field and accent sampled from a Steal ref of the subject's world, each token citing its ref. See "The house default" above |
| Everything centred and symmetric | A named grid; asymmetry with a reason |
| Decorative sparkles, blobs, orbs, floating 3D shapes | Remove them, or replace with a real object or photograph |
| Same weight and size for everything | A real type scale (at least 3 steps, ratio stated); one hero moment |
| Icons from 3 sets at mixed weights | One set, one weight |
| Grey drop shadows | Layered shadows tinted in the background's hue |
| Mismatched corner radii | Concentric radii: inner = outer - padding |
| Stock-photo smiling people, generic "team" shots | Real photos of the real people, product or place, or none |
| Words like "seamless", "elevate", "unlock", "revolutionize" | Plain, specific copy in the brand's voice |
| The swap test passes (a competitor's name fits) | Rewrite with a noun only this subject has |

---

The sections below are per discipline. Each has **slop tells** (with the fix) and **pro tells**: things a working
designer does that the median doesn't. A pro tell you can't point to in the work is a gap to fill before the crit.

## UI and web

What the data says weighs most: the default typeface (Inter, Geist or system, alone) on 57% of 509 scanned sites
and 15% of all slop points; uppercase labels above every heading on 56% of the worst sites and 2% of the best;
identical card grids 54% vs 5%; icons in coloured squares 44% vs 1%; glow on boxes 43% vs 2%; a "New" pill above
the heading 41% vs 0%; the template hero (pill, heading, subhead, two buttons, centred) 41% vs 1%. The purple
gradient is now only on 9% of sites: models moved to neutral grey with one accent (antiwebslop.com, Nov 2026).

| Slop tell | Fix |
|---|---|
| Hero = pill + big headline + subhead + two pill buttons + floating mockup | Lead with the product's real output or a scene from its world (a flight tracker gets a sky) |
| Tracked caps eyebrow above every heading | Delete; the heading carries its own weight |
| Card grid of 3 features with emoji or icon-in-a-square | Show the feature working: a real capture or a short loop |
| Inter, Geist or system font alone, one weight | A chosen pairing, or one family with real contrast in weight, width or size |
| Glassmorphism everywhere, glow on cards and buttons | One material with a reason; depth from surface steps or tinted shadows |
| Everything fades up on scroll | One orchestrated moment; the rest just appears |
| Wrong surface: a hero and feature cards on a dashboard | Name the surface (monitor, operate, compare, configure, decide, explore, inspect) and compose for it |
| Untouched shadcn theme or Lucide icons at defaults | Retheme radius, colour, shadow, type; one icon set at one stroke |
| Invented metrics, logo walls, "Trusted by 10,000+" | Real, sourced, attributed, or remove the section |
| Missing empty, loading and error states; breaks at 360 px | Design all states; check 360, 390, 768, 1440 |

**Pro tells (UI):** the grid has a name and a primary axis; type sizes are matched by x-height and the scale ratio
is stated; one accent with a written job; tokens named after the product's world; states designed (empty, error,
loading, overflow with real worst-case content); one memorable signature element; tabular figures on numbers; the
headline fails the swap test for every competitor. Detail and numbers: `ui-craft.md`.

## Brand and logo

| Slop tell | Fix |
|---|---|
| The obvious industry symbol (tooth for a dentist, shield for security, leaf for wellness, house for property) | Ask what makes this business different, not what represents the industry; build from its real-world object (`brand-craft.md` §4) |
| Initial inside an industry symbol (a D in a tooth, an S in a shield) | Only if it survives the only-us test; otherwise a mark from the object |
| Swoosh, floating dot, random leaf, gradient "for energy" | Remove it. If nothing gets worse, it never belonged (baazihaus) |
| The AI starter pack: blue-violet gradient, rounded sans, symmetric monogram in a circle, interlocking shapes, glow | One flat shape idea, drawn in one colour first |
| A mark that explains the whole business (dumbbell + bolt + arrow + graph + initial) | One idea; the rest is the name's job |
| A logo made by an image model | Sketch with the model if you like; redraw as vector, test in one colour |
| Wordmark in an untouched default font | Kerned by hand in threes; one modification at most |
| Three routes that are three colourways | Three different idea sentences (`art-direction.md` §4) |
| Logofolio cover is a chrome/inflated 3D object or a gradient | A typographic idea or one physical artefact (human-craft.md §6) |
| Every mockup shares the same glossy flash light | Vary light per scene, use real photos first, disclose generated scenes |

**Pro tells (brand):** the mark works at 16 px and in one colour; optical corrections are visible on inspection
(overshoot, thinner horizontals, ink traps); a small-size variant exists; clear space and minimum sizes are written
down; the palette has usage ratios and the accent has a job; the system holds at thumbnail size on a board of 6-9
applications; every name was native-checked (`localisation.md`). Detail: `brand-craft.md`.

## Packaging

| Slop tell | Fix |
|---|---|
| Template box or pouch with the brand dropped on | Start from real category refs, then break one convention on purpose (structure, material, finish or layout) and keep the ones shoppers navigate by. Say which you broke |
| Category clichés: kraft + leaf for natural, black + gold for premium, neon green for cannabis | The real-world object and its actual materials |
| Generated art with fake labels, fake nutrition panels or garbled small print | Real legal copy from the client, set in a layout engine at legal minimum sizes |
| Front panel with five messages of equal weight | One hero message; brand, variant and size readable at shelf distance and at phone-search thumbnail size |
| Mockup-template look (the same box on the same grey sweep) | A real blank photographed in the brand's light, or a lit 3D render with the real dieline art |

**Pro tells (packaging):** the phone-size test passes (shrink to a search-result thumbnail: brand, flavour or variant,
and size all read without zooming; designerbox); the dieline came from the converter; bleed, safe zone, barcode and
legal zones are respected from the first draft; spot colours picked from a physical guide; at least one tactile or
structural decision (finish, emboss, window, fold) that a flat screen mock can't show; a printed 100% proof read at
arm's length. Detail: `print-and-merch.md`.

## Poster, cover and thumbnail

| Slop tell | Fix |
|---|---|
| Three or four elements of equal size competing | One dominant element (image or type) at least 3x the next; a reading order of primary, secondary, detail |
| Credibility wallpaper: spec tables, footers, tiny labels nobody can read at the display size | Cut anything that doesn't read at the real display size, or give it its own frame |
| Text centred over a busy photo with a drop shadow | Type on space left for it in the composition, or a scrim of the background colour |
| Garbled or misspelled generated lettering, fake posters inside the poster | Real type set after, or generated words the OCR check reads letter for letter (`generators.md` §0); a typeset master of every wordmark either way |
| A layout every stock template has (photo top, title band, three-line details block) | A named grid from a real ref family; scale contrast with a reason |
| Thai or other stacked scripts crammed against the top edge or a rule | Headroom for stacked marks (`localisation.md` §3) |

**Pro tells (poster):** it reads at three distances (across the street: the one idea; at arm's length: what, when,
where; up close: the detail); the idea is visible in the thumbnail; type is part of the image, not laid on it; the
crop is deliberate (something leaves the frame on purpose); one colour does the shouting.

## Motion and reels

| Slop tell | Fix |
|---|---|
| Black or fade-in open, logo first, title card | Open on the strongest moving frame; something changes before 1.5 s |
| Cut on every beat for the whole edit | Cut on bars, phrases and section downbeats; bursts of one-cut-per-beat for 4-8 beats only |
| Default editor captions (white Montserrat with black stroke, centred on the face) | Brand type, placed per shot off faces, inside the safe zone |
| Zoom, whoosh and transition on every cut; scale-from-zero entries | Cap moves per 10 s; tie each to a beat or a word; mask reveals or plain cuts |
| Product tiny in frame, label turned away, or a different size in every shot | Product scale rules (`motion-and-reels.md` §6b) |
| Loop seam that jumps (position, angle, light or sound doesn't match) | Plan the last frame first; match the six seam points |
| Long end card with logo and socials | 1-2 s mark at most, or loop straight to frame 0 |
| AI clip with a smooth drifting push nobody is holding | Name the operator, the height and the lens; the move starts late and settles, or the camera stays put (`directed-video.md` §3) |
| Big things that float like toys; a whole house with no strain | Size in metres, slow start, something creaks or falls off |
| AI clip with warping hands, melting props, garbled signage | 8 fps QA; regenerate or cut; real footage for anything that matters |

**Pro tells (motion):** the hook is a question with a payoff timestamp; the cut that breaks the music's grid does
it on purpose (emotion over rhythm); holds are compositions, not dead air; the energy curve has a stop before the
drop; every sound has a visible cause; the loop seam passes when the clip is played three times in a row. Detail:
`motion-and-reels.md`, `sound.md`.

## 3D product

| Slop tell | Fix |
|---|---|
| Razor-sharp edges that catch no light | Bevel or fillet every hard edge (`3d-pipeline.md` §7b) |
| Spotless, single-roughness surfaces | Roughness variation, faint fingerprints where hands go, dust on upward faces: felt, not seen |
| Preset studio HDRI only, symmetric light, no shadow side | Light it like a photographer: large soft key, real fill ratio, rim; asymmetry; light linking for control |
| Floating object, no contact shadow, or a black blob | Object at z = 0, soft contact shadow and occlusion where it touches |
| Toy scale: textures or details at the wrong size, wide-angle distortion | Real-world units and texture scale; 50-105 mm lens |
| Metal reflecting nothing; glass with no thickness; wax or skin looking like painted stone | An environment to reflect; real glass thickness and IOR; subsurface scattering |
| Tight CAD bends on straps, handles and tubes | Fillets sized to the real part |

**Pro tells (3D):** a clay pass was judged before textures; the brightest highlight sits where the eye should go
(moved with HDRI rotation or a linked card); one tiny imperfection a viewer would only find if told; dimensions match
the real object; grain and highlight roll-off like a real camera. Detail: `3d-pipeline.md`.

## Photo and generated imagery

| Slop tell | Fix |
|---|---|
| Fake or misspelled lettering, pseudo-logos, warped hands, melted jewellery, extra teeth | Regenerate, edit only that region, or crop and composite; words either OCR-verified letter for letter or set in real type later |
| Plastic skin, airbrushed symmetric faces, the "AI stare", lifeless eyes | Real photos of the subject; or film stock, grain, natural skin texture, off-axis gaze |
| Lighting too uniform, the "Disney" polish; shadows that disagree with the light | Name one light source, its direction and time of day; check every shadow points away from it |
| Face brighter and cleaner than the wall beside it | Only light that is in the place; the person gets no light of their own |
| Objects set out at even distances, like a shop display | Uneven gaps, overlaps, one thing out of place for a reason |
| Noise absent, or uniform digital noise everywhere | Real grain matched to the stated stock or sensor; or shoot it |
| Orange-and-teal grade on everything | Grade toward the brand palette from a ref |
| Heavy bokeh hiding a weak composition | A real place with depth designed on purpose |
| Upscaled output passed off as native | Generate at size, or shoot it (`qa_gate.py` flags upscaling) |

(Image tells as summarised by Euronews, Feb 2025, and in `generators.md` §11.)

**Pro tells (imagery):** a shot list, not a wish (lens, height, light, time, materials); 3-4 variants that differ on
purpose; every variant viewed at 100%; real subject photos used as identity refs; one imperfection on purpose
(a stray crumb, a scuffed edge); provenance logged.

## Social posts and carousels

- Text on frame 0 or slide 1 that nobody can read in 1 s → one hook line of 5 words or fewer, in designed type, never covering a face.
- Borders, watermarks, frames that are mostly text → full-bleed images, platform-safe zones respected.
- Fake UI furniture (pill badges, widget boxes, floating dots) over photography → pure editorial type, or a feature the product really has.

## Packaging, print and merch production

- Mockup-template look (the same tote, mug and box on grey) → photographed or 3D-rendered with real materials and lighting.
- RGB neon that can't print → check the CMYK or Pantone gamut, and specify the stock and the finish.
- Type below 6 pt, or set too close to the trim → respect the bleed (3 mm), the safe zone and minimum sizes.

## Sources

- antiwebslop.com, "What gives away an AI-made website: data from 500+ sites" (Nov 2026 scan of 509 sites; Oct 2026
  labelled set of 197): https://antiwebslop.com/en/guides/what-gives-away-ai-generated-websites
- Ralabs, "AI design slop: how to review an AI-generated interface" (Oct 2026; "did anyone decide anything here"):
  https://ralabs.org/blog/ai-design-slop-how-to-review-ai-generated-interfaces
- Anthropic frontend-design skill (calibration looks): https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md
- Baazihaus, "Generic and AI slop logos to avoid" (Sep 2026): https://baazihaus.com/journal/generic-logos-to-avoid
- Noramble, "Rebelling with purpose: defying category conventions":
  https://noramble.co.uk/blog/rebelling-with-purpose-the-art-of-defying-category-conventions
- designerbox.ai, "Drink photography" (phone-size test): https://designerbox.ai/blog/drink-photography
- studiokalex, "Why do 3D renders look fake?" (Aug 2026): https://kalex.studio/blog/why-3d-renders-look-fake-photorealism-fixes ;
  UFO3D, "Photorealistic 3D product rendering": https://ufo3d.com/photorealistic-rendering
- Euronews, "AI slop is flooding the internet" (16 Feb 2025):
  https://www.euronews.com/2025/02/16/ai-slop-is-flooding-the-internet-this-is-how-can-you-tell-if-an-image-is-artificially-gene
- Paraphrased from local companion skills: claude-design (slop diagnostic, surface archetypes; NousResearch/hermes-agent),
  unslop (how much to change; Damir Sokolovsky, CC BY 4.0), impeccable (calibration looks; Apache-2.0).
