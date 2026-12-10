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

## Round 3 · owner review of v1 (2026-12-11)
Weakest: colour (2) - owner: "the color scheme in general seems a bit Claude like". Correct: oatmeal paper, rust serif numeral, mono micro-caps is the house default, and no ref supplied the paper. Round 2's colour 5 was the model agreeing with itself
Fix: new direction 3. Field and accents sampled from taxi and benjarong refs, mono dropped, product recoloured in Blender
Scores: concept 4 · hierarchy 5 · type 4 · colour 2 · space 4 · craft 4 · originality 2 · fit 4 · scroll-stop 3 · reach n/a
Beat-the-ref: worse than ref 41 at colour conviction; it borrowed a look instead of a place
QA gate: v1 now WARNs house-default (74% oatmeal field)

## Round 4 · v2 poster (viewed full size; crops of the rims at the split, the numeral, the shadow edge, the spec table)
Weakest: craft (4) - the lit side of the pink enamel washes slightly toward salmon; rails still flat grey
Fix: shipped as is; next pass bakes a brushed-steel texture and a second softbox on the shadow side
Scores: concept 5 · hierarchy 5 · type 4 · colour 5 · space 4 · craft 4 · originality 5 · fit 5 · scroll-stop 5 · reach n/a
Beat-the-ref: better than ref 41 because the livery becomes a grid and a colourway; still worse than ref 05 at material wear
QA gate: see qa/qa_report.json (house-default PASS)

## Round 5 · v3 r3/r4 poster (render v5a, lens 62) · viewed full size; 100% crops of the rim chips + left bracket, the sub copy + English line, the launch strip, the grain on the enamel
Weakest: type (3) - in r1 the ั้ of ชั้น was cut by the top edge and น touched the grip; r3 fixed both, but the stacked mark still sat ~40 px from the edge, and the English sentence widowed "3 ×"
Fix: headline down 22 px, `&nbsp;` in the spec; grain layer (16% overlay) after QA WARNed grain 0.49 DN + 11% banding on the flat wall
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 3 · originality 4 · fit 4 · scroll-stop 4 · reach 4
Beat-the-ref: better than ref 41 because the livery is now the real set the product stands in (bounce and shadow are real); still worse than ref 05 at material truth: the strap ends as two legs on the floor
QA gate: PASS (house-default PASS, grain 1.24 DN)

## Round 5b · external, cross-family (Gemini via `agy`, blunt Bangkok AD prompt) on v3 r4 · its scores, not ours
Weakest: craft (2) - "mechanically impossible pinto": strap legs stop at the floor with no cradle under the bottom tier; the blue grip hangs under the bar; the rim chips read as render glitches. Also hierarchy/fit 2: the English translation of the pun kills the joke and reads like museum wall text; `IG @samchan.bkk` is redundant on IG; ชั้น repeated three times in four lines
Fix (taken): cradle bar under the bottom tier, grip rebuilt as a sleeve around the bar, chips cut from 4 to 2 with a dark blue-grey ground coat, English sentence replaced by one Thai spec line + the Latin wordmark, "IG" dropped, sub copy changed to หมูกรอบ, headline 4.8% from the top. Not taken: "crack a tier open / style it with real pork" (a fair idea for the next shot, but this is a pack-shot launch); "pick cream as the backdrop" (that is the house default this job exists to avoid)
Scores: concept 3 · hierarchy 2 · type 2 · colour 2 · space 2 · craft 2 · originality 2 · fit 2 · scroll-stop 2 · reach n/a
Beat-the-ref: the reviewer named no ref; on its terms the poster beat nothing yet - "polite, bloodless" stock indie-homeware layout
QA gate: n/a (crit only)

## Round 6 · v3 final (render v5, lens 64; poster r6) · viewed full size; 100% crops of the headline vs the grip (~70 px clear at 2x), the top rim chips, the cradle and brackets (clay pass + lit), the launch strip
Weakest: craft (4) - the strap's bends are still tight CAD corners and the render is cleaner than a real enamel pinto (no scuffs on the floor, no fingerprints); the colour clash the external reviewer called "two palettes fighting" is deliberate (taxi pink on a livery set), but the wall reads a touch more mustard than the lit taxi paint in ref 41
Fix: next pass, a larger fillet on the strap bends and one more stop of wall exposure; shipped as is
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4 · reach 4
Beat-the-ref: better than ref 41 at turning the livery into set, colourway and grid in one move, and better than v2 (ref 44's successor) at speaking Thai first; still worse than ref 05 at the lived-in wear of a real tiffin
QA gate: PASS (qa/qa_report.json: 0 FAIL 0 WARN; house-default PASS, oatmeal 0%)
Reach: frame 0 is the headline on a phone in under a second; send trigger is the joke (tag the friend who orders หมูสามชั้น every lunch)
