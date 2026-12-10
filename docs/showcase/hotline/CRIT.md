# Crit log: hotline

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

## Round 1 · 2026-12-10 · first renders: home r1-r2, vendor r1, tracking r1, hero r1 (each viewed full size; home header and tracking map at 100% crops)
Weakest: space (2) - every screen hid its own states: the closed stall sat under the tab bar on home, the sold-out dish under the cart bar on vendor, and on tracking the stall pin hid under the top buttons while the rider marker sat on the road label. The hero stacked the phones over each other and clipped the third at the right edge.
Fix: home: closing-soon cards cut to an 84 px photo with distance moved into the canopy, the long list became compact rows sorted by distance so busy and closed states land above the fold; vendor: hero 262 → 226 px, canopy line shortened, menu rows tightened; tracking: map taller (420 px), sheet starts at 384, road redrawn at 27.8° so its label clears the buttons, stall pin moved off the label; hero: phones 504 px wide, no overlap, 30 px off the edge.
Also: the feature card on home showed khao kha moo under a kra pao stall's name (wrong photo, caught on the full-size view); swapped to the stall's own dish.
Scores: concept 4 · hierarchy 3 · type 4 · colour 4 · space 2 · craft 3 · originality 4 · fit 4 · scroll-stop 3 · reach n/a
Beat-the-ref: better than ref 34 (Grab) at night and at saying when a stall closes; worse than ref 10 (Ratchada aerial) at the sheer pull of the colour, the hero backdrop is a flat tile pattern, not a roof
QA gate: FAIL (vendor.png upscale 2.22x, see Round 2 note)

## Round 2 · 2026-12-10 · out/home.png, out/vendor.png, out/tracking.png (full size + 100% crops of header, menu rows, map), out/hero.jpg (full + right-half 100% crop), 360 px renders of all three
Weakest: craft (4) - at 360 px the vendor menu ran off the right edge and the home wordmark plate wrapped to two lines; fixed (thumb column clamp(72px, 22.5vw, 88px), minmax(0,1fr) text column, nowrap wordmark, ellipsis on the address, nowrap on ไข่ดาว so Thai never breaks inside the word). Hero backdrop now reads as two-pitch tent roofs (lit side / shade side per block), which was the Round 1 complaint.
Fix (left for a next pass): the map is drawn, not a real tile map, so it is honest but simple; the rider dot loop is described in DIRECTIONS but a still can't show it.
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 10 at use (the tarp colour is the navigation and the closing time is on every stall) and better than refs 37/49 (the dark food-app median) at appetite and place; still worse than ref 04 (Yaowarat signs) at the raw intensity of real light, a screen can't glow like a sign and we chose not to fake it
QA gate: FAIL on one file, a false positive: vendor.png reads "upscaled ~2.22x" because the upscale check fires on any text-heavy @2x UI render (repro in CREDITS.md / report). Every other check is clean: no house-default, no violet/neon, type audit PASS, no horizontal overflow at 360 or 390.
