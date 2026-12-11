# Studio scale: doing a big agency's job

Some jobs would take a 20-person team in real life: a rebrand across 15 products, a launch campaign in 8 formats, a merch drop with 30 SKUs. Run them as a studio with departments, not as one long thread.

## Departments (one owner each, files that don't overlap)

| Department | Owns | Delivers |
|---|---|---|
| Strategy | the brief, audience, positioning | `BRIEF.md`, competitor teardown |
| Research | refs, boards, trend notes | `refs/`, `refs.json`, `board.png` |
| Identity | logo, colour, type, brand book | `brand-book.md`, token file, system board |
| Product design | UI screens, components | screens at 360, 390, 768 and 1440 widths, states |
| Content and motion | social, reels, video | beat sheets, edits, covers |
| Packaging and print | physical items | dielines, print PDFs, mockups |
| Production | generation, renders, exports | assets plus `provenance.json` |
| QA desk | the gate, the crit, cross-family review | the `qa/` report, scores, findings |

Small jobs combine departments. L jobs split them across workers or subagents when the harness has them. With one agent, run the departments in order and keep the same files.

## The COMMON brief

Every worker reads one file before starting:
- the why, and the audience
- the brand: live token paths, the brand book path, the **Retired** and **Taken** lists
- the rules: this skill, `anti-slop.md`, the QA gate, hard limits
- deliverables with sizes, output paths and naming
- the order: docs and token files first, images last, each file written the moment it's done
- the report format: what was made, scores on viewed images, QA results, what's blocked

## Running it

1. The lead writes the COMMON brief and the per-department briefs, then dispatches them in parallel where the files don't overlap.
2. Structural workers style only through theme variables, so the identity worker's look reaches every surface automatically.
3. Motion proof is a frame sequence or a short clip, not a still.
4. A reviewer from a different model family gets numbered areas to attack and has to answer each one.
5. The lead merges the work, reruns `qa_gate.py` and `brand_check.py`, builds one contact sheet and views it before reporting.

## Budget and recovery

- **Machine load.** Run one local GPU job at a time (local image models, Blender, video encodes) and one headless
  browser at a time, even when workers run in parallel. Before each heavy step check `uptime`; if the 1-minute load
  is above about 1.5x the core count (14 on a 10-core laptop), wait 60 s and check again. Commit and push after
  each milestone, not at the end. Why: parallel GPU jobs have frozen the owner's laptop hard enough to need a
  forced restart, which kills every worker's unpushed work and whatever the owner was doing. The trade-off: the
  brake costs minutes and serialises the heavy steps; a freeze costs the whole night. Cloud and API generation
  doesn't load the machine, so route bulk generation there when the owner allows it.
- Plan the image quota up front, and split generators so that one quota error doesn't stall every department.
- If a worker dies mid-job, read what it wrote (files and git state). Continue in the same place with a CONTINUE brief that states the exact state. Don't redo finished work.
- A recovery round reuses round 1's research and boards and makes no new images unless they're needed.

## Report like an agency

One message: the hero image, the system board, what each department shipped (counts), QA results, the weakest area, and the decisions the owner needs to make, in order of impact. Separate what you checked yourself from what workers reported.
