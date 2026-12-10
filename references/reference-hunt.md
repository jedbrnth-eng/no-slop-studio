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

## Access tricks (checked against real blocks)

- **The fast path:** `uv run scripts/inspo.py pull --query "<q>" --site pinterest,dribbble,behance,arena,cosmos,fontsinuse --out <job>/refs`
  does the logged-out headless pull below for you (checked 2026-12-11: all six worked; Savee and Mobbin show a
  login wall; Awwwards returns 403). Entries land as `kind: look-only`. Then curate: delete the off-topic ones,
  trace each keeper to its maker, write the lesson. `inspo.py links --query "<q>"` prints links for the rest.

- **Dribbble:** works logged out. Shots are `div.shot2-item` (img plus `a[href*="/shots/<digits>"]`). Take images whose src matches `cdn.dribbble.com/userupload`, add `?resize=800x` and send a `Referer: https://dribbble.com/` header. Drop the promo tiles mixed into the results.
- **Pinterest:** works logged out, with few results per scroll, so keep scrolling.
- **Behance:** blocks curl (403). A headless Chromium with a normal user agent still renders the search page (it answers 403 but serves the grid); `inspo.py` uses that. If it stops working, ask the owner for screenshots rather than fighting the block.
- **Cosmos:** search works logged out. **Savee, Mobbin:** behind a login wall. Use the owner's own logged-in browser to look only, or use the iTunes trick for apps.
- **Award portfolios** with heavy loaders: retry once with a longer wait, then leave them out. Capture the first screen and one scroll step.
- **Download** with `curl -sL -e <site origin> "<img url>" -o refs/NN.jpg`. Keep refs out of public repos unless each ref's licence allows it.

## Score each ref (0-2 per line, keep 7+ out of 10)

1. **Craft:** a talented human clearly made it, with intentional type, spacing and restraint. Not a template, not slop.
2. **Fit:** it matches the job's medium, the audience and the brand.
3. **Specific lesson:** you can name the one thing to take ("mono metadata row", "album art carries all the colour, chrome stays quiet"). "Nice vibe" scores 0.
4. **Source:** original maker, a live link, a date.
5. **Licence known:** inspiration is fine from anything; reuse needs a licence that allows it.

## Output

`refs/` with numbered images, plus `refs/refs.json` (schema in `templates/refs.example.json`): file, url, creator, source, group (steal or avoid), score, lesson, licence. Then build a board with `boards.md`. List the blocked sites in the report.
