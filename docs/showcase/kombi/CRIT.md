# Crit log: kombi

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

## Round 0 · 2026-12-10 · out/logo/primary.svg, out/apps/shutter.png (first renders, before the hero)
Viewed: primary lockup at 1400 px, monogram at 800 px, shutter elevation full and fascia crop at 100%.
Weakest: type (2) - Thai อู่น้อย set at 9.2u collided with the stencil descriptor; on the shutter the phone ran off the hoist panel and the painted plate sat on top of the Thai.
Fix: Thai to 6.4u matched to the wordmark stroke, descriptor right-aligned on the Thai baseline; phone panel `flex-shrink:0`, 60 px Kanit; plate moved down-right, 300 px.
Scores: concept 4 · hierarchy 3 · type 2 · colour 4 · space 3 · craft 2 · originality 4 · fit 4 · scroll-stop 3 · reach n/a
Beat-the-ref: better than refs 66/74/82 (garage badge median) at owning one real part instead of crossed tools; worse than ref 09's real fascia at reading from the street, because the phone panel broke.
QA gate: not run yet

## Round 1 · 2026-12-10 · out/hero.jpg (v1: 4-up application row)
Viewed: full hero at 2400 px, 100% crops of the lockup and the lower row; card spread, IG post, invoice, patch each at full size.
Weakest: originality (3) - the lower half was four equal thumbnails in a row on grease: the template identity-sheet grid (ref 69, Avoid) and the gate's card-grid signal waiting to happen. Labels collided with the card and the patch.
Fix: break the row: shutter bleeds off the left and bottom edges, the IG post rises over the tarp band, cards overlap and stagger, the patch cloth bleeds off the right; one caption line in the field instead of four labels; cards shown trimmed (no bleed) in the sheet.
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 3 · craft 4 · originality 3 · fit 4 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 69 (swatch-circle identity sheet) at showing the brand in use; still worse than ref 61 (the key sign) at saying "trade" in one silhouette, because the lower row was busy.
QA gate: FAIL (resolution on 1080 social exports, upscale false positives on flat vector art, wall mockup 980 px)

## Round 2 · 2026-12-10 · out/hero.jpg (final), out/applications.jpg, out/mock_gate.jpg, out/apps/*
Viewed: hero at 2400 px plus a 100% crop of the lower right (post, cards, patch, avatar, palette); applications sheet at 2400 px; gate mockup at full size; IG post at 1440 × 1800; CMYK card back as a soft preview; logo_check sheets for primary and monogram.
Changes this round: tarp darkened #2F6FBA → #2D6BB4 so tarp-white text passes 4.66:1 (brand_check said 4.40); shutter/fascia/pillars got a fine material noise (zinc and enamel are not flat) which also cleared the gate's banding and grain warnings; IG post photo switched from the car-parts pile to the CC0 chain-and-wire-rope shop (ref 51) because a chain-swap offer over gearboxes was the wrong picture; social masters exported at 1.33-2x; card back small type rebuilt as K only in the CMYK TIFF; second mockup (enamel board on the accordion gate, ref 10) cropped to drop a bystander.
Weakest: craft (4) - the gate-board mockup still reads slightly pasted (mockup.py has no solid-object mode, so the board is lit by hand) and the painted "30 M" on the wall sign is faint at hero size. The post photo is industrial chain, not a motorbike chain. Each is a 4, not a 3: the wall sign is the hero proof and it reads as paint on plaster at 100%.
Scores: concept 5 · hierarchy 4 · type 4 · colour 5 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 61 (locksmith's key sign) because the part also spells the name (OO) and the tarp ties it to one soi; better than ref 09 (a real Bangkok shop fascia) at reading from a bike: Thai first, phone in hoist yellow; still worse than ref 54 (brushed ห้ามจอด) at hand texture: Kanit is a font, and the brief's owner decision is to pay a sign painter for the shutter.
QA gate: PASS (studio.py qa: 9 images 0 FAIL / 8 WARN, 7 of them OCR "typeset text found" notes, plus avatar-centred and invoice pure-white (printed on white paper, on purpose); type audit PASS; card TIFFs PASS print_check; patch PASS print_check --process embroidery; logo_check: no FAIL on any mark)
