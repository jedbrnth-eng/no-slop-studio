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

## Round 3 · 2026-12-11 · external, Gemini via agy (Gemini 4 Neon (High)) · its scores, not ours
Reviewer: Gemini via agy (Gemini 4 Neon (High)), run with `studio.py crit-external` (cold: given the brief, the
anchors and the three files, not our scores or this log)
Viewed: banner@2x.png, card.jpg, presentation.jpg
Scores: concept 4 · hierarchy 3 · type 3 · colour 3 · space 2 · craft 2 · originality 3 · fit 3 · scroll-stop 4 · reach 3
Beat-the-ref: none named
Fix (taken): the dark-red band across the bottom ~10 px of the robe on the banner was real (the red plate, shifted up
4 px, printed over the figure where the filled silhouette thinned out at the crop edge). `make/banner.py` now carries
the silhouette straight down to the edge; banner re-rendered.
Not taken (why): the 1-3 px paper line around the figure is the deliberate trap of the fixed-offset misregistration
the brief asks for, not a matte; we keep it, but the reviewer reading it as a halo is a warning that it reads as a
cut-out at 100%. Still open, not cheap: optical centring of the card, one alignment axis for the banner's title box
and the Upright/Reversed lines, the brand name and product hook missing from the banner, the 16-32 px icon (a
simplified small cut exists, `icon-small.svg`, but the presentation sheet shows downscales), and paper grain that
differs inside and outside the red frame.
Ship rule: our own last-round scores count at most external + 1, so space and craft drop to 3 and the brand is
**not shippable** until those lines reach 4 in a new outside round.

### Reply (verbatim)

### Review

- **Concept (4):** The idea from the brief (`XXII`, `NO SLOP`, fool pouring out black sludge while holding up a stop hand) is directly visible in `card.jpg` and fails the swap test. Held back from 5 because the "tastes everything" half of the brief is absent and `banner@2x.png` crops off the pour.
- **Hierarchy (3):** `card.jpg` reads in order (figure → `NO SLOP` → `XXII`), but `banner@2x.png` splits first-read weight between the yellow cartouche and the fool while burying `Upright: taste. / Reversed: slop.` in red noise; `presentation.jpg` jams the bottom-right strip; the 16–32 px icons lose all reading order.
- **Type (3):** Old-style/woodcut serif voice fits the tarot premise rather than defaulting to a generic UI sans, but `banner@2x.png` mixes centered (`XXII`, `NO SLOP`) and flush-left (`Upright: taste. / Reversed: slop.`) alignment; `XXII` is crowded by the donkey ears in `card.jpg` and touches the top frame rule with zero clearance in the `One colour` tile of `presentation.jpg`; `NO SLOP` sits tight against the side rules in `card.jpg` with uneven letter tracking (`O`–`S` vs `L`–`O`–`P`); background speckles chew into the small serifs on `banner@2x.png`.
- **Colour (3):** The Marseille primary triad (`Frame red`, `Robe`, `Title box`, `Paper`, `Key ink`) sits within the tarot register on `card.jpg`, but `banner@2x.png` floods the entire 2560×1280 surface with the frame accent red and sets small dark body copy directly on noisy vermilion; `presentation.jpg` omits hex/token values and contrast data, and lets the `Paper` swatch visually fuse into the adjacent cream icon square.
- **Space (2):** All three files have structural spacing failures: `banner@2x.png` crops the fool mid-chest so the pouring slop clips off the bottom edge before separating into drips; `card.jpg` centers the asymmetric arm/bowl bounding box, pushing the red rectangle, head, `XXII`, and `NO SLOP` cartouche noticeably right of optical center (wide left margin under the bowl vs tight right margin beside `NO SLOP`); `presentation.jpg` misaligns the bottom-right sub-grid vertically and places the 512 px icon flush against the colour swatches with zero gutter.
- **Craft (2):** Multiple artefacts break at 100% inspection: a 1–3 px white matte/cutout halo runs around the entire fool silhouette and along the top and right outer edges of the `NO SLOP` box in `banner@2x.png`; a straight horizontal translucent dark-red compositing band cuts across the bottom ~15 px of the fool's robe in `banner@2x.png`; blue/grey robe shading and black ink bleed ~8 px past the top rule into the yellow `NO SLOP` box in `card.jpg`; paper grain is mismatched (smooth embossed paper outside the red box vs harsh white photocopy speckles inside it); the `One colour` card in `presentation.jpg` is inconsistently re-traced; the 32 px and 16 px icons are naive downscales that turn into an unreadable blob.
- **Originality (3):** Departs from the default dark-mode/gradient AI-tool visual language on GitHub, but executes as conventional Marseille-tarot woodcut pastiche with no supplied reference exceeded on craft or form.
- **Fit (3):** Tone suits cynical developers and designers running AI coding agents, but fails the explicit 16–32 px GitHub/X avatar and favicon requirement, drops "Studio" and any indication of what the tool does on cold social/README surfaces, and sets `card.jpg` at 1200×1440 portrait rather than a standard 1200×630 OG card.
- **Scroll-stop (4):** One named reason a working designer stops in a GitHub or X feed: a deadpan woodcut donkey-eared fool pouring black sludge breaks the wall of dark-mode UI screenshots and SaaS gradients.
- **Reach (3):** `NO SLOP` and `Upright: taste. / Reversed: slop.` supply a shareable reaction hook for dev/design group chats, but at phone feed width on `banner@2x.png` the cropped pour, speckled black-on-red subcopy, and lack of any product hook weaken cold click-through.

### Three Worst Problems

1. **Cutout halos, compositing seam, and ink bleed at 100% crop.**
   - **Where:** `banner@2x.png` (white 1–3 px matte halo outlining the entire fool silhouette and the top/right edges of the `NO SLOP` box; horizontal translucent dark-red bar slicing across the bottom ~15 px of the blue robe) and `card.jpg` (blue/grey robe fill and black strokes smudging ~8 px downward across the top black border into the yellow `NO SLOP` box).
   - **Fix:** Rebuild the artwork from clean separated ink and spot-colour layers on transparency instead of cutting the figure off cream paper. Clip the robe cleanly to the top border of the `NO SLOP` cartouche (or break it over with crisp unfeathered ink lines), remove the bottom-edge blending strip on `banner@2x.png`, and apply one unified print-grain pass across the full composition.

2. **16–32 px avatar/favicon collapses into an unreadable smudge.**
   - **Where:** `presentation.jpg`, bottom-right (`Icon, 512 to 16 px` — specifically the 32 px and 16 px previews, plus the jagged floating horizontal neck cutoff on the 512 px tile).
   - **Fix:** Stop linearly scaling the detailed woodcut face down to 16–32 px. Draw a dedicated optically simplified small-size mark: drop internal facial lines and hood folds, thicken outer contours, fill 80–85% of the square with a high-contrast silhouette (or a single-read emblem such as the donkey-eared hood silhouette or tilted pouring bowl) so it reads clearly at 16 px in a browser tab and 32 px on GitHub/X.

3. **Clipped pour, mixed text alignment, and broken bottom-right grid.**
   - **Where:** `banner@2x.png` (mid-chest crop severs the slop pour at the bottom frame edge; `XXII` and `NO SLOP` are centered while `Upright: taste. / Reversed: slop.` is flush-left on noisy full-bleed red), `card.jpg` (red frame, `XXII`, and `NO SLOP` sit right of optical center), and `presentation.jpg` (bottom-right 512 px icon tile sits off-grid vertically and touches the colour swatches with zero gutter so `Paper` merges into the icon ground).
   - **Fix:** On `banner@2x.png`, scale/raise the fool so the pouring drips read cleanly above the bottom edge, unify the left typographic block to one alignment axis, and either reduce red noise behind the subcopy or move the banner ground to `Paper` (keeping `Frame red` as an accent). On `card.jpg`, optically center the red frame and `NO SLOP` box on the canvas. On `presentation.jpg`, align `One colour`, the icon block, and the swatch stack to shared top/bottom guides with a consistent dark gutter between the icon tile and the swatches, and add hex/token specs.

### Native-Reader Check

- **`XXII` tarot ambiguity:** Standard Rider-Waite and Marseille Major Arcana run `0` (The Fool) through `XXI` (The World), though several historic French/tarot traditions number The Fool itself as `XXII` — a tarot-literate English reader may read `XXII` as an existing Fool numbering rather than a non-existent card.
- **Missing brand/product name:** Neither `banner@2x.png` nor `card.jpg` includes "Studio" or any cue linking the card to AI coding agents; a cold English reader on X sees a tarot meme rather than a product or studio.
- **Regional spelling & punctuation:** `presentation.jpg` uses British `One colour` while global GitHub developer copy defaults to US `color` (flag only if US English is the house standard). `The card that isn't in the deck. XXII.` reads slightly choppy with a hard period before the numeral; a colon or em-dash reads cleaner.

Scores: concept 4 · hierarchy 3 · type 3 · colour 3 · space 2 · craft 2 · originality 3 · fit 3 · scroll-stop 4 · reach 3
Beat-the-ref: none named
