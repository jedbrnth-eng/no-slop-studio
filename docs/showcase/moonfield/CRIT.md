# Crit log: moonfield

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

## Round 1 · 2026-12-10 · front v1 (band 1,000-1,400 m) + back v1 + tote v1 (cherry ink) + render previews 01-03
Viewed: front at full size and a 100% crop of the village; back at full size; tote at full size; renders at 800x1000.
Weakest: craft (2) - the band upscaled from a 1/4 mask had a blurred halo at 600 ppi (read as glow); back: barcode digits sat on the bars, a Thai proper noun broke mid-word (ดอยอินทน|นท์), legal panel was 30 % empty; front: lat/lon ticks missing (frame bug), village label in lime on lime (invisible), "Ban Pha Mon" ran off the safe zone; render 01 was 2 stops hot and the rock floor read as grey concrete.
Fix: threshold the upscaled ELEVATION, not the mask (crisp ink edge); digits under the bars; nowrap spans on Thai names; panel shrinks to content; fixed ll() argument order so ticks exist; night-ink labels with a lime knock-out stroke on the band; band narrowed to 1,000-1,250 m so it reads as two lit fields instead of half the map; lights cut ~4x; rock material wiring fixed (Mix node colour sockets) and specular lowered.
Scores: concept 4 · hierarchy 3 · type 3 · colour 4 · space 3 · craft 2 · originality 4 · fit 4 · scroll-stop 3 · reach n/a
Beat-the-ref: better than look-only 62/68 (topo wallpaper) at meaning - a real, labelled hill; still worse than ref 39 (USGS quad) at label hierarchy and clean line weights
QA gate: not run yet

## Round 2 · 2026-12-10 · out/moonslope_{front,back}.tif (soft proofs), print/ tote films + mockup v3, out/bag_render.png (3200 render, 1600 output)
Viewed: both faces as CMYK soft proofs with the dieline overlay, 100% crops of the band edge, village, title block and back panel; tote art at full size; tote mockup at 1600x2000 (final whole-bag crop) and a 100% crop; hero render at full size and a 100% crop of the wordmark area.
Weakest: craft (4) - the render's bag ground prints as charcoal (#1F241D after Generic CMYK + black point compensation) and reads greyer than the deep terrace-night on screen; the soft key leaves a pale sheen patch on the left of the bag that a real matte film would show more weakly. Tote: the first mockup crop was 40% natural canvas and tripped house-default; re-cropped to the whole bag in the photo's real white studio surround (canvas 28%, house-default PASS, pure-white WARN instead). The accent is lime, not clay.
Fix (next pass, owner call): proof on the printer's real profile (HP Indigo / ePac or the converter's GRACoL) before chasing the ground colour; for the render, a flag on the key's left edge to break the sheen.
Scores: concept 5 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 39 (USGS Hamilton quad) at one-idea clarity - the only bright ink on the sheet is the data the buyer needs (where the coffee grew) - and better than look-only 68 (stock topo pouch) because every line is a real 40 m contour of Doi Inthanon with real names; still worse than ref 39 at label density and than ref 16 (Hiroshige) at colour subtlety
QA gate: see qa/ (print_check: front TIF + PDF PASS, back PDF PASS, back TIF WARN = 100K overprint on the panel tint, explained in the report; tote films PASS; image gate on render + mockup: 0 FAIL, 2 WARN = mild-upscale estimate 1.23x/1.27x (render is a 2x Lanczos downsample of a 3200x4000 Cycles frame; 100% crops checked) and pure-white surround on the mockup)

## Round 3 · 2026-12-10 · out/moonslope_front.tif (rebuilt), make/pack/front_full.png, out/bag_render.png (3200 render -> 1600)
Viewed: the round-2 hero at full size (Thai name ดอยเดือน sitting on the M's baseline, its first letter wrapped out of view by the bag's curve; a pale smoke-like smear over the upper left of the film); the rebuilt flat front at a 100% crop of the title block; a before/after material preview pair; the final render at full size and a full-res crop of the title block.
Weakest: craft (3, round-2 hero) - two faults. (1) Title block: in the flat art the Thai name's ascenders sat ~1 mm under the wordmark, and with the bag turned -12 deg the belly curve wrapped the left 3-4 mm out of view, so the Thai read as "อยเดือน" jammed against the M. (2) The haze was not smoke or volume: the film had a cloth sheen lobe (0.15), specular 0.42 and a roughness broken up by 0.16 of noise, so the big moon key reflected as a patchy pale cloud.
Fix: title block rebuilt in build_pack.py: wordmark 25.6 -> 21.6 mm, the whole block indented 14 -> 18 mm, Thai name on its own line with a measured 4.3 mm gap under the wordmark glyphs (pixel scan of the 600 ppi art), net weight and scale bar aligned to the same 18 mm right edge; print file regenerated and print_check rerun (front TIF + PDF PASS, 275% max ink). Film: sheen 0, specular 0.30, roughness +0.12 with 0.05 noise, so the key is one broad dim falloff like soft-touch matte film; bag turned -7 deg instead of -12. Soft proofs now come from a script (make/scripts/softproof.py, matches the round-2 proofs to 0.1 DN).
Scores: concept 5 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 39 (USGS quad) at one-idea clarity, and now the bilingual title reads as a real lock-up (English mark, Thai name under it) instead of a collision; still worse than ref 39 at label density and than ref 16 (Hiroshige) at colour subtlety
QA gate: PASS (print_check: front TIF + PDF PASS, back TIF + PDF PASS; image gate 0 FAIL, 2 WARN = upscale estimate 1.27x on the 2x Lanczos downsample, 100% crops checked, and the pure-white surround on the unchanged tote mockup)
