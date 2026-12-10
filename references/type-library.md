# Type library: faces, pairings, licences and setting

Type is the fastest tell. A model with no direction reaches for the same twenty faces, so a page set in them reads as unchosen before anyone reads a word. This file lists those faces, licence-clean alternatives by mood, tested pairings, and the numbers for setting them. The machine-readable catalogue is `scripts/data/fonts.json`; `scripts/fonts.py` queries, audits and downloads from it.

```
uv run scripts/fonts.py suggest list             # moods
uv run scripts/fonts.py suggest editorial-serif  # faces + pairings for a mood (aliases: luxury, poster, code, y2k, thai, cjk ...)
uv run scripts/fonts.py audit src/ --strict      # flag slop / unknown-licence faces in CSS, HTML, JSX/TSX, SVG, JSON
uv run scripts/fonts.py get "Big Shoulders" --dest fonts/   # OFL family + OFL.txt + @font-face CSS from google/fonts
uv run scripts/typeset.py --template cover ...   # set real type over an image, exact pixel size
```

If the house file names a local font library, check it first: it may already hold licence-checked faces with specimens.

## The rule: type is set, never generated

Every word a viewer reads is set in a real layout engine with a real font file: the browser (HTML/CSS, `typeset.py`), a design tool, a DTP app, Blender text objects, or libass/ASS for video captions. Never bake lettering into an image-model output, and never paint it with PIL `ImageDraw` or ffmpeg `drawtext` for work someone will judge. Why: generated lettering misspells and warps; raster drawing has no kerning, no OpenType features, no variable axes and no line breaking; and baked text can't be edited, translated or checked for contrast.

What to do instead:
1. Generate or shoot the image **without text**, and leave the negative space where the type will sit (prompt the empty zone: "clear sky in the upper third").
2. Set the type over it in HTML/CSS. `typeset.py` does this headless at exact pixel sizes, embeds local fonts as base64 (an `about:blank` page can't load `file://` fonts and silently falls back to Times), and exits 3 if any requested face failed to load.
3. View the PNG at 100% and on a mid-grey background, where a fallback serif is obvious.

## Choosing a face: five steps

1. **Read what shipped.** Brand book and live tokens first. If the brand has faces, the job is using them better, not replacing them.
2. **Name the voice in physical terms**, not adjectives: "a hand-painted shop sign", "a 1970s train timetable", "a pharmacy label". "Modern and clean" picks Inter; a physical reference picks a face.
3. **Pull 3 candidates per role** with `fonts.py suggest <mood>`, at least one from outside Google Fonts' first page.
4. **Set the real headline and a real paragraph in each** (`typeset.py` or a scratch HTML page), at the sizes they'll ship. Decide on the rendered shapes, never on the name, the reputation or the specimen page.
5. **Check the boring parts:** digits, currency (฿, €, ₹), punctuation, italics, weights, the scripts the copy needs, and the licence for this use. Then run `fonts.py audit --strict` on the build.

Worked example. Brief: a Bangkok bakery, Thai and English menu, Instagram first. Voice: "the stamp on a paper bread bag". Candidates for display: Young Serif (heavy old-style, OFL), Gloock (high contrast, no italic), Chonburi (Thai + Latin display). Text: Albert Sans, Anuphan. Rendered: Young Serif reads most like the bag stamp but has no Thai, so Thai headings go to Chonburi and body in both scripts to Anuphan (same foundry, Cadson Demak). The glyph check then caught something the render hid: neither Young Serif nor Albert Sans contains ฿ (U+0E3F). The ★ Bakery test card still showed "฿120" because the browser silently borrowed the sign from a fallback font, in a different weight and design. Prices therefore go in Anuphan, which has it. Result: Young Serif for Latin heads, Chonburi for Thai heads, Anuphan for all text and prices, three faces each with one job.

Glyph check one-liner (fontTools): `uv run --with fonttools python -c "from fontTools.ttLib import TTFont; cm=TTFont('Font.ttf').getBestCmap(); print([c for c in '฿€₹—…' if ord(c) not in cm])"`. An empty list means every character is really in the font.

## Slop faces and why

Two levels in the catalogue: **slop** (audit WARN: the default; using it as the chosen face reads as no decision) and **saturated** (audit NOTE: a good face that is everyone's first answer, so the brief must argue for it). Either is fine when the brand already uses it or the owner asks; then say so in the brief.

| Group | Faces | Why it reads unchosen |
|---|---|---|
| First-wave web defaults | Inter, Roboto, Open Sans, Lato, Arial/Helvetica as display | Inter is the default of Figma, Tailwind UI, shadcn demos and models; Roboto is Android's system face. Good engineering, zero voice. Inter is fine as an existing product's UI face, never as the brand's voice. |
| Template geometrics | Poppins, Montserrat, Raleway, Nunito, Quicksand | Poppins's perfect circles and wide set waste line length (lowercase averages 0.543 em per letter vs Hanken Grotesk's 0.504, measured); tracked caps Montserrat is the wedding/real-estate template; Raleway thin is 2016 ThemeForest. |
| The SaaS wave (2019-25) | Work Sans, DM Sans, Plus Jakarta Sans, Manrope, Outfit, Sora, Urbanist, Lexend | each was the "fresh" pick once; now they mark the same startup template. DM Sans is acceptable as quiet body text, never display. |
| "Technical" costume | Space Grotesk, Space Mono, Orbitron, Audiowide | Space Grotesk's Space Mono-derived a, G and y are a fingerprint of crypto and dev-tool pages; mono as decoration rather than for code or figures. |
| Second-wave anti-Inter (saturated) | Geist, Geist Mono, Satoshi, Cabinet Grotesk, Clash Display, General Sans, Syne, Unbounded | taste prompts told models "not Inter, use Satoshi/Geist/Cabinet", so these became the new default. |
| "Luxury" and "editorial" shorthand | Playfair Display (slop); Cormorant Garamond, DM Serif Display, Instrument Serif, Fraunces, Libre Baskerville, Lora, Merriweather, Abril Fatface (saturated) | Playfair is the spa/wedding/real-estate serif, and its hairlines break up under ~24px. Cormorant's x-height is 0.386 em (measured): at 16px that's a 6.2px x-height against Inter's 8.7px, so body text in it is genuinely hard to read. Instrument Serif with one italic word is the 2024-26 AI headline. |
| Poster caps | Anton, Oswald (slop); Bebas Neue (saturated) | the YouTube-thumbnail and 2014 poster defaults. |
| Template scripts | Lobster, Pacifico, Dancing Script, Great Vibes, Sacramento, Righteous | invitation and surf-shop defaults. |
| Joke and system faces | Comic Sans, Papyrus, Impact, Arial Black | memes; system display faces as a page's voice. |

`fonts.py audit` judges only the **first** family in a stack (`"Hanken Grotesk", Inter, sans-serif` passes), because fallbacks are not a design choice.

## Licences in one screen

| Licence | Where | You may | Watch for |
|---|---|---|---|
| SIL OFL 1.1 | Google Fonts, Velvetyne, Collletttivo, League of Moveable Type, most GitHub foundries | use anywhere, embed in apps and PDFs, self-host, subset, convert to woff2, modify (rename if the font has a Reserved Font Name), redistribute with the licence | cannot sell the font file on its own; ship `OFL.txt` with any bundled copy |
| Apache 2.0 | a few Google families (Permanent Marker, Rock Salt, Kosugi Maru) | as OFL, with the notice | keep the `LICENSE.txt` |
| UFL 1.0 | Ubuntu family | like OFL; renamed if modified | |
| ITF Free Font License v2.0 | Fontshare closed-source faces (Satoshi, Switzer, Zodiak, Tanker, Boska, Clash ...) | free personal and commercial use in any medium; self-host on your own site; embed in your own apps and PDFs; logos and trademarks made with it | **no modifying, subsetting or format conversion; no redistribution** (no public repos, no handing files to contractors or printers, who must download their own); no offering it as a selectable font inside a SaaS, template editor or design tool. Checked live at fontshare.com/licenses/itf-ffl on 2026-12-11 (version dated 17 Aug 2026). Fontshare also hosts some OFL faces; the API's `license_type` says which. |
| dafont / "free" sites | mixed | only what the author's own note says | "100% Free" labels are often wrong; "personal use" and "demo" files are not for anything that promotes a business, and demos often lack digits |
| Commercial foundries, Adobe Fonts | Klim, Commercial Type, Pangram Pangram, Adobe | what the owner's licence covers | ask the owner; desktop, web, app and broadcast are often separate licences (details vary by foundry, unverified here) |

Practical consequences:
- **Open-source repos and client handoffs:** use OFL faces. A Fontshare face in a public GitHub repo is a licence breach.
- **Web performance:** OFL faces can be subset and converted to woff2; Fontshare files must be served as distributed (or from Fontshare's CSS API).
- **App and game bundles:** OFL is simplest. Bundle `OFL.txt` and list the font in the credits/notice file.
- **Unknown licence:** `fonts.py audit` flags it. Find the licence file before shipping, or swap the face.

## Alternatives by mood

All verified live on 2026-12-11 (Google entries against `google/fonts` METADATA.pb, Fontshare against its API, others against their repo licence files). Full list with notes: `fonts.py suggest <mood>`.

| Mood | Faces (foundry · licence · source) |
|---|---|
| Editorial serif (display) | Newsreader (Production Type · OFL · Google) · Gloock (Duarte Pinto · OFL · Google) · Young Serif (Bastien Sozeau · OFL · Google) · Hedvig Letters Serif (Kanon · OFL · Google) · Libre Caslon Display (Impallari · OFL · Google) · Redaction (MCKL · OFL · Google) · Zodiak, Boska, Erode, Gambetta, Recia (ITF · ITF FFL · Fontshare) · Bagnard (Sebastien Sanfilippo · OFL · GitHub) · Mazius Display, Sneaky Times (Collletttivo · OFL · GitHub) · Basteleur (Velvetyne · OFL) |
| Text serif | Source Serif 4 (Adobe · OFL) · Literata (TypeTogether · OFL) · Spectral (Production Type · OFL) · Crimson Pro · EB Garamond · Piazzolla · Besley (all OFL · Google) · Sentient (ITF FFL · Fontshare) |
| Grotesk / UI sans | Hanken Grotesk · Schibsted Grotesk · Familjen Grotesk · Bricolage Grotesque · Albert Sans · Onest · Golos Text · Public Sans · IBM Plex Sans · Archivo · Rethink Sans · Reddit Sans (all OFL · Google) · Switzer, Supreme, Author, Clash Grotesk (ITF FFL · Fontshare) · Apfel Grotezk, Ronzino (Collletttivo · OFL) |
| Condensed caps | Big Shoulders (Patric King) · Antonio · League Gothic (League of Moveable Type) · Six Caps · Teko · Saira Extra Condensed · Barlow Condensed · Fjalla One (all OFL · Google) · Tanker (ITF FFL) · Ostrich Sans (League · OFL · GitHub) |
| Mono | JetBrains Mono · IBM Plex Mono · Martian Mono (Evil Martians) · Fragment Mono · Spline Sans Mono · Azeret Mono · Red Hat Mono · DM Mono (all OFL · Google) · Departure Mono (Helena Zhang · OFL · GitHub) · Necto Mono (Collletttivo · OFL) |
| Wide / Y2K | Michroma · Zen Dots · Climate Crisis · Krona One · Tektur · Lexend Zetta (all OFL · Google) · Panchang, Nippo (ITF FFL) · Mattone (Collletttivo · OFL) |
| Display (one job each) | Dela Gothic One · Rubik Mono One · Alfa Slab One · Shrikhand · Bagel Fat One · Gluten · Grenze Gotisch · Pirata One · Sedgwick Ave Display (all OFL · Google) · Chunk, Knewave, Blackout (League · OFL) · Lineal, Ouroboros (Velvetyne · OFL) · Chomsky (OFL · GitHub) · Stardom, Telma (ITF FFL) |
| Handwritten | Permanent Marker, Rock Salt (Apache · Google) · Caveat Brush · Beth Ellen · Shantell Sans · Reenie Beanie · Gochi Hand (OFL · Google) · Comico, Sharpie (ITF FFL) · Interlope (Velvetyne · OFL) |
| Pixel | VT323 · Silkscreen · Pixelify Sans · DotGothic16 · Workbench (OFL · Google) · VG5000 (Velvetyne · OFL) · Press Start 2P (obvious, so costume risk) |
| Thai + Latin | IBM Plex Sans Thai (+ Looped) · Anuphan · Kanit · Bai Jamjuree · Chakra Petch · Mitr · Trirong · Taviraj · Chonburi · Sriracha (Cadson Demak / IBM · OFL · Google). Noto Sans Thai only as coverage fallback. |
| CJK | JP: Zen Kaku Gothic New · Zen Old Mincho · Shippori Mincho · M PLUS 1p · Klee One · BIZ UDPGothic · Kosugi Maru (Apache). ZH: LXGW WenKai / WenKai TC · ZCOOL XiaoWei · ZCOOL KuaiLe · Ma Shan Zheng · Noto Serif SC. KR: Gowun Batang · IBM Plex Sans KR · Black Han Sans · Pretendard (OFL · GitHub). All OFL unless noted. |

More free sources worth a scroll (check each font's own licence): Open Foundry (open-foundry.com, curated, per-font licences), uncut.wtf (catalogue of free fonts with licence notes), the League of Moveable Type, Collletttivo, Velvetyne's GitLab.

## Tested pairings

Each pairing below is in `fonts.json` with its moods, so `fonts.py suggest <mood>` prints it. "Tested" means set with real copy and viewed: the ★ pairs were rendered with `typeset.py` while building this file (fonts loaded live from Google Fonts and the Fontshare CSS API, Thai and Japanese copy included); the other four come from a 1080×1920 pairing-board review in a creator font library.

| # | Name | Display + text (+ accent) | Use | Why it works |
|---|---|---|---|---|
| 1 | Newsroom ★ | Newsreader + Hanken Grotesk | editorial product, reading app | serif carries voice, grotesk carries controls; Newsreader's opsz tightens it for heads |
| 2 | Grower's Journal ★ | Fraunces + Familjen Grotesk + IBM Plex Mono | food, craft, agriculture | Fraunces at opsz 144 + SOFT reads handmade; Familjen's tight curves echo it; mono only for dates and measures |
| 3 | Cover Line ★ | Gloock + Switzer | magazine cover, culture letter | contrast on two axes at once: high-contrast chunky serif vs monoline grotesk |
| 4 | Reserve ★ | Boska + Switzer | luxury, fashion, hospitality | replaces Playfair + Montserrat: Boska italic for stress, Switzer light caps at +0.08em for labels |
| 5 | Drop Day ★ | Tanker + Switzer + Departure Mono | streetwear drop, merch | squared condensed caps shout in little width; mono for sizes, prices, times |
| 6 | One-Sheet | Melodrama + Sentient | film, documentary | tall compressed display vs calm text serif with a true italic for credits |
| 7 | Edit House | Redaction + Hanken Grotesk | investigative, zine | Redaction has degraded siblings so the voice can decay on purpose |
| 8 | Scoreboard ★ | Big Shoulders + IBM Plex Sans + IBM Plex Mono | sports, industrial, data marketing | engineered faces both; condensed heads leave width for long names |
| 9 | One Family, Two Sizes ★ | Bricolage Grotesque (opsz 96/800 + opsz 12/400) | quirky brand, calm UI | the optical-size axis does the pairing inside one file |
| 10 | Docs ★ | Source Serif 4 + JetBrains Mono | documentation | Source Serif 4 x-height 0.475 em sits near JetBrains Mono's 0.55, so inline code at 0.9em lines up |
| 11 | News App ★ | Schibsted Grotesk + Literata | reading app, newsletter archive | grotesk for chrome; Literata was built for e-reading |
| 12 | Bakery ★ | Young Serif + Albert Sans | food, cafe, shop | heavy old-style reads printed-on-a-bag; Albert keeps prices legible |
| 13 | Gallery ★ | Syne + Fragment Mono | art centre, portfolio | Syne ExtraBold goes very wide for one-word heads; Fragment Mono reads as wall labels |
| 14 | Two Tongues ★ | Chonburi + Anuphan (+ IBM Plex Mono) | Thai + English brand | same foundry (Cadson Demak); Thai and Latin share metrics |
| 15 | Night Market | Kanit + IBM Plex Sans Thai + Chakra Petch | Thai street promo | Kanit Black Italic is the billboard voice; Plex keeps body calm; Chakra Petch only for prices |
| 16 | Mincho Editorial ★ | Shippori Mincho + Zen Kaku Gothic New | Japanese editorial | book mincho for heads, a softer gothic than Noto for body |
| 17 | Width Axis ★ | Archivo (wdth 62 heads, 100 body) + Azeret Mono | dashboards, fintech | one family with real contrast from its width axis; tabular mono figures |
| 18 | Group Chat | Dela Gothic One + Schibsted Grotesk + Permanent Marker | meme, youth brand | ultra-heavy gothic shout, newsroom setup, marker for one annotation only |
| 19 | Edit Bay ★ | Hedvig Letters Serif + Antonio | creator brand, music | quirky serif titles vs tall condensed labels: contrast in width and stroke |
| 20 | Dev Tool ★ | Martian Mono + Rethink Sans | developer landing (not Space Grotesk + JetBrains) | Martian's width axis lets the headline go wide; mono earns its place because the product is code |
| 21 | Heritage ★ | Besley + Public Sans | institution, civic, heritage | Clarendon confidence plus the US government's neutral sans |

Pairing rules: one display + one text face, or one family with real contrast (weight, width or optical size). A third face gets exactly one job (mono for figures, a marker for one note). Pair for contrast on at least one axis (serif/sans, width, weight, stroke contrast) and kinship on another (era, x-height, terminal shape). Two similar grotesks together read as an error, not a pairing.

## Setting numbers

**Measured metrics** (default instance, `OS/2` table via fontTools, from files fetched with `fonts.py get`):

| Face | x-height / em | cap / em | avg lowercase width / em |
|---|---|---|---|
| Inter | 0.546 | 0.728 | 0.536 |
| Hanken Grotesk | 0.493 | 0.697 | 0.504 |
| Albert Sans | 0.500 | 0.700 | 0.515 |
| Schibsted Grotesk | 0.527 | 0.703 | 0.526 |
| Poppins | 0.542 | 0.700 | 0.543 |
| Newsreader | 0.426 | 0.670 | 0.463 |
| Source Serif 4 | 0.475 | 0.670 | 0.510 |
| Literata | 0.507 | 0.700 | 0.556 |
| EB Garamond | 0.400 | 0.650 | 0.437 |
| Cormorant Garamond | 0.386 | 0.625 | 0.440 |
| Playfair Display | 0.514 | 0.708 | 0.509 |
| JetBrains Mono | 0.550 | 0.730 | 0.600 |

What the numbers change:
- **Size by x-height, not by font-size.** Two faces at 16px can differ by a third in apparent size. Newsreader text next to Hanken UI needs about 16 × 0.493 / 0.426 ≈ 18.5px to look the same size. EB Garamond and Cormorant want 19-21px for body on screens. In CSS, `font-size-adjust: ex-height 0.5` (or matching sizes by hand) evens out a mixed stack.
- **Measure:** 45-75 characters for body, 60-75 on prose pages; narrow faces fit more characters per px, so set width in `ch`, not px.
- **Leading:** body 1.45-1.6 (serifs and low x-heights toward 1.6, wide measures +0.05); display 1.0-1.15; all-caps display 0.9-1.0, but never under 1.0 if the line can wrap into ascender collisions; captions 1.3-1.4.
- **Tracking:** body 0; lowercase display above ~40px −0.01 to −0.03em (big type looks loose because default spacing is drawn for text sizes); condensed or heavy display 0 to −0.01em; small caps labels +0.06 to +0.12em; never track lowercase body or Thai.
- **Scale:** 1.2 dense UI, 1.25 product, 1.333-1.5 marketing and editorial; display max about 6rem on content pages, larger only for one-word posters.
- **Weights:** three per page at most; real italics only (`font-synthesis: none`), and check the family has an italic before writing `<em>` (Gloock, Bagnard, Tanker have none).

## Type on images, social and video

Canvas pixels are not what the viewer sees. Work out the display scale first: **shown width ÷ canvas width**. A 1080px-wide post shown full-width on a 390pt phone is scaled about 0.36; a 1920px-wide video thumbnail in a phone feed is often shown 340-400pt wide (about 0.2), and smaller in sidebars.

- **Minimum readable size on screen is about 11-12pt for a word or two, 13pt+ for a line.** So on a 1080 canvas at 0.36, body-ish lines need about 36px+; on a 1920 thumbnail at 0.2, nothing under ~60px, and the headline 150px+. `typeset.py` sizes the sub line at 3.0-4.5% of the canvas width for this reason.
- **Thumbnails:** 5 words or fewer, one face, one weight, set large; the image carries the rest. `typeset.py` warns above 5 words.
- **Reels/Stories (9:16):** keep text inside Meta's guide: top 14%, bottom 35%, 6% each side (on 1080×1920: 269px, 672px, 65px), which leaves a 950×979px box. `--safe-zones` draws it and flags intrusions.
- **Over photos:** put type on a known tone. A gradient scrim of the background colour (`typeset.py --scrim`, default 0.72 at the text edge) beats a drop shadow; a text shadow is acceptable only as a soft 0-offset halo under 30% opacity, and never a hard offset shadow outside a deliberate retro style.
- **Video captions** use a real font through libass (`subtitles=...:fontsdir=...` in ffmpeg) or are rendered as PNGs with the browser, then composited. Off faces, per shot, in brand type.

## Kerning, optical sizes and OpenType

- Kerning is on by default in browsers at most sizes; force it with `font-kerning: normal` and check pairs like AV, To, LT, Yo by eye at display sizes. Manual kerning on a headline is a `letter-spacing` on a `<span>`, and it belongs only on display text.
- **Optical sizes:** Newsreader, Fraunces, Source Serif 4, Literata, Bricolage Grotesque, Big Shoulders and Bodoni Moda ship an `opsz` axis. `font-optical-sizing: auto` picks it from font-size; set it explicitly (`font-variation-settings: "opsz" 144`) only for deliberate effects. Static families may ship separate Text and Display cuts: use the one matching the size.
- **Features worth turning on:** `tabular-nums` for figures that compare; `lining-nums` in UI, `oldstyle-nums` in running prose; `case` for punctuation and dashes inside all-caps; real small caps via `font-variant-caps: all-small-caps` only when the font has them; `slashed-zero` for codes and IDs; stylistic sets (`ss01`...) per the font's docs.
- **Use properties, not raw tags,** for common axes and features: `font-weight: 650` rather than `"wght" 650`, because raw `font-variation-settings` silently does nothing on a static fallback.
- **Hanging punctuation:** pull opening quotes into the margin on pull quotes and covers (`typeset.py --template quote` does it with a negative indent; CSS `hanging-punctuation` is Safari-only).

## Loading fonts on the web

1. **Self-host woff2** for OFL faces (subset to the scripts you use; Google Fonts' CSS API already serves `unicode-range` slices). Serve Fontshare faces as distributed or via its CSS API, since its licence forbids conversion and subsetting.
2. **Load only the weights you use;** a variable file beats three statics once you need three or more weights or an `opsz` axis.
3. **`font-display: swap`** for body text so it's never invisible; `optional` for decorative faces where a fallback is acceptable on slow connections.
4. **Kill the swap jump** with a metric-matched fallback: an `@font-face` that points at a local system font with `size-adjust`, `ascent-override`, `descent-override` and `line-gap-override` set from the real font's metrics.
5. **Preload only the one file the first viewport needs** (`<link rel="preload" as="font" type="font/woff2" crossorigin>`); preloading everything delays the page.
6. `preconnect` to the font host when you can't self-host. EU sites often self-host anyway for privacy reasons.
7. Fallback stacks match the build: grotesk → `ui-sans-serif, system-ui, sans-serif`; serif → `ui-serif, Georgia, serif`; mono → `ui-monospace, Menlo, monospace`.

**File budget.** Raw sizes fetched from google/fonts for this file: Gloock 96 KB (one static), Big Shoulders 313 KB (variable opsz + wght), Newsreader 441 KB roman + 484 KB italic (variable), Inter's family about 1.7 MB as TTF. These are uncompressed TTFs with every script the family covers. Subset to Google's Latin range and compressed to woff2 (pyftsubset, all layout features kept), measured: Hanken Grotesk (wght axis) 35 KB, Inter (opsz + wght) 97 KB, Newsreader (opsz + wght) 133 KB. Every extra axis costs bytes, so on a tight budget (aim for roughly 100-150 KB of font in the first view) use statics for the two or three weights you need, or drop to a single-axis family. Load the italic or second family only where it's used.

Outside the web: Troika (three.js) takes ttf/otf/woff but not woff2; extruded `TextGeometry` needs a static instance converted to typeface JSON (variable fonts convert only their default instance); libass matches the font's name ID 1, so variable-only families render their default instance and get synthesized bold. Pick a family with static weights for bold video captions.

## Scripts beyond Latin

- **Thai:** loopless faces (Kanit, Anuphan, IBM Plex Sans Thai) read modern and suit display and UI; looped faces (IBM Plex Sans Thai Looped, Trirong, Taviraj) read formal and suit long text. Leading 1.6-1.8 for body, because stacked vowels and tone marks need vertical room. Never letter-space Thai. Set `lang="th"` so browsers use their Thai word-break dictionary (Thai has no spaces between words). Check that the face has the ฿ glyph before using it; some Latin display faces don't.
- **CJK:** no true italics, so emphasis uses weight, colour or brackets. Body leading 1.7-1.9; no negative tracking. Korean wants `word-break: keep-all` so words don't split mid-syllable-block. Files are large (often several MB): subset, or use Google Fonts' sliced CSS. Mixing Latin: use the CJK family's own Latin or pair a Latin face with matching x-height and weight.
- Always set the real copy in the chosen face before deciding: missing glyphs fall back silently and the fallback is usually the giveaway.

## Before shipping type

- [ ] `fonts.py audit <src> --strict` passes, or each WARN is named and justified in the brief.
- [ ] Every face's licence fits the use (public repo, app bundle, client handoff, SaaS font picker).
- [ ] Display and text faces differ on at least one axis and relate on another; three faces at most, the third with one job.
- [ ] Sizes matched by x-height; body ≥ 16px web; measure 45-75ch; leading per the table.
- [ ] Tabular figures on numbers; real italics; no faux bold; quotes and apostrophes curly.
- [ ] Every word in images was set by a layout engine (`typeset.py` or equivalent), and the render was viewed at 100%.

## Sources

- Slop list and saturated list: hallmark `fonts.md` (github.com/Nutlope/hallmark; banned-as-default and saturated lists), design-taste-frontend (anti-Inter rule, which itself produced the second-wave defaults), frontend-design (generated-design calibration), unslop/unslop-ui (Damir Sokolovsky, CC BY 4.0), a creator font-library review log (faces rejected by an owner as "AI").
- Setting rules: a local typography skill (not public; variable fonts, OpenType, text-box, scale), impeccable `typeset.md` (github.com/pbakaus/impeccable) (Paul Bakaus, Apache-2.0), hallmark `craft.md`, interface-design (hierarchy levers), Matthew Butterick's *Practical Typography* (via impeccable, paraphrased).
- Licences: SIL OFL 1.1 (https://openfontlicense.org), ITF Free Font License v2.0 (https://www.fontshare.com/licenses/itf-ffl, read 2026-12-11), Fontshare API `license_type` (https://api.fontshare.com/v2/fonts), Google Fonts files and METADATA (https://github.com/google/fonts), Velvetyne (https://velvetyne.fr, licence files on https://gitlab.com/velvetyne), Collletttivo (https://www.collletttivo.it, https://github.com/collletttivo), League of Moveable Type (https://www.theleagueofmoveabletype.com, https://github.com/theleagueof), Open Foundry (https://open-foundry.com), Departure Mono (https://github.com/rektdeckard/departure-mono, font OFL, site MIT), Pretendard (https://github.com/orioncactus/pretendard), LXGW WenKai (https://github.com/lxgw/LxgwWenKai).
- Metrics table: measured with fontTools from google/fonts files during this build.
