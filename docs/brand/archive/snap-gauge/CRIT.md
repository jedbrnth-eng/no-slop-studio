# Crit log: brand

Append one block per round. Score only rendered pixels you viewed. Ship when every line scores 4+
(a 1 anywhere means rethink the direction, not polish it), with a Beat-the-ref line in every round
and at least two rounds on M/L work. Scores are `name N` pairs, 1-5, or `name n/a`.

Lines used: concept, mark, type, colour, space, craft, originality, fit, scroll-stop (reach n/a: a repo header
and link preview, not a feed post).

## Round 1 · 2026-12-10 · maker · out/banner.png v1 (mark left, name + line + GO/NO GO legend right, enamel grain plate), out/icon-512.png v1 (u=32 grid, notch + GO step)
Viewed: banner at full size, at 830 and 400 px wide, 100% crop of the 2x; icon at true 16/32 px and x12 magnified; logo_check sheet.
Specificity: authored (an n-shaped snap gauge with a red NO-GO anvil only fits a pass/fail tool).
Slop count: 2 (logo-left/text-right centred lockup is the OG-card template; legend chips under the line read as chart furniture).
Weakest: space (2) - centred lockup with equal margins.
Scores: concept 3 · mark 3 · type 3 · colour 4 · space 2 · craft 3 · originality 3 · fit 3 · scroll-stop 3 · reach n/a
Beat-the-ref: better than ref 07 (Unifeel ad) at reading as a letter at 16 px; worse than ref 07 at scale and conviction: the ad lets the tool fill the page.
QA gate: not run yet (round 1 was a look before the external round)

## Round 2 · 2026-12-10 · external, Gemini family via agy CLI (headless, fresh conversation, cold) · its scores, not ours
Files it saw (scratch dir holding only these): banner.png, icon-512.png, icon-32.png, icon-16.png (round-1 versions). Prompt: make/crit_prompt.txt (brief one-liner, audience, anchors; none of our idea sheet or scores). Raw: make/crit_r1_agy.md + crit_r1_agy.json.
Scores: concept 3 · mark 3 · type 3 · colour 3 · space 2 · craft 2 · originality 3 · fit 3 · scroll-stop 3
Beat-the-ref: better than ref 07 at surviving 16 px; worse than ref 07 at scale and at telling you it is a gauge (the crit read it as a doorway with a bookmark).

<details><summary>Verbatim external crit, round 1</summary>

## Score Breakdown

- **concept (3):** There is a real idea underneath—a Go/No-Go limit gauge standing in for a QA gate that rejects median AI output. What holds it back from 4: the idea is not visible in the mark alone. Oriented mouth-down, the silhouette reads as a chunky lowercase `n`, a doorway, or a magnet with a red bookmark stuck inside; without decoding the 18 px legend at the bottom right, almost no developer or digital designer will recognize a machinist's snap gauge.
- **mark (3):** Built cleanly on a 16-unit grid so straight edges pixel-snap cleanly at 32 px and 16 px, and the outer mass is distinctive. What holds it back from 4: it fails the one-colour / reversed test outright—the red block sits flush against both the top arch and right leg with zero gap, so in single-colour black or reversed white it fuses into a lumpy, chipped `n`. At real 16×16 (`icon-16.png`), the 1 px yellow gap beneath the red bar and the 1 px inward step on the lower-right foot read as stray rendering blips rather than a precision stepped jaw.
- **type (3):** The wide, squared-bowl industrial display face has a defensible voice, pairs sensibly with the neo-grotesque body face, and nothing is clipped. What holds it back from 4: (1) the `■ GO / ■ NO GO` legend is only 18 px tall (~12 px cap height) on a 1280 px canvas—shrinking to ~8 px caps in an 830 px GitHub README and ~5 px unreadable mush in Slack/X link cards; (2) the left margin of the text stack drifts 5 px from top to bottom (`No-Slop` at `x=575`, `Design` at `x=572`, `■ GO` at `x=570`); (3) the leading in `No-Slop / Studio` is too tight, letting the `p` descender drop right into the vertical zone of `Studio`'s top line.
- **colour (3):** Avoids every banned AI default and uses an industrial safety-ochre + near-black base pair (10.06:1) with a signal red that has a clear semantic job. What holds it back from 4: contrast fails on the accent—`#c8262c` on `#e5b638` measures 2.94:1 (below the 3:1 WCAG graphical-object floor), making the 13×13 px red legend swatch look muddy on the mustard ground and softening the red anvil inside the mark.
- **space (2):** Pure default centered lockup in a 2:1 box. The whole composition sits dead-center with equal ~155 px padding on all four sides (`left=154`, `right=153`, `top=155`, `bottom=162`), with the text block artificially stretched via loose row gaps (52 px and 36 px) just to match the 321 px height of the mark. There is no purposeful asymmetry, crop tension, or compositional grid.
- **craft (2):** Fails at 100% on `banner.png`. The background has a heavy procedural embossed drywall/paper bump texture tiled with mirror reflection on a 460×460 grid, leaving glaring vertical and horizontal Rorschach seams across the canvas at `x=460`, `x=920`, and `y=460` (most obvious in the yellow above/below the mark's right leg and above `No-Slop`). Worse, flat digital vectors float on top of this lumpy bump filter with zero material integration, and the icons (`icon-512/32/16.png`) are completely flat—so banner and icon don't even share a surface language.
- **originality (3):** Dodges the usual AI-slop tropes and brings an uncommon metrology metaphor instead of another sparkle/grid/terminal icon. What holds it back from 4: the banner layout is the single most generic GitHub OG template (square mark left, 3-tier text stack right, centered), and without the legend the mark sits too close to dozens of generic geometric `n`-arch / doorway monograms.
- **fit (3):** The unsentimental workshop tone and headline (*"Design like a studio, not a prompt."*) fit a skeptical GitHub dev/designer audience. What holds it back from 4: a tool whose whole premise is fighting slop with real typography and QA gates cannot ship a banner with mirrored procedural texture seams, a 5 px misaligned text axis, and an unreadable micro-legend without undermining its own credibility on sight.
- **scroll-stop (3):** The bold ochre-black-red field cuts through dark-mode and neutral tech feeds for a split second. What holds it back from 4: there is no self-evident visual hook once your eye lands. Because the Go/No-Go gauge doesn't register on contact and the layout reads as a standard repo header card, nothing makes a designer stop or drop it into a group chat.

---

## Direct Answers

**(a) What the idea is (from the pixels alone):**
An inverted Go/No-Go snap gauge doubling as a chunky lowercase `n`—the wide mouth passes real studio work while the red inner stop blocks median AI output—except from the pixels alone it reads first as a black arch/`n` with a red bookmark until the tiny legend explains it.

**(b) Does any of it look AI-made, and where exactly?**
Not Midjourney/DALL-E gloss, but parts look distinctly **agent-scripted / programmatically generated**:
1. **`banner.png` background (entire canvas, seams at `x=460`, `x=920`, `y=460`):** The heavy reflect-tiled bump/stucco filter slapped behind flat crisp vectors screams automated "add tactile paper texture" post-processing rather than art direction.
2. **`banner.png` layout & copy structure (`x=154..1126, y=155..477`):** The dead-centered icon-left / stacked-text-right 2:1 card, combined with the textbook LLM antithesis rhythm (*"Design like a studio, not a prompt."* + *"NO GO: the median"*), feels like a scripted OG-card template.
3. **The mark (`icon-512.png`, right inner wall `x=288..351`):** Looks like a programmer's literal diagram of a stepped tolerance spec rather than an identity designer's distillation—especially the flush red rectangle with no monochrome separation.

**(c) The three worst problems and concrete fixes:**

1. **Mirrored procedural drywall texture on `banner.png` (entire background; literal mirror seams at `x=460`, `x=920`, `y=460`).**
   - **Fix:** Delete the embossed bump texture completely. Use a clean, flat calibrated colour field matching `icon-512.png` (or, if texture is genuinely wanted, apply subtle 1.5–2% monochrome grain across a single non-tiling 1280×640 layer with zero emboss/bump, and keep the surface consistent across banner and mark).

2. **Mark collapses in one colour and doesn't read as a Go/No-Go gauge at 512 px or 16 px (`icon-512.png`, `icon-32.png`, `icon-16.png`, and `banner.png` left `x=154..474`).**
   - **Fix:** Separate the red NO-GO stop from the black frame with a real structural gap (≥ 1 grid unit = 32 px on 512 px) or build the Go/No-Go step purely in the silhouette so the mark survives 1-colour black and reversed white. Orient the C-frame horizontally (opening right or left, like an actual snap gauge—not an `n`/doorway) so the stepped jaws read immediately as a gauge, and eliminate 1-unit slivers/steps so every feature at 16×16 is at least 2 px wide/tall.

3. **Generic centered OG-card layout with an illegible 18 px legend and drifting text alignment (`banner.png` right column `x=570..1126, y=155..477`, and uniform ~155 px outer margins).**
   - **Fix:** Break the centered picture-frame layout—anchor or crop the oversized gauge mark asymmetrically on a real grid (e.g., bleeding off the left/bottom edge so the jaw physically frames or "gauges" the type column). Either cut the redundant bottom legend entirely or elevate `GO / NO GO` into a real typographic scale (≥ 28–32 px cap height) with passing contrast (e.g., deepen red to `#b41d24` and brighten ochre to `#f0c43c` for ≥ 3.8:1). Open wordmark leading by 12–16 px so the `p` clears `Studio`, and optically align every line in the text stack to one strict left axis.

</details>

Fix (taken):
- Grain plate removed: the mirror-tiled high-pass of the Nano Banana enamel study (s2) left seams at x=460/920, y=460 at 1x. Field is now flat #E5B638, same surface as the icon.
- Mark rebuilt on an 8-unit grid (u=64): every feature is 2 px or more at 16 px; the 1 px notch and GO step are gone; the stepped throat (NO-GO anvil 1u x 2u) is in the silhouette itself, so one colour keeps the gauge.
- Banner recomposed: the mark at 1u = 96 px bleeding off the bottom, type on the mark's own rows (cap top = mark top, Studio baseline = cavity ceiling); legend cut; NO GO / GO stamped on the frame like a real gauge (refs 04, 05).
- Red moved from #C8262C to a ref-06 tone with >3:1 on yellow; leading opened so the p clears Studio; left edges optically aligned to one axis.
Not taken (why):
- "Orient the C-frame horizontally like a real snap gauge": the n is the only-us part of the idea (No-Slop) and the reason the mark works as a letter; turning it sideways makes a generic C. Kept the n, made the gauge read through the stepped throat and (round 6) lead-in jaws.

## Round 3 · 2026-12-10 · maker · out/banner.png v2 (cropped giant mark, stamped NO GO / GO), out/icon-512.png v2 (u=64 grid)
Viewed: banner full size, 830/400 px, 100% crop of the stamps at 2x; icon at 16/32/64/128 real size and magnified; logo_check sheets (mark and tile) both PASS.
Specificity: authored. Slop count: 1 (tagline "X like a Y, not a Z" cadence, flagged by the external round).
Weakest: space (3) - 170 px gap between name and line; type (3) - line is small for a link card.
Scores: concept 4 · mark 3 · type 3 · colour 4 · space 3 · craft 4 · originality 4 · fit 3 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 07 at scale (the tool now owns the frame) and at 16 px; still worse at telling a stranger what the object is without the stamps.
QA gate: PASS (0 FAIL; WARN only: typeset text found, grid-aligned edges read as jpeg-blocks)

## Round 4 · 2026-12-10 · external, Gemini family via agy CLI (headless, fresh conversation, cold) · its scores, not ours
Files it saw (scratch dir holding only these): banner.png, icon-512.png, icon-32.png, icon-16.png (round-2 versions). Prompt: make/crit_prompt.txt (brief one-liner, audience, anchors; none of our idea sheet or scores). Raw: make/crit_r2_agy.md + crit_r2_agy.json.
Scores: concept 4 · mark 3 · type 3 · colour 4 · space 3 · craft 4 · originality 4 · fit 3 · scroll-stop 4
Beat-the-ref: better than ref 07 at scale and at 16 px; worse than ref 04 (the real gap gauge) at reading as a tool: our legs read as architecture.

<details><summary>Verbatim external crit, round 2</summary>

### Score Breakdown

- **concept (4):** One clear idea is visible in one named element: a machinist's Go/No-Go snap gauge (doubling as a blocky `N` arch) representing pass/fail quality gates. Held back from 5 because orienting the gauge upright and cropping the mouth off the bottom turns it into a grounded archway at first glance—without squinting at the small `NO GO`/`GO` stamps, a stranger sees an arch with a red rectangle rather than a metrology gauge, and the standalone icon loses the gauge cue almost completely.
- **mark (3):** Bold, drawable from memory, and pixel-grid snapped cleanly at 16 px and 32 px. Held back from 4 by two failures: (1) `#af1418` sits flush against `#0a1112` at only 2.66:1 contrast (luma 67 vs 15), so at real 16 px (`icon-16.png`, red block is 2×4 px) the dark red stop-block collapses visually into the right black leg; (2) because the red block butts directly onto the black inner ceiling and right wall with no gap or structural break, single-colour/reversed reproduction fuses the accent into the frame with no defined monochrome treatment.
- **type (3):** The heavy extended sans on `No-Slop Studio` (68 px cap height) has an earned industrial voice and nothing clips. Held back from 4 by the tagline (`Design like a studio, not a prompt.`), which drops to a timid, anonymous regular-weight grotesque at 22 px cap height (~7 px at 400 px link-card width), by the `NO GO` / `GO` markings at 18 px (~5.6 px at link-card width—illegible), and by unkerned display pairs in `Studio` (`St` is 6 px tight while `di` opens to 13 px).
- **colour (4):** Strong base pair (`#e5b638` safety ochre + `#0a1112` blue-black ink, 10.06:1 contrast) plus one accent (`#af1418` reject crimson, 3.77:1 on ochre) with an actual functional job, completely free of AI palette clichés. Held back from 5 because `#af1418` is too dark where it directly abuts `#0a1112` (2.66:1), dulling the signal-red snap at small icon sizes.
- **space (3):** Built on a real, nameable modular grid (48 px margin, 192 px legs/throat, 96 px red anvil and gutter, horizontal datums at `y=104`, `296`, `488`) with purposeful left-heavy asymmetry and bottom bleed. Held back from 4 by dogmatic grid-math overriding optical grouping: aligning the tagline baseline to the bottom of the red block (`y=488`) leaves a dead 170 px mustard gulf below `Studio`, and `GO` (`y=575..592`, center `583.5`) sits 20 px below the optical center (`y=564`) of the cropped bottom throat, feeling cramped against the bottom edge (`48 px` below vs `87 px` above).
- **craft (4):** Clean vector edges at 100%, zero compression or aliasing artefacts, and strict integer pixel-grid snapping across `icon-512.png`, `icon-32.png`, and `icon-16.png` (no subpixel smear on any straight edge). Held back from 5 by unadjusted display kerning (`St` vs `di`, `No`) and uncompensated optical vertical placement of `GO`.
- **originality (4):** Clearly its own; easily passes the mirror test and avoids every SaaS/AI/GitHub template cliché. Held back from 5 because the right-hand typographic lockup doesn't match the conviction of the left-hand industrial graphic, keeping it below top-tier Swiss/industrial studio references.
- **fit (3):** The hard pass/fail workshop-gauge visual register fits a developer/designer audience and an anti-slop tool well. Held back from 4 because the two elements that explain the concept—`NO GO`/`GO` (18 px) and the tagline (22 px regular)—vanish into near-illegibility in X/Slack/Discord link cards (~400 px wide), the 16 px favicon's red stop-block bleeds into the black leg, and the tagline itself leans on an immediately clockable LLM copy pattern.
- **scroll-stop (4):** One named reason a designer stops: a stark safety-ochre, blue-black, and crimson cropped mechanical monolith cuts straight through dark-mode GitHub READMEs and purple/white social feeds. Held back from 5 because the Go/No-Go punchline disappears at social-card scale, leaving the wit invisible until you zoom in.

---

### (a) What the idea is (from the pixels alone)

A cropped machinist's Go/No-Go snap gauge shaped like an `N` arch, where a crimson stop-block enforces a hard pass/fail quality gate for "No-Slop Studio."

### (b) Does any of it look AI-made, and where exactly?

None of it looks like image-generator AI slop (no gradients, no cream/clay, no serif+mono cliché, no rendered artefacts). Where an **LLM/programmatic hand** still shows through:
1. **The tagline copy and styling** (`banner.png`, `x=720..1191, y=465..493`): `"Design like a studio, not a prompt."` is the textbook LLM antithesis cadence ("X like a Y, not a Z"), dropped in an unstyled, default-feeling regular sans at 22 px.
2. **Math-over-eye layout coordinates** (`banner.png`): Locking the tagline baseline to `y=488` purely to match the bottom edge of the red anvil (creating a 170 px dead gap under `Studio`), and placing `GO` at `y=583.5` (the mathematical center of an uncropped 192 px zone `488..680`) instead of optically centering it inside the cropped frame (`y=488..640`).

### (c) The three worst problems and concrete fixes

1. **Stranded, undersized, generic tagline**
   - **Where:** `banner.png`, right column (`x=720..1191`, `y=465..493`, 170 px below `Studio`).
   - **Why it hurts:** 22 px regular-weight grotesque shrinks to ~7 px in Slack/X/Discord cards, feels typographically unrelated to the chunky extended display face, sits adrift in a 170 px blank gap, and reads like an AI tagline cliché.
   - **Fix:** Move the tagline up to ~36–48 px below `Studio`'s baseline so title and subtitle lock as one unit; set it at ~32–36 px cap height in a medium/semibold grotesque (or a lighter weight of the display family) so it stays readable at 400 px card width; replace the "X, not Y" copy with a concrete studio-discipline line (e.g., naming references, QA gates, and outside crit).

2. **Illegible `NO GO` / `GO` markings and bottom-heavy `GO` placement**
   - **Where:** `banner.png`, inside the right leg of the gauge (`x=470..583`, `y=383..400` for `NO GO` and `y=575..592` for `GO`).
   - **Why it hurts:** At 18 px cap height, both stamps drop to ~5.6 px in social link cards—killing the entire Go/No-Go gauge read before a viewer ever decodes the mark. `GO` is also centered on off-canvas math (`y=583.5`) rather than the visible cropped throat (`y=564`), making it crowd the bottom edge.
   - **Fix:** Scale `NO GO` and `GO` up to ~26–30 px cap height (tightening tracking or stacking `NO` / `GO` if needed to preserve margin inside the 192 px leg) so they survive 400 px link cards, and optically center `GO` in the visible bottom section (`y ≈ 560–564`), or add a subtle chamfered jaw mouth at the bottom so the entry direction of the gauge reads immediately.

3. **Dark crimson collapsing into black in the small icons and lacking a 1-colour spec**
   - **Where:** `icon-16.png` (`x=8..9, y=6..9`), `icon-32.png` (`x=16..19, y=12..19`), and `icon-512.png` (`x=256..319, y=192..319`).
   - **Why it hurts:** `#af1418` touches `#0a1112` flush along two edges at 2.66:1 contrast; at 16 px the 2×4 px red anvil merges visually into the black right leg, and in 1-colour/reversed contexts there is no separation between frame and stop-block.
   - **Fix:** Raise the red accent's luminance to a punchier signal vermilion (e.g., `#dc261e` or `#e02b20`, pushing red-on-ink above ~3.7:1 while holding strong contrast against `#e5b638`), and define a crisp single-colour/reversed version (e.g., separating the stop-anvil with a hairline slot at ≥32 px, or opening the inner throat slightly at 16 px so the stepped L-slot reads cleanly even in monochrome).

</details>

Fix (taken):
- Tagline replaced: "Design like a studio, not a prompt." -> "Nothing ships until it passes the gauge." (concrete, names the mechanism, explains the mark); moved up under the name; set 600 weight at 40 px in two lines.
- NO GO / GO stamps enlarged (cap ~25 px), GO optically centred in the visible throat.
- Red re-sampled from ref 06 at a balanced tone (#C32025: 3.1:1 on yellow and 3.2:1 on black; WCAG 1.4.11 needs 3:1 on both).
- One-colour version defined and shipped (mark-one-colour.svg): the anvil joins the frame, the stepped throat carries the gauge; logo_check PASS.
Not taken (why):
- "Raise the red to #dc261e and keep strong contrast on yellow": impossible on this pair. Yellow and black are 10.1:1 apart, so no colour clears more than ~3.17:1 against both; #dc261e is 2.55:1 on the yellow field. Took the balanced tone instead.
- Kerning claim ("unkerned St/di"): kerning is on (font-kerning: normal, OpenType kern); S-t sits tighter than d-i by the font's own spacing logic (round-to-straight vs straight-to-straight). Revisited in round 6 with a measured optical axis.
## Round 5 · 2026-12-10 · external, Gemini family via agy CLI (headless, fresh conversation, cold) · its scores, not ours
Files it saw (scratch dir holding only these): banner.png, icon-512.png, icon-32.png, icon-16.png (round-3 versions). Prompt: make/crit_prompt.txt (brief one-liner, audience, anchors; none of our idea sheet or scores). Raw: make/crit_r3_agy.md + crit_r3_agy.json.
Scores: concept 4 · mark 3 · type 3 · colour 4 · space 3 · craft 4 · originality 4 · fit 3 · scroll-stop 4
Beat-the-ref: better than ref 07 at legibility from 16 px to 1280 px and at saying pass/fail without an advert's worth of copy; still worse than ref 04 at material truth (ours is flat paint, theirs is worn steel).

<details><summary>Verbatim external crit, round 3</summary>

## Score Breakdown

- **concept (4):** A machinist's go/no-go snap gauge (doubling as a lowercase `n`/gate) with a red `NO GO` stop inside the throat is a real, concrete one-sentence idea tied directly to the name ("slop" = loose mechanical tolerance) and visible in a single named element. Not a 5 because the metaphor disappears once you strip the text labels (as in the icon) and leans hardware/QA rather than holding a tension with "design studio."
- **mark (3):** The 16 px and 32 px exports are cleanly pixel-snapped on integer coordinates with zero straight-edge blur. Held back from 4 for three reasons: (1) without the banner's `NO GO` / `GO` labels, the mark reads as a chunky black `n` or doorway with a red bookmark/tag hanging inside it, not a snap gauge; (2) at real 16 px (`icon-16.png`), the 2×4 px `#c32025` sliver sits at only 3.23:1 against `#0a1112` and muddies dark into the right leg like color fringing; (3) it fails the one-colour and reversed tests—drop the red and you have a generic arch, flatten black and red together and you have a malformed `n` with an unexplained inner lump, strip the yellow tile on GitHub dark mode and the `#0a1112` body disappears.
- **type (3):** Industrial extended grotesque display (`No-Slop` / `Studio`) paired with matching normal-width grotesque subhead and wide uppercase jaw stamps gives a coherent nameplate voice and real scale hierarchy with nothing clipped. Held back from 4 by inverted leading (`No-Slop` and `Studio` are separated by a 47 px air gap between baseline and cap top, while the two subhead lines sit tight enough that `g`/`p` descenders clear `a`/`t` by only ~4–6 px), no optical left overhang on `Studio`'s curved `S` (making it read indented beneath `N`), tight pairs in `passes` (`ss`) and `gauge.` (`ge`), and `NO GO` cramped to 25 px side padding inside the 192 px jaw.
- **colour (4):** Signal/ochre yellow (`#e5b638`) + ink black (`#0a1112`) at 10.06:1 contrast, plus one functional crimson accent (`#c32025`) strictly assigned to the `NO GO` stop (3.12:1 on yellow, 3.23:1 on black). Avoids every banned AI default. Not a 5 because the yellow/black/red triad reads closer to power tools (DeWalt/hardware signage) than a software design studio, and the red is slightly dark next to the black jaw at favicon scale.
- **space (3):** Clear asymmetric split with two intentional locks (`No-Slop` cap top to arch top at `y=104`; `Studio` baseline to inner arch ceiling at `y=296`). Held back from 4 by mismatched outer margins (48 px left vs 104 px top and 91 px right, pinching the gauge to the left edge without bleeding it), a 214×656 px dead yellow void in the bottom-right quadrant (`y=426..639`) aligned to nothing on the gauge, and a bottom crop that cuts off the jaw tips so the snap gauge reads like an architectural arch rising from the floor.
- **craft (4):** Nothing breaks at 100%. Flat vector edges are clean, `NO GO` and `GO` are centered to the half-pixel against their zones (`y=392` vs `391.5`, `y=564` vs `563.5`), and `icon-16.png` / `icon-32.png` hit an exact integer pixel grid with zero mushy anti-aliasing on straight lines. Not a 5 because the micro-typographic finish and bare-primitive gauge geometry stop short of specialist detail.
- **originality (4):** Passes the mirror test—no generic prompt for an AI coding-agent skill lands on an ochre-and-black machinist's limit gauge. Not a 5 because the three-primitive construction (arch + rectangle + red rectangle) stays diagrammatic rather than out-designing real Swiss/industrial identity work.
- **fit (3):** Nails the anti-AI-slop stance and will not embarrass a developer in a README. Held back from 4 because on an X/Slack/Discord link card, nothing in the pixels tells a stranger this is an open-source skill for AI coding agents or a design studio workflow—it reads like a CNC/manufacturing tool or a CI linter—and the rough subhead leading and dead bottom-right layout undercut the "works like a design studio / real typeset type" promise for designers.
- **scroll-stop (4):** One clear named reason to stop: a full-bleed mustard-yellow slab with a massive black-and-red `NO GO / GO` jaw cuts straight through dark-mode GitHub and X feeds. Not a 5 because once you pause, the empty bottom-right quadrant and missing product context give you no reason to drop it in a design group chat.

---

## Direct Answers

### (a) What the idea is, in one line (from the pixels only)
A machinist's go/no-go snap gauge (doubling as a lowercase `n`/gate) that rejects oversized "slop" at a red `NO GO` stop so only in-tolerance work gets through.

### (b) Does any of it look AI-made, and where exactly?
None of it looks like image-generation AI slop (no gradients, blobs, oatmeal/terracotta, or serif+mono tropes). Parts of `banner.png` do look **programmatically / LLM-scripted** rather than optically art-directed:
1. **Math-locked, optically broken type (`banner.png`, `x=720..1188, y=104..425`):** Locking `No-Slop` top to `y=104` and `Studio` baseline to `y=296` opens a 47 px trench between the two headline words while the subhead below runs cramped default leading (~4–6 px descender clearance) with no optical left-hang on `S`. That is coordinate-driven layout without a typographer's eye.
2. **Unresolved bottom-right void (`banner.png`, `x=624..1279, y=426..639`) and 48 px left margin:** Top and inner edges obey neat multiples of 48/96 px, then the right column simply stops halfway down the frame—typical of a scripted template where a bottom metadata line was dropped or never balanced against the bleeding left element.
3. **Primitive-only gauge silhouette (`icon-512.png`, `banner.png` left):** Three unchamfered boxes + two corner radii rely entirely on pasted-on text (`NO GO` / `GO`) to communicate what the object is.

### (c) Three worst problems and concrete fixes

1. **The icon fails without labels, muddies at 16 px, and breaks in one colour / reversed**
   - **Where:** `icon-512.png` (red block `x=256..319, y=192..319`), `icon-32.png`, and `icon-16.png` (`x=8..9, y=6..9`).
   - **Fix:** Build the stepped jaw into the **silhouette itself** so the mark reads as a precision gauge without colour or text: add short inward chamfers at the open mouth tips (so the bottom actually reads as tool jaws, not architectural legs) and cut a crisp 1-unit relief notch/shoulder separating the `NO GO` step from the right jaw so it survives in flat 1-colour monochrome and reversed on dark backgrounds. Shift the crimson slightly brighter/warmer (e.g., `#dc261e`) so the 2×4 px red step doesn't collapse into the black leg at 16 px.

2. **Lopsided banner margins, bottom-right dead zone, and missing link-card context**
   - **Where:** `banner.png` left margin (`x=0..47`, 48 px) vs top (`104 px`) and right (`91 px`), bottom crop (`y=640`), and the empty bottom-right quadrant (`x=624..1279, y=426..639`).
   - **Fix:** Either pull the entire gauge inside the frame on matched ~72–80 px outer margins so the open `GO` jaw tips are visible, or intentionally bleed the gauge off both the left and bottom edges to kill the 48 px pinch. Use the lower right (`y=552..576`, aligned to the `GO` baseline) for one quiet, plain-spoken context line—e.g., `Design studio skill for AI coding agents`—so the right column balances the full height of the gauge and a GitHub/X/Slack link-card viewer actually knows what the tool is.

3. **Inverted type leading, raw spacing, and unanchored gauge labels**
   - **Where:** `banner.png` headline (`y=104..296`), subhead (`y=339..425`), and right gauge leg (`NO GO` `x=457..597, y=380..404`; `GO` `x=496..557, y=552..576`).
   - **Fix:** Tighten `No-Slop` / `Studio` leading by ~18–22 px so the brand name locks as a single unit (do not break display cohesion just to hit `y=296`), optically hang `Studio`'s `S` left by ~3–4 px, open subhead line-height by ~10–12 px and add ~`+0.015em` tracking so `ss` and `ge` stop kissing, scale `NO GO` / `GO` down ~12% for breathing room inside the 192 px jaw, and add a crisp horizontal tick/hairline on the black leg at `y=488` to mark the exact `NO GO` / `GO` step boundary.

</details>

Fix (taken):
- Mark: 48-unit lead-in chamfers on the inner mouth of both legs (the jaw of a real snap gauge, refs 04, 07, 17), so the bottom reads as tool jaws, not an arch on the floor. logo_check PASS on mark, tile and one-colour.
- Banner: whole gauge inside the frame on matched 1u = 80 px margins (left, top, bottom), jaws visible; name tightened to one unit (93/93 px, cap top on the mark top, Studio baseline on the throat ceiling); line opened to 52 px leading and +0.005em; S optically hung; stamps scaled to 21 units for 25 px side room.
- Bottom-right void resolved with the context line the crit asked for: "A design-studio skill for AI coding agents", baseline on the jaw tips (row 6u).
Not taken (why):
- Brighter red (#dc261e): same reason as round 4 (2.55:1 on the field).
- Scribed tick/hairline at the NO-GO/GO boundary: tried mentally against the anti-slop list; hairline rules are part of the house default this job fights, and the chamfered mouth already marks the GO side. Left out.
- "Yellow/black/red reads closer to power tools than software": that is the point of the world (inspection kit, not software chrome); the name and the context line carry "software". Logged as a risk, not changed.
- External round 4 was not run: the brief caps external rounds at 3.

## Round 6 · 2026-12-10 · maker (final; not re-reviewed externally, 3-round cap reached) · out/banner.png + banner@2x.png v4, out/icon.svg/icon-512/1024 v4, out/mark.svg, out/mark-one-colour.svg
Viewed: banner at full size, 830 and 400 px; 100% crops of the stamps, chamfers and type at 2x; icon at true 16/32/64/128 and x12; logo_check sheets for mark, tile and one-colour (all PASS).
Specificity: authored (stamped NO GO / GO on an n-shaped snap gauge; nobody else's name fits under it).
Slop count: 0 found (no cream, clay, serif, mono, hairlines, gradient, blob, sparkle; no centred lockup; no legend chips).
Every external problem from round 5: fixed (mark silhouette + one-colour, margins + void + context, leading + tracking + stamp room) or not taken with the reason above (brighter red, tick hairline, power-tool reading).
Rule check: no line here is more than 1 above the round-5 external score (mark, type, space, fit go 3 -> 4 on the listed fixes; the rest equal).
Weakest: mark (4) - still needs its context (the banner, the name) to read as a gauge for people who have never held one.
Scores: concept 4 · mark 4 · type 4 · colour 4 · space 4 · craft 4 · originality 4 · fit 4 · scroll-stop 4 · reach n/a
Beat-the-ref: better than ref 07 (Unifeel snap-gauge ad) at legibility from 16 px to 1280 px and at saying pass/fail in two stamped words; still worse than ref 04 at material truth.
QA gate: PASS (studio.py qa: 0 FAIL, house-default PASS on every image; banner@2x also gated at 2x of 1280x640: PASS)
