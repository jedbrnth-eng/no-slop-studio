# Crit log: saofon

Append one block per round. Score only rendered pixels you viewed. Ship when every line scores 4+
(a 1 anywhere means rethink the direction, not polish it), with a Beat-the-ref line in every round
and at least two rounds on M/L work, one of them external (`studio.py crit-external`; also on public work).
Scores are `name N` pairs, 1-5, or `name n/a`. Your own last-round score per line counts at most external + 1.

<!-- Example round (copy below this comment, do not edit here):
## Round 1 · 2026-12-11 · out/hero.png
Weakest: type (3) - headline tracking too loose at 9:16, crowds the safe zone
Fix: -2% tracking, move to row 2 of the grid
Scores: concept 4 · hierarchy 4 · type 3 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a · benchmark 4
Beat-the-ref: better than ref 07 at palette restraint; still worse at type texture
QA gate: PASS
-->

## Generation check · 2026-12-11 · raw/*.jpg (Nano Banana 3 via Gemini.app, 4 scenes, no text)
Viewed each at full size. post_sunrise: believable PVC post, open dawn sky on the left for type, no lettering: chosen for the hero. post_dawn: clearest product detail (gauge, shield, panel, box, clamps): used in "How it works". hand_phone: phone near straight-on, flat grey screen, thumb + four fingers correct: used for the phone shot. farmer_ots: good story, phone too small to carry the UI: not used.

## Round 1 · 2026-12-11 · make/screens/fold_1440.png, fold_390.png (first build)
Weakest: hierarchy (3) - the lede and CTAs sat on the treeline and paddy at 1440, where the lede was unreadable; CTAs collided with the facts row. On 390 the copy sat on top of the post.
Fix: split the hero into a top block (headline + Thai, ink on the sky) and a bottom block (lede, CTAs, facts, white on a bottom scrim); on mobile shift the photo so the post sits at the right edge and cap the copy at 292 px.
Scores: concept 4 · hierarchy 3 · type 4 · colour 4 · space 3 · craft 3 · originality 4 · fit 4 · scroll-stop 4 · reach n/a · benchmark 3
Beat-the-ref: already beats SAOFON v1 at first-second read (big headline on a real field vs a grey drawing sheet); worse than Framework 13 at text-over-photo discipline.
QA gate: not yet run

## Finish pass · 2026-12-11
Finish pass: plain version = the category median hardware page: centred headline over a darkened full-bleed photo, white text, three feature cards, a Chart.js-style line chart with legend and gridlines. Plain cleaner on: chart (a legend + gridlines chart is calm; mine had an "88 mm" label colliding with the soil line and a dead band under the card) and section rhythm (my "How it works" photo was a short landscape beside a tall text column). Borrowed: the plain chart's restraint (removed the floating peak label, white value inside the bar, ready-line label moved under the line, title states the finding), a 4:5 photo crop to fill the column, a light cool tint instead of pure white. Now matches/beats on: hierarchy (one headline, ink on real sky instead of a darkened photo), type (Barlow Condensed at 118 px, Thai at 40 px, nothing under 24 px in the hero), finish (no empty bands at 440 px, no sideways scroll at 360/390/768/1440).

## Round 2 · 2026-12-11 · out/hero.jpg, out/phone.jpg, out/chart.jpg, out/screens/full_1440.png, full_390.png
Viewed: all three README images at full size and at 800 px; phone composite at a 100% crop of all four screen edges (no grey gap, no spill onto the bezel); the mobile data section at 390.
Weakest: craft (4) - the phone image's OCR headline check is WARN (17 px at 440): the perspective and photo make OCR miss "Plant when"; by eye it reads at 440.
Fix: none beyond the tighter 3:2 crop; logged as a known WARN.
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 5 · scroll-stop 4 · reach n/a · benchmark 4
Beat-the-ref: better than Framework 13's hero at tying the object to a decision in two languages; better than Arable at a one-glance chart; still worse than Framework at photography (generated, soft at 100% in the trees).
QA gate: PASS (7 files, 0 FAIL; WARNs: typeset text found as expected, chart pure-white fixed with a cool tint, phone upscale 1.2x on a UI screenshot)

## Round 3 · 2026-12-11 · external, Claude Sonnet 5.5 (Medium) via agy, in-loop crit · its scores, not ours
Reviewer: Claude Sonnet 5.5 (Medium) via agy, in-loop crit
Viewed: ../no-slop-studio-work/showcase2/saofon/out/hero.jpg, ../no-slop-studio-work/showcase2/saofon/out/phone.jpg, ../no-slop-studio-work/showcase2/saofon/out/chart.jpg
Reply: qa/external_crit_r1.md (verbatim)
Scores: concept 3 · hierarchy 3 · type 3 · colour 3 · space 3 · craft 2 · originality 2 · fit 3 · scroll-stop 3 · benchmark 2 · reach n/a
Beat-the-ref: none named
Fix (taken): Thai raised from a 40 px footnote to a 62 px second headline (26-28 px on 390, one line) and a Thai lede set first and heavier than the English; nav CTA replaced by a ไทย / EN language toggle and the ghost button removed, so the hero has one primary action (bilingual label); the chart's white "88" label removed.
Not taken (why): "drop the stats and nav from the hero" (a shipped product page needs nav and proof, finish-pass.md); "warped phone": the perspective is the photo's real angle, checked at 100% on all four edges; "the dot is off": it sits on the first week soil is above 35 %, which is the week the title names; "drop the green line or the blue bars": the chart has exactly two series, each labelled directly; "no RESEARCH.md": it exists, the crit prompt was run without --ref. Thai months on the README chart: the chart card is for English README readers; the page's Thai version is the place for พ.ค.-ส.ค., logged for the native reader.

## Round 4 · 2026-12-11 · out/hero.jpg, out/phone.jpg, out/chart.jpg (after the in-loop crit)
Viewed: all three at full size and at 880 / 440 via readability sheets; mobile fold at 390.
Weakest: fit (4) - Thai is now a co-headline, but the Thai copy has not been read by a native Isaan reader.
Fix: native-reader check before public (logged as an owner decision).
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 4 · originality 3 · fit 4 · scroll-stop 4 · reach n/a · benchmark 4
Beat-the-ref: better than SAOFON v1 (ref for the final crit) at first-second read and photography; worse than Framework 13 at photographic realism under a 100% crop.
QA gate: PASS (7 files, 0 FAIL, 5 WARN; type audit PASS). Readability: chart PASS; hero headline PASS 24 px @440 but caption@880 FAIL on an OCR fragment ("he" inside the 27 px button label, see qa/read_final/readability_hero.jpg); phone WARN (OCR misses the perspective headline).

## Round 5 · 2026-12-11 · external, Gemini 4 Neon (High) via agy, final judge · its scores, not ours
Reviewer: Gemini 4 Neon (High) via agy, final judge
Viewed: ../no-slop-studio-work/showcase2/saofon/out/hero.jpg, ../no-slop-studio-work/showcase2/saofon/out/phone.jpg, ../no-slop-studio-work/showcase2/saofon/out/chart.jpg
Reply: qa/external_crit_r2.md (verbatim)
Scores: concept 3 · hierarchy 2 · type 2 · colour 3 · space 2 · craft 2 · originality 3 · fit 2 · scroll-stop 2 · benchmark 2 · reach n/a
Beat-the-ref: worse than refv1hero.jpg at UI craft, outdoor daylight contrast, hardware clarity, responsive framing, and Thai typography; better than refv1hero.jpg only at placing the post in a real rice field and adding a soil-readiness chart
Fix (taken): nav links moved left beside the wordmark so the post stands in clean sky; language toggle now shows EN active (the page is the English version with Thai support lines), removing the ไทย-selected contradiction; สีฟ้า kept together (nowrap on ท่อพีวีซีสีฟ้า); LoRa jargon removed from the Thai lede (แจ้งผลถึงมือถือ); spliced bilingual CTA removed; "2 languages" stat replaced by a design value (24 readings a day); chart: one bar colour, ready line in ink drawn over the bars, one labelled 50 mm gridline as the rain scale, Thai subtitle with the Thai date (26 มิ.ย.).
Not taken (why): a separate light "soil status" app screen for the phone (the brief asks for the page on the phone; a status screen is a good next step); a looped Thai body face (IBM Plex Sans Thai Looped is the right swap, not done in this budget); the field already showing seedlings (it is the photo of the week the post said "ready", but the judge's point that it reads as already planted stands); "no RESEARCH.md": it exists in the job folder, the crit tool does not pass it to the judge.

## Round 6 · 2026-12-11 · external, Gemini 4 Neon (High) via agy, final judge round 2 · its scores, not ours
Reviewer: Gemini 4 Neon (High) via agy, final judge round 2
Viewed: ../no-slop-studio-work/showcase2/saofon/out/hero.jpg, ../no-slop-studio-work/showcase2/saofon/out/phone.jpg, ../no-slop-studio-work/showcase2/saofon/out/chart.jpg
Reply: qa/external_crit_r3.md (verbatim)
Scores: concept 3 · hierarchy 2 · type 3 · colour 3 · space 2 · craft 2 · originality 3 · fit 2 · scroll-stop 3 · benchmark 2 · reach n/a
Beat-the-ref: better than refv1hero.jpg at grounding the blue PVC post in a real Isaan paddy setting and leading with a farmer-outcome headline; worse than refv1hero.jpg at buildable hardware clarity, outdoor contrast, and unclipped readable mobile presentation
Fix (taken): Thai-first hero: Thai headline ลงนาเมื่อดินพร้อม at 104 px (the judge's suggested phrasing, native check pending) over the English line at 90 px; ไทย active on the toggle; Thai nav (วิธีใช้, ข้อมูลฤดูนี้), Thai primary CTA (ดาวน์โหลดคู่มือทำเอง) as a white button that reads on the dark water, English guide as a text link; Thai stat labels with English under; Thai lede now ดูค่าได้บนมือถือ in IBM Plex Sans Thai Looped; chart split into two panels sharing one x axis (rain mm on top with a 50 mm scale line, soil % below with the ready line), Thai + English panel titles and months (พ.ค. May...), one blue matching the bars, end value anchored to a dot; phone shot recropped to 4:5 so the screen reads at 390.
Not taken (why): a real soil-status app screen on the phone (brief asks for the page); new photography of a pre-planting field and cleaner gauge hardware (needs another Gemini batch; out of budget); Android status bar.

## Round 7 · 2026-12-11 · out/hero.jpg, out/phone.jpg (4:5), out/chart.jpg, after rounds 5-6
Viewed: hero at 1000 px and 100%, phone at 450 px, chart card, mobile data section at 390.
Weakest: craft (3) - the generated rain-gauge cap is soft at 100% and the field already shows seedlings.
Scores: concept 4 · hierarchy 4 · type 4 · colour 4 · space 4 · craft 3 · originality 3 · fit 4 · scroll-stop 4 · reach n/a · benchmark 3
Beat-the-ref: better than v1 at first-second read, Thai presence and a chart that reads at 390; worse than Framework 13 at photographic realism.
QA gate: PASS (7 files, 0 FAIL, type audit PASS). Readability: PASS on all three (hero 20.2 px headline @440, phone 27.1, chart 21.0).

## Round 8 · 2026-12-11 · external, Gemini 4 Neon (High) via agy, final judge round 3 · its scores, not ours
Reviewer: Gemini 4 Neon (High) via agy, final judge round 3
Viewed: ../no-slop-studio-work/showcase2/saofon/out/hero.jpg, ../no-slop-studio-work/showcase2/saofon/out/phone.jpg, ../no-slop-studio-work/showcase2/saofon/out/chart.jpg
Reply: qa/external_crit_r4.md (verbatim)
Scores: concept 3 · hierarchy 2 · type 3 · colour 2 · space 2 · craft 2 · originality 3 · fit 2 · scroll-stop 3 · benchmark 2 · reach n/a
Beat-the-ref: better than refv1hero.jpg at Thai-first framing, Isaan field grounding, and translating sensor data into a planting decision; worse than refv1hero.jpg at outdoor contrast, mobile framing/safe areas, visual system consistency, and hardware spec clarity
Fix (taken): none; budget spent. Stopped after three Neon rounds (2-3 on every line each round).
Not taken (why): the remaining asks are structural: a real soil-status app screen on the phone, re-shot hardware or a real photo of a built post, a pre-planting field, a Thai-only page state behind the toggle, and native Thai phrasing (its stat-label rewrites look right but need a native reader). These go to the owner as the next round. Neon still says "No RESEARCH.md is present": the crit tool does not hand it RESEARCH.md, so the benchmark line was judged without it.
