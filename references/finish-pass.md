# Finish pass: beat the plain competent version

Step 7b of the studio loop. Runs after the idea is locked and the piece is made, before the QA gate and the crit.

## Why this step exists

A blind A/B (same model, same tools, same four briefs; one arm plain, one arm with this skill) found the skill
wins on ideas and loses on finish. The owner, a designer, judged the plain agent's work as good or cleaner on two
of four briefs:

- **Logo + banner (a small Osaka coffee roaster).** The plain mark was simple and read instantly; its type looked
  premium. The skill's mark read as a "?", and its wordmark was a font with letter-spacing and nothing drawn.
- **Landing hero (a budgeting app for freelancers).** The plain page looked like a finished, shipped product: nav,
  CTA, proof, real content density. The skill's had the sharper idea (a payslip) inside a flat split layout with
  empty bands.

The model judge missed this, partly because it was the family that steered the making (`critique.md`, "Judge
independence"). The lesson: the process pushes concept so hard that craft can slip below what a good generalist
ships by default. An idea in rough craft loses to a clean obvious answer in front of a real client.

**Cost:** S jobs 2-5 minutes (imagine the plain version concretely and write it down). M and L jobs 15-30 minutes
(build it quickly). Cheaper than the redo round a rough piece earns.

## How

1. **Make the plain version.** The obvious clean answer a good generalist designer would ship for the same brief:
   a sensible grid, one premium face, the category's expected layout, no concept. M and L: actually build it
   quickly (HTML or SVG is enough) and render it at the same size. S: describe it concretely in `CRIT.md` (layout,
   face, size of the mark, what fills the frame), concrete enough that someone could draw it.
2. **Compare side by side** at 100% and at 880 and 440 px wide (`studio.py read`, `studio.py sheet`). Same canvas,
   same background.
3. **Line by line, the piece must match or beat the plain one** on: type quality, spacing and grid, hierarchy,
   alignment, finish. Where the plain one is cleaner, borrow its finish (its grid, its face, its margins, its
   density) and keep your idea. Ideas never excuse rough craft.
4. **Log it** in `CRIT.md` before the crit round: `Finish pass: plain version = <one line>; plain cleaner on
   <lines>; borrowed <what>; now matches/beats on <lines>`.

## Specific checks

- **No empty dead bands.** Every large empty area is negative space you chose and can name, not a column left over
  by a split layout. Squint test at 440 px: if an area reads as "missing content", fill it or crop it.
- **The layout uses the full frame on purpose.** Elements reach the edges, the grid or a deliberate margin; no
  small cluster floating in the middle of a banner.
- **Wordmarks get at least one drawn or custom move** (a cut, a ligature, a modified terminal, custom spacing pairs,
  a redrawn letter), or a premium face chosen for a stated reason. A stock font with tracking is not a wordmark
  (`logo-craft.md`, `human-craft.md`).
- **The mark reads at a glance** at 16 px and at full size, and has no accidental reading: show it to a fresh
  context and ask "what is this?" in one word. If the answer is "a question mark", "a bean", "an egg" and that is
  not the idea, redraw. `logo_check.py` tests size; it cannot test meaning.
- **UI pages look like a real shipped product:** nav with real items, a primary CTA, proof (logos, numbers,
  quotes, ratings), realistic content density and real-feeling copy and data. A hero that is one headline and one
  picture on an empty field reads as a concept board, not a product (`ui-craft.md`).
- **Type finish:** optical sizes, real quotes and dashes, kerned display pairs, no orphans, consistent baseline.
- **Data that has to be read stays plain.** Charts, numbers and tables are judged on how fast they read, not on
  concept. In the owner's verdict on the Ledgerly test, the plain agent's simple bar chart beat the skill's
  themed payslip chart, while the skill's branding and colour won. Put the idea in the frame, the material and
  the copy, and keep the chart itself clean: few series, direct labels, one highlight colour, readable at 440 px.
- **Minimal is a valid answer.** The owner rated the plain agent's quiet Kumo mark (bean, cloud line, serif) as
  good as the skill's concept-heavy one. If the plain version is a calm, well-set minimal mark, the concept
  version must be clearly better, not just more clever; otherwise refine toward the minimal one. More concept
  costs recognition at small sizes; less concept risks looking like the category median.

## When to skip

Never on M and L. On XS (inside an existing system) the system is the plain version; check the piece against
neighbouring screens instead.
