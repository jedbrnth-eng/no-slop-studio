# Directions: samchan

## Direction 1: The lunchbox (shipped as v1, retired after owner review)
- Concept (one line you could see in the work): the product is the poster, labelled like a catalogue page
- Aesthetic + twist: 13 Technical spec sheet structure, 38 Thai street signage surface (painted numeral, Thai-first type)
- Refs it takes from (numbers) and what it takes: 05 silhouette, 24/25 object-first catalogue layout, 17 painted numeral, 26 rim line as device, 31 one mass + one red accent
- Palette tokens: paper #EFE8D8, enamel green #1E5A3C, shophouse red #C23B22, ink #1B1F1A
- Type pairing (with licence): Kanit Black (OFL) Thai display, Chonburi (OFL) numeral, IBM Plex Mono (OFL) specs
- Image / 3D / motion treatment: procedural Blender model, studio HDRI + 3-point, soft contact shadow, paper grain
- Beats the best ref because: ref 25 sells one object with air; this adds a working spec system and bilingual hierarchy
- Anti-slop check (references/anti-slop.md): pass. No gradient, no glow, no stock people, real type, accent from a real object

## Direction 2: The sign painter (rejected)
- Concept (one line you could see in the work): the brand is painted on the shop shutter like ref 17
- Aesthetic + twist: 38 Thai street signage, full surface, hand-painted numerals and enamel plate
- Refs it takes from (numbers) and what it takes: 14 stacked Thai and Latin plate, 17 painted numeral
- Palette tokens: shophouse red #C23B22, market yellow #F2C230, sign blue #1B4F9C
- Type pairing (with licence): Chonburi (OFL) + Sriracha (OFL)
- Image / 3D / motion treatment: photographed shutter texture, product small
- Beats the best ref because: it doesn't; loud and hard to keep consistent on small products, so rejected
- Anti-slop check (references/anti-slop.md): red/yellow drifts toward the fast-food median (the red-and-yellow fast-food fascia from the hunt)
- Why it was retired: the owner looked at v1 and said the colour scheme "seems a bit Claude like". He was right. Paper #EFE8D8 + a rust serif numeral + mono micro-caps is the oatmeal + clay house look (`anti-slop.md`, "The house default"), and the paper wasn't sampled from any ref; it came from taste memory. Round 2 of the crit scored colour 5, which shows a model grading its own work agrees with itself.

## Direction 3: The ride home (picked; v2 shipped, then rebuilt as v3)
- Concept (one line you could see in the work): the tiffin wears Bangkok taxi paint, and the poster wears the taxi livery
- Aesthetic + twist: 38 Thai street signage (Thai-first type, painted numeral), with the colour logic of real Bangkok taxi livery instead of paper
- Refs it takes from (numbers) and what it takes: 41 the green-yellow livery split (the field, split exactly on the middle rim), 40 taxi pink (the enamel body), 42 pink and green in one street frame (the clash is local, not a stunt), 43 benjarong cobalt (the rims), 05 silhouette, 17 painted numeral
- Palette tokens (each with the ref it was sampled from): livery yellow #EBCB2F (ref 41, median #D5BF4E in shade, lifted to the lit paint) · livery green #17702A (ref 41, median #1D8322, one step darker so yellow type holds) · taxi pink #E2246A (ref 40, lit panel #EF4590; the Blender base colour, darkened because AgX lifts it) · benjarong cobalt #132A8C (ref 43, #213587) · ink #0B2A12 (tinted from the livery green)
- Type pairing (with licence): Kanit Black + Medium (OFL) for everything set; Chonburi (OFL, a Thai sign-painter display face) for the numeral only. IBM Plex Mono dropped: mono micro-caps were part of the house look
- Image / 3D / motion treatment: same procedural Blender model, re-materialled as glossy enamel (coat 0.7), AgX Punchy, transparent render with the floor shadow feathered into the green
- Beats the best ref because: ref 41 is a car that happens to be two colours; this turns the livery into a layout grid and a product colourway that only makes sense in Bangkok
- Anti-slop check (references/anti-slop.md): pass. `slop_signals` house-default PASS, no gradient, no glow, real type, every colour from a ref

### v3 of direction 3 (after a cross-family crit of v2)
A blunt external crit of v2 (Gemini via `agy`) scored type, space, craft, originality and fit at 2. It was right
on five points: the giant Chonburi `3` was a template crutch and a second pink; the spec table and the
`NO-SLOP STUDIO SHOWCASE` footer were credibility wallpaper unreadable on a phone; Kanit Black is the first font
every model picks for Thai; English carried the message while Thai was garnish; and nobody noticed that
สามชั้น reads as หมูสามชั้น (pork belly) to every Thai reader. v3 keeps the livery idea and fixes those.

- Concept (one line you can see): the tiffin wears taxi paint, and the poster tells Bangkok it is three tiers, not pork belly
- Layout: the render IS the poster. The tiffin is built inside a set painted livery yellow (wall) and livery
  green (floor), so the split, the bounce light and the contact shadow are real, not a 2D colour block. Headline
  in the yellow wall top-left, launch line on the green floor bottom-left, product on the right. No numeral,
  no eyebrows, no table, no footer.
- Headline options (Thai, the joke is the brand name):
  1. **สามชั้น ไม่ใช่หมู** ("Samchan, not pork"): denies the pork-belly reading out loud. Picked.
  2. สามชั้น ไร้มัน ("three layers, zero fat"): funnier to some, but reads like a diet product.
  3. หมูสามชั้น? ใส่ได้ทุกชั้น ("pork belly? fits in every tier"): leads with the food, loses the brand name as the headline.
  Picked 1 as the shout, with a second beat that flips it back: **แต่ใส่หมูกรอบได้ครบทั้งสามชั้น** ("but it holds
  crispy pork in all three tiers"). v3-r4 used แต่ใส่หมูสามชั้นได้ทุกชั้น; the external crit called the triple
  ชั้น repetition dad-joke cadence, so the final uses หมูกรอบ (crispy pork) instead.
  **Unverified by a native Thai reader.** The external reviewer (a model) called the headline and พรีออเดอร์ 15 ม.ค.
  natural; that is not a substitute for a Bangkok copywriter.
- Copy stack (3 levels): headline + second beat · one Thai spec line (ปิ่นโตเคลือบ 3 ชั้น · ชั้นละ 850 มล.) + the
  Latin wordmark SAMCHAN · launch line พรีออเดอร์ 15 ม.ค. + @samchan.bkk. The English explainer sentence from
  v3-r4 was cut (a translated pun is not a pun; English goes in the caption). `แบรนด์สมมติ · fictional brand`
  is one 14 px line bottom-right.
- Palette tokens (each from a ref): livery yellow #EBCB2F (ref 41) = the set wall; the render lands it at
  #E0C53A-#EDD03E, measured · livery green #17702A (ref 41) = the floor; albedo nudged to #04652C so the yellow
  bounce lands near the ref instead of olive · taxi pink #D81F63 enamel (ref 40), pooling to #97103F at the rims ·
  benjarong cobalt #132A8C rims and grip (ref 43) · gold hairline #C9A23A (ref 43 gilding) · ink #0B2A12 (tinted
  from the green). Type on the wall is ink, type on the floor is livery yellow. No other colours.
- Type (with licence): **Noto Sans Thai Looped** (OFL, variable wdth 62.5-100, wght 100-900), one family. Headline
  900 at 62.5% width; everything else 500-800 at normal width. Picked from a specimen of six OFL Thai faces
  (Noto Looped, Pridi, Mitr, Pattaya, Bai Jamjuree, Chonburi; `job/specimen.html`): the looped heads are the Thai
  of bus boards and shop signs, the condensed cut stacks tall in the wall, and it is not Kanit. Tone marks: the
  stacked ั้ of ชั้น gets ~65 px of headroom from the top edge at display size (v2 hit its eyebrow bar).
- Image / 3D treatment (`scene_pinto.py`): tiers are real meshes with low-frequency waviness and soft dents from
  the spun steel, enamel pools darker toward both rims, two small chips on the top rim show ground coat and dark
  steel, ear brackets are stamped parts (riveted base plate, cheeks, front plate, pressed ribs, rounded ends), the
  carry strap runs under the bottom tier as a cradle, the grip is a sleeve around the bar. Wall wash moved far and
  broad, and the rim and strip lights are light-linked to the tiffin only: that killed the hot spot that the
  rim light burned into the top-right of the wall. Standard view transform, exposure -0.35, 160 spp.
- Beats the best ref because: ref 41 is a car that happens to be two colours; here the livery is the set, the
  product colourway and the layout grid at once, and the name's double meaning becomes the headline.
- Anti-slop check: house-default PASS (oatmeal 0%), no gradient, no glow, no serif + mono, no centred hero, no
  card grid; all colour sampled; real type set in HTML.
