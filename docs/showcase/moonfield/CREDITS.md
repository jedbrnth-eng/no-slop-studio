# Credits: MOONSLOPE / ดอยเดือน (showcase job `moonfield`)

Fictional brand. Everything in the deliverables was made in this job from real data, licence-clean assets and OFL type.
No generated images anywhere (no synthetic refs either).

## Data in the artwork
- **Elevation:** SRTM-derived terrain via AWS Open Data "Terrain Tiles" (Mapzen/Tilezen terrarium tiles, z13,
  `s3.amazonaws.com/elevation-tiles-prod/terrarium/`). Contours computed in `build_map.py` (40 m on the bag,
  80 m on the tote). Credit line printed on the back panel.
- **Names and streams:** © OpenStreetMap contributors, ODbL 1.0 (Overpass API, 2026-12-10): Doi Inthanon peak
  (ele 2565), Mae Klang Luang village, Ban Khun Klang, Ban Pha Mon, Pha Dok Siew waterfall, Nam Mae Klang.
  Credit printed on the back panel.

## Assets (CC0, logged with sha256 by `assets.py`, `assets.py verify` PASS)
- HDRI `rogland_moonlit_night` by Greg Zaal, Poly Haven, CC0 — https://polyhaven.com/a/rogland_moonlit_night
- Textures `dark_rock_02` (diffuse, normal, ARM) by Amal Kumar, Poly Haven, CC0 — https://polyhaven.com/a/dark_rock_02
- Tote base photo "Baghashtag-Kanvas-Bez-Canta.jpg" by Efkanakbiyik, Wikimedia Commons, CC0 —
  https://commons.wikimedia.org/wiki/File:Baghashtag-Kanvas-Bez-Canta.jpg (sha256 7d3185a96bae5a51…). The maker's
  rubber patch and side tab were cloned out so no third-party mark appears under the print.

## Fonts (SIL OFL 1.1, files + OFL.txt in `fonts/`)
- Barlow Condensed and Barlow Semi Condensed — Jeremy Tribby (google/fonts)
- Anuphan — Cadson Demak (google/fonts)

## Licensed references on the public board (`board.jpg`)
Public domain / CC0: 03 coffee cherries (Tarrazu at en.wikipedia, PD); 07 Descartes region topographic map (NASA, PD);
08 Kaweah River topographic map (USGS, PD); 09 Topographic map example (USGS, PD); 16 *Twilight Moon at Ryōgoku Bridge*
and 17 *The Kiso Mountains in Snow* (Hiroshige, The Met, CC0); 20 *The Moon-Viewing Promontory*, 21 *Full Moon on
Kanazawa*, 48 + 49 *Eight Views of Kanazawa at Night* (Hiroshige, Cleveland Museum of Art, CC0); 29 Sacos de café
(Dornicke, PD); 39 Hamilton quadrangle and 40 Harshaw quadrangle (USGS, PD); 41 Everest 3D map (Tom Patterson, CC0);
42 Malaspina panorama (Tom Patterson, PD); 54 *Coffea arabica* drawing (Luigi Balugani, Yale Center for British Art, CC0).

CC BY: 22 Boo Cook risograph print (big-ashb, CC BY 2.0); 23 "Beach Toys" riso detail (Joe Crawford, CC BY 2.0);
25 Impressão em risografia em duas cores (Mario Felipe, CC BY 2.0); 28 La Lucie coffee estates sack (Wonderlane,
CC BY 2.0); 45 Canvas two-tone tote (Tom Beatty, CC BY 2.0); 55 Coffee blossom and fruit (Wellcome Collection, CC BY 4.0).

CC BY-SA (shown with credit, not reused in any deliverable): 01 Cascara (Raimond Spekking, 4.0); 26 Coffee bags
(temporalata, 2.0); 27 Cool green coffee bag (nalundgaard, 2.0); 30 Coffee bag 2 (Almonroth, 3.0); 31 Union
Hand-Roasted bag (Jmcronald, 4.0); 32 Doi Inthanon ridge with Himalayan cherry (Nnthurber, 4.0); 34 + 35 Doi Chang
(LannaPhoto, 4.0); 43 Books & Books tote (Jacklee, 4.0); 46 Rune cotton bag (Runologe, 4.0); 51 Rice terrace at Ban
Mae Klang Luang (Voranat Rajchatan, 4.0); 52 Mae Klang Luang waterfall (Stéphane Bidouze, 4.0); 57 Sunset behind
Doi Suthep (FredTC, 3.0); 58 Mae Chaem river (Takeaway, 3.0). Full URLs per ref in `refs.json`.

Palette tokens were sampled (k-means and percentile sampling in `sample_palette.py`) from refs 51, 03 and 40.

## Looked at (look-only, not reproduced)
Loaded in a headless browser or with `studio.py inspo pull` on 2026-12-10; pixels kept only in the private work folder.
- **Dribbble** `dribbble.com/search/coffee-packaging` (loaded, browser): the median is matte black or white pouches,
  scenic mountain illustrations, and topo lines used as wallpaper. Lesson: contours without a place are decoration.
- **The Dieline** search `thedieline.com/?s=coffee` and the article "Legacy Coffee Brands Love an Origin Story;
  Manolikakis Printed the Actual Paperwork" (loaded, browser): "it went to the archive and found the receipts".
  Lesson: real source material on the pack beats a vague origin story. That is what the DEM does here.
- **Pinterest** (via `inspo pull`, 4 pins saved, refs 59-62): Nørlo scenic tins, sage kraft pouch, Kopi Arang topo
  wallpaper on beige. In the headless browser Pinterest search rendered blank without login (blocked).
- **Behance** search (via `inspo pull`; it returned an Adobe Stock result, ref 68; the browser got HTTP 400 on
  behance.net search pages, so Behance projects themselves were not seen): stock renders of white topo-pattern
  pouches on stone plinths. Lesson: topo pattern + plinth is already stock.
- **Cosmos** (via `inspo pull`, refs 76-78): illustrated teal bag grids on kraft, ink-wash mountains on cream.
- **Are.na and Fonts In Use** (via `inspo pull`): results were off-topic (editorial blocks, type specimens); dropped.
- **ISOLINE** by EALIX (ealixstudio.com/work/isoline): read in web-search result text only; the page timed out in the
  browser, so it was not seen. Closest existing concept (generated contour fields, crosshair, huge altitude number);
  recorded so this job differs on purpose (real DEM, labelled map, one lit band, no altitude-as-name).

## Tools
Python (numpy, scipy, scikit-image, Pillow, pypdf) via uv; Playwright Chromium for all type; ICC conversion with
the macOS Generic CMYK profile (stand-in for the printer's profile); Blender 5.2.3 Cycles (Metal); no-slop-studio
scripts: studio.py, ref_search.py, inspo pull, make_board.py, palette.py, fonts.py, assets.py, print_check.py,
mockup.py, qa_gate.py, provenance.py, sheet.py.
