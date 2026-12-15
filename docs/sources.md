# Where No-Slop Studio looks

Every job starts from real references. This page lists the sources the scripts can reach and the rules they follow.

## Licensed references

`scripts/ref_search.py` (also `studio.py refs`) searches open collections and saves the licence, creator and landing
page next to every image. No keys needed.

| Source | What you get | Licence handling |
|---|---|---|
| Openverse | CC photos and illustrations, mostly Flickr and museums | per image; `--licence cc0`, `by` or `any` |
| Wikimedia Commons | photos, scans, signage, print ephemera | per file, often CC BY-SA |
| The Met | open-access collection | CC0 objects only, unless `--licence any` |
| Art Institute of Chicago | IIIF images | public domain only |
| Cleveland Museum of Art | open-access collection | CC0 filter |
| Cooper Hewitt, Rijksmuseum, Wellcome, Library of Congress | museum and archive collections | licence recorded per object; anything not openly licensed is look-only |
| V&A | museum collection | non-commercial only, so look-only and searched only with `--licence any` |
| Smithsonian | open-access media | CC0; uses the public `DEMO_KEY` (about 10 requests an hour per IP) unless you set your own key |
| Poly Haven | texture, HDRI and model thumbnails as material refs | CC0 |
| iTunes / App Store | every screenshot of a shipped app | look-only: copyrighted, used for Avoid groups and teardowns |

```bash
uv run scripts/ref_search.py --list
uv run scripts/ref_search.py --query "risograph poster" --source openverse,commons --limit 6 --out jobs/x/refs
```

## Look-only inspiration

`studio.py inspo` pulls from the sites designers actually use. The site list lives in
`scripts/data/inspo_sites.json`, and `inspo doctor` re-checks every site live. Last checked December 2026, logged
out, headless:

| Route | Sites |
|---|---|
| Search page in a headless browser | Dribbble, Behance, Are.na, Cosmos, Fonts In Use, Savee (some queries), Refero, Packaging of the World, Brand New, ArtStation, Designspiration |
| The site's own RSS feed | The Dieline, BP&O, Minimal Gallery |
| Public API | Sketchfab |
| Pinterest (opt-in, `--site pinterest`) | public board pins with the outbound source link, board RSS, `--board <url>`, `--cdp`/`--profile` to read through your own logged-in browser, or the official API v5 with your own `PINTEREST_TOKEN` |
| Links you open yourself (`inspo links`) | Mobbin, Page Flows, Nicelydone (login); Awwwards (403); Land-book, One Page Love, Vimeo, Flickr (robots.txt); Godly, Typewolf, It's Nice That, Abduzeedo and others with no usable search page |

```bash
uv run scripts/studio.py inspo pull --query "coffee packaging" --discipline packaging --limit 5 --out jobs/x/refs
uv run scripts/studio.py inspo pull --query "risograph poster" --site pinterest --limit 10 --out jobs/x/refs
uv run scripts/studio.py inspo import ~/Desktop/saved-pins --out jobs/x/refs     # your own screenshots and pins
uv run scripts/studio.py inspo doctor
```

Every pull drops ads, promo tiles, images under 400 px, blank placeholders and near-duplicates, keeps the link to
the item page, and records the maker separately from whoever reposted it. It waits at least a second between
requests, never retries, stops on a 429, caps at 20 per site and respects robots.txt on the automatic routes.
Pinterest's terms forbid automated access without permission, so it is opt-in and capped; the official API only
reads your own account.

Look-only means look-only. These refs are saved as `kind: "look-only"`. They can teach a lesson but never supply
pixels or palette tokens, `board --public` leaves them off anything you publish, and `status` counts them for at most
a third of the minimum and never as a source family. If a site serves a login wall or a captcha, the script reports
it and moves on; it never tries to get around a block.

## Competitors

`scripts/competitors.py find --niche "thai coffee roaster"` lists the leaders in a niche, and
`teardown <urls> --out jobs/x/` screenshots them and measures palette, fonts and layout rhythm into `TEARDOWN.md`.
The agent then writes why each one works, the lesson worth stealing and the gap nobody has taken. Brand and L-size
jobs start here.

## Music

`scripts/music.py` picks songs from evidence instead of vibes:

- `trends` reads charts that work logged out: Tokchart (TikTok), Apple Music, Spotify and YouTube via kworb, and
  YouTube hashtag Shorts through yt-dlp.
- `search --vibe "70s funk" --niche "thai street food"` reads what the top videos in that niche actually use, ranked
  by how often a sound appears and how many views it pulled.
- `analyze` finds BPM, the beat grid and the drops and writes `beats.json`, so cuts land on the music.
- If the Instagram Edits desktop app has its automation server on, `music.py sources` sees it and the agent adds
  the chosen song from Instagram's licensed library. It is never required.

Copyrighted songs are for choosing and beat-syncing only. The post gets its song from the platform's own library,
which is what licenses it. An export with the song baked in is renamed `.DRAFT.mp4`, `music.py check` exits 1 and
`video_qa` warns. Business accounts and ads use the commercial libraries or CC0 / CC BY tracks (`music.py licensed`:
Free Music Archive, ccMixter).

## Synthetic refs

When a board is thin, `studio.py gen ... --synthetic-ref jobs/x/refs` makes style frames and material studies through
one router: Nano Banana (Gemini API or the `agy` CLI), NVIDIA FLUX, Hugging Face Spaces, local mflux, OpenAI or fal.
Paid routes are dry runs unless you pass `--yes-spend`, and every file gets a provenance entry. Synthetic refs are
labelled and never count toward the minimum.

## 3D and free assets

`studio.py assets` downloads from Poly Haven and ambientCG with a licence manifest and sha256 per file.
`studio.py meshy` talks to Meshy's text- and image-to-3D API (dry run by default; community models come in through
your own browser). `studio.py render` runs headless Blender look-dev: AgX, HDRI or three-point light, shadow catcher,
turntables and a clay pass.
