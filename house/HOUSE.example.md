# House file (example)

Copy this to `house/HOUSE.md`, or point the `NO_SLOP_HOUSE` env var at your copy, then fill it in. The studio reads it before every job. Keep your real one private: `house/HOUSE.md` is in `.gitignore`.

## Owner
- Name or handle:
- What you make (products, channels, clients):
- Culture and references that are yours (music, places, scenes, eras):

## Brands
One line per brand: name · signature hex · fonts · motif · where the source of truth lives (live repo path, token file, brand book).
- Personal brand: ... · source: <repo>/<tokens file>
- Product A: ... · source: <path>

## Retired (never use, grep before every job)
- `#hex` / font / motif, plus the date and your words

## Taken colours (signature colours already in use)
- `#hex` Brand A, ...

## Taste log (append newest last: date · the work · exact words · reason)
-

## Tools and routes
(Run `uv run scripts/studio.py doctor` and paste the routes summary here; rerun when you add a key or tool.)
- image_generator: <your preferred image generator for final brand imagery, e.g. agy (Nano Banana via a Google AI subscription), gemini, openai, nvidia; a job's job.json can override it>
- Image models you have, their quotas and costs (list every route, including a subscription app you drive by hand):
- Local libraries to use before downloading anything (fonts with licence files, SFX, music, 3D asset inbox):
- 3D: Meshy plan and credit budget, whether the Meshy MCP server is wired, Blender version:
- Spend ceiling per job without asking:
- Video / 3D tools:
- Browser for logged-in sites:
- Where boards, refs and deliverables are saved:

## Gates
- Needs your yes: paid credits beyond <amount>, publishing, posting, deleting, anything sold
