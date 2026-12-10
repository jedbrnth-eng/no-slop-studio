# Crit log: slabcast

Append one block per round. Score only rendered pixels you viewed. Ship when every line scores 4+
(a 1 anywhere means rethink the direction, not polish it), with a Beat-the-ref line in every round
and at least two rounds on M/L work. Scores are `name N` pairs, 1-5, or `name n/a`.

<!-- Example round (copy below this comment, do not edit here):
## Round 1 · 2026-12-11 · out/hero.png
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 07 at palette restraint; still worse at type texture
QA gate: PASS
-->

## Render check before round 1 · 2026-12-10 · make/render/station.png (exploded render, before any page)
Viewed on a zinc ground with anchor markers. Parts read; anemometer cups too small to read as cups; gauge funnel hidden under a solid rim, so the gauge read as a bucket (ref 21 lesson ignored).
Fix: open-topped gauge body with the funnel sunk inside, bigger cups on longer arms, camera elevation 22° to 27° so the funnel ellipse shows. Done before round 1.

## Round 1 · 2026-12-10 · out/screens/full_1440.png (first build), 1440 viewed in three crops
Weakest: hierarchy (3) - hero is a four-line headline with a title block floating bottom right and nothing on the right half: the product never appears above the fold, so it reads as a type poster, not a kit.
Fix: render the assembled post as the hero image (same Blender scene, explode offsets zeroed) in the right 5 columns with a ground line and a 2,060 mm dimension; move the title block under the CTA; hand-break the headline into three lines.
Also: "1,113 mm" wraps its unit onto a second line (nowrap, smaller clamp); the parts list fills only the top third beside a 1,600 px drawing (make it sticky); accuracy column mixes mono and sans (sans only); spec section rule starts at the page edge, not the content edge.
Scores: concept 4 · hierarchy 3 · type 4 · colour 4 · space 3 · craft 3 · originality 4 · fit 4 · scroll-stop 3 · reach n/a
Beat-the-ref: better than ref 33 (patent exploded view) at tying each part to a name in two languages and a spec; still worse than ref 49 (NASA Landsat) at callout restraint, my balloons sit on top of parts
QA gate: not yet run

## Round 2 · 2026-12-10 · out/screens/full_{360,390,768,1440}.png, out/hero.jpg, make/screens_states/state_hover_1440.png
Viewed: 1440 in crops (hero, data + hardware, spec + build), 390 and 360 as four-column strips, 768 top half, hero.jpg full and at a 100% crop, the chart's hover state, a 100% crop of the parts table.
Fixed since round 1: assembled hero render with dimension and ground lines; title block under the CTA; three-line headline; Thai lead line no longer breaks inside พีวีซี (nowrap span); "35 %" label moved clear of the soil line; hover readout now captured and uses the same month names as the axis.
Found and fixed this round: a short ink rule appeared at the top of every parts-list row in the Detail column. Cause: the cell class `spec` also matched the spec section's `::before` rule. Renamed to `detail`, scoped the section rule to `section.spec`, re-checked at 100% (0 stray pixels). Also the hero composite was soft (QA upscale FAIL 2.2x): Chromium was downscaling the 2x screenshots; resampled with Lanczos to exact display size first, now 1.27x WARN and crisp at 100%.
Weakest: space (4) - at 768 the hero render stacks under the copy at 560 px and pushes the title block and figures a full screen down; acceptable, not elegant.
Scores: concept 5 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 33 and ref 102 (look-only parts sheet) at linking drawing, parts list, spec and build order on one sheet in Thai and English, with the type live, not baked into the drawing; still worse than ref 27 (engraved anemometer plate) at line quality: Freestyle lines are even-weight and lack the engraver's thick-thin.
QA gate: PASS (studio.py qa --ui: 7 files, 0 FAIL, 4 WARN: OCR found typeset text in screenshots as expected; banding on the flat dark panel; alpha edges on the two transparent renders; hero mild-upscale 1.27x). Type audit PASS.
Contrast (computed): ink on zinc 9.3:1, muted on zinc 5.5:1, muted on raised zinc 6.2:1, panel text 12.3:1, panel muted 7.5:1, rice-lt on panel 7.9:1, step numerals (pipe teal, 40 px) 3.9:1 large-text, input-grade border 3.0:1.
Scroll-stop line: a designer would save it for the drawing sheet: a real exploded axonometric with live HTML callouts and a season chart that ends in one green word.
