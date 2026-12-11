# Competitor teardown: why the winners' design works

Load this for any L job, any brand or identity, packaging, a website, or when the owner asks "what are the best people in this niche doing". The tool is `scripts/competitors.py`. Its output is a `TEARDOWN.md` that `studio.py status` accepts once every `<<fill>>` is gone.

The goal is to learn the mechanism that makes a rival's work land, then take a position none of them hold. It is never to copy how they look. Screenshots are look-only references: don't trace them, don't paste them, don't feed them to an image model.

## 1. Find the right rivals

Three to five, and pick them for a reason:

- **The category leader** everyone in the niche measures against.
- **The closest rival** for the same customer at the same price.
- **One brand outside the niche** that solves the same problem better (an aspirational reference).
- For a local brand, at least one rival from the same city or market, so the teardown reflects what local customers already see.

`competitors.py find --niche "<niche>" --platform web|instagram|youtube|packaging` gives a starting list:

- `web`: Startpage in headless Chromium. Brand sites are kept. Yelp, Tripadvisor, Wikipedia, socials, maps and marketplaces are dropped. "Best X in Y" lists come back separately as places to mine for brand names. Read two of them: the brands that show up on several lists are the real leaders.
- `instagram`: handles found through `site:instagram.com` searches, with follower counts when the snippet carries them.
- `youtube`: channels ranked by videos x log10(views) from a yt-dlp search.
- `packaging`: Behance, Packaging of the World and The Dieline results (look-only).

Checked 2026-12-11, logged out: Startpage works in a real headless browser. Bing's HTML page gives scripts first-word-only results ("thai coffee roaster" came back as Thai restaurants in Phoenix). DuckDuckGo and Brave answer with a captcha or 429, and Yahoo with a 500. If `find` returns nothing, use the agent's own web search tool and pass the URLs straight to `teardown`. The owner's knowledge beats any search: ask who they lose customers to.

## 2. Measure them

```
uv run scripts/competitors.py teardown https://a.example https://b.example https://www.instagram.com/handle/ \
    --niche "Thai specialty coffee roasters" --names "A,B,A IG" --out jobs/x/teardown
```

Each URL is opened logged out at 1440x900 and 390x844. You get a hero, a full-page and a mobile screenshot, plus these measurements:

| Fact | How | What it tells you |
|---|---|---|
| Palette by screen area | median-cut on the full-page shot, OKLCH via `palette.py`, accent seeds from `palette.seeds_from_image` | how much of the page each colour owns; a brand with one accent at 3% reads differently from one at 30% |
| Text and background colours | computed CSS, weighted by text length and box area | the real ink and paper, not the logo colours |
| Fonts | rendered `font-family` weighted by text length, `document.fonts`, font hosts | how many families, which carries the body, whether they pay for type |
| Type scale | distinct sizes (display sizes always count) and the geometric-mean ratio | a tight 1.2 scale reads calm and editorial; 1.4+ reads loud |
| Layout rhythm | page length in screens, section count, median section height, spread (cv) | a steady rhythm (cv under ~0.4) feels composed; a wild one feels improvised |
| Spacing grid | share of section paddings and margins on 8 px and 4 px | whether a system is behind the page |
| Image share, words above the fold, max text width | DOM boxes | image-led versus copy-led; how much the first screen asks of the reader |
| Headline and calls to action | visible `h1`, filled buttons with colour and radius | what they promise first and how hard they sell |

Instagram profiles hit a login wall logged out. The teardown records it and keeps the follower and post counts from the page's meta description. For the grid itself, open the profile in the owner's browser, or tear down the site in the bio link instead.

## 3. Judge them (the part the script can't do)

For each rival, fill four lines in `TEARDOWN.md`, each tied to a measured fact:

- **What works and why.** Name the mechanism, not the adjective. Weak: "clean and premium". Strong: "One monospace family at 100% of the text, on a 2-colour palette (paper #dfdcd4, ink #212322), makes a café read like a lab, and the product photo carries all the warmth."
- **What to steal (the lesson, not the pixels).** A principle you can apply in your own form: "let one material photo own the hero, with nothing over it but the nav".
- **The median move we refuse.** What everyone in the niche does by default: the brown-and-cream palette, the "Welcome to X" headline, the latte-art hero, a three-up product grid with VIEW ALL pills.
- **Where the gap is.** What this rival leaves open: a voice, a colour territory, a format, a customer.

Then write **The gap we take**: one paragraph naming the position, the look and the voice none of them hold. That paragraph feeds the directions in `DIRECTIONS.md`.

Look at the screenshots yourself before writing. The numbers say what is there; only looking tells you whether it works.

## 4. Art and branding beyond websites

The same method works on any format:

- **Packaging:** shelf photos (owner's own, or look-only results from `find --platform packaging`). Measure palette with `palette.py --image`, and note the type hierarchy at arm's length, the number of colours, the material, and the single thing you notice first.
- **Social grids:** nine recent posts from the owner's browser. Count how many follow a template, the share of faces, products and type-only posts, the caption length and the hook in the first second.
- **Reels:** use `music.py search --urls` on the rival's reels for the songs, and the Reels Research MCP or `sheet.py` for pacing and cuts.

## 5. Cheap tells in a teardown

Adjectives with no number behind them. Rivals picked because they were the first search results. "What to steal" that describes a layout to copy. A gap that is a colour ("we'll be green") rather than a position. Skipping the mobile shot, when most of the audience sees the brand on a phone first.
