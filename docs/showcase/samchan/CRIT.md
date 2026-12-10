# Crit log: samchan

Append one block per round. Score only rendered pixels you viewed. Ship at 4+ on every line, no 1s,
and at least two rounds on M/L work.

<!-- Example round (replace):
## Round 1 · <date> · <file viewed>
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 07 at palette restraint; still worse at type texture
QA gate: PASS
-->

## Round 1 · lit render r1 + poster r1 (viewed at full size and 100% crop)
Weakest: craft (2) - product render clipped as a rectangle (shadow edge visible), rim green reads mint not enamel green, Thai tone mark touches the rim rule
Fix: darker enamel green, use the opaque render as page background, drop the Thai wordmark 38 px
Scores: concept 4 · hierarchy 4 · type 3 · colour 3 · space 3 · craft 2 · originality 4 · fit 4 · scroll-stop 3 · reach n/a
Beat-the-ref: better than ref 25 at hierarchy; still worse than ref 05 at material truth
QA gate: not run

## Round 2 · lit3 render + poster (viewed full size, crops of wordmark, handle, footer)
Weakest: craft (4) - steel rails read flat light grey rather than brushed; joins at the strap show tiny seams up close
Fix: next pass, brushed-steel texture baked into the GLB (procedural nodes don't survive glTF export)
Scores: concept 4 · hierarchy 5 · type 4 · colour 5 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 25 at bilingual hierarchy and a usable spec system; still worse than ref 05 at material wear
QA gate: PASS (1 WARN: OCR found text; it is real typeset type, not generated lettering)
