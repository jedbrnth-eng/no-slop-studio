# Free, licence-clean assets

Where to get photos, textures, HDRIs, 3D models, icons, illustrations, fonts, sound, music, video and public-domain art without paying, and how to prove every file is allowed. "Free to download" is not "free to ship": the licence on the file decides.

If the house file names a local library (fonts, SFX, LUTs, the owner's own photos), use it first. Those are already cleared for the owner.

## The allow list

| Licence | Ship it? | Obligations |
|---|---|---|
| CC0 1.0, Public Domain Mark | yes | none (credit anyway in LICENSES.md, it costs nothing) |
| CC BY 4.0 | yes | credit line: title, author, licence, link; ship `LICENSES.md` |
| SIL OFL 1.1, Apache-2.0, UFL 1.0, MIT (fonts) | yes | keep the licence with the font files; don't sell the font alone; OFL Reserved Font Names and UFL names can't be reused on modified versions. `fonts.py audit` checks families against its catalogue |
| MIT, ISC, Apache-2.0 (icons, code) | yes | keep the copyright and licence text |
| "owned" (the user's own work, a paid-plan generation) | yes | record the model/owner, prompt and hash |
| CC BY 3.0, 2.5, 2.0 and older | as a ref or inspiration, yes, with credit; in shipped assets only after a manual check, because `assets.py verify` rejects it by default (pass `--allow CC-BY-3.0` etc.) | older versions and ports have different attribution wording |
| Any NC (NonCommercial) | no | a brand's social post is commercial |
| Any ND (NoDerivatives) | no | cropping, grading or compositing is a derivative |
| Any SA (ShareAlike) | no | it would force your deliverable under the same licence |
| "Editorial use only" | no | no ads, products, merch or brand content |
| Custom site licences (Unsplash, Pexels, Pixabay, Mixkit, unDraw...) | case by case, logged by name | usually: no redistribution as-is, no reselling, no implied endorsement, trademarks and people need their own clearance |

Inspiration can come from anything: SA, NC, ND and editorial items are fine on a board as inspiration, never in the deliverable. Copying needs one of the rows marked "yes". Third-party logos, trade dress and real people's likenesses need clearance no matter the file licence.

## Sources by type

Columns: licence (checked live on the date given, else marked), API, login, gotchas. "No login" means an agent can fetch it with plain HTTP.

### HDRIs, PBR textures, materials

| Source | Licence | API | Login | Gotchas |
|---|---|---|---|---|
| **Poly Haven** polyhaven.com | CC0, all assets (checked 2026-12-10) | `api.polyhaven.com`: `/search?q=&t=hdris\|textures\|models`, `/assets?type=&category=`, `/info/<slug>`, `/files/<slug>` (URLs + md5 per map/res/format) | no | API terms ask for a User-Agent naming your tool, and a light "Powered by Poly Haven" credit only if you build the live API into a product; the assets need none. Site pages are JS-built: use the API, scraping is forbidden. `assets.py polyhaven` |
| **ambientCG** ambientcg.com | CC0, all assets (docs.ambientcg.com/license, 2026-12-10) | `ambientcg.com/api/v3/assets?q=&type=material\|hdri\|3d-model\|decal&include=downloads,title,url` (also v2 `full_json`) | no | downloads are zips via `ambientcg.com/get?file=<Id>_<res>.zip` with Color, NormalGL/DX, Roughness, AO, Displacement + .blend/.mtlx/.usdc. Use NormalGL in Blender. `assets.py ambientcg` |
| cgbookcase.com | CC0 (site text, 2026-12-10) | none | no | smaller library; good woods and fabrics |
| ShareTextures sharetextures.com | CC0 (site text, 2026-12-10) | none | no | also has models; check each page's licence line |
| 3DTextures.me | CC0 (site text, 2026-12-10) | none | no | stylised and photo materials |

### 3D models

| Source | Licence | API | Login | Gotchas |
|---|---|---|---|---|
| **Poly Haven models** | CC0 | as above, `t=models`; `/info` gives polycount and real dimensions in mm | no | hand-made, real scale, 1K-8K textures. Some carry real brand markings in the texture (the test camera did): CC0 doesn't clear trademarks |
| **Meshy community** meshy.ai/free-3d-models | CC0 per Meshy ToS, with no rights to third-party characters/brands (2026-12-10) | none for agents (web API is Cloudflare-blocked to scripts) | yes: free account gets limited downloads a month, Pro+ unlimited; no credits spent | use the user's own logged-in browser; never decrypt previews or read tokens. Raw scans 0.1-3M faces. See `3d-pipeline.md` §4 |
| **Kenney** kenney.nl | CC0 (support page, 2026-12-10) | none; the Download button carries a `data-download-id` that JS exchanges at `kenney.nl/download-link/<id>`, which returned an HTML page to plain POST (2026-12-10) | no | toy proportions; huge consistent kits (UI, game, city, furniture). Use the browser to click Download |
| **Quaternius** quaternius.com | CC0 (site text, 2026-12-10) | none (itch.io mirrors) | no | rigged low-poly characters + animation library; first stop for animated NPCs |
| ambientCG 3D models | CC0 | `type=3d-model` | no | photoscanned objects, small set |
| Khronos glTF-Sample-Assets (GitHub) | per asset, SPDX in each `metadata.json` (unverified per asset) | `raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/<Name>/metadata.json` | no | test models; some include vendor logos (trademarks) |
| Smithsonian 3D / Open Access | CC0 for Open Access items (repo licence CC0-1.0, 2026-12-10) | `api.si.edu/openaccess/api/v1.0/search` | free api.data.gov key | check each item's `usage` field; not every scan is Open Access |
| Sketchfab | per model; many NC/ND | `api.sketchfab.com/v3/search?type=models&q=&downloadable=true` works without login (checked) | download needs an account/token | filter `license.label` in code: keep CC0 / "CC Attribution", drop NonCommercial/ShareAlike/NoDerivs; note `faceCount` |
| Poly Pizza | mixed CC0 and CC BY 3.0 (unverified this run) | model pages embed JSON | no | many Google-Poly-era models are CC BY 3.0: skip unless allowed |

### Photos and images

| Source | Licence | API | Login | Gotchas |
|---|---|---|---|---|
| **Openverse** openverse.org | aggregator; per-item CC licence | `api.openverse.org/v1/images/?q=&license=cc0` and `/v1/audio/` (anonymous, rate-limited) | no | a browser User-Agent gets a Cloudflare page; a plain tool UA worked. The image endpoint returned an intermittent 504 on 2026-12-10. Always open the `foreign_landing_url` and confirm the licence at source |
| **Wikimedia Commons** | per file (CC0, PD, BY, BY-SA...) | `commons.wikimedia.org/w/api.php` (`list=search&srnamespace=6`, then `prop=imageinfo&iiprop=extmetadata` for licence + author) | no | lots of BY-SA: rejected. PD in the US is not PD everywhere; read `LicenseShortName` |
| NASA Image and Video Library | US-government works, generally not copyrighted (NASA media guidelines; not a CC licence) | `images-api.nasa.gov/search?q=&media_type=image` (checked) | no | NASA logos, insignia and identifiable astronauts can't imply endorsement; third-party images inside the library keep their own rights |
| Unsplash / Pexels / Pixabay | custom site licences (pages blocked to scripted fetch on 2026-12-10; unverified this run) | APIs need a free key | key | allowed for most commercial use, but no reselling unaltered copies, no implied endorsement, people and brands in frame need their own clearance. Log the licence by name; they are not in the default allow list |

### Museum and public-domain art

| Source | Licence | API | Login | Gotchas |
|---|---|---|---|---|
| **The Met** | CC0 for objects with `isPublicDomain: true` | `collectionapi.metmuseum.org/public/collection/v1.1/search?q=&hasImages=true` (v1 search retired 2026-10-01, returns 410), `/v1/objects/<id>` | no | only `isPublicDomain` objects; `primaryImage` is the full-size file |
| **Art Institute of Chicago** | CC0 images for `is_public_domain` works; API data CC0 except `description` (CC BY) | `api.artic.edu/api/v1/artworks/search?q=&query[term][is_public_domain]=true&fields=id,title,image_id` | no | image URL: `https://www.artic.edu/iiif/2/<image_id>/full/1686,/0/default.jpg` (IIIF; 843 and 1686 px widths both returned 200 on 2026-12-10) |
| **Cleveland Museum of Art** | CC0 (`share_license_status: "CC0"`) | `openaccess-api.clevelandart.org/api/artworks/?q=&cc0=1&has_image=1` | no | filter `cc0=1` |
| National Gallery of Art (US) | CC0 open data (GitHub repo licence, 2026-12-10) | CSV dumps on github.com/NationalGalleryOfArt/opendata | no | images via its IIIF server; check each image's open-access flag |
| Rijksmuseum | images of public-domain works released openly (unverified this run) | `data.rijksmuseum.nl/search/collection?description=` (Linked Art JSON, no key, checked) | no | the new API is linked-data; resolve objects to find image URLs |
| Wellcome Collection | per item: PDM, CC0, CC BY, BY-NC (checked: `pdm` and `open` ids present) | `api.wellcomecollection.org/catalogue/v2/images?query=` | no | read each item's licence id; NC items are out |
| Smithsonian Open Access | CC0 (repo) | `api.si.edu/openaccess/api/v1.0/search?q=&api_key=` | free key | as above |

Public-domain art is great for texture, collage and pattern work. It is not a shortcut to a "style": naming a living artist's style is still off limits (`prompt-craft.md`).

### Icons

| Set | Licence | Notes |
|---|---|---|
| Lucide | ISC (lucide.dev/license, 2026-12-10) | stroke icons, consistent 24 px grid |
| Tabler Icons | MIT (repo) | thousands of stroke icons; tabler.io also sells other products, the icons repo is MIT |
| Phosphor | MIT (repo) | six weights, good for brand systems |
| Heroicons | MIT (repo) | Tailwind's set |
| Iconoir | MIT (repo) | |
| Material Symbols / Material Design Icons | Apache-2.0 (google repo; Templarian MDI also Apache-2.0 via Iconify) | |
| Remix Icon | **Remix Icon License v1.0 (custom, January 2026)**, not Apache any more | Iconify's metadata still says Apache-2.0 (from an older fork): aggregator licence fields can lag. Read the upstream licence before use |
| Iconify API | per set | `api.iconify.design/search?query=` and `/collections?prefixes=` (returns each set's licence; checked). Treat it as a pointer, then confirm upstream |

Icons are a system: take one set, don't mix stroke weights or corner styles across sets.

### Illustrations

| Source | Licence | Gotchas |
|---|---|---|
| Open Peeps | CC0 (site, 2026-12-10) | hand-drawn people, mix-and-match |
| Humaaans | CC0 / public domain (site, 2026-12-10) | vector people kit |
| unDraw | custom unDraw licence (checked): free commercial use, no attribution, but you may not compile the illustrations into a competing library | recolourable, but the look is the median "SaaS illustration"; use only with a strong reason |
| Open Doodles | CC0 (unverified this run) | |

Stock illustration kits are the most recognisable "template" look there is. Prefer a custom illustration direction (`disciplines.md`), and use kits for wireframes and internal docs.

### Fonts

| Source | Licence | API | Notes |
|---|---|---|---|
| **Google Fonts** (github.com/google/fonts) | per family: OFL-1.1 for almost all, some Apache-2.0, a few UFL (Fontsource counts on 2026-12-10: 1,942 OFL, 35 Apache, 5 UFL) | Fontsource `api.fontsource.org/v1/fonts` (no key, per-font `license` field); files at `github.com/google/fonts/raw/main/ofl/<family>/` with `OFL.txt` | UFL (Ubuntu Font Licence) is not OFL: read it before modifying those families |
| Velvetyne, Collletttivo, The League of Moveable Type | OFL (foundry sites; unverified this run) | none | distinctive display faces that escape the Google Fonts median |
| Fontshare (Indian Type Foundry) | ITF Free Font License, custom (unverified this run) | none | free for commercial use per the foundry; log by name, it is not OFL |

Bundle fonts locally for offline apps and print files. Keep `OFL.txt` beside every OFL font file. A font's licence covers the font file; a logo set in it is fine.

### Sound effects

| Source | Licence | API | Login | Gotchas |
|---|---|---|---|---|
| **Freesound** freesound.org | per sound: CC0, CC BY 4.0, CC BY-NC (FAQ, 2026-12-10) | `freesound.org/apiv2/search/text/?query=` with a licence filter (field values are "Creative Commons 0", "Attribution", "Attribution NonCommercial" per the API docs; exact filter syntax unverified) | free account + API token (401 without) | filter to CC0/BY in the query; previews are low-bitrate MP3s, originals need OAuth |
| BigSoundBank | CC0 "royalty-free sounds" (homepage, 2026-12-10) | none | no | needs browser-like headers; full-length OGG at `/UPLOAD/ogg/<n>.ogg` with a Referer; sounds are often named after the recorded brand, rename them |
| Kenney audio packs | CC0 | none | no | UI clicks, game SFX |
| OpenGameArt | per item; filter CC0 | search pages only | no | noisy search; confirm each page's licence field |
| Mixkit sound effects | Mixkit Sound Effects Free License (custom; exists, terms unverified this run) | none | no | log by name |

### Music

| Source | Licence | Gotchas |
|---|---|---|
| Free Music Archive | per track; many NC | filter to CC0 / CC BY only |
| Incompetech (Kevin MacLeod) | Creative Commons with attribution, or a paid no-credit licence (site, 2026-12-10; CC version unverified) | very recognisable tracks: they read as stock |
| ccMixter | per track, many NC | |
| Pixabay Music | Pixabay Content License (custom, unverified this run) | reports of Content ID claims on some tracks (unverified): keep the licence page and download record |
| Openverse audio | per item (checked: `/v1/audio/?license=cc0` returns results) | confirm at source |

If the house file lists a licensed music library or a generator the owner pays for, use that instead. For short brand reels, a custom bed from a paid generator with commercial rights is often cleaner than a recognisable free track.

### Video b-roll

| Source | Licence | Gotchas |
|---|---|---|
| Coverr | Coverr licence, custom: free commercial use, attribution not required (checked 2026-12-10); stock vs AI-generated items flagged separately | no reselling the clips as-is |
| Pexels / Pixabay video | custom site licences (unverified this run) | people and products in frame need their own clearance |
| Mixkit stock video | Mixkit Stock Video Free License (custom) | log by name |
| NASA, Internet Archive (Prelinger Archives) | US-gov / public domain (Prelinger status unverified this run) | archival look; check each item's rights statement |

### Mockup scenes

Free PSD mockup kits mostly carry custom "no redistribution" licences and the same overused staging. Build mockups in Blender instead: a Poly Haven or ambientCG surface, a studio HDRI, the product model (or a simple box/bottle/bag built from the dieline), the real artwork as a texture, and `blender_render.py` for light and camera. You control the light, the angle and the brand colour, and every input is CC0.

## Provenance and the licence manifest

Run this on every asset folder before anything ships.

1. **One `provenance.json` per folder**, one item per file:
   ```json
   {"schema": "no-slop-provenance/1", "items": [
     {"path": "studio_small_03_1k.hdr", "sha256": "...", "bytes": 1686299,
      "source": "polyhaven", "source_url": "https://polyhaven.com/a/studio_small_03",
      "download_url": "https://dl.polyhaven.org/...", "author": "Greg Zaal",
      "licence": "CC0-1.0", "title": "Studio Small 03", "retrieved": "2026-12-10T04:12:00Z"}]}
   ```
   `assets.py polyhaven|ambientcg get` and `meshy.py download` write this for you. For anything else, add the row by hand from the asset's own page, never from a search result.
2. **Read the licence from the item, not the site default.** Aggregators (Openverse, Iconify, Sketchfab, Wikimedia) mix licences, and their metadata can lag the source (Remix Icon above).
3. **`source_url` is the asset's own page**, never a search page. The verifier rejects `/search` and `?q=` URLs.
4. **Generated files** use `"licence": "owned"` plus `model`, `prompt`, input refs and the sha256 of the raw output (`prompt-craft.md` §6).
5. **Build the manifest:** `uv run scripts/assets.py manifest <dir>` hashes every file (sha256), joins it to its provenance, flags byte-identical duplicates and orphans, and writes `manifest.json` + `LICENSES.md` (CC BY credits block first, then a table of every file).
6. **Gate it:** `uv run scripts/assets.py verify <dir>` exits 1 on any of: a file with no provenance, a licence outside the allow list (NC, ND, SA, editorial, unknown, CC BY 3.0 unless allowed), a missing or search-page source URL, a CC BY item with no author, a sha256 that no longer matches the bytes, a provenance row whose file is gone, or bytes that don't match the extension (an HTML error page saved as `.zip`, a PNG saved as `.jpg`). Fix the data, never the check.
7. **Ship `LICENSES.md`** with any deliverable that includes CC BY material, and keep `OFL.txt` beside fonts.
8. **De-brand file names and content:** rename files named after real brands, and list any visible logo or badge as "remove before shipping".

## Sources

- Licence pages and APIs fetched 2026-12-10: polyhaven.com/llms.txt and github.com/Poly-Haven/Public-API (ToS), docs.ambientcg.com (licence, API v3), meshy.ai/free-3d-models and help.meshy.ai, kenney.nl/support, quaternius.com, cgbookcase.com, sharetextures.com, 3dtextures.me, api.openverse.org, commons.wikimedia.org API, images-api.nasa.gov, collectionapi.metmuseum.org (v1.1), api.artic.edu, openaccess-api.clevelandart.org, data.rijksmuseum.nl, api.wellcomecollection.org, api.si.edu, api.sketchfab.com, api.fontsource.org, api.iconify.design, lucide.dev/license, GitHub licence metadata for Remix Icon, Phosphor, Tabler, Heroicons, Iconoir, Material Design Icons, NGA opendata and Smithsonian OpenAccess, openpeeps.com, humaaans.com, undraw.co/license, freesound.org/help/faq, bigsoundbank.com, incompetech.com, mixkit.co/license, coverr.co/license
- A local companion skill for game-asset sourcing (not public): allow/reject rules, per-source download mechanics, manifest and verify design
- Creative Commons licence texts: https://creativecommons.org/licenses/ ; SIL OFL: https://openfontlicense.org
