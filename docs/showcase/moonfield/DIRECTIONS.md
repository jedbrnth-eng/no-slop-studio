# Directions: moonfield (MOONSLOPE / ดอยเดือน)

Three different ideas. Ref numbers are the file prefixes in refs/ (look-only refs 59-78 never on the public board).
Picked: Direction 1. Direction 2 rejected for fit; Direction 3 kept as the tote's fallback if the owner wants a louder market voice.

## Direction 1: Lit Band (picked)
- Concept (one line you could see in the work): a real contour map of Doi Inthanon's east slope where only the coffee altitude, 1,000-1,400 m, is printed in bright young-rice ink (1,000-1,250 m after round 1); the moon is the map's locator disc over Ban Mae Klang Luang.
- Aesthetic + twist: 15 Cartographic for the structure (one layer per ink and weight, index contours every 100 m, italic water, upright places, legend, scale bar, grid ticks with real lat/long) + 18 Risograph for the surface (each layer is a flat spot-style ink, the lime band overprints the cherry contours, a 0.4 mm registration slip on the lime layer). Twist: the map is printed at night; the dark is the forest, not a paper colour. Slop versions named and avoided: "AI fantasy map with fake place names" (we use the SRTM DEM via Terrain Tiles and OSM names) and the "riso filter of uniform noise" (separate layers, grain per layer).
- Refs it takes from (numbers) and what it takes: 51 (the actual village: ground and lime colours), 03 (cherry ink), 40 + 08 + 39 (USGS layer logic, woodland label tint, legend and scale bar as UI), 07 (index-line rhythm), 48 + 16 (a moon as a flat disc, no glow, small in a wide dark field), 22 + 25 (two inks are enough; overprint makes the third), 52 (the stream the map labels).
- Palette tokens: `terrace-night #141A0C` ground (ref 51, darkest terrace shade cluster #0e1107-#242a12); `young-rice #BADE09` coffee band, wordmark, moon (ref 51, top-saturation cluster); `ripe-cherry #C13D40` contours and accents (ref 03, cherry pixels at the 80th luminance percentile; blue > green, so crimson, not terracotta); `woodland #B4C98A` small labels and legend (ref 40, USGS woodland tint, 32 % cluster); `scan-white #FFFFFF` barcode knockout only (on film this is the white ink layer). No cream, no kraft, no terracotta.
- Type pairing (with licence): Barlow Condensed ExtraBold for the wordmark and sheet title (OFL, Jeremy Tribby; survey-sheet sans caps), Barlow Semi Condensed for labels and English body, italic for water (OFL; the atlas's own map-label pick), Anuphan for all Thai (OFL, Cadson Demak; loopless Thai + Latin, weights matched to Barlow by stroke, not cap height). One family plus its Thai partner: no serif, no mono.
- Image / 3D / motion treatment: tote = 2 spot inks on natural canvas, ink 2 young-rice (band, moon) under ink 1 terrace-night (all line work, overprinting). Cherry was the tote's first second ink and was dropped: cream canvas + red tripped the house-default check and read as the Claude look; the natural canvas stays because it is the real blank (atlas 18 wants the substrate to show), the accent on it is lime, not clay. No photography on the pack; the map is the image. Blender: procedural stand-up pouch (Khronos PBR Neutral view transform instead of AgX: AgX pushed the lime toward pale yellow, and brand colour fidelity is the job of a pack render) with the real print file as the texture, matte film with a slight sheen, zipper ridge, valve, lit like moonlight (cool key, warm low fill) on a dark basalt-green set, HDRI from Poly Haven for reflections.
- Beats the best ref because: ref 62/68 (look-only) use contours as anonymous wallpaper; ours is one real hill with real heights, names and a scale bar, and the only bright thing on the bag is the data that matters (where the coffee grew).
- Anti-slop check (references/anti-slop.md): pass. Base pair + one accent from real objects; no gradient, no glow, no centred hero (wordmark sits on the map's lower-left margin like a sheet title, the band runs diagonally), no 3-card grid, no Inter/Poppins/Montserrat, type set in Chromium, 3 mm bleed + 5 mm safe zone, legal text at 6.5 pt+ with x-height over 1.2 mm.

## Direction 2: Eight Views of Inthanon (rejected)
- Concept (one line you could see in the work): a Hiroshige-style night view of the slope, the moon over the terraces, keyblock line and bokashi sky.
- Aesthetic + twist: 44 Ukiyo-e woodblock, twist: Thai terraces instead of Edo.
- Refs it takes from (numbers) and what it takes: 16, 20, 21, 48, 49 (flat blocks, crops, the moon).
- Palette tokens: Prussian `#1F3F6E`-like night sky from ref 21, terrace greens from ref 51, beni red from ref 03.
- Type pairing (with licence): Barlow Semi Condensed (OFL) + Anuphan (OFL) in a title cartouche.
- Image / 3D / motion treatment: drawn illustration (would need a hand-drawn redraw, generated art not allowed in the deliverable).
- Beats the best ref because: it would not. It puts a Japanese print language on a Karen village's coffee in Thailand, the "two cultures as costume" mix the atlas warns against, and it lands next to refs 59/78 (scenic mountain illustrations), the category median.
- Anti-slop check (references/anti-slop.md): fails fit and median; rejected before making. Its one good idea (the moon as a plain disc) moved into Direction 1.

## Direction 3: Market Board (fallback for merch)
- Concept (one line you could see in the work): the roaster's market-stall price board: altitude, process and price painted big in Thai and English, like a Chiang Mai shophouse sign.
- Aesthetic + twist: 38 Thai street signage, twist: the numbers are survey data, not prices.
- Refs it takes from (numbers) and what it takes: 03 (cherry red), 51 (lime), 08 (numbers as the main data).
- Palette tokens: ripe-cherry #C13D40 ground, young-rice #BADE09 type, terrace-night #141A0C outlines.
- Type pairing (with licence): Kanit Black (OFL, Cadson Demak) + Barlow Condensed (OFL).
- Image / 3D / motion treatment: flat type only; would suit a tote or a stall banner.
- Beats the best ref because: louder and more local than ref 43 (bookshop slogan tote), but it throws away the map, which is the one thing no rival has, so it stays a fallback.
- Anti-slop check (references/anti-slop.md): pass on colour and type; risk of "exotic Thai" costume if a non-Thai team runs it, so it would need a Thai sign painter or letterer.
