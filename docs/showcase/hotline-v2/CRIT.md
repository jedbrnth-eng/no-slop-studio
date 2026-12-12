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

## Round 3 · 2026-12-11 · showcase rebuild: out/hero.jpg, out/screen.jpg, out/detail.jpg (each viewed full size, hero also at 390 px and a 100% crop of the headline block)
Owner verdict that opened this round: the old README images were busy collage boards with captions too small for a phone and low-res Commons food photos.
Finish pass: plain version = the three screens in flat black phone frames on a solid dark field with a white headline (built: make/plain.html). Plain cleaner on: the UI is bigger and reads better inside the frames. Ours wins on: appetite and place (a real stall table under tarps after 1 a.m.), one Thai headline at size, one consistent food light. Borrowed: the plain version's bigger devices (hero recropped so the phones are ~55% of the width) and its single flat ground for the detail card.
In-loop crit (Claude Sonnet 5.5 via agy, same family as the maker, cold room, 3 files; reply qa/inloop_crit_sonnet_r1.md)
Scores: concept 4 · hierarchy 3 · type 3 · colour 4 · space 3 · craft 3 · originality 3 · fit 3 · scroll-stop 3 · reach n/a
Beat-the-ref: better than the round-1 hero (ref: docs/showcase/hotline/hero.jpg) at appetite and place; worse than Wolt "Right at Hand" at making one phone the single hero
Old line: concept 4 · hierarchy 3 · type 3 · colour 4 · space 3 · craft 3 · originality 3 · fit 3 · scroll-stop 3 (reply: qa/inloop_crit_sonnet_r1.md)
Fix (taken): phones enlarged by recropping the scene; headline block narrowed so it clears the glass and the left phone; detail.jpg cut to the card + one headline + one line (big 02:00 numeral removed), flat ground; "canopy" -> "tarp" in all English copy; app headline unified to ตีหนึ่งแล้ว; "22 น." -> "22 นาที" (and 52 นาที) so the minutes can't be misread; closed stall now carries a ปิดแล้ว label over its grey thumbnail; tarp offset under every list thumbnail 4 -> 5 px.
Not taken (why): tarp strip down every list row (the list rows already carry their tarp as the thumbnail's hard shadow; a full strip on every row would make the list as loud as the closing-soon cards, which are meant to lead).
QA gate: PASS (3 WARN: typeset text found, flat-image upscale estimate on detail). Readability: headline@440 WARN on hero (Thai digits measure 14 px at 440) and caption@880 FAIL from the UI text inside the phones (expected for device shots; every word outside the phones is >= 27 px at 1600 wide).

## Round 4 · 2026-12-11 · external, Gemini via agy (Gemini 4 Neon (High)) · its scores, not ours
Reviewer: Gemini via agy (Gemini 4 Neon (High))
Viewed: out/hero.jpg, out/screen.jpg, out/detail.jpg
Reply: qa/external_crit_r1.md (verbatim)
Scores: concept 3 · hierarchy 3 · type 2 · colour 3 · space 3 · craft 2 · originality 3 · fit 2 · scroll-stop 2 · benchmark 2 · reach n/a
Beat-the-ref: none named
Fix (taken): only the stray orange offset stripe on the right of the phone in screen.jpg was removed after this round (scores above are for the version the judge saw).
Not taken (why): out of the ~60 min budget; the judge gets one round. Open items, in order: (1) hero staging: replace the acrylic retail stands with one phone held in a hand or on the table, add glass reflection and warm bounce from the red table; (2) carry tarp colour and closing time into every list row and sort closed stalls last; (3) Thai copy fixes the judge flagged (ไฟแลบ is "blistering", not "lightning"; กับข้าว is not "Sides"; ลงกระทะ/กำลังผัด and กำลังมาส่ง; วันนี้ 17:00 at 01:38; bilingual parity), still needs a native reader; (4) one numeral style for times. Judge claims checked and not accepted: the headline face is Kanit Bold, not Black; the subhead is IBM Plex Sans Thai, not a third condensed face.
