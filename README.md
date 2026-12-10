# No-Slop Studio

An agent skill that makes your AI work like a full human design studio: strategist, researcher, art directors, designers, prompt artist, production and a QA desk. Real references, named directions, critique, and scripted quality gates, so nothing ships looking AI-made.

Works with Claude (Claude.ai, Claude Code), Hermes Agent, and any agent that reads `SKILL.md` skills.

## What it does

- **Briefs like a strategist.** Turns "make it insane" or "less AI" into a creative brief with measurable acceptance.
- **Researches like a studio.** Real references from 3+ source families, scored, credited and licence-checked. Covers access tricks for Dribbble, Behance, Pinterest and the App Store.
- **Boards before building.** A **Steal** group (a named lesson per ref) and a **Median / avoid** group (what every template and model produces).
- **Directions, not rerolls.** 2-3 named concepts, each tied to its refs, with tokens, type and a "beats the best ref because..." line.
- **Prompts like a photographer.** Shot-list prompts for image, video and 3D models, deliberate variants, and provenance for anything sold.
- **Gates with scripts, not vibes.** `qa_gate.py` catches upscaled images, low resolution, AI-default violet and neon, off-brand palettes, generated lettering and missing provenance. `brand_check.py` runs WCAG contrast, CIEDE2000 clash checks and retired-token greps.
- **Scales like an agency.** Department split, a COMMON brief and cross-family review for jobs that would need a 20-person team.
- **Remembers your brands.** A private house file plus brand books, with live tokens as the source of truth, so stale notes never resurrect a look you killed.

## Install

```bash
git clone https://github.com/jedbrnth-eng/no-slop-studio
cd no-slop-studio
./install.sh            # Claude Code (~/.claude/skills) and Hermes (~/.hermes/skills) if present
```

- **Claude.ai:** zip the folder and upload it in Settings → Capabilities → Skills, if your plan allows it.
- **Other agents:** point them at `SKILL.md`.

Then make your house file:

```bash
cp house/HOUSE.example.md house/HOUSE.md   # private, git-ignored
```

## Use

Just ask for design work: "rebrand this app", "make a reel cover for this clip", "/better prompt a poster for my rave brand". Or call it by name: "use no-slop-studio".

## Scripts

Python 3.9+, Pillow and numpy. `refmatch.py` also needs Playwright. `tesseract` is optional (for text detection).

```bash
python3 scripts/qa_gate.py out/ --display 1080x1350 --tokens brand/tokens.json
python3 scripts/brand_check.py contrast --tokens brand/tokens.json
python3 scripts/brand_check.py clash appA=#e4572e appB=#2e86e4
python3 scripts/make_board.py refs --title "Launch board" --cols 3
```

## Structure

```
SKILL.md            the studio loop (start here)
references/         brand memory, reference hunt, boards, prompt craft,
                    disciplines, anti-slop, critique, studio scale
scripts/            qa_gate, brand_check, make_board, refmatch
templates/          brief, brand book, refs.json
house/              HOUSE.example.md (your HOUSE.md stays private)
```

## Licence

MIT. See `LICENSE`.
