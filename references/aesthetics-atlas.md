# Aesthetics atlas

A working atlas of 48 visual languages an agent can commit to. Use it the way an art director uses a name: "this is Swiss with a riso surface", not "clean and modern". A named direction tells everyone which rules apply, which refs to pull and which mistakes to watch for.

This file sits between the hunt and the directions in the studio loop. `reference-hunt.md` says where to look in general; this atlas says what each language actually is, so the board and the directions have a spine. `anti-slop.md` lists slop by medium; each entry here adds the slop version of that one language.

## How to use an entry

1. **Pick by job, not by taste.** Read "best for / wrong for" first. A beautiful language on the wrong job is still a miss.
2. **Pull the real refs.** Every entry names archives and search terms. Load at least 5 real artefacts from the era before making anything (M jobs and up). The atlas is a summary; the originals hold the details that make work feel real.
3. **Commit to the moves.** Pick 3-4 signature moves and use them hard. Dabbling in seven reads as a theme party.
4. **Swap the palette for the brand's.** The hex values show the logic (how many colours, what temperature, which one does the shouting). Keep the logic; take the actual colours from the brand's real-world object (`brand-craft.md`).
5. **Name the slop version in the direction write-up** and say how you avoid it. That sentence is the cheapest QA you will ever do.
6. **Twist it.** A pure revival is a costume. Say what belongs to this brand and not to 1968 (see "Mixing aesthetics").

Every hex here is an illustration of the language's colour logic, picked by eye from typical artefacts, not a sampled standard. Sample your own from the refs you load (`scripts/make_board.py` writes `palette.txt`).

## Fonts: the licence rule

Every font picked below (the backticked names on each **Type** line) is in `scripts/data/fonts.json` with its licence and source, checked on 2026-12-11, and `tests/test_atlas_fonts.py` keeps the two in step. Google Fonts families were confirmed by their folder and METADATA.pb in the `google/fonts` GitHub repo: OFL unless marked **(Apache)**, both fine for commercial work. Non-Google picks (D-DIN, Commit Mono, Departure Mono) name their source. No pick is on the catalogue's slop list except one marked "scoped", which is right for that entry and wrong everywhere else. "Avoid" fonts are either paid (fine if the owner holds a licence), overused to the point of reading as a template, or wrong for the language. If the house file names a local font library, check it first; a licensed classic beats a free lookalike.

Free lookalikes of famous paid faces are a compromise, so say so in the direction ("Archivo standing in for Akzidenz"). Never download "free" versions of paid fonts from dafont-style mirrors; they are usually pirated or redrawn badly.

## The 48 entries

**Modernist and classic:** 1 Swiss, 2 Bauhaus, 3 Constructivist, 4 Art Deco, 5 Art Nouveau, 6 Victorian apothecary, 7 Editorial magazine, 8 Luxury quiet, 9 Neo-brutalist web, 10 Rams industrial, 11 Japanese minimal, 12 Scandinavian.
**Systems and information:** 13 Technical spec sheet, 14 Scientific archival, 15 Cartographic, 16 Space-age NASA, 17 Terminal.
**Print subcultures and music:** 18 Risograph zine, 19 Xerox punk, 20 Psychedelic and funk, 21 Memphis, 22 City pop, 23 Rave flyer, 24 Acid graphics, 25 Southern rap bling and mixtape, 26 East Coast hip-hop photo cover.
**Screen era:** 27 Y2K chrome, 28 Frutiger Aero, 29 Vaporwave, 30 Pixel 8/16-bit, 31 Kidcore and toy.
**Street and wear:** 32 Skate graphics, 33 Streetwear drop, 34 Workwear utility, 35 Varsity.
**Roadside and nightlife:** 36 Americana roadside, 37 Vegas casino print.
**Thailand:** 38 Thai street signage, 39 Bangkok night-market neon, 40 Thai hand-painted film poster, 41 Thai temple and craft ornament.
**Cannabis retail:** 42 Cannabis dispensary-luxe, 43 Grow-tent utilitarian.
**Hand and craft:** 44 Ukiyo-e woodblock, 45 Claymation and stop-motion, 46 Paper-cut and collage, 47 Sketchbook, 48 Organic and biophilic.

### Quick pick by job

| Job | Strong first tries | Usually wrong |
|---|---|---|
| Fintech, dev tool, data product | 1 Swiss, 10 Rams, 13 Spec sheet, 17 Terminal | 29 Vaporwave, 31 Kidcore |
| Fashion, beauty, hospitality | 7 Editorial, 8 Luxury quiet, 11 Japanese minimal, 4 Deco | 9 Neo-brutalist, 30 Pixel |
| Music, club night, DJ set | 23 Rave flyer, 24 Acid, 20 Psychedelic, 18 Riso, 25/26 Rap | 8 Luxury quiet, 12 Scandinavian |
| Merch and drops | 32 Skate, 33 Streetwear, 34 Workwear, 35 Varsity, 19 Xerox | 14 Scientific |
| Food, drink, market stall | 38 Thai signage, 36 Americana, 6 Apothecary, 12 Scandinavian | 17 Terminal |
| Game or toy | 30 Pixel, 31 Kidcore, 45 Claymation, 21 Memphis | 8 Luxury quiet |
| AI mini-movie look | 40 Thai film poster, 45 Claymation, 44 Ukiyo-e, 46 Collage, 22 City pop | 9 Neo-brutalist |
| Wellness, cannabis, botanicals | 42 Dispensary-luxe, 48 Organic, 6 Apothecary, 43 Grow-tent | 29 Vaporwave, 39 Neon |

---

### 1. Swiss / International Typographic Style

- **Essence:** Objective communication: a strict grid, a grotesque sans and photography doing the talking.
- **Origin:** Zürich and Basel, 1950s-60s. Josef Müller-Brockmann, Armin Hofmann, Emil Ruder; the journal *Neue Grafik* (1958-65) spread it. Helvetica and Univers both appeared in 1957.
- **Moves:** (1) a modular grid drawn before anything else, often 4-12 columns with every edge snapped to it; (2) flush-left, ragged-right text, never justified; (3) one grotesque family, contrast by size and weight only; (4) huge scale jumps (a 300 pt number next to 9 pt captions); (5) asymmetric balance with large white fields; (6) objective photography or pure geometry, no illustration; (7) text set in tight blocks aligned to image edges.
- **Palette:** white, black and one hot colour, used flat. `#F4F2ED` paper, `#141414` ink, `#E2231A` red, `#1D4E9E` blue, `#BFBAB0` mid grey.
- **Type:** `Archivo`, `Schibsted Grotesk`, `Hanken Grotesk`, `Instrument Sans`. Neue Haas Grotesk or Akzidenz if the owner holds a licence. Avoid: Inter at one weight (that's SaaS, not Swiss); Helvetica clones with bad spacing.
- **Texture:** none, or offset-litho flatness. Crisp edges.
- **Motion:** linear or ease-out, 200-400 ms; elements slide along grid lines; no bounce.
- **Best for:** institutions, events, transit, data products, exhibition graphics. **Wrong for:** anything that needs warmth or appetite.
- **Slop version:** centred hero, Inter, a "grid" that's really a card stack. **Fix:** draw the grid first, set everything flush-left, make one element 10x the size of the rest.
- **Real refs:** Museum für Gestaltung Zürich poster collection (museum-gestaltung.ch, eMuseum), Lars Müller's *Neue Grafik* reprint, Müller-Brockmann *Grid Systems in Graphic Design*, Letterform Archive online archive, Fonts In Use tag "International Typographic Style". Search: "Müller-Brockmann Tonhalle poster", "Hofmann Basel poster".

### 2. Bauhaus

- **Essence:** Form from function, built from circle, square and triangle in primaries.
- **Origin:** Bauhaus school, Weimar 1919 (Gropius), Dessau 1925, Berlin, closed 1933. Herbert Bayer (universal alphabet, 1925), László Moholy-Nagy ("typophoto"), Joost Schmidt.
- **Moves:** (1) primary geometry as the composition, not decoration; (2) red, yellow, blue plus black on off-white; (3) lowercase-only sans (Bayer dropped capitals); (4) heavy bars and rules that organise the page; (5) diagonal and vertical type; (6) photomontage with type as a structural element; (7) visible construction lines.
- **Palette:** `#EFE9DC` paper, `#1A1A1A` black, `#D7262B` red, `#F2C200` yellow, `#1F4E9A` blue.
- **Type:** `Josefin Sans` (geometric), `Jost`, `League Spartan`, `Poiret One` (thin display). Avoid: the "Bauhaus 93" font; Bayer and Bauhaus revivals with fake stencil gaps.
- **Texture:** litho print, slightly uneven solids, paper tooth.
- **Motion:** shapes rotate on grid points, snap with ease-in-out 300-500 ms; mechanical and deliberate.
- **Best for:** education, architecture, design events, kids' learning products with adult taste. **Wrong for:** luxury, food appetite shots.
- **Slop version:** random primary circles sprinkled on a website. **Fix:** every shape must hold text or carry the grid; remove any shape that doesn't.
- **Real refs:** Harvard Art Museums Bauhaus collection, Bauhaus-Archiv Berlin, MoMA collection (search "Herbert Bayer"), Letterform Archive. Book: Magdalena Droste, *Bauhaus 1919-1933*.

### 3. Soviet Constructivist

- **Essence:** Graphic design as machinery: diagonals, wedges, photomontage and red.
- **Origin:** Russia, c. 1917-1932. Alexander Rodchenko, El Lissitzky (*Beat the Whites with the Red Wedge*, 1919), Varvara Stepanova, Gustav Klutsis, the Stenberg brothers' film posters.
- **Moves:** (1) a dominant diagonal that the whole page leans on; (2) hard-cut photomontage, faces at extreme scale; (3) condensed bold sans in blocks, often rotated; (4) red and black on cream, nothing else; (5) circles and wedges as force vectors; (6) type that runs into image; (7) megaphone-shout copy, short and imperative.
- **Palette:** `#EDE3CE` newsprint cream, `#C8202A` red, `#151515` black, `#8A8172` grey-brown, `#D9A441` ochre (rare).
- **Type:** `Russo One`, `PT Sans Narrow`, `Ruslan Display`, `Tektur`, `Rubik Mono One` (all have Cyrillic, checked in each family's METADATA.pb). Avoid: "faux Cyrillic" (Я for R, И for N) which reads as a joke to Russian speakers; Anton and Oswald, the default poster caps of the web; Bebas Neue, which has no Cyrillic on Google Fonts.
- **Texture:** halftone photo, misregistered red, newsprint.
- **Motion:** fast diagonal wipes, 150-250 ms, hard cuts on beat; zooms along the diagonal.
- **Best for:** protest, music, film festivals, sports, punchy editorial. **Wrong for:** calm wellness; anything where the political echo is a liability.
- **Slop version:** red star plus a hammer-ish icon. **Fix:** take the composition (diagonal, montage, scale), drop the state symbols.
- **Real refs:** MoMA's Stenberg Brothers exhibition (1997) pages, RISD Fleet Library Russian poster collection, Letterform Archive. Book: Stephen White, *The Bolshevik Poster*. Search: "Stenberg brothers poster", "Rodchenko Lengiz".

### 4. Art Deco

- **Essence:** Machine-age glamour: symmetry, stepped geometry, metallic line and speed.
- **Origin:** Named after the 1925 Paris Exposition internationale des arts décoratifs. A. M. Cassandre's posters (*Normandie*, 1935), the Chrysler Building, ocean liners.
- **Moves:** (1) bilateral symmetry with a strong central axis; (2) stepped and sunburst forms (ziggurat edges, fan rays); (3) thin-thick geometric display caps, often tall and condensed; (4) speed lines and dramatic low-angle perspective (Cassandre); (5) gold or silver line work on deep grounds; (6) inline and stencil letterforms; (7) airbrushed gradients on posters.
- **Palette:** `#0E1A2B` midnight, `#C9A45C` brass (not yellow-gold), `#EAE0CC` ivory, `#2F5D50` jade, `#8C2F2B` lacquer red.
- **Type:** `Poiret One`, `Limelight`, `Josefin Sans`, `Big Shoulders` (display optical size). Avoid: Broadway on everything; the "Gatsby" filigree template.
- **Texture:** lacquer, brushed metal, inlaid wood, lithographic airbrush.
- **Motion:** symmetric reveals from the centre axis, 400-700 ms ease-in-out; elevator-door wipes.
- **Best for:** hotels, bars, cocktail menus, perfume, cinema, events. **Wrong for:** casual youth brands, dev tools.
- **Slop version:** gold-foil Gatsby frames, black and yellow-gold everything. **Fix:** take Cassandre's perspective and speed, use brass not yellow, and let one strong geometric idea carry it.
- **Real refs:** MoMA (Cassandre *Normandie*), Cassandre estate site, V&A collections ("Art Deco poster"), Cooper Hewitt. Book: Bevis Hillier, *Art Deco of the 20s and 30s*.

### 5. Art Nouveau

- **Essence:** Organic line: whiplash curves, plant forms and a figure framed by ornament.
- **Origin:** c. 1890-1910 across Europe. Alphonse Mucha (*Job*, 1896), Hector Guimard's Paris Métro entrances, Vienna Secession (1897), Jugendstil in Germany.
- **Moves:** (1) whiplash curves that frame and contain; (2) a central figure inside a halo or arch; (3) hand-drawn display lettering that matches the ornament; (4) flat colour inside dark outlines; (5) plant and hair forms flowing into borders; (6) muted, warm palette; (7) mosaic and stained-glass divisions.
- **Palette:** `#E9DFC7` parchment, `#6E7F4E` sage, `#B8763A` copper, `#3B2E2A` umber outline, `#C99A9B` dusty rose.
- **Type:** best hand-lettered. Free supports: `Fraunces` (soft, warm text), `Cinzel Decorative` for small caps, `Federant`. Avoid: "Arnold Böcklin" on a modern product (period costume); Papyrus-adjacent "organic" fonts.
- **Texture:** lithograph, paper grain, gold leaf highlights.
- **Motion:** slow growth along curves, 800-1500 ms ease-out; vines drawing on.
- **Best for:** botanicals, tea, wine, theatre, beauty with a story. **Wrong for:** tech, sport.
- **Slop version:** AI "Mucha-style" girl with melted hands and gibberish lettering. **Fix:** draw the lettering yourself, use a real person or object, and keep ornament structural (it frames, it doesn't fill).
- **Real refs:** Mucha Foundation gallery, Met Open Access (search "Mucha"), Rijksmuseum, V&A. Search: "Secession poster Koloman Moser", "Jugend magazine cover".

### 6. Victorian apothecary label

- **Essence:** Abundant 19th-century commercial print: many typefaces, ornate borders, earnest claims.
- **Origin:** Britain and the US, c. 1840-1900. Wood type posters, chromolithographed labels, pharmacy and patent-medicine packaging. Clarendon (1845) is the period's signature slab.
- **Moves:** (1) 4-8 typefaces on one label, each line a new style; (2) centred, symmetric layout in an oval or shield cartouche; (3) ornamental borders and rules; (4) curved and arched baselines; (5) small caps, numbered formulas, batch numbers; (6) engraved illustrations; (7) cream or white paper with one or two inks.
- **Palette:** `#EFE6D2` label paper, `#2B2A26` black ink, `#7A1F1F` oxblood, `#2E4B3C` bottle green, `#B08D57` faded gold.
- **Type:** `IM Fell English`, `IM Fell DW Pica`, `Rye`, `Sancreek`, `Alfa Slab One`, `Abril Fatface`, `Ultra` **(Apache)**, `Holtwood One SC`, `Old Standard TT`. Avoid: Playfair Display as "vintage"; one-font "vintage" labels.
- **Texture:** letterpress bite, foxing, deckled edge, slightly over-inked counters.
- **Motion:** stamps and wipes; 0-200 ms snaps like a press impression; mostly static.
- **Best for:** craft spirits, soap, hot sauce, herbal products, barbers. **Wrong for:** youth tech, anything modern-medical (it reads as quackery).
- **Slop version:** the hipster label template with crossed arrows, "Est. 2019" and a deer. **Fix:** use real period structures (cartouche, batch number, mixed type) with claims and data true to this product; no "Est." if the brand is new.
- **Real refs:** Wellcome Collection (pharmacy labels, ephemera), Hamilton Wood Type & Printing Museum (woodtype.org), Smithsonian National Museum of American History, Library of Congress prints. Search: "patent medicine label", "wood type poster 1880".

### 7. Editorial magazine

- **Essence:** The spread as theatre: big photography, a confident serif, white space and rhythm across pages.
- **Origin:** Alexey Brodovitch at *Harper's Bazaar* (1934-1958) set the template; Willy Fleckhaus at *twen*, Fabien Baron, today's independents (tracked by magCulture).
- **Moves:** (1) a 12-column grid used loosely, with a strict baseline; (2) display serif at huge size cropped by the page edge; (3) full-bleed photography with type over the quiet part; (4) pacing: loud spread, quiet spread, loud; (5) drop caps, pull quotes and folios as design elements; (6) captions in a small grotesque; (7) one colour lifted from the cover photo for headlines.
- **Palette:** take it from the photography. Logic: `#F5F1EA` paper, `#151412` ink, one accent per issue like `#B3261E`, plus greys `#6F6A63`.
- **Type:** `Instrument Serif`, `Newsreader`, `Fraunces`, `Source Serif 4`, `Gloock` (display), with `Hanken Grotesk` or `Schibsted Grotesk` for captions. Avoid: Playfair Display + Montserrat (the default "magazine" template pair).
- **Texture:** coated or uncoated paper; photography carries the texture.
- **Motion:** slow page-turn pacing; cross-fades of 600-900 ms; text reveals by line.
- **Best for:** long reads, fashion, culture, portfolios, launches with a story. **Wrong for:** dense dashboards.
- **Slop version:** a "magazine layout" with a stock photo and lorem pull quote. **Fix:** commission or shoot the photo, write a real headline, and pace a sequence of at least 3 spreads.
- **Real refs:** magCulture, Fonts In Use (format "magazine"), Letterform Archive, Met's Brodovitch research page. Books: Jeremy Leslie *magCulture*; Kerry William Purcell *Alexey Brodovitch*.

### 8. Luxury quiet

- **Essence:** Wealth that whispers: restraint, perfect spacing, materials and silence.
- **Origin:** Jil Sander, Céline under Phoebe Philo (2008-17), The Row, Aesop's retail and packaging, Japanese and Belgian fashion houses. The look is about what's left out.
- **Moves:** (1) tiny type, wide tracking on caps (+8 to +15%), lots of air; (2) one family, two weights; (3) off-white, stone and near-black; colour comes from product and material; (4) still-life photography lit softly from one side; (5) no badges, no CTAs shouting; (6) asymmetric placements on a big canvas; (7) slow pacing, few words.
- **Palette:** `#EEEAE3` stone paper, `#1D1C1A` near-black, `#A39E93` warm grey, `#5C4A3B` leather, `#D9D2C5` linen.
- **Type:** `Hanken Grotesk` light, `Instrument Sans`, `EB Garamond` in small caps for a serif note, `Newsreader` light. Avoid: Playfair, Didot-everything, Cormorant italic headlines (the template "luxury" look), thin script.
- **Texture:** uncoated cotton paper, blind deboss, raw linen, stone, brushed metal.
- **Motion:** long ease-out (cubic-bezier(0.16,1,0.3,1)), 700-1200 ms; almost nothing moves.
- **Best for:** fashion, hotels, skincare, high-end objects. **Wrong for:** mass-market promos, kids, discount retail.
- **Slop version:** gold serif logo, black background, marble texture, "Luxury Redefined". **Fix:** take colour out, add space, show a real material close up, and cut the copy by half.
- **Real refs:** BP&O, The Brand Identity, Fonts In Use (fashion), Aesop store design press, Brand New. Search: "Jil Sander campaign typography", "Aesop packaging".

### 9. Neo-brutalist web

- **Essence:** Show the structure: raw boxes, hard shadows, system fonts, no polish theatre.
- **Origin:** Pascal Deville's brutalistwebsites.com (2014) catalogued raw, anti-slick sites; Gumroad's 2021 redesign brought "neubrutalism" to product UI.
- **Moves:** (1) visible 1-3 px black borders on everything; (2) hard offset shadows (4-8 px, no blur); (3) flat saturated fills; (4) system or grotesque fonts at large sizes; (5) visible grid and default-looking controls; (6) dense info, little imagery; (7) cursor and hover states that are obvious, not subtle.
- **Palette:** `#FFFDF5` off-white, `#111111` ink, `#FF90E8` pink (Gumroad-like), `#FFC900` yellow, `#23A094` teal. Pick 1-2 fills only.
- **Type:** `Archivo`, `Archivo Black`, `Public Sans`, `Space Mono`, `Martian Mono`. Avoid: Space Grotesk on everything (the 2021 default).
- **Texture:** none; pixels.
- **Motion:** instant or 80-120 ms, step easing; shadow collapses on press (translate 4 px).
- **Best for:** creator tools, indie products, portfolios, zines online. **Wrong for:** luxury, healthcare trust, older audiences.
- **Slop version:** neubrutalism kit: pastel cards with black outlines on a SaaS layout. **Fix:** make the rawness carry an idea (show the data, show the source), keep one fill colour, and break the template hero.
- **Real refs:** brutalistwebsites.com, Gumroad, Are.na, Godly. Search: "neubrutalism UI", "brutalist website index".

### 10. Rams industrial

- **Essence:** Less, but better: functional objects with one colour that means something.
- **Origin:** Dieter Rams at Braun (joined 1955, head of design 1961-1995) and Vitsœ (606 shelving, 1960). His ten principles of good design are published by Vitsœ.
- **Moves:** (1) light grey and white bodies; (2) one functional accent colour (orange or green for the switch that matters); (3) tight grids of dots and slots; (4) small sans labels, all aligned; (5) rounded-square forms, generous radii; (6) controls that explain themselves; (7) honest materials, no fake textures.
- **Palette:** `#E8E6E1` Braun grey-white, `#2A2A28` charcoal, `#C9C6BF` mid grey, `#E5541B` switch orange, `#4C7A54` signal green.
- **Type:** `Hanken Grotesk`, `Schibsted Grotesk`, `Instrument Sans`, `IBM Plex Sans`. Avoid: Akzidenz knock-offs with poor spacing; condensed display fonts.
- **Texture:** matte plastic, anodised aluminium, perforated metal.
- **Motion:** precise and short, 150-250 ms ease-out; toggles with a mechanical feel; no bounce.
- **Best for:** hardware, audio, calculators, utility apps, settings screens. **Wrong for:** nightlife, kids' entertainment.
- **Slop version:** "minimal" app with grey cards and no accent logic. **Fix:** give the one accent a single job (record, power, primary action) and line up every label to a dot grid.
- **Real refs:** Vitsœ "Good design" page, Braun archives, MoMA and Cooper Hewitt collections (search "Dieter Rams"), Teenage Engineering as a modern heir. Book: Sophie Lovell, *Dieter Rams: As Little Design as Possible*.

### 11. Japanese minimal (MUJI school)

- **Essence:** Emptiness as a container: unbleached materials, quiet type and objects without logos.
- **Origin:** MUJI, founded December 1980 as a Seiyu own-brand ("no-brand quality goods"), art-directed by Ikko Tanaka with copywriter Kazuko Koike; Kenya Hara later led its art direction (from c. 2001, unverified exact year). Hara's book *White* (Japanese edition *Shiro*, Chuokoron-Shinsha, 2008; English edition Lars Müller, 2009) states the philosophy.
- **Moves:** (1) a large empty field with one small object; (2) kraft, unbleached and natural colours; (3) small type, often vertical Japanese with tiny Latin; (4) generous margins, nothing touching edges; (5) product photographed flat or from directly in front; (6) no superlatives in copy; (7) labels as information, not decoration.
- **Palette:** `#F3F0E8` unbleached, `#C2B59B` kraft, `#3B3A36` sumi grey, `#8E2B23` small seal red, `#DAD6CC` linen grey.
- **Type:** `Zen Kaku Gothic New`, `BIZ UDPGothic`, `Noto Sans JP`, `Shippori Mincho` for serif moments, plus `Hanken Grotesk` for Latin. Avoid: brush fonts and fake kanji used as decoration.
- **Texture:** kraft, recycled paper, cotton, raw wood.
- **Motion:** almost none; 500-800 ms fades; one element at a time.
- **Best for:** homeware, stationery, calm apps, wellness, tea. **Wrong for:** hype drops, sports energy.
- **Slop version:** "Japandi" interior renders with beige everything and a bonsai. **Fix:** use real materials photographed in real light, and let information (size, weight, material) be the decoration.
- **Real refs:** ggg (ginza graphic gallery) archives, V&A and MoMA (Ikko Tanaka *Nihon Buyo*, 1981), MUJI product pages, Kenya Hara *Designing Design*.

### 12. Scandinavian

- **Essence:** Humane modernism: bold flat pattern, honest craft and light.
- **Origin:** Nordic mid-century design: Marimekko (Maija Isola's *Unikko*, 1964), Olle Eksell (Mazetti cocoa "eyes", 1956), Stig Lindberg ceramics, Arne Jacobsen, Alvar Aalto.
- **Moves:** (1) big flat pattern repeats with hand-cut edges; (2) cheerful primaries softened with white; (3) simple characters and eyes (Eksell); (4) honest wood, wool and ceramic; (5) friendly geometric sans; (6) generous light, pale grounds; (7) one bold motif repeated across everything.
- **Palette:** `#F7F4EE` snow, `#D2372C` poppy red, `#1F3D7A` cobalt, `#E9B44C` mustard, `#2B2B2B` black.
- **Type:** `Familjen Grotesk` (Familjen STHLM), `Albert Sans`, `Figtree`, `Bricolage Grotesque` (with character). Avoid: Work Sans (the 2018-22 SaaS default); thin hipster scripts; "hygge" brush fonts.
- **Texture:** screen-printed cotton, matte ceramic glaze, pale timber.
- **Motion:** playful but calm, 300-500 ms ease-out, small overshoot allowed (1.05).
- **Best for:** homeware, kids' brands with taste, cafes, public services. **Wrong for:** nightlife, luxury quiet.
- **Slop version:** generic flat illustration people with long arms. **Fix:** design one owned pattern from the brand's real object and repeat it.
- **Real refs:** Marimekko journal ("How the Unikko pattern was born"), olleeksell.se, LACMA and Cooper Hewitt textile collections, Nationalmuseum Stockholm.

### 13. Technical spec sheet

- **Essence:** The datasheet as aesthetic: numbers, callouts, tolerances and labels.
- **Origin:** Engineering drawings and component datasheets; DIN 1451 signage type (German standard from the 1930s); modern heirs like Teenage Engineering (OP-1, 2011) and Nothing.
- **Moves:** (1) a visible measurement grid with ticks and coordinates; (2) monospace or DIN-style labels at small sizes; (3) callout lines with numbered balloons; (4) tables of specs as hero content; (5) exploded diagrams; (6) a single signal colour (orange, yellow) for warnings and focus; (7) part numbers and revision codes.
- **Palette:** `#ECEBE6` drafting paper, `#1E1E1C` ink, `#FF5A1F` signal orange, `#9C9A92` graphite, `#2F6FDE` blueprint blue (sparingly).
- **Type:** `D-DIN` (OFL, Datto), `Barlow` and `Barlow Condensed`, `IBM Plex Mono`, `JetBrains Mono`, `Martian Mono`. Avoid: DIN knock-offs from dafont mirrors.
- **Texture:** blueprint diazo, vellum, laser-etched metal.
- **Motion:** stepped and precise; values counting, lines drawing on at constant speed; 120-300 ms linear.
- **Best for:** hardware, audio gear, outdoor equipment, developer tools, product launches. **Wrong for:** romance, food appetite.
- **Slop version:** fake HUD overlays with random numbers. **Fix:** every number on the page is a real spec of this product.
- **Real refs:** Teenage Engineering product pages, Standards Manual reissues, Fonts In Use ("DIN"), datasheets from component makers. Search: "exploded axonometric drawing", "technical datasheet design".

### 14. Scientific / archival

- **Essence:** The specimen drawer: plates, labels, catalogue numbers and the patience of a collector.
- **Origin:** Natural-history plates and museum cataloguing, e.g. Ernst Haeckel's *Kunstformen der Natur* (1899-1904); Edward Tufte's information design (1983 onward) is the modern rulebook.
- **Moves:** (1) objects on a plain ground in a grid, each numbered; (2) small serif labels with Latin names and dates; (3) engraved or stippled illustrations; (4) catalogue metadata rows (ID, date, location); (5) fine rules and plate borders; (6) faded inks on warm paper; (7) charts that follow Tufte: no chartjunk.
- **Palette:** `#EFE8D8` plate paper, `#2C2A25` iron-gall ink, `#5B6E5A` specimen green, `#9A4E36` rust label, `#B7AE98` foxing.
- **Type:** `EB Garamond`, `Crimson Pro`, `Libre Caslon Text`, `Sorts Mill Goudy`, `IBM Plex Mono` for catalogue IDs. Avoid: "old map" grunge fonts.
- **Texture:** laid paper, foxing, pinned labels, glass.
- **Motion:** slow pans across plates; labels typing on; 400-800 ms.
- **Best for:** museums, education, botanicals, research tools, collector products. **Wrong for:** hype, fast retail.
- **Slop version:** AI "vintage botanical illustration" with impossible plant anatomy. **Fix:** use public-domain plates (BHL, Rijksmuseum, Met) with credit, or photograph real specimens.
- **Real refs:** Biodiversity Heritage Library (Haeckel), Wellcome Collection, Smithsonian Open Access (CC0), Public Domain Review, Rijksmuseum. Search: "herbarium sheet", "museum specimen label".

### 15. Cartographic

- **Essence:** The map as layout: layered line work, hierarchy of labels, legend logic.
- **Origin:** National survey maps (Ordnance Survey, USGS, swisstopo), Eduard Imhof's Swiss relief shading, Harry Beck's London Underground diagram (1933).
- **Moves:** (1) layers: water, terrain, roads, labels, each with its own colour and weight; (2) contour lines as pattern; (3) label hierarchy by size, case, italic (water in italic blue); (4) legends, scale bars and north arrows as UI; (5) diagram simplification: 45 and 90 degree angles (Beck); (6) grid references; (7) muted fills with one route colour on top.
- **Palette:** `#F2EFE6` map paper, `#7DA7C4` water, `#C9D6B6` lowland green, `#B5835A` contour brown, `#D2403A` route red.
- **Type:** `Source Serif 4` italic for water, `Barlow Semi Condensed` and `Overpass Mono` for labels. Avoid: "treasure map" fonts.
- **Texture:** fold lines, waterproof paper, relief shading.
- **Motion:** routes drawing at constant speed; zoom with ease-in-out 600-1200 ms; labels fade in by hierarchy.
- **Best for:** travel, outdoor, logistics, city guides, location apps, festivals. **Wrong for:** single-product hero shots.
- **Slop version:** AI fantasy map with fake place names. **Fix:** use real geodata (OpenStreetMap, ODbL with credit) and real symbology.
- **Real refs:** David Rumsey Map Collection (free, 200,000+ maps), Library of Congress maps, swisstopo, OS historical maps. Book: Imhof, *Cartographic Relief Presentation*.

### 16. Space-age NASA

- **Essence:** Optimistic engineering: clean sans, mission patches, orange and white.
- **Origin:** NASA's 1975 Graphics Standards Manual by Danne & Blackburn (the "worm" logotype), reissued in 2015 by Jesse Reed and Hamish Smyth (Standards Manual). Plus Googie and 1960s space-race print.
- **Moves:** (1) a wide or extended sans for headlines; (2) a disciplined manual-style grid with lots of white; (3) mission-patch circles and chevrons; (4) red-orange as the only colour; (5) photography of real hardware and Earth; (6) numbered systems and codes; (7) rounded geometric details (the worm's curves).
- **Palette:** `#F4F3EF` white, `#E03C31` NASA red, `#0B1E3F` deep space navy, `#B9B8B4` aluminium, `#F28C28` reentry orange.
- **Type:** `Jost` (a Futura stand-in; Futura is the Apollo-era face), `Michroma`, `Tektur`, `Hanken Grotesk` for text. Avoid: Orbitron and Audiowide (the stock "sci-fi" faces); Nasalization on everything; Eurostile clones.
- **Texture:** foil, aluminium, mission patch embroidery, archival film grain.
- **Motion:** slow, weighty, countdown pacing; ease-in-out 800-1500 ms; parallax of real photos.
- **Best for:** science, hardware, aviation, ambitious launches, merch. **Wrong for:** organic food, intimate brands.
- **Slop version:** neon "sci-fi" HUD with planets and lens flares. **Fix:** go to the manuals and the real photos; NASA imagery is generally free to use (check each image's terms) but never imply endorsement or use the insignia.
- **Real refs:** standardsmanual.com, images.nasa.gov, Order's project page for the reissue, Smithsonian Air and Space. Search: "NASA Graphics Standards Manual 1975 pages".

### 17. Terminal (done right)

- **Essence:** The honest machine: monospace, plain text, real output, restraint.
- **Origin:** Teletypes and video terminals (IBM 3270 from 1971, DEC VT100 from 1978), green P1 and amber P3 phosphor, Unix man pages, early BBS culture.
- **Moves:** (1) one monospace family at 2-3 sizes; (2) a character grid: everything aligns to the cell; (3) real command output as content (logs, diffs, tables); (4) one accent colour for the prompt or cursor; (5) ASCII rules and box-drawing characters instead of borders; (6) a dark or paper background, never pure black with neon glow; (7) blinking cursor as the only animation.
- **Palette:** `#0F1110` warm off-black, `#D7D3C8` paper text, `#8FBF7F` muted phosphor green or `#E3A857` amber (pick one), `#5E615C` dim grey for comments.
- **Type:** `JetBrains Mono`, `IBM Plex Mono`, `Commit Mono` (OFL, commitmono.com), `Departure Mono` (OFL pixel mono, GitHub rektdeckard/departure-mono), `Martian Mono`, `VT323` for true CRT moments. Avoid: Fira Code ligature showing-off; "hacker" glitch fonts.
- **Texture:** none, or a faint scanline only on video. No CRT bulge filters on UI.
- **Motion:** typed output at realistic speeds (30-60 chars per 100 ms bursts), step easing, cursor blink at ~530 ms.
- **Best for:** developer tools, CLIs, AI agents, changelogs, technical docs. **Wrong for:** fashion, food, kids.
- **Slop version:** Matrix rain, neon green on #000, glitch type, a hooded figure. **Fix:** show the product's real terminal output, tinted off-black, one muted accent, perfect alignment.
- **Real refs:** the product's own CLI, man pages, VT100 manuals on archive.org, Fonts In Use (monospace). Search: "VT100 user guide scan", "IBM 3270 screen".

### 18. Risograph zine

- **Essence:** Spot-colour stencil printing: overprint, grain, misregistration and DIY energy.
- **Origin:** Riso Kagaku's Risograph 007, launched in Japan in August 1984 as a full-auto office duplicator (the digital 007 followed in 1986, the Risograph brand in 1980, per riso.co.jp company history); adopted by zine makers and art-book fairs from the 2000s.
- **Moves:** (1) 2-3 spot inks layered, overlaps make the third colour; (2) slight misregistration (1-2 mm) left in on purpose; (3) grainy halftones and visible stencil texture; (4) fluorescent pink as the signature ink; (5) photocopied or hand-drawn art; (6) staple-bound, small formats (A5, A6); (7) mixed type, often hand-cut.
- **Palette (approximate Riso inks):** `#FF48B0` fluorescent pink, `#0078BF` medium blue, `#FFE800` yellow, `#00838A` teal, `#F2EEE3` paper. These are screen approximations; use real ink names when printing.
- **Type:** `Space Mono`, `Syne`, `Bricolage Grotesque`, `Gloock`, `Rubik Mono One`. Velvetyne's libre fonts fit well (check each font's licence on its page). Avoid: clean Inter that kills the DIY feel.
- **Texture:** stencil grain, ink density variation, uncoated stock, overprint.
- **Motion:** frame-by-frame at 8-12 fps; shifts of colour layers 1-2 px; paper flips.
- **Best for:** zines, small events, indie music, art-book fairs, merch. **Wrong for:** banking, healthcare.
- **Slop version:** a "riso filter" with uniform noise on a digital gradient. **Fix:** separate art into real colour layers, multiply them, offset one layer, and add stencil grain per layer.
- **Real refs:** Riso studios' ink charts, Printed Matter, Letterform Archive, zine fairs. Search: "risograph zine overprint", "riso ink colour chart".

### 19. Xerox punk

- **Essence:** Cut, paste, photocopy: ransom-note type and high-contrast rage.
- **Origin:** Late-1970s punk. Jamie Reid's Sex Pistols graphics (*God Save the Queen*, 1977), Raymond Pettibon's Black Flag flyers, Linder Sterling. Survey book: *Fucked Up + Photocopied* (1999).
- **Moves:** (1) letters cut from different sources (ransom note); (2) photocopy contrast: blacks crushed, mid-tones gone; (3) tape, staples and torn edges visible; (4) one flat spot colour (pink, yellow) behind black; (5) handwritten scrawl over type; (6) collage of found imagery; (7) crooked placement, never centred cleanly.
- **Palette:** `#F2F0EA` copy paper, `#0D0D0D` toner black, `#FF3EA5` punk pink, `#FFE23D` warning yellow, `#9B9B9B` copier grey.
- **Type:** cut letters from real sources (scan them). Supports: `Special Elite` **(Apache)** typewriter, `Permanent Marker` **(Apache)**, `Rubik Mono One`. Avoid: "ransom note" fonts (repeated letters give them away).
- **Texture:** toner speckle, scan bed edges, tape, folds.
- **Motion:** stop-motion collage at 6-12 fps; hard cuts; jitter of 1-3 px.
- **Best for:** gig posters, merch, protest, music releases, edgy campaigns. **Wrong for:** trust-led finance.
- **Slop version:** a grunge texture pack over a clean layout. **Fix:** make it physical: print, cut, photocopy, scan.
- **Real refs:** V&A Jamie Reid archive, It's Nice That (Pettibon Black Flag archive), Boo-Hooray flyer lists. Search: "punk flyer 1979 photocopy".

### 20. Psychedelic and funk (late 60s-70s)

- **Essence:** Lettering that melts into the frame, vibrating colour and cosmic funk characters.
- **Origin:** San Francisco 1966-68 concert posters: Wes Wilson's Fillmore posters for Bill Graham, Victor Moscoso, Bonnie MacLean, Stanley Mouse and Alton Kelley. Funk: Pedro Bell's Funkadelic covers (from 1973), Overton Loyd. UK: Hipgnosis album covers.
- **Moves:** (1) lettering that fills and bends to the shape (Wilson adapted Vienna Secession lettering); (2) complementary colours at equal value so they vibrate; (3) dense, hard-to-read on purpose; (4) swelling, bulbous forms; (5) hand-drawn comic characters with marker-heavy detail (Bell); (6) concentric radiating patterns; (7) photo surrealism (Hipgnosis).
- **Palette:** `#F28C28` orange, `#7A2E8E` purple, `#2FA05A` green, `#F2D43D` yellow, `#E2367A` magenta, on `#F0E6CF`.
- **Type:** best hand-lettered. Supports: `Shrikhand`, `Bagel Fat One`, `Monoton`, `Fraunces` at heavy soft settings (Cooper-ish), `Corben`, `Rammetto One`. Avoid: the "groovy 70s" font packs; Cooper Black on every "retro" job; Righteous (the default "retro" face).
- **Texture:** silkscreen, offset with ink spread, blacklight posters.
- **Motion:** slow morph and colour cycling, 2-4 s loops; liquid-light-show wobble.
- **Best for:** music, festivals, cannabis culture, bars, vintage merch. **Wrong for:** utility UI.
- **Slop version:** a smiley daisy, wavy "groovy" text, orange gradient. **Fix:** hand-letter the title into a shape, choose one vibrating pair, and keep the composition dense.
- **Real refs:** wes-wilson.com, Bill Graham Archives, P-Funk cover art discography (pfunkarchive), georgeclinton.com Pedro Bell page, SFMOMA. Search: "Fillmore poster 1967", "Victor Moscoso".

### 21. Memphis (80s)

- **Essence:** Joyful rule-breaking: clashing patterns, primary pastels and toy-like geometry.
- **Origin:** Memphis group, founded by Ettore Sottsass after a meeting in his Milan home on 11 December 1980; debut of 55 pieces at Arc '74 gallery, 19 September 1981. Nathalie Du Pasquier, Peter Shire, Michele De Lucchi, Martine Bedin. Historian: Barbara Radice (*Memphis*, 1984).
- **Moves:** (1) clashing printed laminates (squiggles, dots, Sottsass's *Bacterio*); (2) geometric solids stacked like toys; (3) black-and-white pattern next to candy colours; (4) asymmetry with balanced weight; (5) thick black outlines; (6) objects as characters; (7) colour blocks on every face.
- **Palette:** `#F5E6CC` cream, `#EF4E7B` pink, `#2DB3B0` teal, `#F7C531` yellow, `#1C1C1C` black, `#5862C8` blue.
- **Type:** `Bungee`, `Rubik Mono One`, `Unbounded`, `Syne`. Avoid: Saved-by-the-Bell confetti squiggle fonts.
- **Texture:** plastic laminate, terrazzo, glazed ceramic.
- **Motion:** bouncy, squash-and-stretch, 300-500 ms with overshoot (1.1-1.2).
- **Best for:** kids-at-heart brands, events, toys, design shops, games. **Wrong for:** law, healthcare.
- **Slop version:** random confetti squiggles behind a SaaS headline. **Fix:** design one owned pattern and one object-character; use the patterns on surfaces, not as background noise.
- **Real refs:** memphis.it history and products, Design Museum London, V&A, Cooper Hewitt. Search: "Nathalie Du Pasquier pattern", "Sottsass Carlton bookcase".

### 22. City pop (Japanese 80s)

- **Essence:** Endless summer seen from a car: pools, palms, airbrush and empty resort light.
- **Origin:** Japanese record covers of the late 1970s and 80s. Illustrators Hiroshi Nagai (born 1947, Tokushima) and Eizin Suzuki; covers for Eiichi Ohtaki, Tatsuro Yamashita and others.
- **Moves:** (1) flat, hard-edged illustration of pools, cars, palm trees and modernist hotels; (2) no people, or tiny ones; (3) clear cyan skies with crisp shadows; (4) airbrushed gradients in skies and chrome; (5) small, neat English and Japanese titling; (6) lots of negative space; (7) late-afternoon or night-city light.
- **Palette:** `#3FB6E0` pool cyan, `#F27D72` coral, `#F6E7C1` sand, `#2B3A67` dusk navy, `#E8C547` sun yellow.
- **Type:** `Zen Maru Gothic`, `M PLUS Rounded 1c`, `Kaisei Decol`, with `Josefin Sans` or `Jost` for Latin and `Yellowtail` **(Apache)** for a script moment. Avoid: vaporwave fullwidth text and pink-teal grids (that's a different, later look).
- **Texture:** airbrush, silkscreen-flat colour, slight print grain.
- **Motion:** slow drift and parallax, 3-6 s loops; car-window pans.
- **Best for:** summer campaigns, music, travel, drinks, chill playlists, AI music videos. **Wrong for:** winter, utility.
- **Slop version:** AI "city pop anime girl" with sunset gradients. **Fix:** study Nagai and Suzuki's composition: architecture, shadow geometry, emptiness; no anime faces.
- **Real refs:** Fonts In Use (Tatsuro Yamashita *For You*, Toshiki Kadomatsu covers), Discogs cover images, Hiroshi Nagai books (e.g. *Time Goes By*, unverified title). Search: "永井博 illustration", "鈴木英人".

### 23. Rave flyer (late 80s-90s)

- **Essence:** The promise of a night: logos, line-ups, 3D chrome, fractals and phone numbers.
- **Origin:** UK acid house and rave from 1988 (the Second Summer of Love) to the late 90s: Fantazia, Dreamscape, Helter Skelter. Early computer graphics (fractals, 3D renders); The Designers Republic's Warp Records work in Sheffield.
- **Moves:** (1) a promoter logo at the top, huge; (2) dense line-up hierarchy with DJ names in different styles; (3) early-CGI fractals, 3D chrome and lens flares (real 1992 render quality, not modern); (4) small print: venue, info line, ticket outlets; (5) A5 and A6 formats, front-and-back; (6) smiley and dove icons; (7) gloss stock with colour-heavy CMYK.
- **Palette:** `#0A0A1E` night, `#00E5FF` electric cyan, `#FF2A6D` magenta, `#FFD400` acid yellow, `#B4FF39` lime. Background often full-bleed image, not black.
- **Type:** `Bungee`, `Bungee Shade`, `Zen Dots`, `Krona One`, `Michroma`, `Rubik Mono One`, `Big Shoulders`. Avoid: modern "rave" fonts with chrome presets; Orbitron and Audiowide as the lazy techno answer.
- **Texture:** glossy flyer stock, early-render banding, scanned folds.
- **Motion:** BPM-locked: 128-140 BPM cuts, strobe and flash on the beat (respect photosensitivity: no more than 3 flashes per second).
- **Best for:** club nights, DJ sets, festivals, mixes, streetwear capsules. **Wrong for:** corporate.
- **Slop version:** neon text on black with generic "techno" fonts. **Fix:** real line-up hierarchy, one era-correct render, and the small print that made flyers real.
- **Real refs:** fantazia.org.uk flyer library, borosix.co.uk UK Rave Flyer Archive, timwatersart.com fractal rave flyers, The Designers Republic site. Search: "1992 rave flyer front back".

### 24. Acid graphics

- **Essence:** Rave revival through modern tools: chrome liquid type, black grounds, organic-metal forms.
- **Origin:** Late 2010s design trend, documented by AIGA Eye on Design ("Acid Graphics Are the New Psychedelia"), which cites David Rudnick as the touchstone; roots in 90s rave and techno graphics and Y2K 3D.
- **Moves:** (1) black or near-black grounds; (2) chrome, liquid or blobby 3D forms; (3) distorted, stretched, or "tribal" sharp letterforms; (4) one saturated acid colour; (5) tiny technical text and barcodes; (6) symmetry and mirrored type; (7) dense, poster-first composition.
- **Palette:** `#0B0B0C` black, `#C9FF27` acid lime, `#D9D9D9` chrome mid, `#FF3B1F` signal red, `#8A8A8A` steel.
- **Type:** `Syne`, `Unbounded`, `Tilt Warp`, `Grenze Gotisch` for blackletter edge, `Space Mono` for micro-text. Velvetyne libre fonts (check each licence). Avoid: preset chrome text effects.
- **Texture:** liquid chrome renders, HDR reflections, film grain.
- **Motion:** slow chrome rotation, morphing type; 4-8 s loops; snap cuts on drops.
- **Best for:** electronic music, fashion drops, posters, album art, AI music videos. **Wrong for:** gentle wellness, kids.
- **Slop version:** a random chrome blob with neon text, "Y2K" in the brief. **Fix:** design the letterforms (don't preset them), use one acid colour with a job, and keep micro-type real (dates, catalogue numbers).
- **Real refs:** Eye on Design article, Are.na channels "acid graphics", Instagram @acidgraphix (look only). Search: "David Rudnick poster".

### 25. Southern rap bling and mixtape (90s-2000s)

- **Essence:** Maximal Photoshop wealth: chrome type, diamonds, cars, money, fire, all at once.
- **Origin:** Pen & Pixel Graphics, founded September 1992 in Houston by brothers Shawn and Aaron Brauch; covers for No Limit, Cash Money and Rap-A-Lot. 2000s street mixtape covers (Gangsta Grillz era) carried the look on.
- **Moves:** (1) chrome and gold bevelled 3D type, the title as an object; (2) artist cutouts composited into a fantasy scene; (3) stacked luxury props (cars, jewellery, champagne, mansions); (4) fire, lightning, explosions; (5) drop shadows and glow on everything; (6) label logo and "Parental Advisory" as part of the design; (7) every corner filled.
- **Palette:** `#C9A227` gold, `#D9DDE3` chrome, `#B3121B` fire red, `#2B1A4A` deep purple sky, `#0C0C0C` black.
- **Type:** custom 3D chrome title built in Blender or by hand; supports: `Black Ops One`, `Bowlby One SC`, `Ultra` **(Apache)**, `Rubik Mono One`. Avoid: one-click chrome text plug-ins (everyone can see it).
- **Texture:** early Photoshop compositing, airbrush, lens flares, 3D bevel.
- **Motion:** spinning chrome logo, slow push-in, flash cuts; 2000s music-video pacing.
- **Best for:** rap releases, ironic merch, comedy, parties, AI mini-movies with a wink. **Wrong for:** quiet premium.
- **Slop version:** a modern AI image "inspired by" with clean renders and no humour. **Fix:** commit to the excess and the era (real cutout edges, over-bevelled type), and make the joke on purpose.
- **Real refs:** University of Houston Libraries Pen & Pixel collection and finding aid, LA Times "Art Takes the Wrap for Rap" (1999), Pen & Pixel book *Pen & Pixel: Hip Hop Album Cover Art* (unverified title). Search: "Pen and Pixel covers No Limit".

### 26. East Coast hip-hop photo cover (90s)

- **Essence:** Street photography as myth: real place, real crew, grain and a small logo.
- **Origin:** 1990s New York and East Coast rap covers and magazine work: Def Jam, *The Source*; photographers like Janette Beckman and Ricky Powell; Hype Williams's music videos and *Belly* (1998) push it towards gloss.
- **Moves:** (1) a documentary photo is the cover: block, stoop, train, kitchen; (2) the logo small and sharp, often in one corner; (3) black-and-white or warm colour film with heavy grain; (4) fisheye and low angles (Hype Williams); (5) graffiti or tag lettering as the only ornament; (6) childhood-photo overlays and personal archives; (7) layout stays plain so the photo wins.
- **Palette:** take it from the photo. Logic: `#141210` shadow, `#E8E1D3` paper highlight, `#B08A57` warm skin and brick, `#3D4E5C` street blue, one logo colour like `#D33A2C`.
- **Type:** `Libre Franklin` (a Franklin Gothic stand-in) or `Archivo Narrow` for logos, `Archivo Black`, `Permanent Marker` **(Apache)** or `Sedgwick Ave Display` for tag moments (or commission a real writer). Avoid: fake graffiti fonts as headlines; Anton and Oswald (the YouTube-thumbnail caps).
- **Texture:** 35 mm grain, light leaks, flash falloff, VHS for video.
- **Motion:** handheld, 24 fps, hard cuts, freeze frames with a small title.
- **Best for:** musicians, streetwear, documentaries, photographers, city brands. **Wrong for:** fantasy, kids.
- **Slop version:** AI "90s rapper" with gold chains and a glitchy boombox. **Fix:** shoot real people in a real place; grain and flash do the rest.
- **Real refs:** Fonts In Use (album art), Discogs cover scans, Complex and Grailed features on *Belly*. Search: "Janette Beckman hip hop", "Ricky Powell photograph".

### 27. Y2K chrome

- **Essence:** Millennium futurism: liquid metal, bubble forms, translucent plastics and techno type.
- **Origin:** c. 1997-2004: The Designers Republic, Tomato (founded 1991), Hype Williams videos, iMac G3 translucency, PlayStation-era 3D. Documented by CARI (Y2K Aesthetic research from 2014).
- **Moves:** (1) chrome and iridescent 3D forms; (2) translucent coloured plastics; (3) wide extended sans and techno type; (4) grids of tiny icons and UI chrome; (5) silver-blue palette with one candy colour; (6) lens flares and blobs from early 3D; (7) futurist optimism.
- **Palette:** `#C7CDD6` silver, `#7FC7FF` ice blue, `#FF6EC7` candy pink, `#B6F2E0` mint plastic, `#1A1F2B` deep blue-black.
- **Type:** `Michroma`, `Zen Dots`, `Audiowide` (scoped: only for Y2K chrome display lines, where its rounded-square forms fit the period; it is a saturated sci-fi default anywhere else), `Syne`, `Unbounded`. Avoid: Orbitron; Eurostile knock-offs and the "Y2K font" packs.
- **Texture:** chrome, translucent polycarbonate, iridescent foil.
- **Motion:** bouncy-elastic, blobs morphing; 300-600 ms with overshoot; slow rotating objects.
- **Best for:** fashion, music, beauty, gadgets, Gen-Z campaigns. **Wrong for:** heritage and trust brands.
- **Slop version:** generic AI chrome blob plus butterfly clip-art and a pink gradient. **Fix:** build one real chrome object (Blender) tied to the product, and set real type in a layout.
- **Real refs:** CARI (cari.institute) Y2K pages, The Designers Republic, Art of the Title (Tomato), Hype Williams videos. Search: "iMac G3 advert", "Designers Republic Wipeout".

### 28. Frutiger Aero

- **Essence:** Corporate optimism of the mid-2000s: glossy glass, water, bubbles, sky and humanist sans.
- **Origin:** Name coined by CARI researchers (credited to Sofi Xian, also known as Sofi Lee, with Froyo Tam), c. 2017, describing c. 2005-2013 tech design: Windows Vista and 7 "Aero", glossy web 2.0, Frutiger-style humanist sans.
- **Moves:** (1) glossy, glassy surfaces with top highlights; (2) nature as tech: water drops, grass, blue sky, fish; (3) bubbles and lens flares; (4) humanist sans; (5) aurora wallpapers and green-blue gradients; (6) skeuomorphic icons; (7) clean white and sky blue grounds.
- **Palette:** `#3BA4E6` sky, `#6CCB5F` grass, `#E8F6FF` glass white, `#0E5AA7` deep aqua, `#C8F0F7` bubble.
- **Type:** `Figtree`, `Source Sans 3`, `Fira Sans`, `Commissioner` (humanist stand-ins; Frutiger, Myriad and Segoe are proprietary). Avoid: Outfit, Nunito and Work Sans (SaaS defaults that read as 2020, not 2007); rounded-cute fonts that push it into kidcore.
- **Texture:** glass, water, glossy plastic, dewdrops.
- **Motion:** smooth ease-in-out 400-700 ms, bubbles rising, glass sheen sweeps.
- **Best for:** nostalgic campaigns, water and eco brands with humour, music, ironic tech. **Wrong for:** serious modern product UI (it dates fast).
- **Slop version:** "Frutiger Aero" AI image with random bubbles, fish and a laptop. **Fix:** pick one real subject (water, sky) photographed for real, one glass material, and humanist type with proper hierarchy.
- **Real refs:** CARI Frutiger Aero page, Frutiger Aero Archive (frutigeraeroarchive.org), Windows Aero history. Search: "Windows Vista wallpaper", "web 2.0 glossy button".

### 29. Vaporwave

- **Essence:** Mall nostalgia as irony: early-web graphics, classical busts and chopped-and-screwed lounge music.
- **Origin:** Music micro-genre c. 2010-2012: Daniel Lopatin's *Chuck Person's Eccojams Vol. 1* (2010), Macintosh Plus's *Floral Shoppe* (Vektroid, released 9 December 2011, Beer on the Rug).
- **Moves:** (1) Windows 95-98 UI elements; (2) Greco-Roman busts, palm trees, dolphins; (3) pink and teal gradients, perspective grids; (4) Japanese text used as texture; (5) VHS degradation; (6) fullwidth Latin text ("Ａ Ｅ Ｓ Ｔ Ｈ Ｅ Ｔ Ｉ Ｃ"); (7) checkerboard floors.
- **Palette:** `#FF71CE` pink, `#01CDFE` cyan, `#05FFA1` mint, `#B967FF` violet, `#FFFB96` pale yellow.
- **Type:** `VT323`, `DotGothic16`, `Press Start 2P`, plus a period-correct serif like `Old Standard TT`. Avoid: using Japanese text you can't read (it may say something wrong).
- **Texture:** VHS noise, JPEG artefacts, CRT.
- **Motion:** slow, slowed-down, 0.8x speed; VHS tracking errors; looping GIFs.
- **Best for:** ironic music, parody, internet-culture campaigns, meme merch. **Wrong for:** nearly everything sincere.
- **Slop version:** the AI sunset grid with a bust and a pink gradient, which is now the default "retro" output. **Fix:** use it only for real irony with a specific target (a real mall, a real OS), and check every Japanese string.
- **Real refs:** MusicBrainz cover art (*Floral Shoppe*), vaporwave.wiki, CARI. Search: "Floral Shoppe cover", "Eccojams".

### 30. Pixel 8-bit and 16-bit

- **Essence:** Limits as style: a fixed palette, a fixed grid, every pixel placed on purpose.
- **Origin:** NES/Famicom (1983) with a small fixed palette; SNES with a 15-bit master palette (32,768 colours) but typically 256 on screen; arcade and home computers before them.
- **Moves:** (1) a stated resolution (e.g. 320x180) scaled by whole numbers only; (2) a fixed palette, 4-16 colours per sprite; (3) hand-placed outlines and selective outlining; (4) dithering for gradients; (5) tile-based layouts; (6) pixel fonts at native size; (7) no anti-aliasing, no rotation by odd angles.
- **Palette:** pick a published one from Lospec (e.g. the NES palette) and stay inside it. Example 16-bit-feel set: `#1A1C2C` night, `#5D275D` plum, `#B13E53` red, `#EF7D57` orange, `#FFCD75` sand, `#38B764` green, `#41A6F6` sky, `#F4F4F4` white.
- **Type:** `Press Start 2P`, `Silkscreen`, `Pixelify Sans`, `Tiny5`, `Micro 5`, `Departure Mono` (OFL), `DotGothic16` for Japanese. Avoid: pixel fonts scaled to non-integer sizes (blurry).
- **Texture:** CRT scanlines only on video; sharp pixels on UI.
- **Motion:** frame-by-frame at 8-12 fps for characters; step easing; screen shake of whole pixels.
- **Best for:** games, playful apps, merch, music visuals, nostalgic AI mini-movies. **Wrong for:** luxury, long-form reading.
- **Slop version:** AI "pixel art" with inconsistent pixel sizes and blurry edges. **Fix:** draw at native resolution in Aseprite or similar, or quantise generated art to a fixed grid and palette, then clean by hand.
- **Real refs:** Lospec palette list, The Spriters Resource (study only: those are copyrighted game rips), Kenney assets (CC0). Search: "pixel art selective outline tutorial".

### 31. Kidcore and toy

- **Essence:** The 90s playroom: primary colours, chunky shapes, stickers and fun without irony.
- **Origin:** An internet aesthetic drawing on 1990s and early-2000s childhood: toy packaging, kids' TV, school supplies, plastic primary toys.
- **Moves:** (1) primary and secondary colours at full saturation; (2) chunky rounded shapes, thick outlines; (3) sticker-like elements with white borders; (4) bubbly display type; (5) patterns of stars, smileys, dots; (6) plastic and rubber materials; (7) hand-drawn doodles.
- **Palette:** `#E63946` red, `#FFC93C` yellow, `#3A86FF` blue, `#2BC253` green, `#FF8FAB` bubblegum, on `#FFF8E7`.
- **Type:** `Fredoka`, `Baloo 2`, `Chewy` **(Apache)**, `Bagel Fat One`, `Mochiy Pop One`. Avoid: Comic Sans as a joke; ten fonts at once.
- **Texture:** glossy plastic, rubber, crayon, stickers.
- **Motion:** squash-and-stretch, springy overshoot (1.15-1.3), 250-400 ms; wobble.
- **Best for:** kids' products, toys, games, candy, playful merch. **Wrong for:** finance, B2B.
- **Slop version:** AI "kidcore" image of melted toys and fake logos. **Fix:** a real toy or a 3D model with clean materials, plus one owned character.
- **Real refs:** Kidcore article (Wikipedia), toy packaging archives, Strong National Museum of Play (unverified online access), Cooper Hewitt. Search: "90s toy packaging design".

### 32. Skate graphics

- **Essence:** Deck art as rebellion: screaming hands, skulls, cartoons and parody.
- **Origin:** California skateboarding from the late 1970s. Jim Phillips's *Screaming Hand* for Santa Cruz (1985), Vernon Courtlandt Johnson for Powell Peralta, Marc McKee and Sean Cliver at World Industries. History: Sean Cliver, *Disposable: A History of Skateboard Art* (2004).
- **Moves:** (1) illustration-first, thick ink outlines; (2) screen-print colour limits (3-5 spot colours); (3) gross-out, horror and parody humour; (4) logos as characters; (5) vertical compositions for the deck shape; (6) hand-lettering with drop shadows; (7) wear: graphics scraped by use.
- **Palette:** `#1E5BC6` Santa Cruz blue, `#F2C12E` yellow, `#D9381E` red, `#121212` black, `#F1ECE1` deck wood.
- **Type:** hand-lettered; supports: `Bowlby One SC`, `Bungee`, `Rubik Mono One`, `Permanent Marker` **(Apache)**. Avoid: generic "street" brush fonts.
- **Texture:** screen-print on maple, scratched graphics, stickers, grip tape.
- **Motion:** hand-drawn boil (redrawn frames, 12 fps), VHS skate-video cuts with fisheye.
- **Best for:** merch, skate and streetwear, music, energy drinks, youth brands. **Wrong for:** institutions.
- **Slop version:** an AI skull with fake brand names. **Fix:** commission or hand-draw; parody needs a target, not a third-party logo (no trade dress in anything sold).
- **Real refs:** Santa Cruz MAH *Screaming Hand* exhibition page, Gingko Press *Disposable Skateboard Bible*, The Deck Wall (thedeckwall.com). Search: "Jim Phillips Santa Cruz deck", "Sean Cliver World Industries".

### 33. Streetwear drop

- **Essence:** One logo device, scarcity and a weekly ritual. The brand is the release.
- **Origin:** Stüssy's signature logo (1980s California); Supreme (New York, 1994), whose box logo imitates Barbara Kruger's Futura Bold Oblique captions (documented on Fonts In Use); Palace (London, 2009), whose Tri-Ferg was drawn by Fergus Purcell.
- **Moves:** (1) one simple, repeatable logo device that works at 1 cm and on a building; (2) product shot flat on plain grounds, plus lookbooks on real streets; (3) drop calendars, countdowns and sold-out states as content; (4) product codes, season codes (FW26) and size runs as type; (5) collab lockups with "×"; (6) humour and in-jokes in copy; (7) the logo placed big on the garment, small everywhere else.
- **Palette:** brand red or one colour, plus black and white. Example: `#E1251B` red, `#FFFFFF`, `#111111`, `#BEBAB2` heather grey, `#2A3B5F` navy.
- **Type:** `Jost` (Futura-like), `League Spartan`, `Archivo Black`, `Big Shoulders`. Avoid: copying a famous box or triangle (that's trade dress, and it's illegal on product); Anton as the drop headline (it is the thumbnail default).
- **Texture:** screen-print plastisol, puff print, embroidery, woven labels, hangtags.
- **Motion:** fast cuts, product spins, countdown ticks; 12-24 fps lookbook stop-motion.
- **Best for:** apparel, merch, collabs, DJ and creator brands. **Wrong for:** services that need to feel stable.
- **Slop version:** a logo in a box in Futura, "limited" in every line. **Fix:** design a device from the brand's own world, release on a real schedule, and keep copy dry.
- **Real refs:** Fonts In Use (Supreme logo entry), New Yorker on Kruger and Supreme, Palace brand history (nss magazine), Hypebeast archives, lookbooks. Search: "streetwear lookbook editorial", "hangtag design".

### 34. Workwear utility

- **Essence:** Built to be used: canvas, rivets, stencils, pockets with a reason.
- **Origin:** American and European work clothing from the 1870s (Levi Strauss and Jacob Davis's riveted work trousers), French chore coats, military-spec stencilling. Now a fashion language too.
- **Moves:** (1) stencil and condensed type for part names; (2) woven labels and leather patches; (3) contrast stitching, rivets and bar tacks as detail; (4) duck canvas, denim and drill textures; (5) earth palette with one safety colour; (6) spec tables (fabric weight in oz or gsm, sizes); (7) honest wear: fading, patches, repairs.
- **Palette:** `#B5833A` duck brown, `#2F3A2C` olive drab, `#1E2A3A` work navy, `#ECE3D0` undyed canvas, `#FF6A13` safety orange.
- **Type:** `Big Shoulders Stencil`, `Saira Stencil One`, `Barlow Condensed`, `Stardos Stencil`, `Alfa Slab One`. Avoid: distressed fonts that fake wear.
- **Texture:** canvas weave, denim twill, leather, enamel pins, metal tags.
- **Motion:** practical: cuts on action, stamps; 200-300 ms ease-out.
- **Best for:** tools, outdoor, coffee, apparel, maker brands, grow gear. **Wrong for:** high-gloss tech.
- **Slop version:** "rugged" logo with crossed tools and a fake "Est." date. **Fix:** spec what the product actually is (weight, material, use) and let that be the graphics.
- **Real refs:** workwear brand archives, Fonts In Use (stencil), Cooper Hewitt textiles. Search: "chore coat label", "mil-spec stencil marking".

### 35. Varsity and collegiate sport

- **Essence:** Earned letters: chenille, arched slab serifs, two-colour outlines and numbers.
- **Origin:** US college sport from the late 19th century; Harvard dates its letter-sweater tradition to the 1880s. Letterman jackets, pennants, jerseys.
- **Moves:** (1) arched, outlined slab-serif letters; (2) two-colour schemes (school colours) with a white or cream outline; (3) chenille and felt textures; (4) big numbers; (5) crests and shields; (6) stripes on knit cuffs; (7) years and class codes ("CLASS OF 26").
- **Palette:** `#0F2340` navy, `#8E1B2B` maroon, `#F1E7CF` cream, `#C8A24A` old gold, `#1F5C3A` forest.
- **Type:** `Graduate`, `Alfa Slab One`, `Bevan`, `Holtwood One SC`, `Big Shoulders`. Avoid: real universities' marks (licensed and protected).
- **Texture:** chenille, felt, tackle twill, wool melton.
- **Motion:** pennant waves, scoreboard flips, 200-400 ms.
- **Best for:** merch, sports clubs, school and alumni, team apps, DJ crews. **Wrong for:** minimal tech.
- **Slop version:** fake college crest with nonsense Latin and a random year. **Fix:** build the crest from the brand's real symbols and dates; write Latin only if someone checks it.
- **Real refs:** letterman tradition histories, museum sports collections, Fonts In Use (collegiate). Search: "vintage pennant", "chenille letter patch".

### 36. Americana roadside

- **Essence:** Signs built to be read at 50 mph: arrows, stars, script and neon.
- **Origin:** US highway culture: Route 66 (1926), Googie architecture (named after John Lautner's Googies coffee shop, 1949), motel and diner signs; letterpress gig posters from Hatch Show Print (Nashville, since 1879); traditional sign painters (*Sign Painters*, Faythe Levine and Sam Macon, 2012).
- **Moves:** (1) arrows, boomerangs, starbursts; (2) script word over a block word ("Eat" over "DINER"); (3) neon tube line drawing; (4) gold-leaf sign painting with drop shades; (5) wood-type posters with mixed sizes; (6) pole signs: vertical stacks; (7) sun-faded colour.
- **Palette:** `#C8102E` diner red, `#F2D16B` sign yellow, `#2E8B8B` motel teal, `#F4EBDD` enamel white, `#1B1B1B` black.
- **Type:** `Yellowtail` **(Apache)**, `Alfa Slab One`, `Bevan`, `Racing Sans One`, `Monoton`, `Rye`; best is a real sign painter's lettering. Avoid: Lobster and Pacifico (the default "retro" pair).
- **Texture:** porcelain enamel, rust, neon tube, gold leaf, letterpress bite.
- **Motion:** neon sequencing (chasing arrows) at 2-4 steps per second; flicker sparingly.
- **Best for:** diners, burgers, bars, road-trip content, merch. **Wrong for:** modern minimal tech.
- **Slop version:** "retro diner" template with Lobster and a checkerboard. **Fix:** design a real sign: arrow, script plus block, and a reason it points somewhere.
- **Real refs:** Hatch Show Print, Getty's *Overdrive* exhibition pages, SAH Archipedia (Googie), Library of Congress (John Margolies roadside photos, public domain per LoC, unverified), the *Sign Painters* book. Search: "Googie sign", "John Margolies motel sign".

### 37. Vegas casino print

- **Essence:** Luck as graphics: felt green, chip red, gold script, starbursts and marquee bulbs.
- **Origin:** Las Vegas from the 1940s. YESCO built many signs; Betty Willis designed the "Welcome to Fabulous Las Vegas" sign (1959). The Neon Museum's Boneyard keeps retired signs. Matchbooks, chips, menus and playing cards carry the print side.
- **Moves:** (1) script wordmarks with drop shade on starbursts; (2) card suits and dice as a system; (3) chip edge spots as a pattern; (4) marquee bulb borders; (5) gold on red or felt green; (6) big numbers and odds; (7) carpet-pattern maximalism in backgrounds.
- **Palette:** `#0F5B3A` felt green, `#C4232B` chip red, `#D4AF37` gold, `#F3E9D2` card cream, `#151515` black.
- **Type:** `Monoton`, `Limelight`, `Yellowtail` **(Apache)**, `Bungee Inline`, `Abril Fatface`, `Rye`. Avoid: slot-machine "777" clip art type.
- **Texture:** felt, gold foil, clay chips, bulbs, matchbook card.
- **Motion:** chasing bulb borders, card flips, chip stacks; 80-150 ms steps.
- **Best for:** nightlife, games, poker or quiz apps, merch, "luck" campaigns. **Wrong for:** health and finance trust (and check gambling advertising law in the market).
- **Slop version:** gold coins and slot "777" with sparkles. **Fix:** borrow from real ephemera (chip edge spots, matchbook layout, carpet repeats) and build an owned suit or chip motif.
- **Real refs:** Neon Museum Las Vegas (Boneyard, Betty Willis pages), UNLV Special Collections (menus and ephemera, unverified online scope), YESCO history. Search: "vintage casino matchbook", "casino carpet pattern".

### 38. Thai street signage and market type

- **Essence:** Bangkok's vernacular: shophouse signs, hand-painted prices, three scripts sharing one board.
- **Origin:** Thai commercial streets from the 20th century: Chinese-Thai shophouse signs (gold on red), hand-painted shop boards, vinyl banners, marker-on-cardboard price tags. Modern Thai type history: looped (traditional, with head loops) versus loopless (modern, Latin-influenced) styles, studied in Typotheque's *New Thai Type* (Biľak, Mangas, Suveeranont). Cadson Demak (Bangkok, founded 2002) made many open Thai fonts.
- **Moves:** (1) Thai, Chinese and English stacked on one sign, each in its own style; (2) loopless bold Thai for shouting, looped Thai for official or trustworthy; (3) heavy outlines and drop shadows for legibility on busy streets; (4) phone numbers and LINE IDs huge; (5) hand-painted price numerals, often red on yellow or white; (6) photos of the dish on the sign; (7) laminated, sun-faded, patched layers.
- **Palette:** `#D7261E` shophouse red, `#F2C230` market yellow, `#1B4F9C` sign blue, `#F6F1E4` painted white, `#1A7F4B` pharmacy green, `#C9A15A` gold leaf.
- **Type:** `Kanit` (loopless, display), `Chonburi` (looped, high-contrast display), `Prompt`, `Mitr`, `Pridi`, `Sarabun` (official text), `IBM Plex Sans Thai` and `IBM Plex Sans Thai Looped`, `Sriracha` and `Itim` for marker-hand moments. Thai national fonts (TH Sarabun PSK etc.) are free under the DIP/SIPA licence, which asks you to notify DIP and SIPA before modifying. Avoid: Latin "Thai-style" fonts that fake Thai shapes (exoticising and unreadable to Thais).
- **Texture:** sun-faded vinyl, enamel paint, plywood, laminated menus, fluorescent tubes.
- **Motion:** street-documentary handheld, tuk-tuk-window pans; sign elements popping in at market rhythm.
- **Best for:** Thai food and drink, street brands, merch, Bangkok travel content, local launches. **Wrong for:** a non-Thai brand using it as "exotic" decor.
- **Slop version:** AI Bangkok street with garbled pseudo-Thai on every sign. **Fix:** real photographs, real Thai copy written or checked by a native reader, and fonts built for Thai (correct tone-mark stacking).
- **Real refs:** *Thaipography* by Tim Sumner (The Brand Identity store page), Typotheque *New Thai Type*, Cadson Demak (cadsondemak.github.io), BangkokType (bangkoktype.com, did not load during research). Search: "ป้ายร้าน เขียนมือ", "Bangkok shophouse sign".

### 39. Bangkok night-market neon (done properly)

- **Essence:** Mixed light at night: LED strips, tarps, grill smoke, fluorescent tubes and wet tarmac.
- **Origin:** Bangkok night markets: the Train Night Market Ratchada, famous for its aerial view of coloured tent roofs (reported closed or near-empty in recent years), Jodd Fairs (Rama 9), Chinatown's Yaowarat at night.
- **Moves:** (1) mixed colour temperatures in one frame (cool LED, warm tungsten, green fluorescent); (2) coloured tarps and canopies seen from above as a grid; (3) smoke and steam catching light; (4) LED flex "neon" signs in Thai and English; (5) reflections on wet ground; (6) crowds as texture, faces not the subject; (7) handwritten menu boards lit from below.
- **Palette:** from real frames: `#0E1220` night sky, `#FF4F7B` LED pink, `#38E1C6` LED teal, `#F7B733` tungsten, `#9BE36D` fluorescent green, `#E8532F` tarp orange.
- **Type:** `Kanit` Black, `Chakra Petch`, `Bai Jamjuree`, `Tilt Neon` for sign moments. Avoid: cyberpunk fonts and Japanese text in a Thai scene.
- **Texture:** smoke, rain, tarp plastic, steel carts, LED diffusion.
- **Motion:** slow push through the crowd, steam drift, sign flicker 1-2 per shot; 24 fps cinematic.
- **Best for:** food, nightlife, travel, music videos, AI mini-movies set in Bangkok. **Wrong for:** calm daytime brands.
- **Slop version:** "cyberpunk Bangkok": purple-blue neon, rain, holograms, Japanese signs, no smell of food. **Fix:** shoot or reference real markets: mixed light, real Thai signs, smoke, plastic stools, actual dishes.
- **Real refs:** your own photos (best), Reuters and AP photo archives (look only), Flickr Commons, Tripadvisor and press photos of Jodd Fairs (look only). Search: "ตลาดนัดกลางคืน", "Ratchada train market aerial".

### 40. Thai hand-painted film poster

- **Essence:** Painted montage: heroes, villains and explosions at many scales, with a hand-lettered Thai title.
- **Origin:** Thai cinema posters of the 1960s-80s, painted by hand. Somboonsuk Niyomsiri ("Piak Poster") was named a National Artist for 2015 in performing arts (film and television), honoured in early 2016 (Bangkok Post, Nation Thailand); Banhan Thaitanaboon and others. The *Bai Pid* (ใบปิด) exhibition in Bangkok (2022, Doc Club & Pub) revived interest.
- **Moves:** (1) painted portraits of the leads, big, with smaller action scenes around them; (2) a hand-lettered Thai title with outline, 3D or perspective; (3) dramatic gestures and expressions; (4) saturated paint with visible brush; (5) a credits block in simple type at the bottom; (6) diagonal montage composition; (7) tagline in a speech-like banner.
- **Palette:** `#D9452B` vermilion, `#F2C14E` marigold, `#2B5DA8` painted sky, `#2E2A26` umber shadows, `#F4E6CC` poster cream.
- **Type:** hand-letter the title (or commission a Thai letterer); `Chonburi`, `Kanit`, `Pattaya` for credits and secondary lines. Avoid: generic Latin "movie" fonts on a Thai poster.
- **Texture:** gouache or poster paint, brush marks, paper folds, cinema paste-up.
- **Motion:** slow Ken Burns across the painting, painted parallax layers, a title stamp.
- **Best for:** AI mini-movies, music videos, event posters, Thai food or drink with humour, film festivals. **Wrong for:** minimal tech.
- **Slop version:** AI "retro movie poster" with smooth digital paint and fake lettering. **Fix:** paint (or paint over) with real brush texture, letter the title by hand, and compose a montage with a clear hierarchy of faces.
- **Real refs:** Bangkok Post ("Reviving a lost art", "Poster boy"), Nikkei Asia on Thai movie posters, Matthew Hunt's Bai Pid write-up (blog.matthewhunt.com), Thai Film Archive (unverified online scope). Search: "ใบปิดหนังไทย วาดมือ", "Piak Poster".

### 41. Thai temple and craft ornament (respectful use)

- **Essence:** The Lai Thai vocabulary: flame-born kranok scrolls, gold on black lacquer, inlay and glass mosaic.
- **Origin:** Lai Thai (ลายไทย) is the traditional ornamental system on temple doors, manuscript cabinets and lacquerware; the kranok motif's prototype is the flame. Lai rot nam is gold leaf on black (rarely red) lacquer. Mother-of-pearl inlay and coloured glass and porcelain mosaic (e.g. Wat Arun) are related crafts.
- **Moves:** (1) kranok scrolls that grow from a stem, always directional; (2) gold line on black or deep red; (3) symmetric panels with framing borders; (4) four-petal (prajam yam) repeats as small patterns; (5) layered tiers (roof finials) as a silhouette idea; (6) inlay contrast: iridescent on black; (7) borders of small repeating units.
- **Palette:** `#121010` lacquer black, `#C8A048` gold leaf (matte, not yellow), `#7B1E1E` lacquer red, `#2D5B4E` glass mosaic green, `#E6DCC8` lime plaster.
- **Type:** `Srisakdi` (traditional decorative Thai), `Charmonman`, `Taviraj`, `Trirong` for looped elegance; Latin pairing: `EB Garamond` or `Fraunces`. Avoid: Latin fonts dressed with fake Thai flames.
- **Texture:** lacquer, gold leaf, mother-of-pearl, carved teak, stucco.
- **Motion:** slow reveals, gold catching light (specular sweep), 1-2 s ease-in-out; no spinning or bouncing of ornament.
- **Best for:** Thai hospitality, craft products, cultural events, premium packaging with Thai origin, used as one detail. **Wrong for:** jokes, alcohol labels with sacred images, footwear and floor graphics.
- **Slop version:** AI "Thai temple" art with a Buddha face, gold everywhere and fake script. **Fix:** decorative motifs only (kranok, prajam yam, borders), drawn properly from real references, used sparingly; never Buddha images, deities, yantra or royal symbols (see Cultural respect).
- **Real refs:** Thailand Foundation on lacquerware, Fine Arts Department publications, National Museum Bangkok, Jim Thompson House, Wikipedia "Kranok pattern" as a starting point. Search: "ลายกนก", "ลายรดน้ำ".

### 42. Cannabis dispensary-luxe

- **Essence:** Cannabis as wellness and design object: calm retail, matte jars, strain data as typography.
- **Origin:** Post-legalisation retail in Canada and the US from the mid-2010s (e.g. Tokyo Smoke in Toronto), apothecary and skincare retail as the model; packaging coverage on The Dieline.
- **Moves:** (1) a calm, gallery-like store and site; (2) strain names and data (type, THC/CBD, terpenes) as a typographic system; (3) colour-coded effect families instead of leaf icons; (4) matte glass, ceramic and paper packaging; (5) still-life photography with one strong shadow; (6) dry, witty copy; (7) a mark that doesn't need a leaf.
- **Palette:** `#EDE8DF` bone, `#2F3B32` deep sage-black, `#C98B5B` terracotta, `#9DB4A0` muted sage, `#6A4C7C` a dusk accent. Keep "weed green" out unless it's the brand's real object.
- **Type:** `Instrument Sans`, `Hanken Grotesk`, `Newsreader`, `Fraunces`, `IBM Plex Mono` for data. Avoid: stoner-cliché fonts; 420 jokes as the only idea.
- **Texture:** matte glass, frosted acrylic, cotton paper, ceramic.
- **Motion:** slow, smoky dissolves, 700-1200 ms; nothing frantic.
- **Best for:** licensed dispensaries, accessories, CBD, wellness. **Wrong for:** markets where it's illegal to advertise. Law note: Thailand decriminalised cannabis on 9 June 2022, then in June 2025 made the flower a controlled herb (prescription required) and banned its commercial advertising. Check current law and get local advice before any public-facing work.
- **Slop version:** a green leaf in a circle, neon green on black, "high quality" copy. **Fix:** take the brand from a real object (a jar, a curing room, a family farm), use data as design, and design a mark with no leaf.
- **Real refs:** The Dieline (cannabis category), GDUSA cannabis branding gallery, studio case studies (Tokyo Smoke credits differ by source: check before citing). Search: "cannabis packaging design dieline".

### 43. Grow-tent utilitarian

- **Essence:** The grower's real world: Mylar, zip ties, LED casts, pH numbers and Sharpie on tape.
- **Origin:** Home and small-farm growing culture: grow tents, LED bars, controllers, feed charts, hygrometers, curing jars. A DIY, data-driven, slightly obsessive visual world.
- **Moves:** (1) reflective Mylar and black tent fabric as surfaces; (2) data front and centre: pH, EC, VPD, temp and RH, day counts; (3) handwritten strain labels on masking tape; (4) controller LCD and 7-segment readouts; (5) magenta or white LED colour casts on everything; (6) zip ties, carabiners and gaffer tape as graphic elements; (7) feed charts and grow logs as layouts.
- **Palette:** `#C9CCCF` Mylar silver, `#141414` tent black, `#E04BD6` grow-light magenta, `#F4F1E6` masking tape, `#3B82C4` painter's tape blue, `#9ACD32` leaf lime only as data colour.
- **Type:** `Martian Mono`, `Barlow Condensed`, `D-DIN` (OFL), `Permanent Marker` **(Apache)** for tape labels (or real handwriting scans), `Departure Mono` for LCD feel.
- **Texture:** Mylar crinkle, tape, plastic pots, coco coir, glass jars.
- **Motion:** time-lapse growth, data ticking, light-cycle fades (18/6 schedule as a timing idea).
- **Best for:** grow-gear brands, grow apps, YouTube grow logs, accessory packaging. **Wrong for:** luxury retail (unless that's the twist).
- **Slop version:** a cartoon leaf with purple smoke. **Fix:** photograph real gear and real numbers; make the data the graphics. Same legal note as entry 42.
- **Real refs:** grower forums and grow diaries (look only, credit makers), equipment manuals, your own grow photos. Search: "grow tent setup photo", "feed chart design".

### 44. Ukiyo-e woodblock

- **Essence:** Flat colour fields, keyblock line, graded skies and daring crops.
- **Origin:** Edo-period Japan (1603-1868). Katsushika Hokusai (*Great Wave*, c. 1830-32), Utagawa Hiroshige, Kitagawa Utamaro. The prints shaped European Japonisme.
- **Moves:** (1) a black keyblock outline with flat colour inside; (2) bokashi (graded colour) in skies and water; (3) extreme foreground framing and crops (Hiroshige); (4) Prussian blue as a hero colour; (5) title cartouches and seals as layout; (6) stylised water, clouds and wind as patterns; (7) visible wood grain in flat areas.
- **Palette:** `#1F3F6E` Prussian blue, `#E9DFC9` washi, `#C0392B` beni red, `#D9A441` ochre, `#3E4A3D` pine green.
- **Type:** `Shippori Mincho`, `Zen Old Mincho`, `Yuji Syuku`, `Klee One` for Japanese; `EB Garamond` for Latin. Avoid: "chop suey" faux-Asian Latin fonts; rayed rising-sun backgrounds (read as the Rising Sun flag, offensive in Korea and China).
- **Texture:** washi fibre, wood grain, baren rubbing, embossing (karazuri).
- **Motion:** layered parallax of flat planes, slow bokashi shifts; 2-4 s holds.
- **Best for:** tea, sake, travel, AI mini-movies, posters, illustration series. **Wrong for:** UI chrome.
- **Slop version:** "Great Wave" pastiche on everything. **Fix:** study the colour separation (one block per colour), crop boldly, and draw a subject from the brand's own world.
- **Real refs:** ukiyo-e.org (John Resig's database of 220,000+ prints), Met Open Access (CC0 public-domain images), Rijksmuseum, Library of Congress Japanese prints, MFA Boston. Search: "Hiroshige 100 famous views of Edo".

### 45. Claymation and stop-motion

- **Essence:** Handmade movement: fingerprints, 12 frames a second and tiny sets lit like real ones.
- **Origin:** Aardman Animations (Nick Park's *A Grand Day Out*, 1989), Laika (*Coraline*, 2009, whose faces were 3D-printed replacement parts), Will Vinton, Czech puppet film.
- **Moves:** (1) animate on twos (12 fps) or ones for fast moves; (2) visible fingerprints and tool marks; (3) slight "boil" between frames; (4) miniature sets with real depth of field; (5) practical light: small lamps, real shadows; (6) chunky, readable character silhouettes; (7) handmade props with real materials (felt, wood, wire).
- **Palette:** clay colours are slightly muted: `#D96C4A` clay orange, `#E7D3B0` putty, `#5D7A54` moss, `#3D5A80` denim, `#F2E3C6` set paper.
- **Type:** hand-cut letters photographed on set; supports: `Gluten`, `Fredoka`, `Bagel Fat One`. Avoid: glossy 3D text.
- **Texture:** plasticine, felt, wood, wire, fingerprints.
- **Motion:** stepped 12 fps, imperfect ease, overlapping action.
- **Best for:** explainers, kids, ads with charm, AI mini-movies, mascots. **Wrong for:** urgent news.
- **Slop version:** an AI "claymation" with plastic smoothness at 60 fps and morphing limbs. **Fix:** in 3D, add displacement fingerprints, subsurface scattering, step the animation to 12 fps; in AI video, keep shots short and lock the character design with references.
- **Real refs:** Laika Hidden Worlds (laikahiddenworlds.com), Aardman behind-the-scenes, Guardian "How we made Wallace and Gromit". Search: "stop motion set lighting".

### 46. Paper-cut and collage

- **Essence:** Scissors and glue: hard cut edges, flat painted paper, found images in new orders.
- **Origin:** Dada photomontage (Hannah Höch, from c. 1919), Henri Matisse's gouache cut-outs (1940s-1954), Saul Bass's cut-paper title sequences (*Anatomy of a Murder*, 1959).
- **Moves:** (1) scissor-cut edges, slightly irregular; (2) gouache-painted flat paper colours; (3) real cast shadows between paper layers; (4) scale jumps between found images; (5) torn edges vs cut edges as a contrast; (6) cut letters; (7) negative space as a shape.
- **Palette:** Matisse-like: `#1F4FA8` ultramarine, `#E94B35` red, `#F4C542` yellow, `#2E8B57` green, `#F6F0E2` paper.
- **Type:** cut by hand and scanned; supports: `Gloock`, `Shrikhand`, `Rubik Mono One`. Avoid: "paper" Photoshop actions.
- **Texture:** paper fibre, glue sheen, shadows, scan noise.
- **Motion:** stop-motion paper at 8-12 fps; layers sliding with real shadows; Saul Bass rhythm cut to music.
- **Best for:** title sequences, editorial illustration, music, kids' books, campaigns. **Wrong for:** dense data UI.
- **Slop version:** AI "paper-cut style" with even bevels and no shadows. **Fix:** cut real paper, photograph under one lamp, then composite; or in 3D, model paper thickness and a key light.
- **Real refs:** MoMA's *Henri Matisse: The Cut-Outs* (2014) pages, MoMA on Hannah Höch, Art of the Title (*Anatomy of a Murder*), Public Domain Review for source imagery. Search: "Höch Cut with the Kitchen Knife".

### 47. Sketchbook

- **Essence:** Thinking visibly: pencil construction, notes in margins, real pen pressure.
- **Origin:** Artists' and designers' sketchbooks, reportage drawing (the Urban Sketchers movement), Saul Steinberg's line drawings, field notebooks.
- **Moves:** (1) construction lines left in; (2) handwritten annotations with arrows; (3) line weight that varies with pressure; (4) limited colour from one or two markers or a watercolour wash; (5) paper edges, spiral binding, tape; (6) multiple small studies on one page; (7) crossed-out ideas left visible.
- **Palette:** `#F3EEE2` sketch paper, `#2A2A2A` graphite, `#2F5DA8` ballpoint blue, `#E2553A` marker red, `#9BB7A2` wash.
- **Type:** real handwriting scanned (best); supports: `Caveat`, `Patrick Hand`, `Klee One`, `Rock Salt` **(Apache)**. Avoid: handwriting fonts for long passages (letters repeat identically and give it away).
- **Texture:** paper grain, graphite smudge, marker bleed.
- **Motion:** line drawing on at hand speed, page flips, erasing.
- **Best for:** process stories, education, explainers, founder notes, app onboarding. **Wrong for:** high-polish luxury.
- **Slop version:** AI "sketch" with perfect symmetric lines and gibberish notes. **Fix:** draw it, scan it at 600 dpi; annotate with real thoughts.
- **Real refs:** Urban Sketchers, Letterform Archive (sketchbooks), Cooper Hewitt drawings. Search: "designer sketchbook process scan".

### 48. Organic and biophilic

- **Essence:** Nature as structure: growth patterns, botanical detail, daylight and natural materials.
- **Origin:** William Morris's Arts and Crafts patterns (1860s-90s), Ernst Haeckel's natural forms, E. O. Wilson's *Biophilia* (1984) and biophilic architecture.
- **Moves:** (1) patterns from growth (spirals, branching, phyllotaxis) rather than blobs; (2) botanical photography in daylight; (3) natural materials shown close; (4) irregular, hand-cut radii; (5) earth palettes with one living green; (6) repeat patterns built on a real plant; (7) layouts that breathe like a garden: clusters and clearings.
- **Palette:** `#EEE8DA` linen, `#3F5B3A` leaf, `#B66A3C` clay, `#D8C08F` straw, `#2B2722` soil.
- **Type:** `Fraunces`, `Young Serif`, `Bricolage Grotesque`, `Lora`. Avoid: thin script + sage green (the default "organic" template).
- **Texture:** linen, clay, paper, leaves, wood.
- **Motion:** growth: slow ease-out, 800-2000 ms; sway loops; nothing mechanical.
- **Best for:** food, wellness, gardening, architecture, sustainability. **Wrong for:** fast-paced games.
- **Slop version:** sage-green blobs, a leaf icon, "eco-friendly". **Fix:** one real plant from the brand's world, drawn or photographed accurately, and a pattern grown from it.
- **Real refs:** V&A (William Morris), Biodiversity Heritage Library (Haeckel), Public Domain Review, Rijksmuseum botanical prints. Search: "William Morris wallpaper block".

---

## Mixing aesthetics

Two languages blended evenly make mush: half a palette from each, two type systems, ornaments from both. A real art director mixes on purpose with one rule: **one structure, one surface.**

- **Structure** is how the work is organised: grid, hierarchy, type system, layout logic, pacing.
- **Surface** is how it feels on contact: palette, texture, image treatment, ornament, motion texture.

Take all of the structure from one language and all of the surface from the other. Say it in one sentence: "Swiss structure, riso surface." If the sentence needs a third "and", cut one.

| Structure from | Surface from | Result and why it works | Real precedent |
|---|---|---|---|
| 1 Swiss | 44 Ukiyo-e | Japanese modernist poster: grid plus flat traditional colour | Ikko Tanaka, *Nihon Buyo* (1981) |
| 1 Swiss | 18 Riso | Rigorous info, warm imperfect print | Art-book fair posters |
| 13 Spec sheet | 43 Grow-tent | Grow app or gear: data-first, real gear photos | Teenage Engineering-style manuals |
| 7 Editorial | 40 Thai film poster | Magazine pacing, painted Thai hero images | (twist: no direct precedent) |
| 17 Terminal | 30 Pixel | Dev tool with a game soul: mono grid, pixel accents | Departure Mono's own site |
| 8 Luxury quiet | 41 Thai lacquer | Calm premium with one gold-on-black Lai Thai detail | Thai hotel stationery (search) |
| 10 Rams | 31 Kidcore | Serious hardware, toy colours | Teenage Engineering |
| 23 Rave flyer | 38 Thai signage | Line-up hierarchy, Bangkok sign surfaces | (twist) |
| 3 Constructivist | 33 Streetwear | Diagonal campaign layout on a drop | Many 2010s lookbooks |
| 15 Cartographic | 39 Night market | Market map with real light photography | Festival maps |

Rules:
1. **80/20.** The surface language touches at most two layers (say palette and texture). Everything else obeys the structure.
2. **One type system.** Type belongs to structure. Borrow one display face from the surface language at most, for one job.
3. **Make the anachronism visible.** A 1960s grid with 2026 photography is a choice; say so. Half-period mush reads as a template.
4. **Test it blind.** Show a crop of the work: can someone name both languages? If they can name neither, it's mush.
5. **Never mix two sacred or culture-specific languages** for novelty (e.g. Lai Thai with ukiyo-e). Each has its own meaning.

## Cultural respect

Using a living culture's visual language is fine and often the best work there is. Caricature, sacred misuse and uncredited taking are not. These rules apply even when the culture is the owner's own.

**Three tiers:**

| Tier | What | Rule |
|---|---|---|
| Never use as decoration | Buddha images, deities, yantra and sak yant designs, monks as props; royal portraits and royal or state emblems (Thailand's Garuda needs a royal warrant to display); the rayed rising-sun motif (reads as the Rising Sun flag, offensive in Korea and China); religious symbols of any faith used as pattern | Leave them out. In Bangkok, billboards say "Buddha is not for decoration" (AFP fact check). Laws on royal symbols and lèse-majesté carry real penalties |
| Use with care, research and credit | Lai Thai motifs (kranok, prajam yam), temple colour schemes, Indigenous and ethnic patterns, traditional costume, a script you can't read | Draw from real references, use as a detail not wallpaper, credit the source on the board, get a person from the culture to check |
| Use freely, credit makers | Street vernacular, market signage, vintage commercial print, music-scene graphics | Credit photographers and sign makers; don't mock the people who made it |

**Working rules:**
- **Every non-Latin string gets a native reader before it ships.** AI and fonts produce wrong or rude text. Write down who checked it.
- **No fake scripts.** No Latin fonts dressed as Thai, Chinese, Arabic or Cyrillic ("Я" for R). They read as mockery to people who use the script.
- **No caricature.** No accents in copy, no costume stereotypes, no "exotic" framing of everyday life.
- **Placement matters.** Keep sacred and respected imagery off floors, doormats, footwear, underwear, toilets and alcohol labels; in Thai etiquette the feet and the floor are low (cultural norm, not a law; unverified as legal requirement).
- **Pay and credit living makers.** If the look comes from a living craft (sign painters, letterers, lacquer artists), hire or credit them. A commission beats a pastiche.
- **Ask, then log it.** When in doubt, ask someone from that culture and record their answer in the house file's taste log.
- **The owner's culture is an edge, not a costume.** The owner's own scenes (the house file lists them) give work authenticity no template has; use them from the inside, with real photos, real places and real people.

## Sources

- Taste input distilled (paraphrased, not copied) from hue (github.com/dominikmartn/hue: "every adjective becomes a number", observed vs fallback), the popular-web-designs index (github.com/NousResearch/hermes-agent), and local companion skills on art direction and character art (not public; source of the rising-sun rule).
- Archives and references loaded during research (2026-12-11): Museum für Gestaltung Zürich (museum-gestaltung.ch, emuseum.ch), Letterform Archive (letterformarchive.org, oa.letterformarchive.org), Fonts In Use (fontsinuse.com), memphis.it, standardsmanual.com, cari.institute, frutigeraeroarchive.org, brutalistwebsites.com, vitsoe.com/gooddesign, wes-wilson.com, georgeclinton.com, mother.pfunkarchive.com, thedesignersrepublic.com, magculture.com, fantazia.org.uk, borosix.co.uk, timwatersart.com, neonmuseum.org, woodtype.org, ukiyo-e.org, publicdomainreview.org, davidrumsey.com, images.nasa.gov, data.rijksmuseum.nl, wellcomecollection.org, collections.vam.ac.uk, artofthetitle.com, eyeondesign.aiga.org, olleeksell.se, laikahiddenworlds.com, sah-archipedia.org, typotheque.com (New Thai Type), thaigraph.com (Lai Thai), memorablepress.com (DIP/SIPA licence), commitmono.com, github.com/rektdeckard/departure-mono, lospec.com, Wikipedia (Emblem of Thailand, Kranok pattern).
- Confirmed via search results but blocked to direct fetch: Cooper Hewitt collection, MoMA collection, Met Open Access, Smithsonian Open Access, Library of Congress, Biodiversity Heritage Library, University of Houston Pen & Pixel collection, AFP fact check, Design Reviewed, Discogs, The Spriters Resource.
- News and history: Reuters, AP and Thai Government PR Department (Thai cannabis law, 2022 and 2025), Bangkok Post (Thai film posters), Nikkei Asia, LA Times (Pen & Pixel, 1999), New Yorker (Kruger and Supreme), Getty (*Overdrive*), MoMA exhibition pages (Matisse, Stenberg, Höch).
- Font licences: google/fonts GitHub repository licence folders and METADATA.pb files; github.com/amcchord/datto-d-din (D-DIN, OFL with Reserved Font Names); github.com/eigilnikolajsen/commit-mono `LICENSE-FONT` (OFL); openfontlicense.org.
- Dates: riso.co.jp company history (Risograph 007, August 1984); Bangkok Post and Nation Thailand (Piak Poster, National Artist 2015); Kenya Hara, *Shiro* (Chuokoron-Shinsha, 2008) and *White* (Lars Müller, 2009), as cited in the Asian Conference of Design History and Theory journal no. 4.
