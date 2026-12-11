# Brand craft: building an identity from scratch

How a top identity studio builds a brand, translated into steps an agent can run. `brand-memory.md` covers how a brand is stored, read and kept current (house file, 12-section book, live tokens). `disciplines.md` lists the identity deliverables. This file is the craft between them: how each decision gets made and why. The worked example at the end runs every step on one fictional brand.

## The sequence

| Step | Output | Gate before moving on |
|---|---|---|
| 1 Discovery | answers to the questions below, in the brief | the owner confirms the brief |
| 2 Positioning | one-liner, 3 words, is / is-not list | you can say it in one breath |
| 3 Naming (if needed) | 3-5 finalists with checks | screening clean, a native speaker has heard each name |
| 4 The real-world object | one object, photographed or referenced | it gives shape, colour, material and a story |
| 5 Routes | 3 routes, each from a different idea | `anti-slop.md` run on all three |
| 6 Logo and wordmark | constructed vector, lockups | 16 px, one-colour, reversed and busy-photo tests pass |
| 7 Colour and type | token file, contrast table | `brand_check.py contrast` and `clash` pass |
| 8 Devices, imagery, voice | rules with examples | each rule has a do and a don't |
| 9 Applications | 4+ real applications | they look like one brand at thumbnail size |
| 10 Book | 12-section brand book + tokens + asset folder | another agent can make a new asset without asking |

Three routes means three ideas, not three colourways. A route is a sentence ("the brand is a lunchbox", "the brand is a lab label", "the brand is a sign painter"), and each route gets its own mark, palette and type.

## 1. Discovery

Ask these before designing anything. Most answers fit in a line. If the owner can't answer one, write your assumption and flag it.

**Business:** What exactly is sold, to whom, at what price? Where is it bought (shelf, app store, DM, market stall)? What has to be true in 3 years for this to have worked?
**Audience:** Who buys it and who uses it (often different)? What do they already own, wear, watch and follow? What would embarrass them to be seen with?
**Competition:** Name 5 competitors and 3 brands outside the category the audience loves. What does the whole category look like (the "category median")? Which convention should we break, and which must we keep so people know what it is?
**World:** What physical things exist in this product's world: tools, places, packaging, rituals, materials? Where is it made? What's the founder's story in one true sentence?
**Constraints:** Legal and regulatory limits on claims, images or advertising in each market. Languages and scripts. Print methods and budget. Existing assets that must survive.
**Taste:** 3 brands they admire and why; 3 they hate and why; anything already retired (check the house file's Retired list).

**Every brand and art job starts with a competitor teardown** (owner rule; method and tool in
`references/competitor-teardown.md` and `scripts/competitors.py` when present). For the 3-5 best competitors, write:
why their design works (the specific decision, not "it's clean"), the one lesson worth stealing, and the median move
we refuse. Then one paragraph on **the gap**: the position and the look nobody in the category holds. On L jobs this
is `TEARDOWN.md`; on S and M a short block in the brief is enough. The gap feeds the idea sheet in `art-direction.md`.

Rule: every adjective the owner uses becomes a number or a named reference. "Premium" becomes "price point 2x category average, uncoated stock, no more than 2 colours". "Fun" becomes "humour in copy, one playful device, no mascot". (Idea borrowed from the hue skill.)

## 2. Positioning

Write one sentence: **For [audience] who [need or tension], [brand] is the [frame of reference] that [difference], because [proof].**

- Test it: if a competitor could sign the same sentence, it's not positioning. Rewrite the difference until they couldn't. Then flip it: if the opposite isn't a real choice anyone would make ("we make bad work"), the claim says nothing (`art-direction.md` §2).
- Then pick **3 words** the work must feel like. Make them concrete ("stacked, kept, made-here"), not values everyone claims ("quality, innovation, trust").
- Write an **is / is not** list of 4-6 pairs. The "is not" column is the more useful one for designers ("not stoner cartoon", "not neon dispensary").

## 3. Naming

Generate 30-60 names across routes before judging any: descriptive (says what it does), evocative (a feeling or image), compound, invented, borrowed word (from another language, used correctly), founder or place. Then shortlist with these checks:

| Check | How |
|---|---|
| Say it | Read it aloud in every market language. One pronunciation, no stumble |
| Spell it | Say it to someone; can they type it? |
| Meaning | Three independent native speakers per market language check slang, double meanings and regional or political readings; ask for observations, not opinions; write down who checked and when (`localisation.md` §1) |
| Search | Web search the name plus the category; you don't want to share page one with a bigger brand |
| Handles and domain | Check the main platforms and a domain; a suffix ("-studio", "-supply") is acceptable, a typo spelling is not |
| Trademark screen | Search the registries for identical and similar marks in the relevant Nice classes |

Trademark screening tools (checked to load on 2026-12-11): USPTO Trademark Search (tmsearch.uspto.gov), WIPO Global Brand Database (branddb.wipo.int, covers many national registries), Thailand's Department of Intellectual Property search (search.ipthailand.go.th; it blocked scripted access, use a browser). **Caveat: a screen is not clearance.** Similar-sounding marks, unregistered rights and local rules all matter. Tell the owner to have a trademark lawyer clear the finalist before money is spent on it. Never report a name as "available".

## 4. Find the brand's real-world object

The fastest route out of generic is to build the brand from one real object in its world. It gives the shape language, the palette, the materials and a story people already feel.

1. List 20 physical things in the product's world: tools, containers, signs, uniforms, places, rituals.
2. Score each 0-2 on: distinctive shape, usable colour, honest link to the product, story (would a customer smile in recognition?), not used by a competitor.
3. Pick the top one. Get real references: photograph it, or load museum and archive images. Never use a generated image as the source object.
4. Extract: silhouette (for the mark), 3-5 colours (sample them from photos, don't invent), materials and finishes, details (a rim, a rivet, a stitch) that become graphic devices.

Examples in `brand-memory.md`: a radio dial, a flight recorder, a grow tent, a casino chip.

## 5. Logo construction

**Pick the type of mark for the job.** Wordmark (name is distinctive, needs recognition), lettermark (long name), symbol plus wordmark (needs an app icon or a stamp), emblem (heritage or badge use; fails small). Most new brands need a wordmark and a simple symbol that also works as the avatar.

**Process.**
1. Sketch 30+ thumbnails at 2-3 cm, fast. Image models can help sketch, but the mark is redrawn as vector by hand: the SVG is the master.
2. Pick 3 per route, then build the best on a construction grid: choose a unit (often the main stroke width), and make every stroke, gap and radius a multiple or simple fraction of it.
3. Apply optical corrections. A geometrically perfect mark looks wrong:
   - Round forms overshoot the baseline and cap height by about 1-3% so they look the same size as flat ones.
   - Horizontal strokes are drawn thinner than verticals (about 5-10%) so they look equal.
   - Pointed apexes (A, V, triangles) overshoot further than rounds.
   - The optical centre sits slightly above the geometric centre; centre symbols in containers by eye, then check.
   - Where strokes meet, thin the joint or cut an ink trap so it doesn't fill in at small sizes or in embroidery.
   - Circles next to squares: the circle needs to be slightly bigger to look equal.
4. Test, in this order, and fix after each:
   - **16 px** (favicon) and 32 px: does it survive? If not, draw a simplified small-size variant on purpose.
   - **One colour** (black on white): it must work with no colour at all.
   - **Reversed** (white on the brand dark): adjust weight if it bleeds.
   - **Busy photo:** place it on the real photography style.
   - **Physical:** embroidery, a rubber stamp, a laser etch or a 1-colour screen print, whichever the brand will actually use.
5. Set clear space (usually the cap height or a mark unit) and minimum sizes (print in mm, screen in px).
6. Lockups: horizontal, stacked, symbol only, and a bilingual lockup if the brand uses two scripts.
7. Deliver: SVG (outlined), PDF, PNG at 1x/2x/3x, favicon (SVG + 32 px ICO), app icon master at 1024 px, one-colour and reversed versions.
8. **Presentation imagery comes from the user's generator, the mark from the vector.** Application scenes, banners and poster heroes are made with the user's preferred image generator (`generators.md` §0: `image_generator` in `job.json` or the house file, else ask once; fallback Nano Banana 3 / Pro, GPT Image, FLUX). The method that worked best: generate the scene or illustration with no text and no logo (a blank shopfront, a blank cup, an empty wall in one named light), then composite the real vector mark onto it and set copy in real OFL type in HTML. Why: the mark stays exact at every size and the scene still gets the generator's material and light. The trade-off: a composite can look pasted on, so match perspective, light and surface (multiply on paper, a slight emboss on card) and check it at a 100% crop. Passing the SVG render as `--ref` and letting the generator draw the mark is fine for exploration; if the shape drifts at all, composite the real vector instead. Hand-lettering may be generated when OCR and a 100% crop read it letter for letter, then vectorized. Avoid the literal "photograph the object" render (the mark extruded into chrome on a plinth): the owner rejected it as slop; the scene should show the brand in use, not the logo as a sculpture. Vary the light per scene and disclose generated scenes (`human-craft.md` §6, `presentation.md`).

## 6. Wordmark kerning

Start from a font with the licence to modify (OFL allows it; check the font's Reserved Font Name rule if you rename it), convert to outlines, then space by eye.

- **Kern in threes.** Judge each letter between its two neighbours, not pairs in isolation.
- **Spacing logic:** two straight sides need the most space, straight-to-round less, round-to-round least, and diagonals (A, V, W, Y) can tuck under or overlap.
- **Tests:** flip it upside down (you stop reading and see the gaps), blur it (dark and light patches show uneven spacing), and view at 3 sizes. Uppercase wordmarks usually want +2 to +6% tracking before optical kerning.
- **One modification maximum.** A custom ligature or one altered letter is a signature. Three is a costume.
- **Multi-script:** match the Thai (or other) wordmark to the Latin by stroke weight and optical size, not by cap height. Thai sits differently on the line; balance by eye.

## 7. Colour system

Build in OKLCH (`oklch(L C H)` in CSS, supported in current browsers per MDN). Its lightness is perceptual, so a ramp built by stepping L looks even, and two colours with the same L have similar contrast against the same ground. Hex stays the delivery format for tools that need it.

**Structure:**
- **Base pair:** a ground and an ink, both tinted with the brand's hue (no pure #000 or #fff). Body text contrast at least 4.5:1, ideally 7:1+.
- **Accent:** one colour with a written job ("the one primary action", "price and sale only"). If it has no job, it's decoration.
- **Secondary:** optional, one, and lower in chroma than the accent.
- **Neutrals:** 5-9 steps sharing the ground's hue, chroma under about 0.03.
- **Semantic:** success, warning, error at matched L, tuned so they don't fight the accent.

**Ramp recipe:** fix H, step L (for example 97, 93, 86, 76, 66, 56, 46, 36, 26, 18), lower C toward both ends, then check every step stays inside sRGB (and P3 if you target it). Convert to hex for the token file.

**Usage ratios** (state them in the book; adjust per brand): about 70% ground, 20% ink and neutrals, 7% secondary, 3% accent. The accent is loud because it's rare.

**Checks:** `scripts/brand_check.py contrast` for every text-on-ground pair, `clash` against competitors and sibling brands (CIEDE2000 below 5 looks the same side by side). For print, pick spot or CMYK matches from a physical swatch book under daylight; screen colours lie. Dark mode is a second palette tuned by L, not an inversion.

## 8. Type system

- **Roles:** display (personality, big sizes), text (reading), utility (labels, data, often mono). One superfamily can cover all three; two families is the usual maximum, plus a mono.
- **Pairing reason:** write why ("both have the same x-height", "display is wide, text is narrow, so headlines and body never blur").
- **Scale:** ratio stated (1.25 or 1.333), at least 3 steps used, body 45-75 characters per line.
- **Multi-script:** pick families designed together where possible (e.g. IBM Plex Sans with IBM Plex Sans Thai, Noto with Noto). Thai text needs more line height than Latin because vowels and tone marks stack above and below; start around 1.6-1.8 and check with real copy (rule of thumb, test it).
- **Licence:** OFL, Apache-2.0, UFL or MIT (or a system font, or a licence the owner holds) for anything shipped; Fontshare ITF faces only for the owner's own use (no redistribution). Note each family's licence and source in the book.

## 9. Graphic devices and motifs

A device is a repeatable element that is not the logo but is clearly the brand: a stripe, a frame, a cut corner, a pattern, a way of cropping. Good devices are:
- **Owned:** drawn from the real-world object, not a trend.
- **Flexible:** works cropped, scaled, in one colour, on a sticker and on a screen.
- **Ruled:** the book says when it appears, how big, and when it never appears.

Write 3-5 rules per device with a do and a don't. One device used consistently beats five used randomly.

## 10. Photography and illustration direction

Write it like a shot list (see `prompt-craft.md`):
- **Light:** source, direction, time of day, hard or soft.
- **Angle and lens:** e.g. "overhead or 30 degrees, 50 mm equivalent, never wide-angle distortion on product".
- **Surfaces and props:** real ones from the brand's world, listed.
- **People:** who, doing what, how much of them (hands only? faces?), with consent.
- **Grade:** warm or cool, contrast, grain, and what colours get pulled toward the palette.
- **Never list:** what is banned (legally or by taste).
- **Illustration:** one hand, one line weight logic, palette-only colours. If generated imagery is used, provenance goes in the asset folder.

## 11. Voice

- 3 traits, each written as "this, not that" ("dry, not sarcastic").
- Vocabulary: 10 words to use, 10 to avoid (always including the hype words in `anti-slop.md`).
- Sentence length and rhythm, humour rules (what's a fair target, what isn't).
- Multilingual brands: write each language natively (transcreation), don't translate line by line; each needs a native writer or checker.
- 5 sample lines: a product label, an error message, a social caption, a sold-out notice, a thank-you.

## 12. Application system

Design real applications early, because they test the system. A brand that only works on a logo sheet doesn't work.

| Application | What carries the brand | Watch for |
|---|---|---|
| Packaging | material, structure, one device, type hierarchy | legal and barcode areas, print gamut, 3 mm bleed |
| Merch | the symbol, the device, one line of voice | trade dress of others, embroidery minimum stroke |
| Social | photography style, type, layout grid for covers | frame 0 legibility, platform safe zones |
| UI | tokens: colour, type, radius, spacing, motion | contrast, 360 px width, states |
| Signage and print | wordmark scale, device, wayfinding type | viewing distance, materials |

Make a system board: 6-9 applications on one page at thumbnail size. If they don't read as one brand at thumbnail size, the system is too loose.

## 13. Brand book delivery

Use the 12 sections and template in `brand-memory.md` / `templates/brand-book.md`. Ship with it:
- a token file (`tokens.css` or `tokens.json`) with OKLCH and hex;
- an asset folder: `logo/` (all lockups and formats), `fonts/` (OFL files plus licence texts), `colour/` (swatches, print matches), `devices/`, `photography/` (approved refs), `templates/` (social, packaging dielines);
- a one-page "brand on a page" for quick use: logo, palette with ratios, type, one device, 3 voice lines, 3 dos and 3 don'ts.

The test of a book: hand it to a different agent with no other context and ask for a new poster. If they need to ask a question, the book is missing an answer.

## Failure modes

| Failure | Cause | Fix |
|---|---|---|
| Brand looks like the category | no real-world object; copied competitor cues | redo step 4 with competitor colours in the avoid group |
| Three routes look alike | routes were colourways, not ideas | write each route as a different sentence first |
| Logo dies at 16 px | detail lives in thin lines | simplified small-size variant; thicker unit |
| Accent everywhere | accent has no job | write the job; cap at about 3% |
| Thai and Latin feel like two brands | families chosen separately | pick a matched superfamily or match weight and optical size by eye |
| Book unused | too long, no quick page | add the brand-on-a-page |

---

## Worked example: SAMCHAN (fictional)

**The ask.** A small Bangkok workshop wants a brand for stackable storage, grinders and rolling trays for Thai home growers. They make them from stainless steel and enamel. Everything below is invented for teaching; the decisions and their reasons are the point.

**1. Discovery.** Buyers are Thai home growers aged 25-45 who cure and store their own harvest; many also cook, many ride motorbikes, most shop on Instagram and LINE. Competitors sell imported acrylic grinders and glass jars with leaf logos, neon-green packaging and stoner jokes: that's the category median. The workshop's real story: the owner's family repaired enamel lunch carriers in Thonburi. The big constraint: in June 2025 Thailand made cannabis flower a controlled herb and banned its commercial advertising. So the brand sells accessories and never shows flower, smoke or effect claims. This isn't optional and it isn't a creative limitation to work around: the brand is built so it never needs those images. A real job gets local legal advice before launch, and the brief records that.

**2. Positioning.** "For Thai home growers who cure and keep their own harvest, Samchan is the storage kit that stacks, seals and travels like the enamel lunch carrier their grandparents used, because it's made by a family who repaired those carriers for 40 years." A competitor can't sign that sentence, which is the test. Three words: **stacked, kept, made-here.** Is / is not: kitchen-honest, not stoner cartoon; workshop-made, not imported-generic; warm humour, not 420 jokes; Thai first, not "exotic Thailand".

**3. Name.** Routes tried: descriptive (Bangkok Grind Co.), evocative (Khwan), Thai word (Samchan). Samchan, สามชั้น ("three tiers"), wins: the product is literally three tiers, and it's also the Thai name for three-layer pork belly (หมูสามชั้น), which gives the brand a built-in food joke without any cannabis reference. Checks: easy to say for Thai and English speakers; one obvious spelling in Latin; the double meaning gets checked with 2-3 native speakers for anything unwanted, and their names go in the brief. The trademark screen runs on USPTO, WIPO and Thai DIP for identical and similar marks in the classes covering smokers' articles and household containers (Nice classes 34 and 21; confirm against the current Nice edition). This example reports no results because the brand is fictional. A real job records the query, the date and every hit, and still sends the finalist to a lawyer.

**4. Object.** Twenty candidates were listed: tiffin carrier (pinto, ปิ่นโต), rubber band jar, curing rack, Lampang rooster bowl, motorbike seat box, market scale, and others. The pinto scored highest: stacked tiers (the product's structure), a side clip and handle (a unique silhouette), enamel colours (cream body, coloured rims), real wear (chips), and a family story that's true. The rooster bowl came second, but it's a protected regional icon with its own identity, so borrowing it would be taking someone else's brand.

**5. Routes.** (A) "The lunchbox": built on the pinto. (B) "The lab label": a spec-sheet brand, clinical and precise. (C) "The sign painter": hand-painted market signage. B tested as cold and close to dispensary-luxe competitors. C was loud but hard to keep consistent on small products. A was picked, using C's hand-painted numerals as one surface detail. In atlas terms: structure from **13 Technical spec sheet** (product data, part codes, clean grid), surface from **38 Thai street signage** (enamel paint, painted numerals).

**6. Logo.** The symbol is three stacked rounded bars with the carrier's clip down one side. It's built on a 24-unit grid where the rim line is 1 unit and each tier is 6 units tall. Optical fixes: the bottom tier is drawn about 4% taller because equal tiers looked top-heavy, and the clip's round end overshoots the top line slightly. At 16 px the rim lines fill in, so the favicon is a separate drawing: three bars and the clip, no rims. One-colour, reversed and embroidery tests passed after the clip stroke was thickened to 1.5 units. The wordmark is SAMCHAN in Archivo at its widest setting with outlines kerned by hand. A-M tightened, C-H opened, +4% tracking overall, and no modified letters because the symbol carries the personality. The Thai wordmark สามชั้น is set in Kanit SemiBold and balanced to the Latin by stroke weight. Both fonts are OFL, which allows modification.

**7. Colour.** Sampled from photos of real enamel carriers, then tuned for contrast (values computed with OKLCH conversion and WCAG contrast, 2026-12-11):

| Token | Hex | OKLCH | Job | Share |
|---|---|---|---|---|
| enamel (ground) | `#F1EADB` | 93.8% 0.021 86 | every ground | ~70% |
| chipped-black (ink) | `#1C1B19` | 22.2% 0.004 85 | text, the mark | ~18% |
| rim-cobalt (secondary) | `#1F3A8A` | 37.9% 0.137 266 | the rim stripe device only | ~7% |
| tiffin-red (accent) | `#B5302A` | 51.5% 0.171 28 | price, "buy", sold-out; nothing else | ~3% |
| grey-text | `#6B655A` | 50.9% 0.019 83 | secondary text | ~2% |

Contrast on enamel: ink 14.4:1, cobalt 8.6:1, red 5.1:1, grey 4.8:1, so all pass 4.5:1 for body text. The first red, `#C8372D`, only reached 4.3:1, which fails for small text. It was darkened by about 4 L points instead of being limited to large sizes, because the red has to work on small price tags. No green anywhere: every competitor is green, and Samchan's object isn't. For print, cobalt and red are matched from a physical spot-colour swatch book in daylight, not converted from the screen.

**8. Type.** Display: Archivo (wide) for Latin headlines and Kanit for Thai display. Text: IBM Plex Sans with IBM Plex Sans Thai Looped. They were designed as one family, so Thai and Latin body text share colour and rhythm, and looped Thai reads as calm and trustworthy for labels and instructions. Utility: IBM Plex Mono for part codes and batch labels (SC-3T-150). Scale 1.25. Thai body line height starts at 1.7 and gets checked with real copy. All OFL, and the licence texts ship in `fonts/`.

**9. Devices.** (1) **The rim stripe:** a 1-unit cobalt line that wraps packaging edges, divides UI sections and trims merch. It's always horizontal, always full-width of its container, and never used as an underline. (2) **The tier grid:** every layout splits into three horizontal bands (name, object, data), echoing the pinto. (3) **Painted numerals:** prices and tier counts are hand-painted by a Bangkok sign painter who is paid and credited, then scanned. They're used only for numbers. (4) **The chip:** one small irregular cream dot that breaks the rim stripe once per layout, like real enamel wear. It never appears twice.

**10. Imagery.** Light: window daylight from the left, mid-morning, soft. Angles: overhead for sets, 30 degrees for single products, 50 mm equivalent. Surfaces: terrazzo, worn teak, steel workbench. People: the workshop's hands at work and growers' hands stacking and labelling, with signed consent. Grade: warm, low contrast, fine grain. Never: flower, buds, leaves, smoke, lighters in use, effect words, or anyone who looks under 20. Illustration: only technical line drawings (exploded views of the tiers) in ink and cobalt.

**11. Voice.** Warm, not cute. Dry, not sarcastic. Practical, not preachy. Thai is written first by a native writer, and English is written separately rather than translated. Sample lines: label "สามชั้น ปิดสนิท พกได้ / Three tiers. Sealed. Goes where you go."; error "That tier's out of stock. The other two aren't."; sold-out "Sold out. Next batch leaves the workshop Friday."; caption "Same clip Grandma used. Better gasket."; thank-you "Made in Thonburi. Kept by you." The workshop owner reads the Thai lines aloud before they ship.

**12. Applications.** *Packaging:* a three-part kraft box that stacks like the product, printed in cobalt and red spot colours with the rim stripe on every edge. Legal text sits in the bottom band, and the dieline has 3 mm bleed. *Merch:* a chore coat with the symbol embroidered small on the chest, the rim stripe on the cuffs, and an enamel pin of the favicon. *Social:* covers use the tier grid, and frame 0 shows the product stacking, with a hook of 5 words or fewer in Kanit. Posts show making, stacking and labelling, never flower. *UI:* the shop and batch-log web app use enamel ground, ink text, cobalt dividers and red only on "add to cart". Radius is 6 px, from the carrier's corner radius scaled down, and motion is a 250 ms ease-out "stack" with tiers landing in sequence.

**13. Book.** 12 sections per `templates/brand-book.md`, a token file with the table above, the asset folder, and a brand-on-a-page. The test to run: give a second agent only the book and ask for a market-stall banner. A pass is a banner with three bands, a painted price, the rim stripe and Thai-first copy, made without asking anything.

## Sources

- Structure ideas paraphrased from hue (github.com/dominikmartn/hue: "every adjective becomes a number", observed vs fallback) and local companion skills on art direction and character motifs (not public).
- Trademark search tools loaded 2026-12-11: tmsearch.uspto.gov, branddb.wipo.int; Thailand DIP search (search.ipthailand.go.th) found via search, blocked to scripted fetch.
- OKLCH: MDN `oklch()` reference; Evil Martians, "OKLCH in CSS: why we moved from RGB and HSL".
- Thai cannabis law: Reuters (9 June 2022 decriminalisation), AP and Thailand Government Public Relations Department (June 2025 controlled-herb notice and advertising ban).
- Tiffin carrier (pinto) as a Thai object: Wikipedia "Tiffin carrier"; Lampang rooster bowl: thailand.go.th "The Legend of Rooster Bowl GI Lampang".
- Font licences: google/fonts repository licence folders (Archivo, Kanit, IBM Plex Sans, IBM Plex Sans Thai Looped, IBM Plex Mono all OFL).
- Palette numbers: computed with a short OKLCH script during the build (hex to OKLCH, WCAG 2 contrast); `scripts/colorlib.py` does the same maths.
