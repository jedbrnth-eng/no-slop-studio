# No-Slop Studio

**An agent skill that turns your AI into a full design studio.** It researches real references, commits to a named
idea, sets real type, builds in 3D, renders, and then checks its own work with scripts before showing you anything.

Works with Claude Code, Claude.ai, Hermes Agent, Codex and any agent that reads `SKILL.md` skills.

![SAMCHAN launch poster, made end to end by an agent running this skill](docs/showcase/samchan/poster.jpg)

<sub>A fictional brand, start to finish in one session: open-licence refs pulled from museum and Commons APIs, a
material study made with Nano Banana, a procedural Blender model, a Cycles render, Thai and Latin type set in a real
layout engine, two crit rounds, and a QA gate. The brief, directions, crit log, refs, provenance, QA report, Blender
script and the poster's HTML (with its OFL fonts) are in [`docs/showcase/samchan`](docs/showcase/samchan).</sub>

## Why this exists

Ask any model for a poster and you get the median: a violet gradient, a glowing orb, Inter in one weight, fake
lettering melted into the image. The model can do better. What's missing is process: nobody looked at a reference,
nobody picked an idea, and nobody checked the result.

Human studios solve this with process: research, a board, named directions, crits, a production checklist. This
skill gives the agent that whole process, the craft knowledge each step needs, and the tools to do it for real.

## What one job looks like

![Process: clay form, first render, a synthetic material study, the corrected render, the final poster](docs/showcase/samchan/process.jpg)

<sub>Left to right: clay pass to check form, first lit render (crit: the rim green reads mint and the round chrome
handle is wrong), a material study generated from a real ref, the corrected render (flat bent strap, enamel green),
the poster.</sub>

1. **Brief.** "Make it pop" becomes a brief with checks you can measure.
2. **Brand read.** Live tokens from what actually shipped, plus a private house file of your brands, taste log and
   retired looks.
3. **Hunt.** Real refs from 3+ source families. `ref_search.py` pulls open-licence images (The Met, Art Institute of
   Chicago, Cleveland Museum of Art, Smithsonian, Wikimedia Commons, Openverse, App Store screenshots) with the
   licence attached.
4. **Board.** A Steal group, each ref with a named lesson, and an Avoid group showing what everyone else does
   ([the SAMCHAN board](docs/showcase/samchan/board.jpg)).
5. **Directions.** Two or three named ideas from a 48-entry aesthetics atlas, each with tokens, licence-clean fonts
   and a line on why it beats the best ref.
6. **Make.** The right route for the medium: code for UI, typeset posters, Blender for 3D, code-rendered motion for
   reels, generators for plates and studies.
7. **Gate and crit.** Scripts catch upscaling, AI-violet, glow, plastic smoothness, banding, fake lettering, bad
   contrast, loudness and print problems. A crit scored on pixels the agent actually viewed has to reach 4/5 on
   every line.
8. **Ship.** `studio.py status` has to say SHIPPABLE first. It checks that every step really happened and that the
   QA report is newer than the files.

## What's inside

**Craft knowledge** (`references/`, 20 files, about 3,600 dense lines of working rules):

| File | What it teaches |
|---|---|
| `aesthetics-atlas.md` | 48 named visual languages (Swiss, risograph, rave flyer, Southern rap mixtape, Y2K chrome, Thai street signage, Vegas casino print...) with origins, signature moves, palettes, licence-clean fonts, the slop version and where to find real refs |
| `brand-craft.md` | building a brand from nothing: positioning, naming checks, the real-world object, logo construction, colour and type systems, a full worked example |
| `ui-craft.md`, `type-library.md` | UI and web craft (grids, OKLCH colour, states, motion, density dials), slop fonts and licence-clean alternatives, 15+ pairings |
| `motion-and-reels.md`, `sound.md` | hooks and send triggers, platform specs and safe zones, motion grammar with easing values, captions, loudness targets |
| `generators.md`, `synthetic-refs.md` | which image, video and 3D model to use for what, consistency tricks, and how to make your own references without letting them replace real ones |
| `3d-pipeline.md`, `free-assets.md` | the asset ladder (Poly Haven, ambientCG, Meshy community, then Meshy generation, then Blender), look-dev, turntables, licence manifests |
| `print-and-merch.md` | print processes, CMYK and spot colour, bleed, dielines, apparel placement, mockups that don't look like templates |
| `anti-slop.md`, `critique.md` | what slop looks like in every medium and the fix; the 10-line crit bar |

**Tools** (`scripts/`). One front door, `studio.py`, runs everything. Each script declares its own dependencies,
so `uv run` works with zero setup:

| Command | Does |
|---|---|
| `studio.py doctor` | shows what this machine can do: keys present (never their values), Blender, ffmpeg, companion skills, MCP servers, and the routes that follow |
| `studio.py init` / `status` | makes a job folder, then checks the loop: brief filled, refs counted, board built, gate fresh, crit 4+ |
| `refs` | open-licence reference search and download, with credits |
| `board` | inspo board (HTML, PNG and palette) from your refs |
| `gen` | one CLI for image generation (Gemini / Nano Banana by API key or the `agy` CLI, NVIDIA FLUX, Hugging Face, OpenAI, fal), with provenance written every time and paid routes gated behind `--yes-spend` |
| `fonts`, `type` | slop-font audit, licence-clean suggestions, OFL downloads; real typesetting over images in a headless browser |
| `palette`, `logo`, `vector` | OKLCH palettes with WCAG and APCA tables and token files; logo stress test at 16 px, one colour, reversed; raster-to-SVG starting vectors |
| `assets`, `meshy`, `render` | Poly Haven and ambientCG downloads with licence manifests; Meshy text/image-to-3D (dry run unless approved); headless Blender look-dev with AgX, HDRI or 3-point light, shadow catcher, turntables and a clay mode |
| `sheet`, `qa`, `brand`, `match` | contact sheets of images and video frames; QA gates for images, video and code; contrast, clash and retired-token checks; likeness against a reference |
| `print`, `mockup` | print preflight (ppi at size, bleed, gamut, thin lines for embroidery); a flat design warped onto a product photo with the folds showing through |

**Companions.** If you have other good skills installed (impeccable, hallmark, Meshy's official plugin, Blender
skills, a reel production skill), `references/companions.md` says which to load at each step. Everything still
works without them.

## Install

```bash
git clone https://github.com/jedbrnth-eng/no-slop-studio
cd no-slop-studio
./install.sh      # symlinks it into ~/.claude/skills and ~/.hermes/skills/creative (and ~/.hermes/team-skills) when they exist
```

- **Claude.ai:** build a clean zip with `git archive --format=zip --prefix=no-slop-studio/ -o no-slop-studio.zip HEAD`
  (it leaves out your private house file) and upload it under Settings → Capabilities → Skills, if your plan has skills.
- **Any other agent:** point it at `SKILL.md`.
- **Tools:** install [uv](https://docs.astral.sh/uv/) and every script runs with `uv run scripts/<name>.py`.
  Without uv, Python 3.9+ with Pillow and numpy covers the core. Playwright, Blender, ffmpeg and tesseract switch on
  more tools when present. `uv run scripts/studio.py doctor` shows what you have.

Then make your private house file:

```bash
cp house/HOUSE.example.md house/HOUSE.md    # git-ignored; or set NO_SLOP_HOUSE=/path/to/your/file
```

## Use it

Ask for design work the way you'd brief a studio:

- "Rebrand my app. Here's the repo."
- "Poster for my rave night, 4:5, Bangkok, no neon slop."
- "Make a 3D hero of this product for the launch post."
- "Reel cover and captions for this clip."
- "Rewrite this prompt so it doesn't come out as slop: a risograph poster for a coffee roaster."

The agent sizes the job first. A bug fix gets no moodboard; a rebrand gets the full studio.

## Ground rules the skill enforces

- Real references first. Generated "references" are labelled synthetic and never count toward the minimum.
- Words are set in a real layout engine, never baked into a generated image.
- Licences matter: copy pixels, fonts or code only under CC0, CC BY, OFL, MIT or Apache. NC, ND and "editorial"
  material is for inspiration only. No third-party logos in anything sold.
- Nothing that costs money runs without your yes. Paid generation scripts are dry runs by default.
- Anything sold (merch, print, app stores) carries provenance: model, prompt, inputs and a hash of the raw output.
- Logged-in sites only through your own browser, look-only. No account scraping, no session tokens.

## Tests

```bash
uv run --with pytest --with pillow --with numpy --with pypdf --with cairosvg python -m pytest tests -q
```

177 tests, all offline. Tests that need ffmpeg, tesseract or Playwright skip themselves when those are missing.

## Credits

The craft references distil ideas from many open skills and resources, credited at the bottom of each file. They
include Anthropic's `frontend-design`, pbakaus/impeccable, Nutlope/hallmark, tasteskill, ui-ux-pro-max,
dominikmartn/hue, Meshy's official MCP server and skill (MIT), Poly Haven, ambientCG, and the open-access programs
of The Met, the Art Institute of Chicago and the Cleveland Museum of Art. The text is rewritten, not copied.

## Licence

MIT. See `LICENSE`. Showcase reference images keep their own licences; see
[`docs/showcase/samchan/CREDITS.md`](docs/showcase/samchan/CREDITS.md).
