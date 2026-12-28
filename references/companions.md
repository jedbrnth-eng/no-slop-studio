# Companions: skills, plugins and MCP servers that make the studio stronger

No-Slop Studio works on its own. Everything here is optional. When a companion is installed, load it at the step
named and let it do the specialist work; the studio loop (brief, refs, board, directions, gate, crit) still runs
around it. When it isn't installed, use the fallback. `scripts/studio.py doctor` reads the backticked names in the
second column of the table below, reports which of them it found, and checks for the MCP servers named further
down. This file is the single list: edit it here and doctor follows.

Rule of thumb: the studio decides WHAT and WHY (idea, refs, direction, bar). Companions are departments that do
the HOW faster. Never let a companion's defaults (its starter fonts, its demo palette) skip the studio's brief:
starter kits are the median by definition.

## By loop step

| Step | Companion (if installed) | What it adds | Fallback |
|---|---|---|---|
| Brief | `better-prompt`, `human-writing` or `humanizer` | turning a vague ask into a tight brief; copy that reads human | `references/prompt-craft.md` §1 |
| Brand read | `hue` (turns a brand into its own design-language skill), `extract-design-md` / `design-md` (tokens out of a codebase into DESIGN.md) | a reusable brand skill or DESIGN.md per product | `references/brand-memory.md` live-token recipe |
| Hunt | a real logged-in browser tool (the user's own browser, read-only), `reference-hunt` | Pinterest/Behance/Savee/Mobbin through the user's session | `scripts/ref_search.py` (open APIs) + `references/reference-hunt.md` access tricks |
| Board | none needed | | `scripts/make_board.py` |
| Directions | `frontend-design`, `design-taste-frontend` (variance/motion/density dials) | a committed UI direction | `references/aesthetics-atlas.md` + `references/ui-craft.md` dials |
| Make: UI and web | `impeccable` (craft/critique/polish commands), `hallmark` (themes + quality checks), `ui-ux-pro-max` (palette/pairing search), `interface-design` (dashboards), `shadcn` (component work in shadcn projects), `better-typography`, `popular-web-designs` (real design systems as HTML) | specialist craft passes | `references/ui-craft.md`, `references/type-library.md` |
| Make: signature moment | MengTo/Skills (310 build recipes for scroll, ink, glass, weather and 3D scenes) | how to build the one effect the direction asks for | `scripts/techniques.py find`, built in |
| Make: images | `nvidia-image-gen` (free FLUX key), a Gemini key for Nano Banana, `photo-edit-renders` (restyle a real photo keeping geometry), `personal-brand-character-art` (character kits) | generation routes | `scripts/gen_image.py`, `references/generators.md` |
| Make: video and reels | `social-reel-production` (a video hub: reach playbook, routes, captions, delivery), `huashu-motion` (HTML+GSAP rendered frame by frame), `rossark-motion-skill`, `colab-video-factory` (free AI video), `claude-animated-shorts` / `cartoon-3d-short` (3D story shorts), HyperFrames / Remotion skills | the production line | `references/motion-and-reels.md` + ffmpeg |
| Make: sound | `real-sound` (SFX beds and mix), `earshot` (listen and judge audio), a local SFX library named in the house file | the half of video people feel | `references/sound.md` |
| Make: 3D | Meshy MCP server (see below), `game-asset-sourcing` (community harvest scripts, licence manifests), `blender-core` / `blender-workflow-recipes` / `blender-asset-qa`, a Blender MCP server, `archviz-walkthrough` | generation, free community models, Blender control | `scripts/assets.py`, `scripts/meshy.py`, `scripts/blender_render.py`, `references/3d-pipeline.md` |
| Make: infographics and decks | `baoyu-infographic`, `claude-design`, `pptx` or `powerpoint` | layouts for data and slides | `references/disciplines.md` |
| Make: pixel and game art | `pixelfx`, `godot-game-development` | sprites, effects | `references/aesthetics-atlas.md` (pixel entry) |
| QA | `dogfood` (exploratory web QA), `impeccable` audit, `hallmark` checks, a reviewer from a different model family | a second set of eyes | `scripts/qa_gate.py`, `video_qa.py`, `brand_check.py`, `refmatch.py`, `references/critique.md` |
| Learn | the house file's taste log; an Obsidian or notes vault if the house file points at one | memory across sessions | `house/HOUSE.md` |

## Where to get them

"Local skill, optional" means there is no public release to point at: skip it and use the fallback column above.
The public repos below were checked to exist on 2026-12-11; read each one's licence before vendoring anything.

| Companion | Where |
|---|---|
| impeccable | github.com/pbakaus/impeccable |
| MengTo/Skills | github.com/MengTo/Skills (MIT; index pinned in `templates/techniques.json`) |
| hallmark | github.com/Nutlope/hallmark |
| interface-design | github.com/Dammyjay93/interface-design |
| ui-ux-pro-max | github.com/nextlevelbuilder/ui-ux-pro-max-skill |
| design-taste-frontend | github.com/Leonxlnx/taste-skill |
| frontend-design, pptx | github.com/anthropics/skills |
| shadcn | github.com/shadcn-ui/ui (skills/shadcn) |
| hue | github.com/dominikmartn/hue |
| extract-design-md, design-md | github.com/google-labs-code/stitch-skills |
| humanizer | github.com/blader/humanizer |
| popular-web-designs, claude-design, dogfood | github.com/NousResearch/hermes-agent (skills/) |
| baoyu-infographic | github.com/JimLiu/baoyu-skills |
| huashu-motion | github.com/alchaincyf/huashu-motion |
| claude-animated-shorts | github.com/mromidev/claude-animated-shorts |
| blender-core, blender-workflow-recipes, blender-asset-qa | github.com/EL4CTEO/blender-skills |
| pixelfx | github.com/patch-gg/pixelfx |
| HyperFrames, Remotion | github.com/heygen-com/hyperframes, github.com/remotion-dev/skills |
| better-prompt, human-writing, reference-hunt, better-typography, nvidia-image-gen, photo-edit-renders, personal-brand-character-art, social-reel-production, rossark-motion-skill, colab-video-factory, cartoon-3d-short, real-sound, earshot, game-asset-sourcing, archviz-walkthrough, powerpoint, godot-game-development | local skill, optional |

## MCP servers worth wiring (any MCP client)

- **Meshy** (`@meshy-ai/meshy-mcp-server`, github.com/meshy-dev/meshy-mcp-server, needs `MESHY_API_KEY`):
  text/image/multi-image to 3D, retexture, remesh, rig, animate, print prep. `scripts/meshy.py` covers only
  text-to-3D, image-to-3D, status, download and balance, so the other operations need this server or the REST API
  called directly. Every call spends credits, so the studio's spend rule applies: size the job, state the
  estimate, get the owner's yes. Hermes ships it as the official `meshy` plugin
  (github.com/NousResearch/hermes-official-plugins), which bundles a `meshy-3d` skill (scenario playbooks,
  polycount table, format picker, delivery rules) and an approval prompt per paid call. When that skill is
  loaded, follow it for the Meshy calls themselves and keep this studio's loop around them.
- **Blender** (a Blender MCP add-on/server, e.g. github.com/ahujasid/mcp-for-blender): live scene control for
  look-dev when a headless script is too blind. Headless `blender -b` with `scripts/blender_render.py` covers
  renders without one.
- **Browser automation** (github.com/microsoft/playwright-mcp or github.com/ChromeDevTools/chrome-devtools-mcp):
  screenshots at 360, 390, 768 and 1440 px wide, live-site token reads, refmatch loops. Logged-in inspo sites only
  through the user's own browser, look-only.
- **Figma** (Figma's official MCP server, when the user works in Figma): read real frames, variables and
  components as the source of truth instead of guessing from screenshots.

## Picking between overlapping companions

- UI: `frontend-design` picks the idea, `design-taste-frontend` sets the dials, `impeccable` polishes and critiques,
  `hallmark` runs the checklist. Don't run three critique skills on one screen; pick one plus the studio crit.
- Video: start at `social-reel-production` for anything with a feed in mind; it routes to the motion skills.
- 3D: free community model first, generation second, modelling third (`references/3d-pipeline.md`).

## When a companion disagrees with the studio

The owner's house file and taste log win, then the brand's live tokens, then this skill, then the companion. A
companion's ban list is advice; the studio's QA gate and crit are the bar.
