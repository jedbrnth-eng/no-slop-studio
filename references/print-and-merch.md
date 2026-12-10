# Packaging, print and merch production

What a production artist knows that a screen designer doesn't: which process the job is really for, what that
process can and can't hold, how to build a file the printer accepts the first time, and how to show the result
without it looking like a template. Numbers below were checked against the named printer or standard on
2026-12-11 unless marked (unverified). Printer specs change and differ per machine: **the printer's own spec sheet
beats this file every time.** Ask for it before you build the file.

## 0. Order of work

1. **Process first, then art.** Quantity, budget, substrate and look decide the process (section 1); the process
   decides colour count, minimum line, resolution and file type. Designing first and "making it print" later is
   how jobs end up redrawn.
2. **Get the printer's template and spec sheet:** dieline, bleed, safe zone, profile, ink limit, file format,
   minimum line and type. POD services (Printful, Printify) publish per-product file guidelines; use their template.
3. **Build at final size** in a layout or vector app, with bleed, a safe zone and the dieline on its own layer.
4. **Preflight:** `uv run scripts/print_check.py <file> --size "WxH mm" --process <p>` plus the printer's own check.
5. **Proof** (section 11) and get sign-off on a physical sample when money or a run of more than a few hundred
   units is at stake.
6. **Mock up** honestly (section 10). A mockup sells; it never replaces the proof.

## 1. Pick the process

| Process | Use it for | Colour | Holds (minimum) | Watch for |
|---|---|---|---|---|
| Offset litho (CMYK + spot) | 500+ sheets, boxes, books, labels | CMYK + Pantone spots, varnish | 0.25 pt lines, 6 pt type is the usual floor (unverified, ask) | plates cost, so short runs are dear; ink limit; rich black only on big shapes |
| Digital (toner/inkjet) | 1-500 units, variable data, proofs | CMYK (some add white, clear, neon) | close to offset | colour drifts between runs and machines; some RIPs handle rich black differently (prepressure) |
| Risograph | zines, posters, art prints, 50-1000 | pre-mixed spot drums, 1-2 per pass | soft; shift tolerance 0-2 mm between colours | uncoated paper only, ink smudges; registration is loose by design |
| Screen print | apparel runs (12-24+), posters, bags | 1 screen per spot ink; white underbase on darks | about 0.25 mm lines (unverified, ask the shop) | each colour is a screen and a setup fee; halftones need an LPI the mesh can hold |
| DTG (direct to garment) | POD, one-offs, photos on cotton | full colour from sRGB; white ink on darks | soft edges and semi-transparency print badly | no white ink on white garments; black on black prints grey (Printful) |
| DTF (direct to film) | full colour on cotton and blends, small runs | full colour + white layer | lines 1 pt / 4 px at 300 DPI; text 10-12 pt (Printful) | stiff hand at first; small isolated text can peel; avoid soft edges |
| Embroidery | caps, polos, chest logos, patches | 6 thread colours per design on Printful standard | 1.27 mm (0.05 in) lines, 6.35 mm (0.25 in) text | no gradients, fine detail is dropped; digitising fee per design |
| Sublimation | all-over prints, mugs, jerseys | full colour, dye into polyester | fine | needs polyester (or poly-coated blanks) and white/light bases; dyes don't bond with cotton (Impressions) |
| Letterpress | cards, invitations, premium labels | 1-2 spot inks, solids | 0.25 pt lines, 6 pt type; reverse type 12 pt+ (Boxcar Press) | no tints (use a second, lighter ink); light ink on dark paper shows through |
| Foil stamping | logos, accents | metallic or pigment foil, opaque | 0.25 pt lines; 8 pt type, reverse 10 pt (Boxcar Press) | type prints bolder; foil can't cross a score, keep 1/8 in clear |
| Emboss / deboss | tactile marks on board | blind or registered to print | strokes about 1 pt to 0.5 mm, gaps 1 mm (printer pages vary, unverified) | detail thinner than the stock disappears; shows on the reverse |
| Spot UV | gloss accents on matte laminate | clear coat | about 0.3-0.5 mm lines (vendor pages, unverified) | registration about ±0.3-1 mm: never butt a spot UV shape tightly to printed type |

Rule of thumb for apparel: **embroidery for small, simple, premium** (chest logos, caps); **screen print for runs
of one design in few colours**; **DTG for many designs, few units, photographic art on cotton**; **DTF when DTG
can't handle the fabric or you need bright colour on a blend.**

## 2. Colour for print

**Screens show more colour than ink can make.** Saturated RGB blues, violets, neon greens and oranges fall outside
CMYK and go dull when converted. Decide on purpose: accept the shift (and proof it), redesign the colour, or pay for
a spot ink.

**Profiles.** Ask the printer which condition they print to. Common ones and their total area coverage (TAC),
from the ICC characterisation registry:

| Condition | Profile | TAC |
|---|---|---|
| Europe, coated (ISO 12647-2:2004) | Coated FOGRA39 (e.g. `Coated_Fogra39L_VIGC_300`; ISO Coated v2 is its ECI profile) | 300% for the VIGC 300 variant (260% variant exists) |
| Europe, current coated / uncoated | PSO Coated v3 (FOGRA51) / PSO Uncoated v3 (FOGRA52) | 300% for PSO Uncoated v3 |
| North America, coated | GRACoL2013 (CRPC6) | 320% |
| North America, publication | SWOP2013 (CRPC5) | 300% |
| Uncoated North America | GRACoL2013 Uncoated (CRPC3) | 280% |

So "keep total ink under about 300%" is a safe default, but the real number is the printer's. Newsprint and
uncoated stocks want less. `print_check.py --ink-limit` takes the number.

**Black.**
- Small type and thin rules: **100K only**, set to overprint. A 4-colour black on 8 pt text shows colour fringes
  when plates shift.
- Large solids: **rich black**, because 100K alone looks grey. Common builds: 40C 40M 40Y 100K, or 60C 40M 40Y
  100K (240%, more neutral); cool 60C 0M 0Y 100K; warm 0C 60M 30Y 100K (prepressure). Use it for shapes at least
  about 5 mm thick. Ask the printer for their house recipe.
- Never use the "Registration" swatch (100/100/100/100) as black. Pillow's naive `convert("CMYK")` makes black
  100C 100M 100Y 0K, which is the same mistake; convert with a real ICC profile.

**Spot colour (Pantone).** Use a spot when the brand colour is out of CMYK gamut, must match across runs and
substrates, or the job is 1-3 colours anyway (screen print, letterpress, riso, foil). Pick it from a **physical**
guide under daylight. The C and U suffixes are the same ink shown on coated and uncoated paper (Pantone support):
pick the guide that matches your stock, because the same ink looks different on each. Name spots exactly as the
printer's library names them, and never leave an unused spot in the file.

**Overprint and trapping.** White objects must never be set to overprint (they disappear). Black text overprints.
Where two spot inks meet, the printer usually adds trap; ask before you do it yourself. Riso and screen jobs often
want deliberate overlap, which you set up as overprint.

## 3. Files a printer accepts

- **Format:** PDF/X. **PDF/X-1a** = CMYK, greyscale and named spots only, no RGB/Lab, fonts embedded, no
  transparency in the 2003 flavour. **PDF/X-4** = PDF 1.6, live transparency and layers allowed, RGB/Lab/ICC data
  allowed and converted downstream, needs an output intent (the press profile or a condition identifier like
  FOGRA39) (prepressure). Send X-4 when the printer's RIP accepts it, X-1a when they ask for flattened CMYK.
- **Bleed:** 3 mm on every side (HelloPrint and most European printers); US printers say 1/8 in (3.175 mm).
  Stickers: Sticker Mule asks 1/16 in (1.6 mm) round the cut line. Anything that touches the trim extends into it.
- **Safe zone:** keep text and logos at least 5 mm inside the trim (HelloPrint); 3 mm is a common minimum for
  small items (unverified). Packaging panels: keep type clear of folds and glue areas by 3 mm or more (unverified;
  use the dieline's marked zones).
- **Resolution:** 300 ppi at final size for paper (HelloPrint, Sticker Mule). POD garments accept 150-300 DPI
  (Printful); Printify recommends 300 DPI and accepts 120-150 for very large products. Typing "300" into a
  resolution box adds nothing: ppi at final size is pixels divided by printed inches.
- **Fonts:** embedded or outlined. Outline the logo and wordmark always (they are artwork, not text).
- **Colour:** CMYK or named spots for offset and letterpress. **sRGB for POD garments:** Printful asks for sRGB
  (IEC 61966-2.1) and converts itself. Don't send CMYK to a POD printer unless asked.
- **Dieline:** a vector path on its own layer, as a named spot swatch (e.g. "Dieline"), set to overprint and not
  to print. Cut, crease and perforation in different spots or line styles, as the template shows.
- **Transparency and effects:** drop shadows, blends and glows must be flattened properly or sent as X-4. Check the
  flattened preview; white boxes and stitching lines around transparent objects are a classic failure.

## 4. Packaging structure and dielines

Always start from the converter's or printer's dieline. Your own drawing will be off by the board caliper.

- **Tuck-end cartons.** Reverse tuck end (RTE): top and bottom tucks close from opposite sides, cheapest to make.
  Straight tuck end (STE): both tucks close from the same side, so the front window and print look cleaner;
  slightly more board. Tuck top with auto-lock bottom for heavier products. Panels run glue flap, back, side, front,
  side (check the template). The flap is unprinted where it glues (no ink or varnish on glue areas).
- **Board grain** runs parallel to the main folds where possible, or panels bow. The converter decides; ask.
- **Mylar / stand-up pouches.** Artwork sits on a flat template showing seal areas (top and side seals, often
  around 5-10 mm, unverified), the zipper line, the tear notch and the bottom gusset. Keep type off seals and out
  of the gusset fold. On metallised film you need a white ink layer under anything that should not look metallic;
  leave the white out on purpose for metallic accents. Clear windows are areas with no white and no colour.
- **Labels.** Roll labels need the unwind direction (which edge comes off the roll first) for the labelling machine.
  On round containers, a wrap label's width must leave a gap or overlap the converter specifies; keep key type out
  of the overlap. Check the curvature: a label wider than about a third of the circumference can't be read at once.
- **Regulatory zones.** US: the principal display panel is the part most likely to be seen at retail (21 CFR
  101.1); identity of the product goes there, and the net quantity statement sits in the bottom 30% of it (21 CFR
  101.105, unverified this run). EU food: mandatory information in characters with an x-height of at least 1.2 mm,
  0.9 mm on small packs (largest surface under 80 cm², threshold unverified this run) (Regulation 1169/2011, via
  FSAI and BMLEH). Category rules
  (cosmetics, supplements, cannabis, alcohol, tobacco) differ per market: get the legal copy and its minimum sizes
  from the client's compliance person, and record who signed it off.
- **Barcodes (EAN-13 / UPC-A).** X-dimension 0.264-0.66 mm for retail point of sale (80-200%); target 0.33 mm =
  100%, where the symbol is 31.35 mm wide plus quiet zones of 3.63 mm left and 2.31 mm right, bars 22.85 mm tall.
  Never go under 80%, never truncate the height (GS1 Australia fact sheet). Dark bars on a light ground; black on
  white is safest. Red bars and red grounds fail because scanners use red light (rule of thumb). Get the GTIN from
  the client's GS1 membership, never invent one.

## 5. Apparel placement and sizes

Measured on an adult unisex tee; printers scale placement per garment size, so check the mockup for S and 3XL.

| Placement | Print size | Position | Source |
|---|---|---|---|
| Left chest | 2.5 x 2.5 in to 5 x 5 in (6.4-12.7 cm) | about 3 in (7.6 cm) below the neckline, 2 in from the armpit | Printful blog |
| Centre chest | 6 x 6 to 10 x 8 in; 8 x 8 in most common | top 3-3.5 in (7.6-8.9 cm) below the collar | Printful blog |
| Full front (DTG) | 12 x 16 in (30.5 x 40.6 cm); 15 x 18 in on selected products and sizes | 3-4 in below the collar | Printful help + blog |
| Full back | 10 x 12 to 12 x 16 in by product | high between the shoulder blades for upper back | Printful blog |
| Sleeve | most often 4 x 3.5 in max | centred on the sleeve, clear of hem and shoulder seam | Printful blog |
| Inside label (neck) | 3 x 1.13 in max | inside back neck | Printful blog |
| Embroidery left / centre chest | 4 x 4 in max | as print | Printful blog |
| Embroidery large front | 10 x 6 in | centred on the collar | Printful blog |

Design moves that look professional: the print is sized for the smallest garment it ships on, not the biggest;
a full-front print usually looks better at 10-11 in wide than at the 12 in maximum on M and smaller; type on a
left-chest print needs to survive 2.5 in (see the embroidery and DTF minimums).

## 6. Embroidery

From Printful's embroidery guide (flat and unlimited-colour embroidery):

- Minimum text height **0.25 in (6.35 mm)**; letters under 0.1 in (2.54 mm) may be removed. Minimum line
  thickness **0.05 in (1.27 mm)**. Thinner lines become run stitch or disappear.
- 3D puff (hats): lines between 0.2 and 0.5 in; bolder, simpler shapes.
- Standard embroidery: **up to 6 thread colours per design** from a 15-colour palette; no gradients or soft
  shading (unlimited-colour embroidery can do gradients in the CMYK gamut, not neon or metallic).
- Digitising: a one-time fee per design ($6.50 at Printful on 2026-12-11); you get an approval sheet.
- Avoid photos, distressed textures and fine repeating patterns. Leave negative space so a dense fill doesn't
  pucker the fabric, especially on stretch knits.

Craft notes (rule of thumb, unverified): satin columns read best between about 1.5 and 7 mm wide; wider areas
become fill stitch with a visible direction, so choose that direction as part of the design. Draw a separate
small-size version of the logo for embroidery rather than shrinking the print one. `print_check.py --process
embroidery` measures the thinnest stroke and gap in mm and counts flat colours.

## 7. Screen print, DTG and DTF specifics

- **Screen print on darks:** the shop prints a white underbase, flashes it (cures it just enough), then prints the
  colours on top, often with a final "highlight white". The underbase is usually choked (shrunk slightly) so it
  doesn't peek out at the edges (unverified detail; the separator does this). Each ink, including the underbase,
  is a screen. Tonal art is printed as halftones; many shirt printers run about 45-55 LPI (unverified, ask the
  shop). Using the shirt colour as one of the "inks" (knock it out of the design) saves a screen and softens the hand.
- **DTG:** send sRGB PNG with transparency, 150-300 DPI at size. Replace semi-transparent areas with halftone
  dots; leave black areas transparent on black garments (black ink over the white underbase prints grey); no white
  ink on white garments; light ink on red or maroon can look tinted; avoid hard rectangular borders, because
  the print can shift slightly as the garment comes off the pallet (all Printful).
- **DTF:** lines at least 1 pt (4 px at 300 DPI), text roughly 10-12 pt, no soft or feathered edges (the dots
  don't carry enough adhesive and the edge goes blotchy). Put a background shape behind small isolated text so it
  doesn't peel (Printful).

## 8. Stickers and labels

Sticker Mule (die-cut stickers and labels): vector or 300 PPI raster; standard border 0.1 in, minimum 1/16 in;
bleed 1/16 in round the cut line; mark a custom cut line with a 0.05-1 pt magenta stroke; text at least 6 pt and
lines at least 1 pt; CMYK colours recommended. Other printers use similar numbers; use their template.

- **Die-cut** cuts through the backing (the sticker is its own shape). **Kiss-cut** cuts only the vinyl, so the
  backing stays rectangular (easier to peel, room for a printed backing).
- Clear vinyl needs a white ink layer under anything that should be opaque; without it colours go see-through.
- Outdoor or bottle labels: vinyl or BOPP with a laminate, not paper.
- Keep the cut line away from thin features: a cut path can't follow a 1 mm spike cleanly; add border.

## 9. Riso, letterpress, foil and spot UV notes

- **Riso:** set every ink as a spot colour; the lab will name the drums and their nearest Pantone (one example lab:
  Bright Red ~ Pantone 185 U, Blue ~ 3005 U, Fluorescent Pink ~ 806 U). Set overprint on purpose. Expect 0-2 mm shift
  between colours and design for it (trap by overlapping, avoid hairline registration). Uncoated paper only.
- **Letterpress:** 1-2 spot inks is normal; lines 0.25 pt or more; no type under 6 pt; reverse type 12 pt or larger
  and maybe stroked to survive ink gain; no tints, print a lighter second ink instead; add crop marks or a 1 pt
  outline for trim instead of building at trim size (Boxcar Press).
- **Foil:** 0.25 pt lines minimum; 8 pt type; avoid reverses (10 pt minimum if you must); set type loosely
  because foil spreads; light foil on dark stock works because foil is opaque (Boxcar Press).
- **Spot UV, emboss:** separate layer or file, 100% solid spot, no gradients. Leave room for registration: don't
  make a spot UV shape that must line up exactly with a printed line.

## 10. Mockups that don't look like templates

Template mockups are slop: the same grey hoodie on the same concrete wall that every shop uses, with the art
floating flat on top. A good mockup shows the real product in the brand's world and gets the physics right.

**Choose the base (in this order):**
1. A photo of the real blank in the brand's light and setting (shot list in `mockup.py --blank`).
2. A licence-clean photo (CC0 or public domain; Commons and Openverse filter by licence:
   `ref_search.py --licence cc0`). Unsplash and Pexels use their own licences; read them for anything sold.
3. A Blender render of the product (`blender_render.py`): the best route when the brand already lives in 3D, or you
   need many colourways with identical light.

**Make it believable (what `scripts/mockup.py` automates):**
- **Perspective:** the 4 corners of the print area, read off the photo, not eyeballed scale.
- **Drape:** folds bend the art (displacement from the photo's own shading). Flat stripes across a fold are the
  tell of a fake.
- **Light:** the shading of the cloth multiplies through the ink, so a shadowed fold darkens the print and the
  light falloff crosses it. Light colours on a dark tee stay bright (underbase), black ink on a black tee nearly
  vanishes, as in real DTG.
- **Surface:** the weave or paper tooth shows on the ink; edges are slightly soft. Embroidery is raised, casts a
  small shadow and has stitch sheen (`--ink embroidery`).
- **Scale:** the print size on the photo matches the real spec (a 4 in chest logo on a medium tee is about a
  fifth of the flat chest width, roughly 20 in (unverified, measure the blank)). Measure from the collar seam.

```
uv run scripts/mockup.py --base tee.jpg --design front.png --quad "812,640 1290,655 1275,1240 798,1222" --out mock.png
uv run scripts/mockup.py --base cap.jpg --design logo.png --quad "..." --ink embroidery --out cap_mock.png
```

Then view it at 100% next to the base photo. Check that the folds cross the print, the edge isn't a sharp cut,
and the colour sits in the same light as the cloth. Hero shots for sale pages: render the art as a UV texture in
Blender, or print a real sample and photograph it. If a mockup shows an AI-generated model, follow the marketplace's
disclosure rule (Printful has a help article on this; read the current version).

## 11. Proofing

- **Soft proof:** view the CMYK conversion on screen with the press profile (Photoshop/Affinity proof colours;
  `print_check.py` estimates the out-of-gamut share). Good for spotting dull blues, not for final colour.
- **Hard proof:** a contract proof printed to the condition (e.g. FOGRA39) with a control strip, for brand colour
  sign-off on offset jobs.
- **Physical sample:** sew-out for embroidery, strike-off or wet sample for screen print, one POD sample order for
  DTG/DTF. Check it in daylight and after one wash for garments.
- **Pantone check:** hold the physical swatch book against the sample under the same light.
- **100% print-out:** print the label or box panel at actual size on any printer and read the smallest type at arm's
  length. Screens lie about size.
- **Approve in writing** with the proof file's name and date, so a later dispute has a reference.

## 12. Preflight script

`scripts/print_check.py` checks a raster or PDF against a process and writes JSON + Markdown next to the file
(or `--out`). Exit 1 on any FAIL.

```
uv run scripts/print_check.py poster.tif --size "420x594 mm" --bleed 3                 # offset, 300 ppi, CMYK
uv run scripts/print_check.py front.png --size "12x16 in" --process dtg --min-ppi 150    # POD garment
uv run scripts/print_check.py chest.png --size "4x4 in" --process embroidery            # strokes, gaps, colours
uv run scripts/print_check.py box.pdf --size "90x60 mm" --cmyk-profile PSOcoated_v3.icc
```

It checks: effective ppi at final size; whether the pixels include bleed; colour mode against the process; TAC
against `--ink-limit`; out-of-gamut share (round trip through a CMYK ICC profile: `--cmyk-profile`, env
`NO_SLOP_CMYK_ICC`, or a system profile; otherwise a labelled chroma heuristic); thin pure-black or rich-black
detail; CMY-built black; thinnest stroke and gap in mm; embroidery colour count; for PDFs the Trim/Bleed boxes,
font embedding, PDF/X output intent and the ppi and colour space of every placed image. It does **not** replace
the printer's preflight: it can't see overprint settings, spot names, trapping or whether a dieline is on its own
layer. Get the press profile from the printer for a real gamut number; system generic CMYK profiles are rough.

## 13. Anti-slop for print and merch

| Slop | Fix |
|---|---|
| RGB neon art sent to offset, comes back dull | design in the press gamut or buy a spot ink; proof the conversion |
| Screen-sized logo shrunk onto a cap | a separate embroidery drawing: 1.27 mm strokes, 6.35 mm text, 6 colours max |
| Art floating flat on a stock mockup | real blank or render, 4-corner warp, folds and light through the ink |
| Same grey hoodie on concrete as every shop | the brand's own setting, product and light (`mockup.py --blank`) |
| White box edge after trimming | 3 mm bleed (1/8 in US) and nothing critical within 5 mm of the trim |
| 72 ppi web image "set to 300" | real pixels: 300 ppi at final size for paper, 150-300 for POD garments |
| Rich black on 8 pt type | 100K overprint for type; rich black only on solids 5 mm and up |
| Full-front print maxed on every size | size for the smallest garment; 10-11 in wide often looks better |
| Barcode shrunk or cut short to fit | 80% minimum, full height, quiet zones, dark on light |
| Gradient and drop shadow on a 1-colour screen print | design for the inks: flat shapes, halftones on purpose, garment colour as an ink |
| Legal copy squeezed under the minimum | the legal minimum (e.g. EU 1.2 mm x-height) is part of the layout from the start |
| Mockup shown as proof of colour | physical sample or contract proof for colour sign-off |
| Template box with the brand dropped on | break one category convention on purpose (structure, material or finish) and say which |

## 14. Worked example: SAMCHAN merch and box (fictional, from `brand-craft.md`)

- **Chore coat chest mark:** embroidery, 3.5 x 3.5 in, three tier bars in cobalt and red on natural twill. The
  print logo's 1-unit rim lines were 0.6 mm at this size, under the 1.27 mm minimum, so the embroidery drawing drops
  the rims and thickens the clip to 1.5 mm. The gate is `print_check.py chest.png --size "3.5x3.5 in" --process embroidery`
  (must PASS: strokes, gaps, 2 thread colours), then a sew-out approved before the run.
- **Tee:** centre chest, 8 x 8 in, 2-colour screen print on natural cotton (cobalt and red, no underbase needed on
  a light shirt); 1 colour on the sleeve. For a black colourway, the shop adds an underbase screen: 3 screens front.
- **Three-tier box:** kraft board, 2 spot inks matched from a physical uncoated guide (U, because kraft is
  uncoated), RTE dieline from the converter, 3 mm bleed, legal and barcode in the bottom band per the tier grid,
  EAN-13 at 100% in black on a cream knockout panel (kraft brown lowers scanner contrast; verify with a scan test).
- **Mockups:** the workshop's own photos of a blank coat on a worn teak bench in window light, then
  `mockup.py --ink embroidery`; the box rendered in Blender with the real dieline art as a texture.

## Sources

- Printful: "How should I prepare my design for embroidery?" (help.printful.com), Design file guidelines
  (printful.com/design-file-guidelines), "What should I know about the standard 15 x 18 print placement for DTG
  products?", T-shirt design placement guide and "Everything you need to know to prepare the perfect print file"
  (printful.com/blog). Loaded 2026-12-11.
- Printify help: "What type of print files does Printify require?".
- Sticker Mule FAQ: artwork specifications for die-cut stickers and labels.
- Boxcar Press: letterpress design tips; designing for foil stamping.
- prepressure.com: Rich black; What is PDF/X-1a; What is PDF/X-4.
- International Color Consortium, characterisation data registry (color.org/registry): TAC per profile.
- ECI downloads page (eci.org): PSO Coated v3 / FOGRA51-52, eciCMYK.
- GS1 Australia, EAN-13 barcode fact sheet (August 2026).
- eCFR 21 CFR 101.1 (principal display panel). EU 1169/2011 x-height via FSAI and the German BMLEH summaries.
- HelloPrint help centre (3 mm bleed, 5 mm safe area, 300 dpi CMYK PDF), via search result text.
- Pantone support: coated and uncoated. St. Edward's University Risograph Lab guide (registration, Riso-Pantone
  equivalents). Impressions magazine: apparel sublimation basics.
- Spot UV and emboss figures: vendor pages found by search (printpeppermint.com, nonstopprinting help), not
  independently confirmed; marked unverified above.
- Consulted for structure: `brand-craft.md` (this skill), github.com/EL4CTEO/blender-skills and a local reels
  companion skill (mockup routes). No text copied.
