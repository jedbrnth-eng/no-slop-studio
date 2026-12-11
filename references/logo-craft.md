# Logo craft: from sketch to mark without the AI look

Read this before any logo, monogram, wordmark or app icon. Pair it with `references/human-craft.md` (lessons pulled
from the owner's reference logofolios: tile grids, construction drawings, application tiles), `brand-craft.md`
(strategy, systems) and `anti-slop.md` (the general tells). The bench is `scripts/logo_lab.py`.

Why this file exists: six rounds of No-Slop Studio marks (snap gauge, HANKO, HAZMAT, SIDE-EYE, SNOUT, DELE) were
judged "pretty slop... a generic AI generated icon and banner" by the owner. The causes were process, not taste:

1. A language model hand-wrote SVG, so every mark was built from stiff primitives (circles, rounded rects, font
   outlines overlapped by hand). Nothing was drawn, so nothing had a hand in it.
2. The idea was picked before any volume exploration. One sketch per idea is a guess, not a search.
3. The lettering was a font, typed and stacked. No drawn joins, no terminals, no spacing by eye.
4. No print reality: every presentation was a flat vector on a flat colour, so it read as a render.

## 1. The process real identity designers use

| Step | What happens | How we do it here |
|---|---|---|
| Brief + words | Write the one idea and a word list before drawing | `BRIEF.md` with an `## Idea seeds` list (3-6 seeds, each a different idea, not a different style) |
| Volume thumbnails | 20-200 small, fast, rough sketches; bad ideas allowed, they lead to good ones | `logo_lab.py explore --n 48` (seeds x drawing tools x approaches), plus `--sketch-dir` for the owner's own scans, which always come first |
| Cull | Pick 3-4 on silhouette, idea and ownability, from a numbered sheet, never from memory | view `contact.png` at full size, `logo_lab.py pick 7 19 33 --why "..."`; `rerender --size 768x768` re-draws AI picks at full size with the same prompt and seed (explore small, spend pixels on survivors) |
| Finish pass (raster) | Redraw the pick as a finished drawing | `logo_lab.py finish --lab DIR --provider agy` (the owner's image generator; pick goes in as the reference image) |
| Digitise | Trace the sketch, then redraw it point by point on extrema; the trace is reference, not the mark | `logo_lab.py vectorize` (trace) and `clean` (redraw), then by-eye fixes |
| Refine | Optical corrections, stroke weights, spacing, small-size versions | checklist in section 3; `--overshoot`, `--grid`, `--stroke` |
| Lettering | Draw or modify letters as one picture, not set a font | `logo_lab.py letter` (glyph surgery) or a human letterer (section 5) |
| Test | 16 px, one colour, reversed, real contexts, print | `logo_lab.py sheet`, `scripts/logo_check.py`, `logo_lab.py texture` |
| Present | Logofolio: hero, colourways, construction, applications | `logo_lab.py folio` (see `human-craft.md` for the layouts it copies) |

What the sources agree on:

- Thumbnails come in volume. A working logo designer reports "about 50 thumbnail sketches per project", loose and
  fast "without the pressure or time-investment of tiny details", then picks 3-4 to digitise by drawing over the
  sketch in Illustrator [Sarah Ann Design]. Process guides put the floor at 20+ and commonly 50+ thumbnails before
  any vector work [Roadhook; PSTA]. Draplin's own process: "sketching, taking notes, thinking, making lists and
  then taking the sketches into Illustrator, and fine-tuning them digitally" [Creative Boom].
- The fast sketch is the product of practice, not luck. Paula Scher drew the Citi arc on a napkin in the first
  meeting: "It took me a few seconds to draw it, but it took me 34 years to learn how to draw it in a few seconds"
  [Blake Crosley on Scher's TED talk]. The lesson for an agent: the volume run is how we buy that intuition.
- Chermayeff & Geismar & Haviv judge marks on appropriate, simple, memorable, and keep the mark simple enough that
  "it can take on any treatment or filter"; choosing is "not about what one likes or dislikes: it's about what
  works" [Logo Design Love, Sagi Haviv interview]. Sketches should refine one concept, not keep adding to it
  [Haviv, Skillshare class outline].
- Grids are a guide, not a rule: "use grids only as a guide, and not a rule. Correct by eye" [Logo Geek]. Most
  famous golden-ratio overlays were drawn after the fact; the Apple one is a myth [Fast Company; Vistaprint;
  Creative Bloq]. A construction drawing should show the alignments the mark really uses (`folio` does exactly this:
  shared node lines, nodes, handles), never decorative circles.

## 2. The "generic AI logo" tells

Check every candidate against this list. One tell is noise; three or more is the AI median. Most are human habits
first; models amplified them until they became fingerprints [signs-of-ai-design, Part IV].

1. **Centred symbol over or beside a font wordmark in a rounded square**, the default lockup of every generator.
2. **Perfect symmetry everywhere.** Mirror-perfect marks with no lean, no weight shift, no accident.
3. **Uniform stroke.** Every line the same weight, no thick-thin, no taper: the look of `stroke-width="8"`.
4. **Primitive geometry.** Circles, rounded rects and 45-degree cuts stacked together; corners all the same radius.
5. **Literal metaphor or category cliche.** Lightbulb for ideas, rocket for growth, shield + check for trust,
   brain/circuit for AI, flame for fitness, leaf for wellness, upward arrow for finance [Kalex; signs-of-ai-design].
6. **The gradient orb / glossy blob / sparkle.** Blue-purple-teal gradient, soft glow, four-point star
   [About That Brand; signs-of-ai-design].
7. **Geometric drift and type wobble.** Repeated shapes that are not quite identical, curves wobbling into
   straights, stray anchor points, uneven spacing in the wordmark: "the most technically reliable logo tell"
   [signs-of-ai-design].
8. **Mockup-only delivery.** A glossy render on a fake storefront with no flat, one-colour or icon version
   [signs-of-ai-design]. Ask for the SVG and the one-colour master.
9. **Fails the favicon test.** Highlights, inner shadows and hairlines that vanish at 16-24 px.
10. **Font outlines overlapped by hand.** Two letters pushed together with both outlines still in the file
    (overlap seams, even-odd holes when filled), instead of one drawn join.
11. **No optical corrections.** Round letters sitting exactly on the baseline, white-on-black at the same weight as
    black-on-white, crotches clogged at small sizes.
12. **Text inside a generated image.** Garbled or near-miss lettering; under the current policy AI lettering is
    only kept when OCR reads it back exactly (`finish --text`), and the master lettering is still rebuilt in vectors.

Why it happens: generators "regress to the mean" (a prompt for a fintech logo returns the average fintech logo) and
template makers share one icon library across millions of customers; Ipsos and Jones Knowles Ritchie found only 15%
of tested brand assets were truly distinctive [Kalex]. Sameness is also a trademark risk: common shapes get refused
or opposed [Kalex].

## 3. Optical-correction checklist

Run this on every mark before the crit. `clean` does the mechanical parts; the rest is by eye at 16 px and at 2 m.

- [ ] **Overshoot.** Round and pointed forms pass the flat lines they sit on. Measured in shipped marks: Toyota's
      O is 6.1% taller than its T (3% each side), Amazon's o 6.2% (1.7% above, 4.4% below), Lacoste's S 4.0%,
      Sony's O 12.4% against a heavy slab N [Brainy Papers]. Pointed apexes overshoot more than rounds; slow curves
      less [Frere-Jones via Slate]. `clean --overshoot 3` pushes round extrema past the flats it finds.
- [ ] **Nodes on extrema, handles at 0 or 90 degrees.** Anchors belong at the farthest point of each curve; if a
      curve needs an angled handle, the anchor is in the wrong place [Jake Rainis; Envato Tuts+]. `clean` refits on
      extrema and squares handles; the report shows the share of 0/90 handles.
- [ ] **Fewest nodes.** "Mo Beziers, mo problems" [Ecker]. A circle is four nodes. The `clean` report shows the
      count before and after (a typical sketch trace drops 80-90%).
- [ ] **Horizontal strokes thinner than verticals.** Equal strokes look unequal; horizontals read heavier, so they
      are drawn slightly thinner (Scannerlicker's example: about 1%), and diagonals need their own compensation
      [Scannerlicker].
- [ ] **Reversed version is thinner.** White on black spreads (irradiation); take weight off the reversed master
      rather than recolouring the positive [Logo Geek].
- [ ] **Ink traps / opened crotches** where strokes meet at acute angles, so joins don't clog when small or
      printed [Google Fonts glossary; Toshi Omagari]. `letter --op inktrap` cuts them at acute junctions.
- [ ] **Ink gain in print.** Letterpress and riso print heavier than the file; type for those processes is drawn
      slightly lighter [Papertrail]. Proof it with `texture --spread`.
- [ ] **Construction is real.** Shared alignments, repeated radii and unit stroke widths you can point to;
      corrected by eye where the grid looks wrong [Logo Geek].
- [ ] **16 px and one colour.** `logo_check.py` and `logo_lab.py sheet`. If it needs a highlight to read, it is
      not done.

## 4. Lettering: drawn, not typed

Lettering is "illustrations of letters": the letterer draws the word as one image, so the letters only work in
that order, unlike a typeface, which must work in any order [Jessica Hische]. Hische's first rule: strip the
swashes and the letterforms must still stand [Design Week, 21 tips].

Modified type vs custom lettering [Khair]: starting from a typeface gives proven spacing and proportions, but
"insufficiently modified type looks like a typeface, not a logo"; changing weight plus one ligature is usually not
enough. Modify aggressively: terminal angles, contrast, spacing, one or two letters drawn new.

`logo_lab.py letter` does real glyph surgery on an OFL font with fontTools + skia-pathops:

- `--axis wght=820 --axis wdth=80` instance a variable font first (fontTools `varLib.instancer`).
- `join:i` slides letter i+1 into letter i by a quarter stem and boolean-unions them into one outline (a drawn
  ligature, not two overlapping outlines).
- `bar:i:j:y:th` adds a drawn connecting stroke; `cut:i:y:deg:w` a slice or stencil break; `terminal:i:top:deg`
  angled terminals; `inktrap[:depth]` notches acute junctions; `kern`, `track`, `shift`, `scale`, `alt` for spacing
  by eye and stylistic alternates.
- Output is one overlap-free path plus a before/after PNG and the font licence it read from the name table.

It is a sketching instrument for type. It does not replace drawing: run it, look at the before/after, then decide
which letters still need a human hand.

## 5. When to hire a human letterer or identity designer

Say so in the presentation when any of these is true:

- The wordmark is the whole identity (no symbol) and the name has awkward pairs (rv, ll, Ty, double letters).
- The brand needs a script, a connected or calligraphic wordmark, or a non-Latin script (Thai, Japanese): always a
  native letterer plus a native reader (`localisation.md`).
- The mark will be registered as a trademark or carved, embroidered, signwritten or engraved at scale.
- Two crit rounds stall below 4 on craft lines, or the owner says "generic" twice.
- Budget reality: a custom wordmark runs from several thousand to over ten thousand dollars [Khair]. Offer the
  `letter` version as the interim and the brief for a letterer (the drawn sketch, the rules, the refs).

## 6. Tools and routes (checked 2026-12)

| Tool | Use | Notes |
|---|---|---|
| Owner's image generator (Nano Banana via `agy`, Gemini) | exploration and the finish pass for raster brand imagery | owner policy: the default for final raster presentations; SVG/code stays for vector masters, icons, mockups, exact type. Subscription quota is small and resets on a timer |
| local mflux (`explore --provider mflux-batch`) | free exploration on Apple Silicon, model loaded once | z-image-turbo q4 weights cached. Measured 2026-12-11: 17 s for a 384 px sketch when the GPU was quiet, 2-5 min per sketch while two other agents' mflux jobs shared it. Explore at 256-384 px, then `rerender` the picks |
| NVIDIA build (FLUX) | free key in this env | flux.1-dev and flux.1-schnell reached end of life 2026-12-06 (HTTP 410); flux.2-klein-4b rejects any `seed` field and on 2026-12-11 returned solid black frames, which `explore` now rejects as blank |
| HF Spaces (FLUX.1-schnell, Z-Image-Turbo) | free, keyless | anonymous quota; returned `data: null` on 2026-12-11 |
| vtracer | raster to vector, MIT, Rust, pip wheel; colour and binary | parameters map to potrace: filter_speckle ~ turdsize, corner_threshold ~ alphamax, path_precision ~ opttolerance [loomvector; vtracer README] |
| potrace | best binary curve quality | GPL (matters inside closed products); `alphamax` ~0.8 keeps pen corners [loomvector] |
| Inkscape CLI | batch path ops | `inkscape in.svg --batch-process --actions="select-all;path-union;path-simplify;export-plain-svg"` [Inkscape wiki: Action; Stack Overflow] |
| fontTools + skia-pathops | glyph outlines, variable instances, boolean ops | `letter` uses both |
| Recraft (V4.1 vector) | native SVG generation | paid: $0.08 per SVG, $0.30 Pro vector; API units prepaid, no free units [Recraft pricing] |
| Ideogram | best generated lettering | paid API, from $0.03 per image; text accuracy is its selling point [Ideogram pricing; Ideogram text rendering]. Still OCR-check and rebuild in vectors |
| Poly Haven / ambientCG | CC0 paper and grit scans for `texture` | `texture --fetch-paper Paper001` runs `assets.py ambientcg get` with provenance |

## 7. logo_lab.py in one screen

```
uv run scripts/logo_lab.py explore --brief jobs/x/BRIEF.md --n 48 --out jobs/x/lab --provider mflux-batch --size 512x512
uv run scripts/logo_lab.py explore --brief jobs/x/BRIEF.md --sketch-dir ~/scans --out jobs/x/lab    # owner sketches first
uv run scripts/logo_lab.py pick 7 19 33 41 --lab jobs/x/lab --why "silhouette reads at 16 px"
uv run scripts/logo_lab.py finish --lab jobs/x/lab --provider agy --look "1930s sign-painter brush line"
uv run scripts/logo_lab.py vectorize --lab jobs/x/lab --overshoot 2.5        # NN.raw.svg, NN.clean.svg, before_after.png
uv run scripts/logo_lab.py letter "noslop" --font Font.ttf --axis wght=850 --op join:1 --op inktrap --out wm.svg
uv run scripts/logo_lab.py texture mark.svg --fetch-paper Paper001 --out print.png
uv run scripts/logo_lab.py sheet mark.svg --out sheet.png
uv run scripts/logo_lab.py folio mark.svg alt.svg --wordmark wm.svg --brand "#d23a1e" --name "No-Slop Studio" --out folio.png
```

Rules the bench enforces: every sketch has provenance (model, provider, prompt, seed, sha256) in `lab.json`; AI
sketches are raw exploration, never shipped raw; AI lettering survives only an exact OCR read; texture renders are
labelled presentation-only; `clean` reports fidelity so a cleanup can't quietly change the drawing.

## Sources

- Sarah Ann Design, behind the scenes of a logo project: https://sarahanndesign.co/logo-designs-creatives-behind-scenes-video
- Roadhook, logo design process (50+ thumbnails): https://roadhook.in/artblog/logo-design-process-guide
- PSTA, logo design process (20+ thumbnails): https://psta.com.pk/blog/logo-design-process
- Creative Boom, Aaron Draplin interview: https://creativeboom.com/inspiration/aaron-draplin-on-hard-work-keeping-things-small-and-fun-and-his-honest-design-process
- Blake Crosley, Paula Scher (Citi napkin, TED quote): https://blakecrosley.com/blog/design-philosophy-paula-scher
- Logo Design Love, Sagi Haviv interview: https://www.logodesignlove.com/sagi-haviv-interview
- Sagi Haviv, Designing Brand Symbols (Skillshare): https://www.skillshare.com/en/classes/designing-brand-symbols-the-principles-and-process-of-making-logos-that-last/404415631
- Logo Geek, optical corrections (grids as guides, irradiation): https://logogeek.uk/logo-design/optical-corrections/
- Brainy Papers, overshoot measured in Sony, Toyota, Amazon, Lacoste: https://brainy.ink/paper/overshoot-in-logo-design
- Slate, Tobias Frere-Jones on overshoot: https://slate.com/human-interest/2015/04/tobias-frere-jones-explains-the-optical-illusion-that-tricks-our-brains-into-perceiving-typeface-letters-are-of-equal-height.html
- Scannerlicker, The Art of Eyeballing IV, stroke optics: https://scannerlicker.net/writings/2014/10/25/the-art-of-eyeballing-iv-the-stroke-optics
- Jake Rainis, the 0/90 handle technique: https://jakerainis.com/blog/0-90-technique-improve-vectors/
- Envato Tuts+, vectoring letterforms on extrema: https://design.tutsplus.com/tutorials/hand-lettering-how-to-vector-your-letterforms--cms-23248
- Ecker Design, Bezier tutorial: https://www.eckerdesignco.com/blog/bezier
- Google Fonts Knowledge, ink trap: https://fonts.google.com/knowledge/glossary/ink_trap
- Toshi Omagari, Ink traps and pals: https://tosche.net/blog/ink-traps-and-pals
- Papertrail, handling ink gain: https://papertrail.ca/blog/matrix-making-handling-ink-gain
- Split Arrow Prints, risograph quirks (misregistration, tire tracks, smudges): https://splitarrowprints.com/learn/risograph-printing-quirks-an-intro-into-risograph-imperfections-and-their-causes/
- Jessica Hische, lettering vs fonts: https://jessicahische.is/semanticizing
- Design Week, 21 tips from Jessica Hische: https://designweek.co.uk/21-top-tips-from-letterer-jessica-hische
- Khair, custom lettering vs modified type: https://khair.ink/writing/custom-lettering-vs-modified-type-340
- Fast Company, the Apple golden ratio myth: https://www.fastcompany.com/1672682/debunking-the-myth-of-apple-s-golden-ratio
- Vistaprint, logo grid do's and don'ts: https://www.vistaprint.com/hub/logo-grid-system-construction-guides
- Creative Bloq, tips for logo grids: https://www.creativebloq.com/logo-design/6-tips-using-grids-logo-design-11513984
- Kalex, why AI logos look alike (regression to the mean, Ipsos/JKR 15%, trademark risk): https://kalex.studio/blog/ai-generated-logos-look-alike-similarity-risk
- Matt Darm, why AI logos look the same: https://mattdarm.com/blog/why-ai-logos-look-the-same
- About That Brand, why tech and AI logos look the same: https://www.aboutthatbrand.com/branding-insights-blog/why-tech-and-ai-logos-all-look-the-same
- signs-of-ai-design (CC BY-SA 4.0), Part IV logos and branding: https://github.com/febbhav/signs-of-ai-design
- loomvector, potrace vs vtracer (licences, parameter map): https://loomvector.github.io/posts/potrace-vs-vtracer.html
- vtracer README (CLI flags): https://github.com/visioncortex/vtracer and https://pypi.org/project/vtracer/
- fontTools pens and instancer: https://fonttools.readthedocs.io/en/latest/pens and https://fonttools.readthedocs.io/en/stable/varLib/instancer.html
- Inkscape actions: https://wiki.inkscape.org/wiki/Action and https://stackoverflow.com/questions/7299564/automatizing-simplify-path-for-a-svg-file-using-inkscape
- Recraft API pricing: https://recraft.ai/docs/api-reference/pricing
- Ideogram API pricing and text rendering: https://ideogram.ai/blog/ideogram-api-pricing/ and https://ideogram.ai/features/text-rendering/
- Poly Haven licence (CC0): https://polyhaven.com/license ; ambientCG paper (CC0) via Mixos: https://mixos.io/free-textures/paper/Paper001
