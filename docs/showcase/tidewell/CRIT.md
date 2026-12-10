# Crit log: tidewell (SOUR SOI)

Append one block per round. Score only rendered pixels you viewed. Ship when every line scores 4+
(a 1 anywhere means rethink the direction, not polish it), with a Beat-the-ref line in every round
and at least two rounds on M/L work. Scores are `name N` pairs, 1-5, or `name n/a`.

## Look-dev notes before round 1 · make/test1-4 sheets (540x960 stills, viewed)
Not a scored round. Found and fixed before the first full render: everything pastel under AgX
Base (backdrop rendered (223,145,151) against token #CF4761), so AgX Punchy at -0.55 EV + rose saturation 1.25
(now (192,91,101)); pod was a fat leaf blob (1:2) so redrawn at tamarind proportion (0.46 x 0.098 m, 5 bulges,
blunt ends); `strip()` only offset in x so horizontal branch and rachis strips rendered as hairlines (fixed to a
true normal offset); can stuck out of the pod's bent centreline (can moved onto the bend); burst finished in two
frames (0.55 s expo) so the halves were never seen (now 0.9 s cubic out, slide 0.36 m); the 8.0-12.5 s stretch
had nothing new (added chili-salt flakes on the send-trigger line and a slow creep-in).

## Round 1 · 2026-12-10 · out/reel.mp4 r1 (make/reel_r1.mp4): sheets r1_1fps.jpg, r1_first3.jpg, frame 0 full size, f0330 at 100%
Weakest: craft (3) - the pod shell is a flat pale beige cut-out with four straight pencil lines; at full size it reads as a slug or a feather, not a brittle tamarind shell, and it is lower contrast against the rose than the can is. Pulp fibre strips poke past the pod outline at the tips; chili flakes fall across SOUR SOI on the final mark; the camera is centred on x=0 while the can sits on the pod's bend, so the can drifts right in the close-up.
Fix: shell val 0.78 / sat 1.05 (reads cinnamon, not beige or orange), 10 long torn darker patches on the shell (ref 09 mottling), veins darker and kept inside the silhouette, fibres shortened inside the pulp, camera x follows the can during the push, flakes fall beside the can (1 in 7 crosses it).
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 3 · originality 4 · fit 4 · scroll-stop 3 · reach 4
Beat-the-ref: better than ref 34 at designed, moving paper layers with real shadows on the beat; still worse than ref 09 at the shell's material truth (it looks cut from card, not grown)
QA gate: PASS (video_qa r1: -14.0 LUFS, LRA 7.7, TP -2.7 dBTP after replacing loudnorm's dynamic mode, which first gave LRA 2.7 and TP -0.5 = FAIL)

## Round 2 · 2026-12-10 · out/reel.mp4 final (r2 full render + r3 re-render of 6.0-14 s): out/sheet.jpg, out/hero.jpg, frame 0 full size, loop seam pair (last vs first frame), 6.2 s burst full size, 11.0 s 100% crop of can + slip
Mid-round fix: at 11.0 s the creep-in pushed the can lid under the send-trigger slip (viewed at 100%); close framing moved to centre y 890, creep 10% -> 6%, slip s5 tightened (top 274 px, big line 88 px). Re-viewed: lid clear, slip top inside the 269 px safe line.
Weakest: originality (4) - the payoff stretch (8-12.5 s) is a well-made can on a backdrop; the paper world does its best work in the first six seconds and the burst, and the close-up pulp fibres read as straight sticks rather than tamarind strings.
Fix: next pass (not done): curl the fibres and let two of them stretch between the halves during the setback so "sticky" is drawn, not just written; that would also give the 4.0-5.0 s crack a reason to snap back.
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4 · reach 4
Beat-the-ref: better than ref 34 (cut-paper collage diorama) at designing every layer and shadow and timing them to a 120 BPM grid with a payoff, and better than the Dribbble craft-soda median at owning a story instead of a bubble wordmark; still worse than ref 09 at the pulp's sticky, fibrous material truth
QA gate: PASS (video_qa --target reels: 1080x1920, 30 fps, 14.0 s, -14.0 LUFS, LRA 7.7 LU, TP -2.7 dBTP, no borders, no black open, no freeze, frame-0 text "what's in the"; image gate 3 WARN = OCR finding real typeset type, house-default oatmeal field 1%)
