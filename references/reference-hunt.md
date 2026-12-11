# Reference hunt

A real studio's first day on a job is research. Here you find the best existing work, learn exactly what makes it good, and then make something that beats it and fits the brand.

## Rules

- Search at least 3 source families for M jobs and 4 for L. One site's algorithm gives you one look.
- Page one of any inspo site is the median. Scroll deeper, and put the median clones in the **avoid** group.
- Trace reposts back to the original maker (Pinterest, Instagram repost accounts, "inspo" pages). Credit the maker, not the reposter.
- A ref only counts if it loaded and you viewed it. Write "blocked" for a site that didn't load, and never pretend.
- Search our own past work first: approved boards, the brand's `docs/brand/`, the taste log. Extending what the owner already approved beats starting over.
- Real-world refs (photographed objects, packaging, signage, print, places) beat screen refs for anything that has to feel human. A generated image is never a real reference: if you use one, label it synthetic (see below).

## Fast start: open-licence refs by script

`uv run scripts/ref_search.py --query "risograph poster" --source openverse,met,aic,wikimedia --out <job>/refs`
pulls images from open APIs (museum open access, Openverse, Wikimedia Commons, app-store screenshots) with
creator, source URL and licence filled in, and appends them to `refs.json`. You still view each one, score it and
write its lesson. These sources are strongest for real-world material (print, packaging, signage, posters, type
specimens, objects); for current UI and brand work you still need the inspo sites below.

When real refs are thin for a niche (a fictional product, a material nobody has shot), extend the board with
self-made references: `synthetic-refs.md`. They are labelled `kind: synthetic` and never count toward the minimum.

## Where to look, by discipline

- **UI, UX and product:** Mobbin, Refero, Godly, Awwwards, SiteInspire, Land-book, Lapa Ninja, One Page Love, Dribbble (scroll past page one), Apple HIG, Material 3, and shipped product sites (Linear, Stripe, Vercel, Arc, Raycast, Teenage Engineering, Nothing).
- **Shipped apps with no login wall:** the iTunes lookup API. Call `https://itunes.apple.com/search?term=<app>&entity=software&country=us` to get the id, then `https://itunes.apple.com/lookup?id=<id>` and read `screenshotUrls`. Swap `392x696bb` for `780x0w` in the URL for bigger files.
- **Brand and identity:** Behance case studies (they show whole systems), Brand New (UnderConsideration), BP&O, The Brand Identity, Fonts In Use, Savee, Are.na, and studio sites (Pentagram, Collins, Koto, DesignStudio, Mucho, Wolff Olins, Base, Order).
- **Type:** Fonts In Use, Typewolf, Pangram Pangram, Displaay, Velvetyne, Open Foundry, Google Fonts (OFL).
- **Editorial, print and packaging:** It's Nice That, Eye on Design (AIGA), The Dieline, Packaging of the World, risograph and zine archives, museum collections (Cooper Hewitt, MoMA, V&A open access).
- **Motion and video:** Motionographer, Vimeo staff picks, Cosmos, title-design archives (Art of the Title), and real reels from the target platform.
- **Art, illustration and 3D:** ArtStation, Sketchfab, Poly Haven, Kenney, Quixel, itch.io, Behance illustration. For 3D, check existing asset libraries before generating or modelling.
- **Code you can learn from:** GitHub (`gh search repos`, `gh api repos/<o>/<r>/readme -H "Accept: application/vnd.github.raw"`), CodePen, Shadertoy, Three.js examples, shadcn, Aceternity, Magic UI.
- **Culture:** album covers, merch, skate graphics, local street signage and markets, casino and nightlife print, '90s/Y2K internet, scene flyers. The house file lists the owner's own culture. Use it, because it's the edge no template has.

## Access: the inspo connector (`scripts/inspo.py`)

`inspo.py` pulls look-only refs from the sites below into `<job>/refs` (`kind: look-only`, licence
"look-only (all rights reserved)"): they teach a lesson, never pixels, and `make_board.py --public` drops them.

```
uv run scripts/inspo.py pull --query "coffee packaging" --discipline packaging --out <job>/refs   # every working site for a discipline
uv run scripts/inspo.py pull --query "risograph poster" --site dribbble,cosmos,arena --out <job>/refs
uv run scripts/inspo.py sites [--discipline ui]     # the registry: route, status, login, checked date
uv run scripts/inspo.py doctor [--site a,b] [--write]  # live check, nothing saved: works / blocked / login / robots
uv run scripts/inspo.py links --query "<q>" [--discipline ui]   # URLs for the sites you open yourself
uv run scripts/inspo.py import <folder|urls.txt> --out <job>/refs [--site savee] [--maker "Studio"]
```

Disciplines: `ui brand packaging type motion 3d poster photo`. The registry is `scripts/data/inspo_sites.json`
(search URL, item-link regex, image hints, needs_login, robots, status, checked); `doctor --write` refreshes the
status. Every pull is polite: one search page or feed per site, a real browser UA, at least 1 s between requests to a
host, no retries, a stop on http 429, at most 20 per site, robots.txt respected on every automatic route.
Quality filters: only images whose own link is a result page on that site; ads, promos, avatars, logo icons and
category tiles dropped; long side under 400 px, banner shapes and blank/placeholder tiles dropped; perceptual
duplicates (dhash) dropped, also against refs already in the folder. `creator` is the maker when the page names one
(Pinterest attribution, "X by Studio" titles, a tile's author line); `posted_by` (blog editor) and `pinner` are kept
apart, because the person who posted it is not the maker. Then curate: delete off-topic tiles (a search engine's
idea of relevance is loose: Refero returned job-board screens for "fintech dashboard"), trace each keeper to its
maker, write the lesson.

### Site matrix (logged out, headless, checked 2026-12-10)

| Site | Disciplines | Route | Works logged out? | Checked |
| --- | --- | --- | --- | --- |
| Dribbble (`dribbble`) | ui, brand, poster, type, motion | search page, headless | yes | 2026-12-10 |
| Behance (`behance`) | brand, packaging, poster, photo, type, 3d | search page, headless | yes | 2026-12-10 |
| Are.na (`arena`) | poster, photo, type, brand | search page, headless | yes | 2026-12-10 |
| Cosmos (`cosmos`) | photo, poster, brand, motion | search page, headless | yes | 2026-12-10 |
| Fonts In Use (`fontsinuse`) | type, brand, poster, packaging | search page, headless | yes | 2026-12-10 |
| Savee (`savee`) | poster, brand, photo, ui | search page, headless | some queries (others: login wall) | 2026-12-10 |
| Refero (`refero`) | ui | search page, headless | yes | 2026-12-10 |
| Packaging of the World (`packagingoftheworld`) | packaging, brand | search page, headless | yes | 2026-12-10 |
| Brand New (UnderConsideration) (`brandnew`) | brand | search page, headless | yes | 2026-12-10 |
| ArtStation (`artstation`) | 3d, poster, motion | search page, headless | yes | 2026-12-10 |
| Designspiration (`designspiration`) | poster, brand, photo, type, packaging | search page, headless | yes | 2026-12-10 |
| The Dieline (`dieline`) | packaging, brand | site's RSS search feed | yes | 2026-12-10 |
| BP&O (`bpando`) | brand, packaging | site's RSS search feed | yes (host flaky: 503 at times) | 2026-12-10 |
| Minimal Gallery (`minimalgallery`) | ui | site's RSS search feed | yes | 2026-12-10 |
| Sketchfab (`sketchfab`) | 3d | public JSON API | yes | 2026-12-10 |
| Pinterest (`pinterest`) | poster, brand, packaging, photo, type, ui | widgets / board RSS / API v5 / your session | boards yes; search needs your session/API | 2026-12-10 |
| Mobbin (`mobbin`) | ui | open it yourself | login | 2026-12-10 |
| Awwwards (`awwwards`) | ui | open it yourself | blocked | 2026-12-10 |
| Godly (now recent.design) (`godly`) | ui, motion | open it yourself | no search | 2026-12-10 |
| Land-book (`landbook`) | ui | open it yourself | robots | 2026-12-10 |
| SiteInspire (`siteinspire`) | ui | open it yourself | no results | 2026-12-10 |
| Lapa Ninja (`lapaninja`) | ui | open it yourself | no results | 2026-12-10 |
| One Page Love (`onepagelove`) | ui | open it yourself | robots | 2026-12-10 |
| Httpster (`httpster`) | ui | open it yourself | no search | 2026-12-10 |
| Maxibestof (`maxibestof`) | ui | open it yourself | no results | 2026-12-10 |
| Hoverstat.es (`hoverstates`) | ui, motion | open it yourself | no search | 2026-12-10 |
| Nicelydone (`nicelydone`) | ui | open it yourself | login | 2026-12-10 |
| Page Flows (and Screenlane) (`pageflows`) | ui | open it yourself | login | 2026-12-10 |
| Spotted in Prod (`spottedinprod`) | ui | open it yourself | no results | 2026-12-10 |
| World Brand Design (`worldbranddesign`) | brand, packaging | open it yourself | no search | 2026-12-10 |
| LogoBook (`logobook`) | brand | open it yourself | too small | 2026-12-10 |
| Logo Archive (`logoarchive`) | brand | open it yourself | no results | 2026-12-10 |
| Identity Designed (`identitydesigned`) | brand | open it yourself | no search | 2026-12-10 |
| Typewolf (`typewolf`) | type | open it yourself | no search | 2026-12-10 |
| Art of the Title (`artofthetitle`) | motion | open it yourself | suspect | 2026-12-10 |
| Motionographer (`motionographer`) | motion | open it yourself | no results | 2026-12-10 |
| Vimeo (`vimeo`) | motion | open it yourself | robots | 2026-12-10 |
| Flickr (`flickr`) | photo | open it yourself | robots | 2026-12-10 |
| It's Nice That (`itsnicethat`) | poster, brand, photo | open it yourself | no results | 2026-12-10 |
| Abduzeedo (`abduzeedo`) | poster, brand, ui | open it yourself | no results | 2026-12-10 |
| Muzli (`muzli`) | ui, brand | open it yourself | no search | 2026-12-10 |
| Cargo (`cargo`) | ui, poster | open it yourself | no search | 2026-12-10 |

"no search" = the site has no search URL (browse it); "no results" = the search page renders no result images
headless; "robots" = it renders, but robots.txt disallows that URL, so the script won't fetch it; "too small" =
thumbnails under the 400 px floor; "suspect" = Art of the Title's feed served unrelated shop spam on 2026-12-10, so
open it by hand only. Are.na's and Flickr's own APIs refuse unidentified automation; Vimeo's needs a token.

### Pinterest (opt-in: `--site pinterest`, never picked by `--discipline`)

Pinterest's robots.txt disallows every crawler (`www` and `widgets.pinterest.com`) and its terms forbid automated
access "without our express prior permission". The connector therefore asks for it by name, caps at 20 pins, and
prefers the most sanctioned route it can use:
1. **API v5** (official): set `PINTEREST_TOKEN` (an app token with `pins:read`, `boards:read`) in the environment;
   it is read from the env only and never printed or saved. It reads *your* pins (`/v5/search/pins`) and your
   boards whose name matches the query. It cannot search other people's pins.
2. **Your own session** (`--cdp` or `--profile`, below, plus `--pinterest-route session`): Pinterest search as you see
   it logged in. Logged out, search shows gated pins with no links, so this needs your login.
3. **Public boards** (works logged out): boards come from `--board` (repeatable: `user/board`, a board URL, a
   profile, or a pin URL), else from Pinterest's own board search rendered once (`/search/boards/?q=`; finds boards
   for common queries like "risograph poster" or "coffee packaging", none for niche ones like "thai street signage").
   Each board is read through the endpoint Pinterest's own board widget calls
   (`widgets.pinterest.com/v3/pidgets/boards/<user>/<board>/pins/`: up to 50 pins with the outbound source link and,
   when Pinterest knows it, the maker as `attribution.author_name`), falling back to the board RSS
   (`/<user>/<board>.rss`: ~25 newest, no source link). Pins from several boards are interleaved.
   For niche queries, web-search `site:pinterest.com <query>` and pass the board and pin URLs it returns:
   `--board https://pinterest.com/rafimetz/thai-language-signs-in-thailand --board https://es.pinterest.com/pin/710372541226977760`.
Images come at `/originals/` with `1200x`, `736x`, `564x` fallbacks (originals 403s when Pinterest re-encoded).
Credit the maker (`creator`, `source_link`), never the pinner. Pins are often reposts with no source: trace them or
leave `creator` blank.

### Walled sites: look through your own browser

For Pinterest search, Savee's members-only queries, Mobbin, Awwwards and anything else behind a login, use your own
logged-in browser. The script only opens and closes its own tabs, never logs in, never reads or stores cookies.
- **Connect to Chrome you started** (`--cdp`): quit Chrome, start it with a separate profile dir (Chrome 136+ refuses
  remote debugging on the default profile), log in to the sites, then pull:
  ```
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir="$HOME/.chrome-inspo"
  uv run scripts/inspo.py pull --query "risograph poster" --site pinterest --pinterest-route session --cdp http://127.0.0.1:9222 --out <job>/refs
  ```
  Anyone on this machine can drive a browser with an open debugging port: close it when you're done.
- **A profile dir** (`--profile ~/.chrome-inspo [--headed]`): Playwright opens that Chromium profile itself (Chrome
  must not be running on it).
- **Or by hand:** `inspo links --query "<q>"` prints every site's search URL; save screenshots or pin URLs and
  `inspo import ~/Desktop/saved --out <job>/refs --site mobbin` (folder) or `inspo import urls.txt ...` (one
  `URL | maker | page url` per line; pin URLs are read through the public pin widget for image, source and maker).
  It asks for the page URL and maker per image when run in a terminal (`--no-input` skips), dedupes by dhash, and
  keeps everything `kind: look-only`.
Use a session to look, not to bulk-collect: the 20-per-site cap stays, and automating an account can get it
flagged.

### Other access notes

- **Shipped apps with no login wall:** the iTunes lookup API (above), via `ref_search.py`.
- **Dribbble:** works logged out; the first page is the median look, so pull more and keep the best.
- **Behance:** blocks curl (403); a headless Chromium still renders the grid, which `inspo.py` uses. If it stops,
  ask the owner for screenshots rather than fighting the block.
- **The Dieline:** its search page sits behind a bot check (403); its own WordPress search feed
  (`?s=<q>&feed=rss2&orderby=relevance`) is open and is what `inspo.py` reads. BP&O and Minimal Gallery the same.
- **Award portfolios** with heavy loaders: retry once with a longer wait, then leave them out. Capture the first
  screen and one scroll step.
- Keep refs out of public repos unless each ref's licence allows it.

## Score each ref (0-2 per line, keep 7+ out of 10)

1. **Craft:** a talented human clearly made it, with intentional type, spacing and restraint. Not a template, not slop.
2. **Fit:** it matches the job's medium, the audience and the brand.
3. **Specific lesson:** you can name the one thing to take ("mono metadata row", "album art carries all the colour, chrome stays quiet"). "Nice vibe" scores 0.
4. **Source:** original maker, a live link, a date.
5. **Licence known:** inspiration is fine from anything; reuse needs a licence that allows it.

## Output

`refs/` with numbered images, plus `refs/refs.json` (schema in `templates/refs.example.json`): file, url, creator, source, group (steal or avoid), score, lesson, licence. Then build a board with `boards.md`. List the blocked sites in the report.
