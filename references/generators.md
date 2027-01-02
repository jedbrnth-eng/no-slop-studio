# Generators: which model for which job

The routing atlas for image, video, 3D and audio generation. Use it at step 7 (Make) and when writing synthetic refs (`synthetic-refs.md`). Model ids, endpoints and prices below were checked against the providers' own docs on **2026-12-11**; anything not checked is marked `(unverified)`. Models and prices move every few weeks, so re-check a price before quoting it to the owner.

Order of authority: the house file's tool routes (what the owner actually pays for) beat this file, and this file beats memory.

## 0. Before you pick a model

1. Run `uv run scripts/doctor.py` once per session. It lists which keys are PRESENT (never their values), which CLIs and companion skills exist, and prints the routes this machine really has. Plan around that, not around this whole atlas.
2. Ask: does this need generation at all? Real photos of the real subject, licensed stock, CC0 museum scans (`scripts/ref_search.py`), community 3D models and code-made motion beat a generated stand-in for anything with a real product, place or person in it.
3. **Use the user's generator for final brand imagery.** Logo presentations, banners, posters and product shots default to the user's preferred image generator. Read `image_generator` from the job's `job.json` (e.g. `"image_generator": "agy"`) or the house file's "Tools and routes"; if neither names one, ask once and write the answer to `job.json`. Fallback order when the user has no preference: **Nano Banana 3 / Pro** (`--provider agy` on a Google AI subscription, or `--provider gemini` with a key and a yes to spend) → **GPT Image** (`--provider openai`, paid) → **FLUX** (`--provider nvidia` / `hf` / `mflux`, free). SVG and code stay the tool for vector masters, icons that must scale to 16 px, UI, mockups and exact type. The pattern that works best: generate the scene or illustration with no text and no logo, then composite the real vector mark and set copy in real type in HTML (`brand-craft.md` §5 step 8). Passing the SVG render as `--ref` so the generator draws the mark in the scene is fine for exploration, but composite the real vector the moment the shape drifts.
4. **Text in the frame is allowed when it comes out right.** Current Nano Banana 3 / Pro and GPT Image can often spell short display words; treat that as unproven per image. Keep words few and short, quote them exactly in the prompt, then OCR-check the spelling (`qa_gate.py` runs tesseract; also read it at 100% crop) and regenerate or edit-chain any wrong letter. Never ship misspelled or garbled lettering. Keep a typeset or vector master of every wordmark: the generated frame is a presentation, the SVG is the source of truth. Small print (legal lines, captions under ~24 px) still garbles on most models, so set it in a real layout engine.
5. Free first, then paid within the job's size. Anything paid needs the owner's yes; `gen_image.py` refuses paid routes without `--yes-spend` and prints the estimate first.

## 1. Quick routing table

| Job | First choice | Fallback | Free route |
|---|---|---|---|
| Mood frames, texture/material/lighting studies | FLUX (NVIDIA free key) | Nano Banana 2 Lite | NVIDIA FLUX, HF Space FLUX.1-schnell, mflux local |
| Edit a real photo, keep geometry (room, product) | Nano Banana 3 / Pro edit | GPT Image edit with markup | `agy` subscription CLI (section 13); HF Space FLUX.1-Kontext (drifts, label "mood only") |
| Style match from 1-3 reference images | Nano Banana Pro (3 style-ref slots) | GPT Image 2.6 edit | `agy` subscription CLI (section 13), else the owner pastes into the Gemini app |
| Character consistency across frames | Nano Banana 3 (4 characters) / Pro (5) | Seedream edit on fal | none reliable |
| Type-heavy sketch (poster lockup idea, sign) | Ideogram 4.5 | GPT Image 2.6 Sunburst | none reliable |
| Vector / icon / brand-style illustration | hand-coded SVG (exact, scales to 16 px) | Recraft (vector models, style_id), Nano Banana 3 `svg_layering` | SVG by hand is free |
| Logo presentation, brand banner, poster hero | the user's preferred generator for a blank scene, real vector composited (§0) | Nano Banana 3 / Pro, then GPT Image | `agy` subscription CLI (section 13); FLUX for mood only |
| Transparent cut-out asset | Nano Banana 3 `background: transparent` | Ideogram remove-background | `rembg` locally (unverified) |
| Upscale a keeper | Nano Banana 3 `task: upscale` (2K/4K/8K) | Recraft crisp upscale | Real-ESRGAN ncnn locally |
| Image-to-video from a real still | Gemini Omni Flash / Seedance 2.x | Kling v3 (fal) | HF ZeroGPU LTX Space (daily quota) |
| Text-to-video B-roll | Gemini Omni Flash | Seedance 2.x | none: use footage or code-made motion |
| 3D prop or hero object | community CC0 model -> Blender | Meshy image-to-3D | Poly Haven / Kenney + Blender |
| Music bed | licensed library from the house file | Lyria 3.5 | FMA / CC0 libraries (`fma-music-sourcing` if installed) |

## 2. Image models

### Google Nano Banana family (Gemini API)

Ids (from ai.google.dev, 2026-12-11):

| Id | Name | Notes | Price per output image (paid tier) |
|---|---|---|---|
| `gemini-nano-banana-3` | Nano Banana 3 | current default: alpha, layers, segmentation, SVG layering, mask edits, upscale, 1K/2K/4K/8K | $0.0336 1K, $0.0504 2K, $0.113 4K, $0.34 8K |
| `gemini-nano-banana-2.1` | Nano Banana 2.1 | fast workhorse, multi-turn character consistency, text rendering, 1K-4K | same as above to 4K |
| `gemini-3.1-flash-lite-image` | Nano Banana 2 Lite | fastest, cheapest; NOT for multi-ref or multi-turn edits | $0.0336 (1K) |
| `gemini-3-pro-image` | Nano Banana Pro | "thinking" model: complex instructions, brand consistency, best text | $0.134 1K/2K, $0.24 4K |
| `gemini-3.1-flash-image` | Nano Banana 2 | previous gen; use 3 for new work | $0.045 0.5K, $0.067 1K, $0.101 2K, $0.151 4K ($60 per 1M image tokens, twice the 3 / 2.1 rate; checked 2026-12-11) |
| `gemini-2.5-flash-image` | Nano Banana (original) | deprecated, shuts down 2027-03-15 | $0.039 |

- **Free tier: none.** Every image model shows "Not available" on the free tier, and a free key returns 429 `limit: 0`. Treat Gemini as paid. The Gemini consumer app (a Google AI Pro subscription) is a separate quota the owner can drive by hand.
- **Endpoints.** Both the Interactions API (`POST /v1beta/interactions`, `response_format.aspect_ratio` / `image_size`) and `generateContent` (`POST /v1beta/models/<id>:generateContent`, `generationConfig.imageConfig.aspectRatio` / `imageSize`) are documented for Nano Banana 3. `gen_image.py` uses `generateContent` with inline base64 images. Header `x-goog-api-key`.
- **Aspect ratios:** 1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9, plus 1:4, 4:1, 1:8, 8:1 on Nano Banana 3 / 2.1 / 2. Default output matches the input image's ratio, else square. 1K 9:16 is 756x1344, 2K is 1530x2720.
- **Reference images:** up to 14 in total. Nano Banana 3 / 2.1 / 2: up to 10 object refs at high fidelity plus up to 4 character refs. Nano Banana Pro: 6 object refs, 5 character refs and 3 dedicated **style** refs. The original 2.5 model works best with 3 or fewer.
- **Consistency features:** multi-turn editing (keep the conversation, or `previous_interaction_id`, and say "keep everything else exactly the same"), character refs, hard mask edits (white pixels editable), layer decomposition into 3-6 PNG layers, layered editable SVG.
- **SynthID:** every output carries an invisible SynthID watermark. Fine for refs and comps. Say so when an asset is sold or submitted anywhere that asks about AI content.
- **Strengths:** best at editing a real photo while keeping geometry; multi-image composition; edit chains; native transparency.
- **Weaknesses:** small text still garbles on the Flash tiers (the docs suggest generating the text first, then asking for the image with it); the model "won't always follow the exact number of image outputs"; its people filter reads some adult faces as minors and refuses scenes with smoke, weapons or drugs (one retry in a fresh chat, then route elsewhere).
- **Prompt dialect:** full sentences, a described scene, camera language ("85 mm, low angle, shallow depth of field"), positive phrasing ("an empty street" beats "no cars"). Label refs in the prompt: "Image 1 is the style reference only. Image 2 is the product: keep its exact shape and label."
- **Use it for:** photo edits, edit chains, multi-ref composites, transparent assets, upscaling keepers. Pro for type-adjacent or brand-heavy frames.

### Imagen

Shut down in the Gemini API. The docs redirect to Nano Banana (`gemini-nano-banana-3`, or `gemini-3.1-flash-lite-image` for low latency). Remove `imagen-*` ids from old scripts.

### OpenAI GPT Image

- **Ids:** `gpt-image-2.6-sunburst` (detail, edits that must be precise), `gpt-image-2.6-flare` (fast everyday), the 2.5 pair, and `gpt-image-2`. Models before `gpt-image-2` (including `gpt-image-1`) are shut down. Some orgs must pass Organization Verification before the API will serve image models.
- **Endpoints:** `POST https://api.openai.com/v1/images/generations` (JSON) and `/v1/images/edits` (multipart, repeat `image[]` per reference). Sunburst/Flare add a `markup` image for "change what's circled" edits, a `complexity` field (low/medium/high, default high) and SVG/GIF output.
- **Sizes:** any WxH with both edges multiples of 16, long edge at most 3840, ratio at most 3:1, 655,360 to 8,294,400 pixels. Quality low/medium/high (+ xhigh/max on 2.5/2.6).
- **Cost:** $30 per 1M image output tokens on the 2.6 models; the guide's calculator shows 824 tokens = $0.025 for one setting. Higher quality and size cost more, and reference images add input tokens (`gpt-image-2` always reads inputs at high fidelity). Batch is half price.
- **Strengths:** the cleanest lettering and UI-like layouts; strong style matching from a reference; markup edits.
- **Weaknesses (OpenAI's own list):** up to 2 min latency on complex prompts, text placement still imperfect, recurring characters can drift, precise layout placement is hard.
- **Prompt dialect:** instruction style. Say what to keep and what to change in separate sentences. Quote any text exactly and keep it short.
- **Use it for:** type explorations, UI mock texture, style transfer from a ref, precise single-object edits.

### FLUX (Black Forest Labs)

**Via NVIDIA build (free trial key, `NVIDIA_API_KEY`).** `POST https://ai.api.nvidia.com/v1/genai/black-forest-labs/<model>`, JSON `{prompt, width, height, steps, seed}`, reply `artifacts[0].base64`.
- `flux.1-dev`: best quality on the key. Steps 5-100 (default 50; 28-30 is plenty), `cfg_scale` up to 9, `mode` base/canny/depth. Width and height come from the enum 768-1344 in steps of 64.
- `flux.2-klein-4b`: fast (about 2 s), steps 1-4, caps at about 1.06 MP (HTTP 422 `exceeds supported image size 1062400`): 1024x1024, or 1024x768 for 4:3.
- `flux.3-image-klein` appears in NVIDIA's reference index (unverified on a trial key). `flux.1-kontext-dev` returned 404 on a tested key.
- Image inputs on these preview endpoints accept only NVIDIA's built-in example images, so treat NVIDIA FLUX as **text-to-image only**.
- Limits: about 40 requests per minute per key; HTTP 429 means wait a minute or switch. `finishReason: CONTENT_FILTERED` returns an empty image: shorten the prompt and drop brand or platform names. `flux.1-dev` can return 500 or 404 `Function ... not found` while `flux.2-klein-4b` still works; switch models before retrying. Trial use is for prototyping, not production.

**Via fal.ai (`FAL_KEY`, paid).** `fal-ai/flux/dev` costs $0.025 per megapixel, rounded up. Sync calls go to `https://fal.run/<model>` with header `Authorization: Key $FAL_KEY`; `https://queue.fal.run/<model>` is the queued version. fal also hosts FLUX Kontext, FLUX.2 trainers and many LoRA endpoints. Replicate hosts the same family (prices unverified).

**Via Hugging Face.** The official `black-forest-labs/FLUX.1-schnell` and `FLUX.1-dev` Spaces answer the Gradio REST API keyless (`POST https://<owner>-<space>.hf.space/gradio_api/call/infer`, then GET the event stream). ZeroGPU daily quota: 2 min unauthenticated, 5 min for a free account, 40 min for PRO. Spaces can change their inputs or go to sleep, so read `/gradio_api/info` before relying on argument order. HF Inference Providers (the router) need purchased credits on a free account.

- **Strengths:** natural photographic light and texture, good material studies, fast free iteration.
- **Weaknesses:** no real reference input on the free routes; schnell ignores subtle wear words ("misregistration", "ink starvation") and comes out clean, so push them harder or move to dev; hands and small type still fail.
- **Prompt dialect:** a natural-language shot list, most important noun first, about 40-80 words. No negative prompt on these endpoints: describe what is there instead.
- **Use it for:** mood frames, lighting and material studies, colour scripts, cheap variant exploration.

### Ideogram

- API v2 (`https://api.ideogram.ai`, header `Api-Key`): `POST /v2/image/generate/{model}` with Ideogram 4.5, or `auto` to let it pick; precise-edit with a mask and up to 4 reference images; remix (`image_weight` 1-100); reframe; replace and remove background; upscale 2x/4x/8x; describe (Ideogram 4.0 returns a structured JSON prompt); `design/layerize` (pulls the text out of an image as positioned text blocks with fonts); `POST /v2/svg/generate/{model}` (Ideogram Vector 1, or GPT Image 2.6 Flare). Credits are prepaid; no free API tier (unverified).
- v1 Ideogram 3.0 (legacy) takes `style_codes`, a `color_palette` (preset or hex with weights), `rendering_speed` FLASH/TURBO/DEFAULT/QUALITY, `magic_prompt` AUTO/ON/OFF and `seed`. Turn magic prompt OFF when you've written a shot list, or it rewrites your prompt.
- **Strengths:** the best lettering of any generator; layout-aware posters; "describe" to reverse-engineer a ref into a prompt.
- **Use it for:** lockup and sign sketches and poster composition studies. The final type is still set by hand.

### Recraft

- API base `https://external.api.recraft.ai/v1` (`POST /images/generations`, OpenAI-compatible). Default model `recraftv4_1`; `recraftv4_styles` when style references are attached; vector models such as `recraftv3_vector` return SVG. Prices run from $0.007 per image (V4.1 Flash V2) to $0.30 per Pro vector image; vectorize $0.01-0.04, remove background $0.01, style creation $0.005.
- **Consistency:** `POST /styles` turns 1-5 brand images into a reusable `style_id`; `colors` takes an array of preferred colours plus a background colour. That's the closest thing to a brand lock in any API.
- **Use it for:** icon sets, spot illustrations and vector brand graphics that must share one style. Check every SVG for stray nodes and open paths before it ships.

### ByteDance Seedream (images) and Seedance (video)

- On fal: `fal-ai/bytedance/seedream/v4/edit` (multi-ref edit), `bytedance/seedance-2.0/fast/{text,image,reference}-to-video` at $0.2419 per second of 720p, and `bytedance/seedance-2.5/us/...`. On BytePlus ModelArk and the Lumina CLI: Seedream 5.5 and Seedance 2.5 flash / 2.0 Mini (credit prices move; run the provider's estimate command first).
- **Strengths:** accepts real faces and adult scenes that Gemini's filter refuses; strong identity from 2-3 selfies; first/last-frame video.
- **Weaknesses:** brand or product names in a video prompt come back as a "sensitive information" risk refusal (describe the gear generically); some front-ends stamp an "AI" badge and a logo on every output (crop or inpaint them before re-feeding a frame, or the marks stack); a minimum clip length of about 4 s on some tiers.
- **Use it for:** character sheets from real selfies, start frames, image-to-video when Gemini refuses.

### Midjourney

No public API (unverified; it has never offered one, and automating the Discord or web app breaks its terms). Route: write the prompt, the owner pastes it in and sends back the image. MJ dialect is terse, comma-separated and parameter-driven (`--ar 4:5 --style raw --sref <url> --cref <url> --seed`). Record the output with `provenance.py add <file> --provider midjourney --model "midjourney <version shown in the app>" --prompt "<the prompt you gave>" --kind manual` (`--model` and a prompt are required). Use it for mood and style exploration when the owner already pays for it.

### Hugging Face Spaces (free GPU)

Free ZeroGPU Spaces cover FLUX.1-schnell and dev, FLUX.1-Kontext (edits), Z-Image-Turbo, LTX image-to-video and many more. `gen_image.py --provider hf --model <owner/space>` fills the Space's inputs from `/gradio_api/info` by parameter name. Quota and queue priority scale with account tier (above). One finished run reserves more quota up front than it burns, so short requests stretch the day further. Never upload private photos to a public Space.

### Local

- **mflux** (Apple Silicon, MLX): `uv tool install --upgrade mflux`. It ships CLIs per model: `mflux-generate-z-image-turbo` (Z-Image, 6B, fast and realistic), `mflux-generate-flux2` / `-flux2-edit`, `mflux-generate-flux3` / `-flux3-edit` (FLUX 3 Image Klein, up to 10 reference images), `mflux-generate-kontext`, Krea 2 and more. Flags include `--prompt --width --height --seed --steps -q 8 --output`. The first run downloads the weights (several GB). Free, private and unmetered. Check each model's licence before using its output on anything sold: some are non-commercial. `gen_image.py --provider mflux` runs text-to-image only (default `z-image-turbo`, called as `mflux-generate-<model>`); it does not pass `--ref`, so it is never picked by `auto`. For edits or reference images, run the `-edit` CLIs by hand and log them with `provenance.py add`.
- **ComfyUI:** node graphs on a local or rented GPU. Use the official templates exported to API format, and validate the graph before paying for GPU time. It's the only route to ControlNet, LoRA stacks and exact repeatability across a batch.

## 3. Video

| Model | Where | Price (checked) | Strength | Watch out |
|---|---|---|---|---|
| Gemini Omni Flash `gemini-omni-1.2-flash` | Gemini API (paid only), Gemini app | ~$0.07/s at 720p ($0.70 per 10 s), $0.023/s at 360p, $0.104/s for 1080p upsampled | up to 15 s with native audio; keyframes, extension, character consistency | the face filter (above); drifts likeness after a location change; ignores Portrait sometimes, so ffprobe every clip |
| Seedance 2.0 fast / 2.5 | fal, BytePlus/Lumina | $0.2419/s at 720p (2.0 fast on fal) | accepts real faces, first/last frame, reference-to-video | brand names trigger a risk refusal; watermark on some front-ends |
| Seedance 2.6, 2.6 flash | Lumina CLI, Higgsfield | Lumina, no video input (CLI schema, 2027-01-01): full 49 credits/s at 720p, 121 at 1080p, 194 at 4K; flash 10 at 480p, 20 at 720p, 41 at 1080p | several timed shots in one clip, steady likeness from sheets, native audio | prompt limit 15,000 characters on Lumina; no 480p on the full model, so draft on flash |
| Kling v3 Pro | fal | $0.112/s audio off, $0.168/s audio on | strong motion and physics | price adds up fast on rerolls |
| LTX image-to-video | HF ZeroGPU Space | free daily quota | real still -> moving clip with audio, about 22 s per clip | width and height must divide by 64; artefacts in the last 0.5-1 s, so trim the tail |
| Wan 2.2, HunyuanVideo, LTX open weights | local or rented GPU via ComfyUI | GPU hourly | no per-second cost, full control | 16-24 GB of VRAM quantized; destroy the instance when done |

Rules: image-to-video from a real frame beats text-to-video for anything that must look like the real product. Text-to-video is for atmosphere and B-roll only, never an app screen or a real person's face. One action per clip (on Seedance 2.5/2.6 with timed shots: one event per beat, `directed-video.md` §2), and every prop must already be in the start frame. Review contact sheets before cutting: `sheet.py --fps 8` for a single AI clip or any range of 30 s or less, `--fps 1` for a whole reel. Prompt rules live in `prompt-craft.md` section 3. If installed, `social-reel-production` and `colab-video-factory` carry the full playbooks.

## 4. 3D

1. **Existing assets first:** Poly Haven (CC0), Kenney (CC0), the Meshy community library, Sketchfab (filter by CC0 / CC BY). If installed, `game-asset-sourcing` handles licence-clean downloads. Why: a good existing model beats a generated mesh on topology and saves credits.
2. **Meshy** (API needs a Pro plan; the credit calculator shows 30 credits for a default image-to-3D: 20 mesh + 10 texture). Current model `meshy-7.5`; `meshy-7` stops doing 3D generation on 2026-12-31. Also does rigging, animation, remesh and retexture. Check the balance before and after each run, and log it.
3. **fal 3D:** `fal-ai/hunyuan-3d/v3.1/pro/image-to-3d` ($0.375 per generation, +$0.15 for PBR), Hyper3D Rodin v2.5, Trellis-2. NVIDIA's hosted `microsoft/trellis` timed out in testing.
4. **Blender headless** for look-dev, renders and fixes. Input for image-to-3D: one clean front 3/4 view on a plain light-grey background, the full object with margin, the material stated. Judge rig and animation fitness separately from looks. If installed, `blender-core` and `blender-asset-qa` gate the mesh.

## 5. Audio

- Licensed libraries named in the house file come first, then CC0 and CC BY libraries. If installed, `real-sound` builds soundtracks and `earshot` judges the mix.
- Lyria 3.5 (`lyria-3.5`, Gemini API): $0.08 per full song, paid only. `lyria-3-clip-preview` is $0.04 per 30 s clip.
- fal hosts ElevenLabs music, SFX and TTS, MiniMax Music 2.x, Lyria 3 and ACE-Step (prices on each model page).
- Suno has no official public API (unverified); the owner generates and you write the prompt.

## 6. Prompt dialects in one table

| Model family | Length | Style | Refs | Negatives |
|---|---|---|---|---|
| Nano Banana | 1-3 short paragraphs | conversational, scene plus camera | inline images, labelled "image 1 = style only" | phrase positively |
| GPT Image | instruction list | "Keep X. Change Y. Exact text: '...'" | `image[]` multipart, markup image | "do not change" sentences |
| FLUX | 40-80 words | shot list, main subject first | none on the free routes | not supported: describe what IS there |
| Ideogram | short; quoted text | poster or graphic language | style codes, remix image | `negative_prompt` field |
| Recraft | short | style keyword + subject | `style_id`, colours array | n/a |
| Midjourney | terse tags | comma list + parameters | `--sref`, `--cref` (unverified) | `--no` |
| Seedance / Omni video | time-coded beats | "0-3 s ... 3-7 s ..." | start frame, @-tagged cast | "nothing else appears or disappears" |

## 7. Consistency techniques

- **Style lock with a reference image first.** Generate or pick one hero frame, approve it, then pass it as image 1 ("style reference only") on every later call. Text-only style descriptions drift by frame 3.
- **Character sheet before scenes.** One full-body front, 3/4 and profile sheet on plain grey, approved first, then used as the character ref everywhere. List the visible traits (hair part, brows, build, outfit) in words while making the sheet, and add "do not slim or idealise". In shot prompts, point at the approved sheet for the face and describe only the outfit (`directed-video.md` §2).
- **Edit chains instead of rerolls.** In Nano Banana or GPT Image, edit the accepted image with "keep everything exactly the same, change only: 1... 2... 3...". Batch every pending tweak into one edit. A reroll throws away what the owner already approved.
- **Identity vs style labels.** "IDENTITY ONLY from images 2-4: don't copy their photo style or background." Without it the strongest image's style wins.
- **Never attach a stand-in person.** A generated or stock face in a storyboard frame gets copied over the real subject.
- **Seed control.** Fix the seed to compare one variable at a time (lens, light). Change the seed and the prompt together only when you want a new composition. NVIDIA, fal, Ideogram, HF Spaces and mflux take seeds; Gemini and OpenAI are not reliably reproducible.
- **Brand style objects.** Recraft `style_id`, Ideogram style codes and colour palettes, MJ `--sref`. Store the id in the brand book.
- **Counts and geometry in words.** "exactly ONE mirror", "a 2.0 m counter along the far wall". Models duplicate furniture and ignore relative directions otherwise.
- **Same model for one set.** Mixing generators inside one carousel or icon set shows. Pick one for the set and record it.

## 8. Quota, failure and switching rules

- **On a quota error, switch models. Don't sleep until the reset.** 429, `RESOURCE_EXHAUSTED`, a ZeroGPU "exceeded your quota" message or a NVIDIA 404 `Function ... not found`: move to the next route at once (`gen_image.py --provider auto` does this) and tell the owner which model made what.
- Stop a batch at the first 429; don't retry every image into the same wall. If the better model is worth waiting for, read the reset time and schedule one job after it, and keep delivering from the fallback meanwhile.
- A timeout is "unproven", not "unavailable". Retry once, then switch.
- **One route failing is not the generator being out.** A model usually has several routes: the API key, a subscription CLI (`agy`), the subscription's own app or web page the owner drives by hand, a free Space. A 429 on the API or an exhausted `agy` pool says nothing about the subscription app, which often has a separate and bigger pool. Before telling the owner "Nano Banana is out" (or any model), list each route you tried with its result, and name the routes you didn't try, including "you can paste this prompt into your subscription app". Why: an owner who pays for a plan reads "out" as "my plan doesn't work" and may stop using the right tool. The trade-off: hand-driven routes cost the owner's time, so offer them, don't assume them. Record the owner's routes in the house file's "Tools and routes" (no personal paths, no keys).
- Content filter: shorten the prompt, drop brand, platform and celebrity names, describe gear generically. One reword, then route to a provider whose policy fits the content. Never route around a filter that exists for a real safety reason.
- Run parallel jobs only where the provider allows it (one active task per account on some video front-ends). Collect outputs by job or session id, never by "newest file".

## 9. Cost discipline and provenance

- Before any paid run, print the estimate (`gen_image.py` does), compare it with the job's size, and get a yes. Check the balance before and after on credit systems (Meshy, Lumina, Recraft units).
- Lock cheap things first: character sheet and keyframes (images) before video seconds, a test clip at the shortest length before the full render.
- Every generated file gets a `provenance.json` entry in its own folder: model, provider, date, prompt, refs, sha256 of the raw bytes (`gen_image.py` writes it; `provenance.py add` for manual routes; `provenance.py verify` before shipping). `qa_gate.py --sold` fails without it.
- Model licences differ: check the model card before selling output from open weights (some are non-commercial), and never put third-party logos or trade dress in sold work.

## 10. Worked example: a merch tee graphic, size M, no paid keys

1. `doctor.py` says: image gen = hf Space (anon) + mflux; no edit route; Blender present.
2. Real refs come first (`ref_search.py --query "risograph gig poster" --licence any`, plus scene flyers from the house file). 18 refs, 4 families, avoid group named.
3. Synthetic refs: 4 FLUX material studies of two-colour riso overprint (different paper, ink pair, registration error, grain scale), labelled `kind: synthetic` (`synthetic-refs.md`). They teach the ink behaviour; they don't count toward the 15.
4. Directions are drawn as vector shapes in code or Blender, not generated, because a tee needs clean separations: a generated raster with fake halftone won't screen-print.
5. If the owner later adds a Gemini key with a yes to spend: use Nano Banana 3 `svg_layering` for one layered sketch to compare, at about $0.05 a frame.
6. Provenance: the final art is hand-built, so `provenance.py add art.svg --provider manual --model n/a --prompt "n/a" --ref refs/...`, with the synthetic studies listed as refs.

## 11. What to check on every generated image (before it goes anywhere)

| Failure | Where it shows | Fix |
|---|---|---|
| Fake or misspelled lettering, pseudo-logos | signs, labels, screens, tees | OCR + 100% crop; wrong letters: edit-chain or regenerate; small print or a model that can't spell: "blank label", set real type later |
| Hands, jewellery, teeth | any person | crop, edit-chain that region only, or use a real photo |
| Plastic skin, symmetrical "AI face" | portraits | lower stylisation, real identity refs, film stock + grain words |
| Geometry drift in edits | rooms, products | "KEEP the exact camera angle and every window/door", counts in words |
| Upscale mush | everything at 1K | generate at the target tier, never upscale a draft into a final |
| Watermark or badge (front-end apps) | corners | crop or inpaint before re-feeding; never ship it |
| Duplicated objects | furniture, props | state the exact count and position |
| AI-violet / neon default palette | "futuristic", "tech" prompts | give hex or named pigments from the brand tokens |

Then run `qa_gate.py`, view at a 100% crop, and crit against `critique.md`.

## 12. The tool

```
uv run scripts/doctor.py                                   # what this machine has
uv run scripts/gen_image.py --list                         # routes, usable here or not
uv run scripts/gen_image.py --prompt-file shot.txt --aspect 4:5 -n 4 --out make/            # free route first
uv run scripts/gen_image.py --provider gemini --ref refs/04.jpg --prompt-file p.txt --image-size 2K --dry-run
uv run scripts/gen_image.py --provider agy --ref refs/04.jpg --prompt-file p.txt --aspect 3:4   # subscription, no key
uv run scripts/gen_image.py --provider gemini --ref refs/04.jpg --prompt-file p.txt --image-size 2K --yes-spend
uv run scripts/provenance.py verify make/
```

## 13. Subscription CLIs (Nano Banana without an API key)

**Routes to one model, and what each failure means.** Check them in this order before reporting a model as out (§8):

| Route | Who drives it | Quota | A failure here means |
|---|---|---|---|
| Gemini API key (`--provider gemini`) | the agent, paid, `--yes-spend` | API billing | the API route only |
| `agy` subscription CLI (`--provider agy`) | the agent, headless | the subscription's agent image pool, small, shared by every agy caller | the agy pool only; the app may still work |
| The subscription's own app or web page | the owner, by hand (the agent writes the prompt) | the app's own pool, often bigger | the plan's daily limit is really spent |
| Free Spaces / other providers (`hf`, `nvidia`) | the agent | per-day free quota | that free route only |

Other subscriptions (ChatGPT, Midjourney) follow the same pattern: a CLI or API route the agent drives, and an app the owner drives. Write the owner's real routes in the house file, never a personal path or key.

A Google AI plan (Pro/Ultra) has no Gemini API image quota, but the **Google Antigravity CLI** (`agy`) runs an agent that owns a built-in Nano Banana `generate_image` tool. `gen_image.py --provider agy` drives it headless: no window, no browser, no focus change. `auto` tries it right after a paid Gemini key (which needs `--yes-spend`), so on a subscription-only machine it is the first route and the only free one that takes reference images.

**How the route works** (what `gen_image.py` does, so you can do it by hand if needed):
1. Makes an empty temp workspace, copies each `--ref` into it as `ref_01.<ext>`, `ref_02.<ext>`...
2. Runs `agy -p "<instruction>" [--model "<driver>"] --sandbox --dangerously-skip-permissions --output-format json --print-timeout <N>s` with stdin from `/dev/null`, in its own process group. The instruction asks for exactly N images at an aspect from the tool's list, names the ref files in order, wraps your prompt in `<<< >>>`, and says: copy each output in here without re-encoding, touch nothing outside this folder, no Python imports, no URLs, no browser (a stuck run once ran `import antigravity`, which opens a web page).
   agy runs with `--sandbox` in a fresh temp folder holding only the needed files; see [SECURITY.md](../SECURITY.md) for the remaining prompt-injection risk.
3. Collects the images from the workspace; if the agent skipped the copy, takes the raw file from agy's per-conversation folder `~/.gemini/antigravity-cli/brain/<conversation_id>/` (override with `AGY_BRAIN_DIR`).
4. No image + quota words (`429`, `RESOURCE_EXHAUSTED`, `exhausted your capacity`, `No capacity available`, `Too many requests`) in the reply or the conversation transcript = quota error, so `auto` moves to the next route at once. Timeout kills the whole process group (orphaned agy runs block later calls).
5. Provenance: `provider: agy`, `model: "gemini-image via agy (unverified id)"`, plus `agy_driver` and `agy_conversation`. `--model` on this route picks the **driver chat model** (names from `agy models`), not the image model; leave it off and agy uses its own current default.

**What testing showed (December 2026, macOS, a Google AI Pro account):**

- `agy --help`: print mode `-p`, `--output-format text|json|stream-json`, `--print-timeout`, `--model`, `--mode`, `--sandbox`, `--dangerously-skip-permissions`, `--add-dir`; subcommands `models`, `usage`, `login`. There is no image flag: images only happen through the agent's tool.
- `agy models` lists driver chat models only; no image model is listed. Names change between agy releases, which is why `gen_image.py` no longer pins one.
- `agy usage` prints the chat quota as a weekly and a five-hour percentage remaining. It spends nothing and `doctor.py` reads it. The image pool is separate and not shown.
- A one-shot text prompt from an empty folder took about 80-90 s and returned a 1024x1024 JPEG in the brain folder. When the prompt asked for `.png`, the agent re-encoded it, hence the "keep the tool's own format" line in the instruction.
- The tool's `AspectRatio` accepts only 1:1, 2:3, 3:2, 3:4, 4:3, 9:16 and 16:9; a 4:5 request came back 3:4, so the script snaps to that list.
- With `--ref`, the transcript shows `generate_image` called with the copied ref paths in `ImagePaths`: refs reach the image model.

**Limits and failure modes:**
- The image model id is never reported. The agent's own summary said "Nano Banana (`generate_image`)"; C2PA says only "Google Generative AI". Don't claim a version.
- The driver agent rewrites your prompt before calling the tool. Precise wording (counts, positions) can drift; check the output, and put the hard constraints in short plain sentences.
- No seed, no 2K/4K control: outputs came back at about 1 MP (1024x1024, 864x1152; 1376x768 for 16:9 in older runs). Fine for refs and comps; not a delivery size.
- One call at a time. Parallel `agy -p` calls hang. Batches of N go in one call (the agent retries frames itself) and take about 1.5-2.5 min per image.
- The image quota is small and shared by every agy caller on the account. A spent quota names its reset ("Your quota will reset after <h>m<s>"); report that time, don't loop.
- A driver name not in `agy models` prints the list and exits 0 with no file. The script reports "agy rejected --model".
- Not signed in: only the owner can fix it (`agy` once, interactively, browser sign-in). Never script the sign-in.

**Other subscription CLIs checked:**
- `gemini` (Gemini CLI, npm): not a route for subscription images. Consumer-account sign-in is reported to fail with `IneligibleTierError: UNSUPPORTED_CLIENT` (unverified), and with an API key it is the paid Gemini API anyway. Use `--provider gemini` with a key, or agy with a subscription.
- Consumer web apps (`gemini.google.com`, ChatGPT, Midjourney) on the same plans often have bigger image pools, but they need a logged-in browser. The owner uses them by hand: the agent writes the prompt, the owner pastes it and sends back the image, and the agent logs it with `provenance.py add --kind manual`. The agent's own routes are official CLIs and APIs (agy, the Gemini API). No scripted driving of logged-in web apps: it breaks most terms of service and puts the owner's account at risk.

**What two test refs looked like** (Gemini via agy, not shipped): a pear and, from it as style ref, a glass bottle; pink and teal on grey speckled paper with a halftone. The style ref carried over cleanly (same paper, same offset fringe, same violet), with no pear left in the bottle frame and no stray text. Two weaknesses a riso printer would spot: the "misregistration" is one uniform shift of the whole outline (pink left, teal right), which reads as a digital RGB split, not drifting drum registration; and the pink-over-teal overlap renders as a flat third violet ink instead of two halftones mixing (the prompt did ask for "a dark violet where they overlap", so ask for the halftone mix explicitly next time). Ink starvation showed only as faint streaks on the pear's left side. Lesson: good for palette and paper studies; for real riso texture use a scan.

## Sources

- Google Gemini API docs: Nano Banana image generation, models, pricing, Imagen shutdown notice, ai.google.dev/gemini-api/docs (checked 2026-12-11)
- OpenAI image generation guide and pricing, developers.openai.com/api/docs (checked 2026-12-11)
- NVIDIA NIM API reference for black-forest-labs flux.1-dev and flux.2-klein-4b, docs.api.nvidia.com (checked 2026-12-11)
- fal.ai model pages and docs (flux/dev, nano-banana-pro, seedance-2.0, kling v3, hunyuan-3d), fal.ai and docs.fal.ai
- Ideogram API v2 docs, developer.ideogram.ai; Recraft API reference and pricing, recraft.ai/docs
- Hugging Face Inference Providers pricing and ZeroGPU docs, huggingface.co/docs
- Meshy API pricing, docs.meshy.ai; mflux README, github.com/filipstrand/mflux
- Working notes from local companion skills (not public; see `companions.md`) on NVIDIA catalogue probing, free AI video, photo edit chains and character kits. Paraphrased.
- Google Antigravity CLI (`agy`): `--help`, `models`, `usage` and three live image runs in December 2026; agy pitfalls (parallel hangs, quota reset text, the `import antigravity` browser trap) from a local companion skill.
