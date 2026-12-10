# No-Slop Studio

An agent skill that makes your AI work like a small design studio instead of a prompt box. It pulls real,
licensed references, picks a named idea, builds the thing with real type and real light, then has to pass
scripted gates and a scored crit before it is allowed to show you anything.

Works with Claude Code, Hermes Agent, Codex and any agent that reads `SKILL.md` skills.

## Six jobs, start to finish

Every piece below is a fictional brand made by an agent running this skill. Each folder in
[`docs/showcase/`](docs/showcase) holds the brief, refs with lessons, the board, the directions, the crit log, the
QA report, provenance, credits and the source files, so you can check every claim here.

### SAMCHAN · สามชั้น, launch poster (and the version we threw away)

<table>
<tr>
<td><img src="docs/showcase/samchan/v1-poster.jpg" width="380" alt="SAMCHAN v1 poster: cream paper field, rust serif numeral, mono captions"></td>
<td><img src="docs/showcase/samchan/poster.jpg" width="380" alt="SAMCHAN v3 poster: pink tiffin on a yellow and green set painted like a Bangkok taxi"></td>
</tr>
<tr><td>v1, retired</td><td>v3, shipped</td></tr>
</table>

- **Medium:** 4:5 social poster with a 3D product hero (Blender Cycles, procedural), type set in HTML/CSS.
- **Idea:** the three-tier tiffin stands in a set painted like a Bangkok taxi, and the headline สามชั้น ไม่ใช่หมู
  ("three tiers, not pork belly") answers the joke every Thai reader makes about the name.
- **Aesthetic:** atlas 38, Thai street signage.
- **Palette:** livery yellow and green sampled from ref 41 (*Thai Taxi*, Peter Zoon, CC BY 2.0), taxi pink from
  ref 40 (*Pink Taxi*, same photographer), cobalt and gold from ref 43 (a benjarong bowl, CC BY 4.0).
- **Result:** `studio.py status` SHIPPABLE, image gate 13/13 PASS, final crit round 4 on every line.

**What happened to v1.** The first version scored colour 5 in our own crit. The owner looked at it and said the
colour scheme "seems a bit Claude like". He was right: cream paper, a rust serif numeral and mono micro-caps is the
house look that Claude and most current models fall back on when nobody hands them a palette, and no reference
had supplied that paper. The crit had just agreed with itself. So v1 was retired, the brief now bans that look by
name, the image gate's `house-default` check flags v1 at 74% oatmeal field, and the rule became: every palette
token has to be sampled from a ref of the subject's world, with the ref number written next to it.

### HOTLINE · สายด่วน, late-night street-food delivery app

<img src="docs/showcase/hotline/hero.jpg" width="800" alt="HOTLINE: three dark mobile screens on a backdrop of coloured tarp roofs">

- **Medium:** app UI, three iPhone screens (home, stall menu, live tracking) at 390 × 844 @2x, built in real
  HTML/CSS and shot headless with Playwright.
- **Idea:** every stall keeps its tarp colour and its closing time; the hard offset shadow under each card is the
  colour its canopy throws on the ground.
- **Aesthetic:** atlas 9 (Neo-brutalist web) for structure, atlas 39 (Bangkok night-market neon, done properly)
  for the surface.
- **Palette:** tarp colours from the Ratchada train-market aerials (refs 10 and 11, aotaro, CC BY 2.0), the warm
  near-black field from the shadow side of refs 05 and 20 (Yaowarat at night, Ninara, CC BY 2.0; a late-night
  skewer grill, PattayaPatrol, CC BY-SA 4.0), sign gold from Yaowarat (ref 04, CC0).
- **Result:** SHIPPABLE; image gate 0 FAIL (WARNs are OCR finding the real typeset text, banding, and an upscale
  estimate the gate itself marks unreliable on UI screenshots); crit round 2 scored 4 or 5 on every line. The Thai
  copy still needs a native reader, and the brief says so. Refs come from four licensed families: Openverse,
  Wikimedia Commons, The Met and the Cleveland Museum of Art ([board](docs/showcase/hotline/board.jpg)).

### OO NOI MOTO · อู่น้อย, identity for a motorbike garage

<img src="docs/showcase/kombi/hero.jpg" width="800" alt="OO NOI identity: chain side-plate mark, blue and white tarp stripe, shutter signage and applications">

- **Medium:** identity system: mark, wordmark, Thai lockup, shop shutter, patch, card, social, invoice, mockups on
  CC0 photos of Talat Noi.
- **Idea:** the little garage in the little market. The mark is a chain side-plate whose two pin holes spell OO,
  coloured like the blue and white tarp every soi workshop hangs.
- **Aesthetic:** atlas 34 (Workwear utility) for structure, atlas 38 (Thai street signage) for the surface.
  Atlas 35 (Varsity) was tried and dropped.
- **Palette:** tarp blue, tarp white, grease and oil-drum green all sampled from ref 10 (*Pile of rusty used car
  parts*, Mussi Katz, CC0); hoist yellow from ref 51 (a chain and wire-rope shop, same photographer, CC0). Rust was
  sampled too and rejected, because it is the whole district's background and the AI house accent.
- **Result:** SHIPPABLE; `logo_check` at 16 px and one colour, `print_check` for embroidery and CMYK bleed; image
  gate 0 FAIL; crit round 2 scored 4 or 5 on every line. Tarp blue was darkened one step after `brand_check` measured
  4.40:1 for white-on-tarp text (now 4.66:1).

### MOONSLOPE · ดอยเดือน, coffee pouch and tote

<img src="docs/showcase/moonfield/hero.jpg" width="480" alt="MOONSLOPE coffee pouch: dark contour map with one lime band, coffee cherries beside it">

- **Medium:** packaging. A 140 × 230 mm pouch front and back as CMYK TIFF and PDF/X-4 (3 mm bleed, dieline layer,
  EAN-13, English and Thai panel), a two-ink screen-printed tote, a Blender Cycles product render.
- **Idea:** the pack is a real 40 m contour map of Doi Inthanon, and the only bright ink marks the 1,000 to 1,250 m
  band where the coffee grows.
- **Aesthetic:** atlas 15 (Cartographic) with atlas 18 (Risograph) inks.
- **Palette:** terrace-night ground and young-rice green from ref 51 (*Rice terrace at Ban Mae Klang Luang*,
  Voranat Rajchatan, CC BY-SA 4.0); ripe-cherry red from ref 03 (coffee cherries, public domain).
- **Result:** SHIPPABLE; `print_check` PASS on both PDFs, the front TIFF and the tote films; the back TIFF WARNs on
  100K overprint type, explained in the report; image gate 0 FAIL. Crit round 3 scored 4 or 5 on every line.

### SAOFON · เสาฝน, landing page for a DIY rain post

<img src="docs/showcase/slabcast/hero.jpg" width="800" alt="SAOFON landing page: a technical drawing of a rain post built from blue PVC pipe, desktop and phone">

- **Medium:** responsive landing page, HTML and CSS, 360 to 1440 px, Thai and English. The product drawing is a
  procedural Blender model with Freestyle lines; its anchor points are exported to the HTML callouts.
- **Idea:** the landing page is the kit's drawing sheet. A season of sample rain and soil data ends in one green
  phrase, "ready to transplant".
- **Aesthetic:** atlas 13 (Technical spec sheet) for structure, atlas 10 (Rams industrial) for the one-accent rule.
- **Palette:** zinc paper from ref 76 (galvanised nuts, John Loo, CC BY 2.0); ink and pipe blue from ref 66
  (*PVC Pipe*, Pam_Broviak, CC BY-SA 2.0).
- **Result:** SHIPPABLE; image gate 0 FAIL on all four widths and the hero; crit round 2 scored 4 or 5 on every
  line. That round caught a stray rule on every parts-list row (a CSS class collision) and a soft hero that the
  upscale check had failed at 2.2x. Live page source: [`site/index.html`](docs/showcase/slabcast/site/index.html).

### SOUR SOI, a 14-second reel for a tamarind soda

<a href="docs/showcase/tidewell/reel.mp4"><img src="docs/showcase/tidewell/hero.jpg" width="800" alt="SOUR SOI reel still: a cut-paper tamarind pod opening on a rose field, the can inside"></a>

[Watch the reel (MP4, 14 s, 1080 × 1920, sound on)](docs/showcase/tidewell/reel.mp4)

- **Medium:** vertical reel, Blender 5.2 EEVEE (procedural pod, leaves and can, the HTML label UV-wrapped), type
  frames rendered in Playwright, CC0 Freesound music and effects mixed in numpy and ffmpeg.
- **Idea:** a stubborn cut-paper tamarind pod won't open, bursts on the drop, and the can is the seed inside.
- **Aesthetic:** atlas 46, Paper-cut and collage, on a Thai-market surface.
- **Palette:** rose field from ref 25 (Polish *wycinanki* paper cuts, 1924, public domain); pod cinnamon and pulp
  brown from ref 09 (*Tamarind fruits*, Ivar Leidus, CC BY-SA 4.0); can maroon and sugar from ref 44 (tamarind
  candies, debbietingzon, CC BY 2.0).
- **Result:** SHIPPABLE; `video_qa --target reels` PASS: 1080 × 1920, 30 fps, -14.0 LUFS, true peak -2.7 dBTP,
  no borders, no black first frame, no freezes. Crit round 2 scored 4 on every line. Build steps are in
  [`README.md`](docs/showcase/tidewell/README.md) in that folder.

## How it works

The agent opens a job folder and works through a fixed loop. `studio.py status` reads the folder and refuses to
call the job SHIPPABLE until every step has really happened, in order, with a QA report newer than the files.

```
brief -> real refs -> board -> directions -> make -> QA gates -> crit -> provenance -> status
```

```bash
# 1. Job folder with BRIEF.md, refs/refs.json, DIRECTIONS.md, make/, out/, qa/, CRIT.md, provenance.json
uv run scripts/studio.py init jobs/night-poster --size M --brand "Night Shift"

# 2. Real, licensed references (licence, creator and landing page saved with each image)
uv run scripts/studio.py refs --query "night market lantern" --source met,aic,cma --licence cc0 --out jobs/night-poster/refs
# Look-only inspiration from where designers actually look
uv run scripts/studio.py inspo pull --query "night market poster" --site dribbble,arena,cosmos --out jobs/night-poster/refs

# 3. Board: every ref needs a group ("Steal: light", "Avoid: ...") and a lesson in refs.json before it counts
uv run scripts/studio.py board jobs/night-poster/refs --out jobs/night-poster

# 4. Directions: palette sampled from a Steal ref, licence-clean type
uv run scripts/studio.py palette --image jobs/night-poster/refs/04_met_lantern.jpg --out jobs/night-poster/make/colour
uv run scripts/studio.py fonts suggest list
uv run scripts/studio.py fonts get "Kanit" --dest jobs/night-poster/make/fonts

# 5. Make it (HTML/CSS, Blender, generators for plates), then gate everything in out/
uv run scripts/studio.py qa jobs/night-poster/out --out jobs/night-poster/qa --display 1080x1350

# 6. Look at it: contact sheets of images or video frames, then append a scored round to CRIT.md
uv run scripts/studio.py sheet --help

# 7. The checker: names the next missing step, exit 1 until shippable
uv run scripts/studio.py status jobs/night-poster
```

What `status` checks, per step:

| Step | Passes when |
|---|---|
| brief | `BRIEF.md` has no `<<fill: ...>>` markers left |
| refs | enough real refs, each with a lesson (15+ from 3+ source families for an M job, plus an Avoid group); look-only refs count up to a third of the minimum and never as a family; synthetic refs never count |
| board | `board.png` exists |
| directions | 1 filled direction for S, 2 for M, 3 plus a competitor teardown for L |
| make | deliverables in `out/` |
| QA gate | no FAIL in the reports, and the reports are newer than the files they checked |
| crit | at least two rounds on M and L, every line 4 or more, a "Beat-the-ref" line in every round |
| provenance | `provenance.json` ledgers have entries when there are files in `make/` (WARN if empty); `qa --sold` is the hard check |

Here is the HOTLINE status after the last refs went in:

```
PASS  1 brief       filled
PASS  3 refs        23 real (licensed), 10 look-only (5 counted), 4 families, 0 synthetic (not counted)
PASS  4 board       board.png
PASS  6 directions  2 directions
PASS  7 make        4 deliverables in out/
PASS  8 QA gate     no FAIL (image, type)
PASS  9 crit        2 rounds, min 4
PASS  prov          18 provenance entries in 3 ledger(s)
SHIPPABLE: all loop steps pass. Present it (SKILL.md step 10).
```

One step earlier it said `FAIL 3 refs: 2/3 source families`. Everything came from Openverse and Wikimedia Commons,
so the agent went to The Met and the Cleveland Museum of Art and came back with a Hiroshige print of Osaka night
stalls (each stall's name is written on its own lantern) and a La Tour painting lit by one lantern in a warm
brown-black room. Both lessons went into the board.

<img src="docs/showcase/hotline/board.jpg" width="560" alt="HOTLINE public reference board: night-market photos and museum images, each with a lesson">

## Where it looks for references

**Licensed sources, through `scripts/ref_search.py`** (also `studio.py refs`). All keyless.

| Source | What you get | Licence handling |
|---|---|---|
| Openverse | CC photos and illustrations, mostly Flickr and museums | per image; `--licence cc0`, `by` or `any` |
| Wikimedia Commons | photos, scans, signage, print ephemera | per file, often CC BY-SA |
| The Met | open-access collection | CC0 objects only, unless `--licence any` |
| Art Institute of Chicago | IIIF images | public domain only |
| Cleveland Museum of Art | open-access collection | CC0 filter |
| Smithsonian | open-access media | CC0; uses the public `DEMO_KEY` (about 30 requests an hour per IP) unless you set your own key |
| Poly Haven | texture, HDRI and model thumbnails as material refs | CC0 |
| iTunes / App Store | every screenshot of a shipped app | look-only: copyrighted, used for "Avoid" groups and teardowns |

```bash
uv run scripts/ref_search.py --list
uv run scripts/ref_search.py --query "risograph poster" --source openverse,commons --limit 6 --out jobs/x/refs
```

**Look-only inspiration, through `studio.py inspo pull`.** A logged-out headless Chromium opens one public search
page per site, scrolls twice and keeps the largest result images with a link to the shot or project. Hard cap of 20
per site, no accounts, no cookies.

| Site | Logged-out result |
|---|---|
| Dribbble, Are.na, Cosmos, Fonts In Use | linked results |
| Behance | answers 403 but still renders gallery results |
| Pinterest | renders gated pins with no `/pin/` links, so it usually returns 0 and the script says so |
| Savee, Mobbin, Awwwards | login wall or 403; `studio.py inspo links --query "..."` prints the search URLs so you can open them in your own browser |

Look-only means look-only. These refs are saved as `kind: "look-only"`, they can teach a lesson but never supply
pixels, `board --public` leaves them off anything you publish, and `status` counts them separately. If a site
serves a login wall or a captcha, the script reports it and moves on; it never tries to get around a block.

**Synthetic refs.** When a board is thin, `studio.py gen ... --synthetic-ref jobs/x/refs` makes style frames and
material studies through one router: Nano Banana (Gemini API or the `agy` CLI), NVIDIA FLUX, Hugging Face Spaces,
local mflux, OpenAI or fal. Paid routes are dry runs unless you pass `--yes-spend`, and every file gets a
provenance entry. Synthetic refs are labelled and never count toward the minimum.

**3D and free assets.** `studio.py assets` downloads from Poly Haven and ambientCG with a licence manifest and
sha256 per file. `studio.py meshy` talks to Meshy's text- and image-to-3D API (dry run by default; community
models come in through your own browser). `studio.py render` runs headless Blender look-dev: AgX, HDRI or
three-point light, shadow catcher, turntables and a clay pass.

## The anti-slop gates

Gates are scripts, so they flag the same thing every time. They are heuristics: a WARN asks for a look, a FAIL blocks
the job until it is fixed or explained in the crit.

| Gate | Catches |
|---|---|
| `qa_gate.py` house-default | 35%+ of the frame in a warm oatmeal or parchment field, with any clay accent noted: the "tasteful AI" look from SAMCHAN v1 |
| `qa_gate.py` upscale | soft, upscaled images, from the drop-off in the FFT power spectrum (FAIL at 1.3x; only a WARN on UI and flat graphics, where the test is unreliable) |
| `qa_gate.py` slop signals | violet and blue gradient fields, glow orbs, plastic surfaces with no grain, banding, dead-centre symmetric subjects, the three-equal-cards row, pure-white fields, JPEG blocks, sharpening halos, and fake lettering in generated art (FAIL with `--generated`) |
| `qa_gate.py --tokens` | dominant colours more than 18 ΔE2000 from every brand token |
| `qa_gate.py --sold` | anything sold whose sha256 is missing from `provenance.json` |
| `fonts.py audit` | AI-default faces (Inter, Poppins, Montserrat and friends) as the chosen face, fonts whose licence it can't vouch for, Fontshare faces that can't be redistributed |
| `palette.py` | text pairs under WCAG 4.5:1, and seeds in the AI-default violet range (OKLCH hue 265-305 with chroma 0.15+) |
| `brand_check.py` | contrast per token pair, signature colours that clash with sibling brands, retired hex values or font names still in the files |
| `logo_check.py` | marks that turn to mush at 16 px, strokes and gaps that close up at 32 px, marks that need colour to read, poor contrast on a busy photo |
| `print_check.py` | low ppi at the printed size, missing bleed, total ink over the limit, out-of-gamut colour, lines too thin for the process (embroidery, screen, riso and others) |
| `video_qa.py` | wrong size or aspect for the platform, under 30 fps, missing audio, loudness off target, true peak over -1 dBTP, letterbox bars, a black first frame, freezes, too many words on frame 0 |

`studio.py qa` routes each file to the right gate: images to `qa_gate`, video to `video_qa`, code and SVG to the
font audit, print PDFs and TIFFs to `print_check` when the job has a print size.

## What's inside

- `SKILL.md`: the loop, job sizing, routes by medium, and hard limits the agent follows.
- `references/`: 20 files of craft rules, including a 48-entry aesthetics atlas (each with origins, signature
  moves, palettes, licence-clean fonts, its slop version and where to find real refs), brand, UI, type, motion,
  sound, 3D, print and the crit bar.
- `scripts/`: every tool above. `studio.py` is the front door; each script declares its own dependencies, so
  `uv run` needs no setup.
- `docs/showcase/`: the six jobs above with their full paper trail.

## Install

```bash
git clone https://github.com/jedbrnth-eng/no-slop-studio
cd no-slop-studio
./install.sh      # symlinks into ~/.claude/skills and ~/.hermes/skills/creative when those exist
cp house/HOUSE.example.md house/HOUSE.md    # your private house file (git-ignored), or set NO_SLOP_HOUSE
uv run scripts/studio.py doctor             # what this machine can do: keys present, Blender, ffmpeg, routes
```

- **Tools:** install [uv](https://docs.astral.sh/uv/) and every script runs with `uv run scripts/<name>.py`.
  Without uv, Python 3.9+ with Pillow and numpy covers the core. Playwright, Blender, ffmpeg and tesseract turn on
  more tools when present.
- **Claude.ai:** `git archive --format=zip --prefix=no-slop-studio/ -o no-slop-studio.zip HEAD` builds a clean zip
  without your house file; upload it under Settings → Capabilities → Skills if your plan has skills.
- **Any other agent:** point it at `SKILL.md`.

Then brief it like a studio: "Poster for my rave night, 4:5, Bangkok, no neon slop." The agent sizes the job first.
A bug fix gets no moodboard; a rebrand gets the whole loop.

## Limits

- The crit scores are the agent's own, scored on pixels it loaded. SAMCHAN v1 shows how that fails. In that job
  the owner's review and a reviewer from a second model family (Gemini through `agy`) were logged as crit rounds
  too, and the outside reviewer scored the poster lower than the agent did.
- Gates catch measurable habits, not taste. A clean QA report on a dull idea is still a dull idea.
- Museum and Commons search is keyword search over catalogue text. Expect to throw most results away.
- Logged-out inspiration sites change without notice. The site table above was checked live in December 2026.
- Thai copy written by the agent needs a native reader before it goes public.

## Tests

```bash
uv run --with pytest --with pillow --with numpy --with pypdf --with cairosvg --with playwright==1.65.3 \
  python -m pytest tests -q
```

211 tests, all offline. Tests that need ffmpeg, tesseract or Playwright skip themselves when those are missing.

## Credits

The craft references distil ideas from many open skills and resources, credited at the bottom of each file,
including Anthropic's `frontend-design`, pbakaus/impeccable, Nutlope/hallmark, tasteskill, ui-ux-pro-max,
dominikmartn/hue, Meshy's official MCP server and skill (MIT), Poly Haven, ambientCG, and the open-access programs of
The Met, the Art Institute of Chicago and the Cleveland Museum of Art. The text is rewritten, not copied.

## Licence

MIT, see `LICENSE`. Showcase images, fonts and reference photos keep their own licences; each showcase folder has a
`CREDITS.md`.
