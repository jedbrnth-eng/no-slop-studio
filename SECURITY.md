# Security

No-Slop Studio is an agent skill: Markdown instructions plus Python scripts that an AI coding agent (Claude Code,
Hermes, Codex and others) runs on your machine. This page says what those scripts touch, how keys are handled, and
the risks that stay after hardening.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting on this repository: **Security tab → Report a vulnerability**.
Please do not open a public issue for a security problem. Include the script, the command you ran, and what
happened. You will get a reply in the advisory thread.

## Secrets

- Keys come from **environment variables only**: `NVIDIA_API_KEY`, `HF_TOKEN`, `GEMINI_API_KEY` /
  `GOOGLE_API_KEY`, `OPENAI_API_KEY`, `FAL_KEY`, `MESHY_API_KEY`, `PINTEREST_TOKEN`, `SI_API_KEY` /
  `DATA_GOV_API_KEY`. Export them in your shell. Never paste them into chat with an agent.
- No script reads another tool's `.env` or credential file to find a key. The one explicit exception is
  `logo_lab.py --env-file <path>`: you name the file, and only the known provider key names above are read from it.
- Keys are sent only in request headers to the provider that issued them, never in a URL query string, and never
  to a different host (a Hugging Face Space cannot redirect your `HF_TOKEN` to another domain).
- Keys are never printed, logged, or written to `provenance.json`, `CRIT.md` or any report. Dry runs show
  `<redacted>`. Error messages are passed through a redactor that masks bearer tokens, `key=`/`token=` query
  parameters and known key prefixes.
- `doctor.py` reports which key **names** are set, never values.

## Config files the scripts read (and why)

| Script | File | What it reads | Opt out |
|---|---|---|---|
| `doctor.py` | `~/.claude.json`, `~/.hermes/config.yaml`, `~/.hermes/plugins/`, `./.mcp.json` | MCP server **names** only (dict keys), to tell you which design tools are wired up. Commands, env blocks and tokens are not kept or printed. | `NSS_NO_CONFIG_SCAN=1` |
| `music.py sources` | `~/.claude.json`, `~/.hermes/config.yaml`, `~/.codex/config.toml` | Whether an MCP entry points at the Edits app on `127.0.0.1:19501`. JSON: only `mcpServers` url/command/args. YAML/TOML: only lines naming that port. Returns yes/no; nothing is stored or printed. | `NSS_NO_CONFIG_SCAN=1`, or set `NSS_EDITS_MCP` |
| `gen_image.py` (agy route) | `~/.gemini/antigravity-cli/brain/<conversation>/` (or `AGY_BRAIN_DIR`) | Images produced by the agy run it just started, and that run's transcript tail for quota errors. | don't use the agy route |
| `inspo.py --profile <dir>` / `--cdp <url>` | the browser profile or session **you** point it at | your logged-in session, only when you pass the flag | don't pass the flag |

## Network

Every request has a timeout. Scripts that take URLs from scraped or API data accept `http(s)` only (never
`file://`, `ftp://`, `data:`, `javascript:` or `chrome://`), and response bodies have size caps (pages 15 MB,
images 40 MB, 3D/texture downloads 4 GB). Downloaded images are checked by magic bytes before they are saved;
HTML error pages and SVGs are never saved as references.

Hosts contacted, by purpose:

- **Image generation** (only when you pick that route): `ai.api.nvidia.com`, `generativelanguage.googleapis.com`,
  `api.openai.com`, `fal.run`, Hugging Face Spaces (`*.hf.space`), `api.meshy.ai`.
- **Open-licence references** (`ref_search.py`): Openverse, Wikimedia Commons, the Met, Art Institute of Chicago,
  Cleveland Museum of Art, Smithsonian (`api.si.edu`), Cooper Hewitt, V&A, Rijksmuseum, Wellcome Collection,
  Library of Congress, iTunes search.
- **Inspiration boards** (`inspo.py`, `slop_score.py bank add-behance`): the gallery sites listed in
  `scripts/data/inspo_sites.json` (Behance, Dribbble, Pinterest, Are.na, Savee and others), logged out unless you
  pass your own browser session. robots.txt is honoured on automatic routes, one request per second, stop on 429.
- **Assets and fonts**: `api.polyhaven.com`, `ambientcg.com`, `raw.githubusercontent.com/google/fonts`.
- **Competitor and music research**: `www.bing.com`, `www.startpage.com`, the competitor sites you name,
  YouTube (through `yt-dlp`), and the chart sources in `scripts/data/music_sources.json`.

Nothing is uploaded except the prompt and any reference images you pass to a generator you chose.

## Files written

Scripts write only under the output folder you pass (`--out`, the job folder, or `qa/`), plus caches under
`~/.cache/no-slop-studio` (or `NO_SLOP_CACHE`). File and folder names that come from remote data (titles, API
ids, zip members, glTF includes, font metadata) are sanitised to one path component and confined to the output
folder with a real-path check, so `../`, absolute paths and symlinks cannot escape it. Zip members that are
symlinks are skipped.

`install.sh` makes symlinks named `no-slop-studio` inside `~/.claude/skills`, `~/.hermes/skills/creative` and
`~/.hermes/team-skills`, only when those agent folders already exist. It never uses the network or sudo, refuses
to run as root, and never replaces a real file or folder.

## Subprocesses

All subprocess calls use argument lists, never a shell. Values that could start with `-` and come from scraped
data (URLs and search queries passed to `yt-dlp`) go after `--`, and `yt-dlp` runs with `--ignore-config`.

## The agy (Antigravity CLI) reviewer and generator: residual risk

`studio.py crit-external`, `abtest.py` and `gen_image.py --provider agy` run Google's Antigravity CLI headless
with `--dangerously-skip-permissions`, because there is nobody to click "allow". The agent then looks at
images and text that may come from the web (reference images, generated images, scraped captions). Text inside
an image can carry instructions (prompt injection).

What limits the damage:

- Every call adds `--sandbox` (agy's terminal restrictions).
- Every call runs with its working directory set to a fresh temporary folder holding only the files it needs
  (the images being judged, or the generation's reference images), never the job folder, `CRIT.md`, your repo or
  your home directory. The folder is deleted afterwards.
- stdin is closed and the run has a hard timeout; the whole process group is killed on timeout.
- Output files are accepted only if they are real raster images under the size cap; symlinks the agent creates
  in the folder are ignored.

What remains: `--sandbox` is agy's own mechanism and its exact limits are up to that tool; a successful injection
could still try network calls or read files the sandbox allows. If that matters to you, don't use the agy routes
(`studio.py crit-external --print-prompt` gives you a prompt to paste into a reviewer you control), or run the
skill inside a VM or container.

## HTML rendered locally

- `make_board.py` boards hold scraped titles, credits and captions: everything is HTML-escaped, links are
  `http(s)` only, and the page carries a Content-Security-Policy that blocks scripts and remote loads.
- `deck.py`, `text_contrast.py`, `typeset.py`, `refmatch.py` and `logo_check.py` render **your own** HTML/SVG
  in headless Chromium. Don't point them at untrusted HTML files.
- `competitors.py teardown` and `inspo.py` open public web pages in a fresh, logged-out headless Chromium
  (unless you pass your own session) and only `http(s)` URLs.

## Repository hygiene

- `.gitignore` covers `.env*`, key files, `jobs/`, scratch folders, caches, and local reference banks (which
  hold third-party images that must never be committed).
- `.gitleaks.toml` allowlists only three known test fakes; `gitleaks git .` and `gitleaks dir .` should both
  report no leaks.
- Test fixtures are saved public API/RSS responses, trimmed, with private users' names and handles replaced by
  placeholders.
