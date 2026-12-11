# PROOF SHEET: landing page plan

## Audience
Developers who run coding agents and designers who review what those agents make. They already know the feeling
of a first draft that "looks AI": the gradient, the sparkle, the word "seamless". They read the README on GitHub
at ~880 px and on a phone at ~440.

## The one idea
**Everything gets proofread.** The page is a printed proof that an editor has already marked up. The median
copy and the median logo are struck out in red fineliner; what survives gets "stet" (Latin for "let it stand",
the proofreader's word for keep it). The red pen is the crit gate, made visible. Tension: an editorial page
about taste that refuses the editorial house look (no cream, no serif, no mono micro-caps). It is cool office
paper, a heavy grotesk and a red pen.

## Sections and real copy
1. **Hero.** Top line, set in Archivo 600 at 34 px, then struck through by hand in red:
   ~~"Elevate your creative workflow with seamless, AI-powered design."~~ with the margin note "says nothing"
   (Nanum Pen Script, red, 56 px). Under it, the line that stands, Archivo 800 at 132 px:
   **"Most of it gets crossed out."**
   Body (26 px): "No-Slop Studio makes your coding agent work like a design studio with an editor. It pulls real
   references, sets real type, and marks up its own work against a gate before you see any of it."
   Actions: "Install the skill" (ink block) and "Read a crit log" (link). The mark sits top left with a red dotted
   stet line under it.
2. **Proof.** Full-bleed photo-style flat lay `brand6/setB/banners/w2_proof@2x.png` (the generic "NoSlop.ai"
   gradient-squircle logo struck out, our mark marked stet). Caption: "Round 6: the default logo, struck. Ours,
   kept." Then the six README jobs as a proof list, each with a red tick, and one honest line: "SAMCHAN v1 was
   struck too. The owner said it looked a bit Claude-like, and he was right."
3. **How it works.** Four proof marks as section numbers, each a real proofreading sign drawn in red:
   ¶ Brief: "It turns 'make it pop' into checks you can fail."
   ^ Refs: "It inserts real, licensed references and writes down what each one teaches."
   O Make: "It circles one idea and builds only that, with real type and real light."
   stet Gate: "What passes the gate stands. Everything else goes back."
4. **The gate.** Headline: **"Stet means it stands."** A marked-up checklist of the real gates (qa_gate,
   slop_score, logo_check, crit), each with a red tick or the red note the gate actually wrote on our work
   (for example "WARN 16 px: use the icon"). Line: "A model from another family scores it too. When the two
   disagree, both scores go in the log."
5. **Install.** Ink block with two commands, 30 px. Margin note in red: "that's it".
6. **Footer.** Plywood-brown field, paper-white mark, "MIT licence. Proofed by the skill, on itself."

## Type (all OFL)
- Display and text: **Archivo** (Omnibus-Type), one family with real contrast: 800 at 132 px for the line that
  stands, 600 at 34 px for struck copy, 400 at 24-26 px for body. Width axis 92 on display for a tighter set.
- Annotations: **Nanum Pen Script** (Sandoll, OFL) in red, 44-64 px. Used only for the editor's voice.
- No serif, no mono. Scale: 24 / 34 / 56 / 132 (x1.4, x1.6, x2.4).

## Palette (sampled from brand6/setB/banners/w2_proof@2x.png and its CC0 plywood scan)
| token | hex | job |
|---|---|---|
| proof paper | #E5E7EA | page field (cool office paper, not cream; w2 paper sample) |
| ink | #16171A | type, the action block, install field |
| fineliner red | #C8262C | every mark the editor makes, and nothing else (w2 red #B92F34, lifted for screen) |
| desk | #7E6040 | footer field and photo surround (Poly Haven plywood scan, CC0) |
| table shadow | #D9DBDE | second field for the gate section (w2 paper in shadow) |
Red has one job: it is the editor. It never fills a button or a background.

## Imagery
- `brand6/setB/banners/w2_proof@2x.png` and `brand8/contact_final@2x.png` (both built from CC0 scans with modelled
  light; not photographs, said in the caption).
- A faint paper tooth on the page field made from the ambientCG Paper005 scan (CC0), greyed and flattened to ±3 DN.
- Device shots: the page composited into CC0 laptop and phone photos.
- NB3 queue: R1 (blank proofs + red pen flat lay), R2 (phone over proofs), R3 (laptop on birch table) in
  `../NB3_QUEUE_pixel_proof.md`. Not run (this worker is not Gemini-OK).

## Motion notes
- On load, the red strike draws across the struck line (stroke-dash, 600 ms, one time), then the margin note
  appears. Nothing else moves. Reduced motion: marks are simply there.
- Hover on links: a red hand underline, not a colour change.

## Why it fits
The skill's core is a crit that sends work back. A proof sheet is the oldest honest picture of that: an editor's
marks on a page. It also lets the page show the median and reject it in the same frame, which is the argument.

## What would make it slop
- Cream paper + serif headline + mono caps labels (the house default, and the obvious "editorial" move).
- A handwriting font used for body copy, or red used as a brand colour on buttons and fields.
- Marks that are perfect vectors (straight lines, perfect circles) or a "scribble" effect on every heading.
- Faking a crit score or a quote. All gate notes on the page come from real QA files in this repo's work folders.
