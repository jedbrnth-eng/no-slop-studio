# Synthetic refs: making your own references when the real ones are thin

Sometimes the hunt comes back thin: a niche material (two-colour riso on kraft), a lighting set-up nobody has photographed for this product, a character that doesn't exist yet, a colour script for a reel that hasn't been shot. Then the studio makes its own study frames with an image model, the way a concept artist paints thumbnails before the shoot.

Synthetic refs are a sketching tool. They teach one lesson each and then get thrown away. They never stand in for real research.

## The five rules

1. **Real refs anchor.** Hunt first (`reference-hunt.md`, `scripts/ref_search.py`). Make synthetic refs only to fill a named gap ("no real ref shows chrome type under sodium streetlight"), and build every prompt from a real ref's lesson. Why: a model left alone gives you its median, which is exactly the look you're trying to beat.
2. **Labelled, always.** Every synthetic ref goes in `refs/refs.json` with `kind: "synthetic"`, `source: "synthetic:<provider>"`, `model`, `prompt`, the input `refs`, and `group: "Synthetic"`. `gen_image.py --synthetic-ref <refs dir>` writes all of that and saves the file to `refs/synthetic/` with its own `provenance.json`. Fill in `lesson` yourself.
3. **They never count toward the real-ref minimum.** Size S needs 5 real refs, M 15 from 3 families, L 30 from 4. `studio.py status` counts only `kind != synthetic`. On a board they sit in their own "Synthetic" group, never mixed into Steal.
4. **Never the final deliverable without the full QA.** If a synthetic study turns out to be the answer, it goes back through Make as a real job: generated at the delivery size, `qa_gate.py`, crit, provenance with `kind: generated`. A ref-grade 1K frame is never upscaled into a final.
5. **Beat-the-ref still compares against REAL refs.** "Why it beats the best ref" names a real, credited piece. Beating your own synthetic frame proves nothing.

## What to make, and how

Each study type answers one question. Write the question first; if you can't, you don't need the study.

| Study | Question it answers | Prompt core | Variants (differ on purpose) | Model |
|---|---|---|---|---|
| **Style frame** | What does direction A look like as a finished image? | subject + the direction's palette tokens + named movement/technique + type-safe composition (empty zone where type will sit) | 4: same subject, 2 compositions x 2 light set-ups | Nano Banana 3 with a real style ref as image 1; FLUX if text-only |
| **Material / texture study** | How does this surface behave at the size we print or show it? | macro or 1:1 crop, the material, the process ("two-colour riso overprint, 10% misregistration"), raking light, no subject | 4: substrate, ink pair, wear level, grain scale | FLUX dev (free), mflux Z-Image |
| **Lighting study** | Which light sells the product's material? | the same neutral stand-in object (grey cube, blank bottle) in every frame; only the light changes | 4: key direction, hardness, colour temperature, practicals | FLUX dev; Blender for exact repeatability |
| **Colour script** | How does colour move across the reel or the page sequence? | 6-12 tiny frames of the beats, flat shapes, palette from the brand tokens, no detail | 2 scripts: warm-to-cold vs one accent pop | any fast model at 1K, then tile them |
| **Character turnaround** | Is the character readable and consistent before we spend on scenes? | full body on plain grey; front, 3/4, profile, back; traits listed in words; real identity photos as "IDENTITY ONLY" | 2-3 outfit or proportion options, then lock one | Nano Banana 3 / Pro (character refs); Seedream for real faces |
| **Mood frame** | What should the viewer feel in the first second? | place + time + weather + one human-scale anchor; camera and lens; no hero product | 4: time of day x framing | FLUX, Nano Banana |
| **Packaging / merch rough** | Does the idea survive on a real object at real scale? | plain object (tee, can, box) photographed straight-on, the graphic as a flat placeholder shape, real material named | 3: object colourways or print placements | Nano Banana edit on a photo of the REAL blank; FLUX only as a vibe |
| **Layout thumbnail** | Which composition reads in 1 s on a phone? | grey boxes for type, one image zone, the grid named ("12-col, 4-col margin"), no rendered text | 6-9 tiny thumbs | GPT Image or Ideogram for layout sense; faster still: draw them in HTML |

Rules that apply to every study:
- No text, logos or UI in the frame. Mark type zones as plain blocks. Why: generated lettering trains the eye on fake type.
- Use brand tokens (hex or named pigments) instead of mood words for colour. "Futuristic" and "premium" summon AI-violet and chrome glow.
- Make 4 variants that each change one named variable. Four rerolls of the same prompt teach nothing.
- View every variant at a 100% crop before writing its lesson. A ref you didn't look at doesn't exist.
- Keep studies small (1K is plenty). They're for decisions, not for print.

## How many, by job size

| Size | Synthetic studies | Typical use |
|---|---|---|
| XS | none | follow the system |
| S | 0-4 | one material or lighting question |
| M | 4-12 | a style frame per direction plus 1-2 material studies |
| L | 12-30, split by department | colour script, character turnarounds, packaging roughs, one remix loop per direction |

More than the real-ref count is a warning sign: the job is drifting toward the model's taste. Free routes first: `gen_image.py --provider auto` tries Gemini only with `--yes-spend`, then agy (subscription, takes refs), NVIDIA FLUX, a keyless HF Space, and OpenAI or fal only with `--yes-spend`; mflux is local text-to-image only and never auto-picked; paid ref-capable models only when the study needs a real ref as input, and only with `--yes-spend` after the owner agrees.

## The remix loop

The core move: turn a real ref's lesson into deliberate new options, then pick one with a crit, not by vibe.

1. **Real ref.** Pick one credited real ref with a high score (7+), e.g. `refs/07.jpg`, a 1970s Thai cinema poster.
2. **Describe the lesson** in one concrete sentence, without naming the artist: "Hand-painted faces carry all the colour; the background is two flat inks with visible brush edges; the title sits in a solid band."
3. **Generate 4 deliberate variants** that each push one part of the lesson into our brand:
   - A: same structure, our palette tokens swapped in
   - B: the brush-edge flat background, our subject, different crop
   - C: the solid title band pushed to the full width (type zone left blank)
   - D: the opposite move, to test the lesson: photographic face, painted background
   If the provider takes refs, pass the real ref as image 1, "style reference only: copy the technique, not the people or the text". Otherwise describe the lesson in words.
   ```
   uv run scripts/gen_image.py --prompt-file studies/A.txt --aspect 2:3 --synthetic-ref jobs/x/refs
   ```
4. **Crit** each variant on the lesson only, using the `critique.md` lines that apply (concept, colour, composition, craft). Write one line per variant: what it proves, what failed. Example: "B: brush edge reads at thumbnail size; the AI smoothed the edge into a gradient, so the real build needs a scanned brush texture."
5. **Pick** one (or none) and write the decision into `refs.json` as that synthetic ref's `lesson`, prefixed with the real ref it came from: `"from 07: flat two-ink field with brush edge reads at 1 s; needs a real scanned brush"`.
6. **Feed into Make** as a written principle and a palette or composition decision, not as pixels. The make step rebuilds it properly: real type, real textures or scans, real photos, delivery size, full QA.

Stop rule: two rounds of 4 is the cap for one question. If nothing beats the real ref after 8 frames, the gap isn't visual. Go back to the brief or hunt harder.

## refs.json entry (what `--synthetic-ref` writes)

```json
{
  "file": "synthetic/riso-texture_hf_20261211-015034_01.webp",
  "url": "",
  "creator": "hf/black-forest-labs/FLUX.1-schnell",
  "source": "synthetic:hf",
  "group": "Synthetic",
  "score": null,
  "lesson": "from 07: fluoro pink over teal reads at arm's length; schnell drew it too clean, real misregistration needs a real riso scan",
  "licence": "generated: see synthetic/provenance.json",
  "kind": "synthetic",
  "model": "black-forest-labs/FLUX.1-schnell",
  "prompt": "Material study: two-colour risograph print ...",
  "refs": [],
  "sha256": "41a6e1eb...",
  "date": "2026-12-11T01:50:34+07:00"
}
```

Real refs from `ref_search.py` carry `kind: "real"`. Older refs with no `kind` count as real. `file` is relative to the refs folder. `make_board.py` boards every entry in `refs.json`, including ones in subfolders such as `refs/synthetic/`; synthetic entries keep `group: "Synthetic"`, so they sort into their own group and never mix into Steal.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Every study looks like the same stock image | prompt built from adjectives, not a real ref's lesson | rewrite from step 2 of the loop |
| Studies prettier than anything shippable | the model's gloss (perfect light, plastic surfaces) | add process and wear words; compare at 100% against the real ref |
| The board quietly fills up with synthetic frames | skipping the hunt | `studio.py status` counts only real refs; hunt before generating |
| A study's composition gets copied pixel for pixel into the final | treating a sketch as an asset | rebuild in the make step; provenance must show the final as its own file |
| Synthetic character face drifts from the real person | stylisation smooths identity | real photos as identity refs, a locked turnaround, and say "reads as 'a person like X'" honestly |
| Free model ignores subtle words (misregistration, grain) | fast distilled models flatten detail | move to flux.1-dev or a ref-capable model, or use a real scan |

## Honesty

- Never present a synthetic ref as found research, and never credit a generated frame to a person.
- In the presentation, say which frames are studies and which model made them.
- Synthetic refs of real people need that person's consent and real photos as input; never generate a stand-in "of" a real person from imagination.

## Sources

- Concept-art and pre-viz practice: thumbnails, colour scripts and turnarounds as decision tools (general studio practice)
- Distilled from local companion skills (not public) on reference hunting ("generators as reference engines", the innovate-don't-copy loop), art direction (image and prompt design, the bar), character kits (identity vs style labels) and photo edit chains. Paraphrased.
- Model capabilities: see `references/generators.md` and its sources (Google Gemini API docs, NVIDIA NIM reference, Hugging Face ZeroGPU docs, checked 2026-12-11)
- Live test: `gen_image.py --provider hf --synthetic-ref` run on 2026-12-11 (FLUX.1-schnell rendered a clean halftone but ignored the misregistration and ink-starvation words, which is the source of the last failure-mode row)
