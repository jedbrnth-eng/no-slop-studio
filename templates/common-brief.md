# COMMON brief: <job>

Every worker reads this file before starting and re-reads it after any CONTINUE brief.

## Why
<the business reason, the audience, the one thing they should feel or do>

## Brand
- Source of truth read: <live token file / repo@sha / brand book path + date>
- Palette tokens: <hex + role>, pasted from the source above, not from memory
- Type: <families + licence + where the files are>
- Motifs and image treatment: <...>
- **Retired** (never use): <hex / font / motif + date>
- **Taken** (other brands' signature colours): <hex · brand>

## Direction (approved)
- Name and concept line: <...>
- Idea, tension and signature (`references/art-direction.md`): <...>
- Competitor gap we take (`references/competitor-teardown.md`): <...>
- Aesthetic + twist: <...>
- Board: <path to board.png> · key refs: <numbers and lessons>

## Rules
- The no-slop-studio skill: SKILL.md, `references/anti-slop.md`, the QA gate, hard limits.
- Style only through tokens/theme variables, so the identity worker's look reaches every surface.
- Words are set in a real layout engine, never baked into generated images.
- Every non-Latin string and every name goes to the native reader before it ships: <name/role per language> (`references/localisation.md`).
- Crit: anchored scores on viewed pixels; the external reviewer for the final round is <model family or person> (`references/critique.md`).
- Paid credits: budget <amount or "none">. Anything above needs the owner's yes.

## Departments and deliverables (no overlapping files)
| Worker | Owns (paths) | Delivers (file · size · format) |
|---|---|---|
| <research> | `refs/` | <...> |
| <identity> | `brand/` | <...> |

## Order
Docs and token files first, images last. Write each file the moment it's done. Run
`studio.py qa <your out dir> --out <your qa dir>` before reporting.

## Report format
What you made (paths + counts), crit scores on images you viewed, QA results with exit codes, what's blocked,
and what you did NOT check.
