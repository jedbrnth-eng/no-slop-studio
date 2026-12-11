# Crit log: tarot

Append one block per round. Score only rendered pixels you viewed. Ship when every line scores 4+
(a 1 anywhere means rethink the direction, not polish it), with a Beat-the-ref line in every round
and at least two rounds on M/L work, one of them external (`studio.py crit-external`; also on public work).
Scores are `name N` pairs, 1-5, or `name n/a`. Your own last-round score per line counts at most external + 1.

<!-- Example round (copy below this comment, do not edit here):
## Round 1 · 2026-12-11 · out/hero.png
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 07 at palette restraint; still worse at type texture
QA gate: PASS
-->

## Round 1 · 2026-12-11 · out/card.png, banner/banner-1280x640.png, presentation.jpg (viewed at full, 880, 440)
Weakest: craft (3) - hood was red on the red frame and sank into it; title overflowed the banner box; np.roll wrapped robe pixels to the banner top
Fix: hood moved to the periwinkle plate; banner title 170 px in a 920 px box; shifts without wrap
Scores: concept 5 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 3 · originality 4 · fit 4 · scroll-stop 4 · reach n/a
Beat-the-ref: the ref's frame break is decoration; ours is the joke (the slop leaves the frame), and the title box is the brand name. Worse than the ref at line life (traced generator line vs a real hand)
QA gate: WARN (house-default bone on the card; typeset text)

## Round 2 · 2026-12-11 · after fixes (self only, no outside crit run: agy is off-limits for this job)
Weakest: craft (4) - small icon features look crude above 32 px
Fix: small cut only ships at 16-32; 512 icon keeps the drawn face
Scores: concept 5 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4 · reach n/a
Beat-the-ref: same as round 1
QA gate: banner PASS, card/presentation WARN (see NOTES)
