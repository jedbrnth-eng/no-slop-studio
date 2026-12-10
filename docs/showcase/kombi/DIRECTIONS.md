# Directions: kombi → OO NOI MOTO

Name note: the ask said KOMBI MOTO "or a better name you test". Tested in BRIEF.md; OO NOI (อู่น้อย, "little garage", same น้อย as Talat Noi) won. All three directions use it so they differ by idea, not name.

## Direction 1: Tarp & Plate (CHOSEN)
- Concept (one line you could see in the work): the garage is built from what hangs in it: a chain side-plate is the logo (its two holes are the OO), the blue-and-white soi tarp is the colour.
- Aesthetic + twist: **34 Workwear utility** structure (part-spec labels, stencil part type, patch, honest materials) + **38 Thai street signage** surface (Thai-first, phone number huge, painted fascia, brushed numerals). Twist: no badge, no tools crossed; the mark is a literal part, the way ref 61's locksmith hung a giant key as his sign.
- Refs it takes from (numbers) and what it takes: 13 + 11 (chain plate = two holes joined by a waisted body → the OO ligature); 61 (the trade's own part as the sign); 10 (tarp blue/white, zinc gate, drum green, grease: the palette, and the painted house number on the post); 51 (hoist yellow); 54 (Thai brushed street hand → Kanit Black as nearest open face, Thai set first); 30 (Thai over Latin at equal weight on one panel); 18 + 65 + 94 (stencil ties as drawn cuts → label face Big Shoulders Stencil); 37/38 + 88 (numbers as identity: the bay number painted huge); 09 (the shop front is one fascia board).
- Palette tokens (hex · where sampled):
  - `tarp` #2D6BB4 · ref 10 tarp, sampled #519BD2 in sun, taken to the shade value (OKLCH L ≈ 53, C ≈ 0.13, H 254). First pick #2F6FBA gave tarp-white text 4.40:1 (brand_check), so it was darkened ~2 L to #2D6BB4: 4.66:1 with tarp-white, 5.42:1 with white
  - `tarp-white` #E6EFF7 · ref 10 tarp's white stripe, sampled #CFE1F1, lifted; a cool blue-white, not paper cream
  - `grease` #16181B · ref 10 grease on the parts pile, sampled #1E1919, tinted to the tarp hue
  - `hoist` #F7AE2E · ref 51 chain hoists, sampled #F9AF38 · job: OPEN / price / the one thing to look at; ≤ 5% of any layout
  - `drum` #4F5E57 · ref 10 oil drum, sampled #596761; confirmed by ref 44 (Thai mechanics' green work shirts) · job: garments and the patch ground only
  - `zinc` #8E9690 · ref 10 accordion gate, sampled #5D645D, lifted for a usable mid-grey · job: rules, secondary text on dark
  - Rejected: rust/terracotta (`#C1916A` sampled from ref 10 rust and chosen by `palette.py --image`): rust is the background of the whole district (ref 49) and it is the AI house accent. Hoist yellow does the accent job instead.
  - Ramps and light/dark role tokens: `make/colour/tokens.css` (palette.py, seeds tarp + hoist, PASS).
- Type pairing (with licence): wordmark hand-built (no font); **Kanit** Black/SemiBold for Thai display and Thai-first headlines (Cadson Demak, OFL; loopless = street shout, ref 54); **Big Shoulders Stencil** Bold for Latin part labels and spec lines (Patric King, OFL; workwear stencil, refs 17/18/94); **Bai Jamjuree** for body, invoice and Thai text (Cadson Demak, OFL; Thai + Latin in one family, tabular figures). Contrast: stencil-condensed Latin vs round loopless Thai; kinship: both mono-linear, both low-contrast industrial.
- Image / 3D / motion treatment: real photos only, at floor height (refs 45/46): hands, parts, the soi; no models. Graphic device 1: **tarp stripe** (equal blue/white bands, always parallel to the longest edge, never curved, never as an underline). Device 2: **the plate number** (shop's bay number in big brushed/stencil numerals, like the post in ref 10). Motion (if ever): a chain pitch step, 1 plate per 120 ms.
- Beats the best ref because: ref 61 makes a part the sign but says nothing about where; this mark is the part *and* spells the name (OO), and the tarp ties it to one soi in Bangkok. It beats ref 09 (a real shop front) at legibility from a moving bike.
- Anti-slop check (references/anti-slop.md): pass. Mark is from the product's real world, not a monogram in a circle; tested at 16 px and one colour (logo_check). No cream field, no terracotta, no serif + mono microcaps, no gradient, no 3-card grid. Changed during the check: first sketch put the plate inside a roundel badge (refs 66/82 median) → removed the roundel.

## Direction 2: Bay 22 (team shirt)
- Concept (one line you could see in the work): the mechanics are a team and the shop is their number: "22" in chenille on the back of every work shirt, like a win rider's vest or a speedway board.
- Aesthetic + twist: **35 Varsity and collegiate sport** structure (arched slab letters, two-colour outlined numerals, chenille patch, knit-cuff stripes) + **38 Thai street signage** surface (Thai under the arch, phone number on the sleeve).
- Refs it takes from (numbers) and what it takes: 37/38 (numbered vests as street identity), 12/14 (speedway number board), 21 (chenille letter), 88 (huge mixed-size numerals).
- Palette tokens: `bay-navy` #1D2B4A (ref 14 tank shadow) · `vest-orange` #E66A44 (ref 37 win vests, sampled) · `chenille-white` #F2F2EE · `grease` #16181B.
- Type pairing (with licence): Alfa Slab One (OFL) for arched letters and numerals + Kanit (OFL) for Thai + Bai Jamjuree (OFL) text.
- Image / 3D / motion treatment: felt and chenille textures photographed flat; numbers flip like a scoreboard.
- Beats the best ref because: it would own a number the way the win riders do.
- Anti-slop check (references/anti-slop.md): FAILS on two counts, so not taken further. (1) The orange numbered vest is the official win moto-taxi vest: regulated trade dress, borrowing it misleads riders. (2) Varsity reads as an American-campus costume in Talat Noi (refs 21, 22 sit in the Avoid group); the orange also lands on the terracotta ban. Its one good idea, the big number, moved into Direction 1 as the plate-number device.

## Direction 3: Chiang Kong Ledger
- Concept (one line you could see in the work): the shop as the parts trade's ledger: every job is a line with a part code, the brand is the receipt book.
- Aesthetic + twist: **13 Technical spec sheet** structure (part codes, data grid) + Chinese-Thai shophouse surface (gold leaf on red board, refs 31, 02).
- Refs it takes from (numbers) and what it takes: 08 (the used-parts trade), 02 (three scripts on one wall), 31 (gold-on-red board), 17 (lettering guides).
- Palette tokens: `board-red` #B3201C (ref 31) · `leaf-gold` #C9A15A (ref 31) · `ledger-white` #F4F2EC · `ink` #1A1A1A.
- Type pairing (with licence): IBM Plex Sans Thai + IBM Plex Mono (OFL).
- Image / 3D / motion treatment: flat scans of receipts and part tags.
- Beats the best ref because: it would be the most "true" to Talat Noi's chiang kong trade on paper.
- Anti-slop check (references/anti-slop.md): rejected. Gold-on-red is Yaowarat's gold-shop look (ref 31, Avoid) and would read as a gold shop from the soi; the ledger white drifts to the banned paper-cream field; mono-everything is the "technical costume". Nothing to see from a moving bike.
