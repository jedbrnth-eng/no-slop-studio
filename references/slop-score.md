# Slop score: an objective "does this look like generic AI output" check

`scripts/slop_score.py` answers one narrow, checkable question: **in an image-embedding space, is this piece nearer
to what free generators make from median prompts, or to award-level human work?** It exists because our judges
were miscalibrated: the agent's own crit and a Gemini crit both scored the v1 brand marks 3-4, and the owner said
they "all look like a generic AI generated icon and banner". A model asked "is this good?" rates the median well,
because the median is what it learned good looks like. A nearest-neighbour distance does not have an opinion.

It is evidence for the crit, not a replacement for it. A high score is a hard signal ("this sits in the generator's
cloud"); a low score only says "not obviously median" and never means "good".

## What it returns

```
uv run scripts/slop_score.py score out/icon-512.png out/banner.png --discipline auto \
    --sheet qa/slop_sheet.jpg --json qa/slop_score.json [--compare-source owner-pick] [--fail-on-generic]
```

| Field | Meaning |
|---|---|
| `slop_score` | 0-1. Logistic fit of the kNN margin, calibrated on a held-out split of the banks. Higher = more like the generated median. |
| `verdict` | `generic` (>= the discipline's calibrated threshold), `borderline` (within 0.15 below it), `distinct`, or `unclear (unlike both banks)` when the piece is sparser than 90 % of both banks' own neighbourhoods (kNN has nothing close to compare with) |
| `margin` | mean cosine sim to the k=5 nearest SLOP images minus the k=5 nearest PRO images (same discipline) |
| `vote` | share of SLOP among the 10 nearest across both banks |
| `median_ness` | percentile of the piece's top-5 slop similarity among the slop bank's own leave-one-out top-5 similarities. 100% = sits deeper in the generator cloud than a typical generated image does. Independent of the pro bank. |
| `nearest_slop`, `nearest_pro` | 5 neighbours from each bank with similarity, source and (for pro) the maker. The `--sheet` draws them, so you **see** what the piece resembles. |
| `sim_target`, `margin_vs_target` | with `--compare-source X`: top-5 similarity to one bank source (e.g. the owner's picked logofolios) |

## Building the banks (local only, never committed)

Banks live in `~/.cache/no-slop-studio/banks/` (or `$NO_SLOP_CACHE/banks`). Recipes (queries, prompts, routes) are
in `scripts/data/slop_score_banks.json`.

```
uv run scripts/slop_score.py bank pull-pro                    # look-only refs via inspo.py, per discipline
uv run -q --with playwright==1.65.3 scripts/slop_score.py bank add-behance 243538069,223965577 --source owner-pick
uv run scripts/slop_score.py bank gen-slop                    # median prompts, local mflux (free), 2 model families
uv run scripts/slop_score.py bank add ~/Desktop/ai-templates --bank slop --discipline banner --source templates
uv run scripts/slop_score.py bank build                       # embed (CLIP ViT-L/14 on MPS/CPU), calibrate, AUC
uv run scripts/slop_score.py bank status
```

- **PRO bank**: look-only thumbnails from Brand New, BP&O, Fonts In Use, Behance, Savee, Cosmos, Are.na, Refero and
  Minimal Gallery, plus galleries the owner names as the target (`add-behance`). Dribbble and Designspiration are
  left out on purpose: their default search is the human median. Pro images are someone's copyrighted work: they
  are stored only as local thumbnails and embeddings for measurement, never shown on a public board, never fed to a
  generator, never committed.
- **SLOP bank**: what a generator makes when nobody had an idea: "minimal modern logo for a design studio", "tech
  startup banner", "modern saas landing page design" (13-16 prompts per discipline, 2 seeds x 2 models). Generated
  locally with mflux from pre-quantised community checkpoints (Z-Image-Turbo q4, FLUX.2-klein-4B 4-bit), so it costs
  nothing and needs no key. `bank add` takes any obvious AI-template samples you collect.
- **Groups**: a prompt's seeds share a group, a Behance gallery's pages share a group. Every leave-one-out and
  held-out measurement hides the whole group, so siblings never vouch for each other (without this, AUC is inflated).
- **Shape**: images up to 1.6:1 are letterboxed to a square; wider or taller ones are embedded as square tiles and
  averaged. Every banner-discipline image (bank and query) is first centre-cropped to the same 2:1 window. Without
  this, the score learned "3:1 letterbox = slop" (0 % of pro banner refs are >= 2.5:1, 100 % of generated ones were).
- **Near-empty pages** (under 2 % ink: black slides, a tiny mark in a corner) are dropped from the banks; they match
  anything simple on colour alone.
- **Per-discipline maps**: margin -> probability and the cut are fitted per discipline (logo, banner, poster, ui
  each have their own scale); a discipline with under 8 train items per bank falls back to the global map.

## Calibration and honesty checks (`bank build`)

1. **Held-out split** (25 % of groups, stratified, seed 7): the logistic map margin -> probability and the
   threshold (Youden's J) are fitted on the train part with leave-group-out margins; the held-out part is scored
   against train-only banks. Reported: held-out AUC, vote AUC, per-discipline AUC, accuracy/TPR/FPR at threshold.
2. **Leave-one-generator-out AUC**: each slop model is scored against a slop bank without it. If this collapses to
   ~0.5, the bank learned one model's fingerprint, not "median"; add another generator before trusting scores.
3. **Confound to remember**: pro case studies are often photographed applications (signage, merch, mockups) while
   generated images are flat. The slop prompts include mockup prompts ("brand identity mockup...", "poster mockup on
   a concrete wall", "website mockup on a laptop") to cut that shortcut, but flat pieces still lean towards slop a
   little. Compare like with like: score the flat mark against the logo bank, the applied shot against banner/poster.

## How QA and status should use it

- `studio.py qa` (images in `out/` for logo, banner, poster, UI jobs): run `slop_score.py score <images>
  --discipline <job discipline> --sheet <qa>/slop_sheet.jpg --json <qa>/slop_score.json`. Missing bank -> exit 3:
  report "slop score: no bank" as INFO, never as a pass.
- Gate: on **banner and UI** (strong separation), `generic` = WARN that blocks SHIPPABLE on M/L and public work
  until the external crit has seen the sheet and written why it is not median, or the piece is redone. On **logo
  and poster** (pro work is flagged 30-60 % of the time) `generic` is a WARN that must be answered in CRIT.md, not a
  block. `borderline` = WARN with the sheet. `distinct` and `unclear` = INFO. Never a pass by itself.
- Crit: the crit round must open `slop_sheet.jpg` before scoring "Specificity". If the 5 slop neighbours are the
  same kind of thing as the piece (rounded-square gradient icon, centred wordmark on a soft field), Specificity
  cannot be above 2, whatever the model's taste says.
- Stale rule: like every QA report, a `slop_score.json` older than the files does not count.

## Research behind it

- **Embedding similarity as the measure.** CLIP (Radford et al. 2021, https://arxiv.org/abs/2103.00020) is the
  default because the generator families we are measuring were trained to agree with CLIP-like text encoders, so
  their "median" is legible in CLIP space. SigLIP (https://arxiv.org/abs/2303.15343) and DINOv2
  (https://arxiv.org/abs/2304.07193) are alternatives: DINOv2 is self-supervised and weighs layout/shape more,
  CLIP weighs concept and style more. The script takes `--model clip-b32|siglip-b16`; open_clip ViT-B-32
  (https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K) is a lighter choice.
- **Style-specific descriptors.** CSD, "Measuring Style Similarity in Diffusion Models" (Somepalli et al. 2024,
  https://arxiv.org/abs/2404.01292, code https://github.com/learn2phoenix/CSD) fine-tunes CLIP to retrieve by style,
  not content. "When Style Similarity Scores Fail" (https://arxiv.org/abs/2605.09030) shows raw CSD cosine is not
  automatically evidence of a style (it failed a basic discrimination check for 20 of 89 artists), which is why we
  calibrate a margin against two banks and report a held-out AUC instead of trusting a raw cosine.
- **kNN in CLIP space works for real-vs-generated.** UnivFD (Ojha et al., CVPR 2023,
  https://arxiv.org/abs/2302.10174) found that nearest-neighbour / linear probing on frozen CLIP ViT-L/14 features
  generalises across generators far better than trained detectors. We use the same idea one level up: not
  "generated vs real" but "median generated look vs pro human look". Large detector datasets such as Community
  Forensics (https://jespark.net/projects/2024/community_forensics/) target pixel-level provenance; that is a
  different question from ours (a hand-drawn SVG can still look median), so we do not use a forensic detector.
- **Median-ness and rarity.** Improved precision/recall (Kynkaanniemi et al. 2019,
  https://arxiv.org/abs/1904.06991) models a set's manifold with k-NN balls; the Rarity Score (Han et al. 2022,
  https://arxiv.org/abs/2206.08549) shows common samples sit close to each other and rare ones far, in nearest
  neighbour distance. Our `median_ness` is that idea applied to the slop bank. The Vendi Score
  (https://arxiv.org/abs/2210.02410) is the set-level version if we ever score a whole direction board.
- **Why generators converge on a median.** Diversity collapse is measured directly: within-prompt outputs of
  DALL-E 3 and Imagen 4 collapse to about 10 of 768 effective CLIP dimensions ("Measuring Aesthetic Homogenization in
  Text-to-Image AI", https://zenodo.org/records/21385707); GRADE (https://arxiv.org/abs/2410.22592) finds limited
  variation in all 12 models it tested, worse in stronger ones; "Patterns of Creativity"
  (https://arxiv.org/abs/2410.06768) ties homogenisation to template-like prompts. "Interrogating Design
  Homogenization in Web Vibe Coding" (https://arxiv.org/abs/2603.13036) finds the same in LLM-built websites. At the
  human level, Doshi and Hauser (Science Advances 2024, https://www.science.org/doi/10.1126/sciadv.adn5290) found AI
  help raises individual creativity scores while making outputs more similar to each other.
- **Why not an aesthetic score.** The LAION aesthetic predictor (https://github.com/christophschuhmann/improved-aesthetic-predictor,
  https://laion.ai/blog/laion-aesthetics) is a linear/MLP head on CLIP ViT-L/14 trained on human ratings of web
  images; generated images were then filtered and tuned towards it, so it rewards the polished median. It is the
  judge that is miscalibrated in the same direction as our crits; it is deliberately not part of the slop score.

## Results on our own work

Measurements on a small local bank, pasted by hand so later builds can be compared. Not truths.

**Bank, 2026-12-11** (CLIP ViT-L/14, k=5): 861 images after the near-empty filter. PRO 646 (logo 233 incl. 84
owner-picked logofolio pages, banner 150, poster 150, ui 113). SLOP 215 (logo 64, banner 53, poster 50, ui 48;
Z-Image-Turbo and FLUX.2-klein, 2 seeds per prompt). The Gemini route (agy) was out of quota and the free NVIDIA
and HF routes were dead that day, so there are no commercial-model or template samples yet.

| Check | Result |
|---|---|
| Held-out AUC, kNN margin (all disciplines) | **0.890** (vote 0.851; train leave-group-out 0.842) |
| Held-out AUC, linear probe (second opinion) | 0.942 |
| Per discipline, held-out AUC (cut; TPR / FPR) | banner 0.977 (0.33; 1.00 / 0.05), logo 0.931 (0.47; 1.00 / 0.28), poster 0.841 (0.45; 0.83 / 0.35), ui 0.978 (0.64; 1.00 / 0.14) |
| Unseen-generator AUC | FLUX.2-klein 0.928, Z-Image-Turbo 0.906: it learned "median", not one model |
| Leave-group-out share flagged generic, by source | logo: Behance 32 %, Cosmos 27 %, Arena 41 %, **owner picks 62 %**, slop 94 %. banner: pro 0-12 %, slop 92-100 %. ui: pro 4-37 %, slop 88 % |

Read that last row before trusting a logo verdict: a single flat mark on a plain field sits close to the generated
median in CLIP space whoever drew it. The owner's own target logofolios get flagged 62 % of the time (one gallery,
243538069, only 7 %; two others 86-93 %). **On logos the score is weak evidence; on banners and UI it is strong.**

**Our work** (`--discipline` given, owner picks compared with `--compare-source owner-pick`):

| Piece | slop_score | verdict | what the neighbours show |
|---|---|---|---|
| docs/brand/icon-512 (snap-gauge) | 0.80 | generic | median-ness 88 %: deeper in the slop cloud than most generated logos. Nearest slop: a bold "O" ring, a gradient C, a gradient play hexagon. |
| brand2 dele icon | 0.69 | generic | nearest slop: "O" ring, serif "K" monogram, coffee-cup logo |
| brand2 hanko icon | 0.67 | generic | low median-ness (16 %): far from everything; slightly nearer slop |
| brand2 pig icon | 0.59 | generic | near the slop coffee/leaf/gradient-hexagon flat icons |
| brand2 throwup icon | 0.57 | generic | same cluster |
| brand2 hazmat icon | 0.19 | distinct | its nearest pro are orange Zugo pizza-branding pages: a colour match, not proof of craft |
| all 6 banners | 0.35-0.88 | generic (throwup: unclear) | **every banner's 5 nearest slop are Z-Image "Design studio" / "Design Tool" wordmark-on-a-flat-field banners**; vote 60-90 % slop |
| showcase hotline (ui) | 0.26 | distinct | nearest pro: Cosmos UI shots |
| showcase slabcast (ui) | 0.23 | distinct | nearest pro: Cosmos/Savee |
| showcase kombi (identity hero) | 0.08 | unclear | unlike both banks: a multi-application composite |
| showcase moonfield (pack) | 0.56 | generic | weak: poster is the noisiest discipline (FPR 0.35) and there is no packaging bank |
| showcase samchan (poster) | 0.44 | borderline | |
| showcase tidewell (reel hero) | 0.45 | borderline | |

Against the owner's picks the marks sit about as close to them as to the slop bank (slop minus target from +0.003
for the snap-gauge icon to -0.071 for hazmat): the marks are the same kind of object as a logofolio page, which is
why the logo score cannot be the whole story. The banner result agrees with the owner's verdict and is the
clearest: a wordmark plus a line of small text on one flat colour is exactly what a generator makes for "banner for
a design studio".

Known confounds: CLIP reads words, so "Studio" on our banners pulls toward slop images that also say "Design
studio"; CLIP weighs colour heavily (hazmat). Next bank work: commercial-model slop (Gemini, GPT Image) when quota
allows, real 2:1 pro banners (README and social-preview headers by named studios), a packaging bank, and the
owner's own "this is slop" examples via `bank add`.
