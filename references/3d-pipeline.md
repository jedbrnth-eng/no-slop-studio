# 3D pipeline: from brief to a shipped render

The 3D route for design work: product hero shots, brand mascots and characters, props for reels, 3D type, small scenes, merch and packaging mockups, and game or app assets. It covers where the model comes from, how to process it headless, how to light and shoot it so it doesn't read as CG, and how to log what you used.

Tools in this repo: `scripts/assets.py` (free CC0 libraries + provenance + licence gate), `scripts/meshy.py` (Meshy API, dry-run by default), `scripts/blender_render.py` (headless import, scale, light, hero, turntable, clay, face close-ups). If installed, the `blender-core`, `blender-asset-qa` and `blender-workflow-recipes` skills go deeper on modelling and mesh QA, and the official Meshy plugin skill (`meshy-3d`) drives Meshy through MCP. Everything below works without them.

## 1. What the deliverable needs

Decide this before sourcing anything, because it sets the polycount, texture size and file format.

| Deliverable | Typical output | Mesh budget | Textures | Notes |
|---|---|---|---|---|
| Product hero still (web, print, social) | 2048-4096 px PNG + RGBA layer | no hard cap; 50k-2M is fine | 4K on anything filling >40% of frame | close-up detail matters; no decimation on the hero |
| Turntable / 360 for reels | 48-120 frames, MP4 | under ~500k for render speed | 2K | one rotation in 4-6 s at 24-30 fps |
| Brand mascot / character still | stills in 2-4 poses | 30-150k | 2-4K | face and hands checked at full size (section 9) |
| Mascot that animates | rigged GLB/FBX + clips | 15-60k tris | 2K | A-pose or T-pose at source; rig verified in file |
| Props for a reel or scene | GLB per prop | handheld 3-8k, furniture 15-60k, trees ~100k | 1-2K | decimate scans; cap textures before long renders |
| 3D type / logo extrusion | Blender-built from the real outlines | n/a | procedural | generated 3D lettering drifts from the real font and mark, so build from the real outlines; a generated version is a look study unless OCR and a 100% crop pass |
| Merch / packaging mockup | stills on real-looking materials | low | 2-4K | the artwork goes on as a texture from the real print file |
| Web / AR viewer | GLB under 5 MB, USDZ for iOS | under 30k, 1-2 materials | 1-2K, WebP/KTX2 | test in `<model-viewer>` or Quick Look |
| Game or app asset | engine format (Godot GLB, Unity/Unreal FBX) | hero 15-30k, NPC 5-15k, prop 300-3k | 1-2K | not "game-ready" until LODs, collision, pivot and scale are done |

## 2. The decision ladder

Go down the ladder and stop at the first rung that meets the bar. Write one line in the job notes for each rung you skip and why: "no CC0 kettle with a 3/4 spout in Poly Haven, ambientCG or Meshy community, so generating".

0. **The owner's own assets.** Real product CAD, a previous model, photos of the real object. A real product must be the real product: a generated lookalike of a client's product is a fake.
1. **Free licence-clean libraries** (`references/free-assets.md`): Poly Haven, ambientCG, Kenney, Quaternius, Khronos samples, Smithsonian 3D. Script: `assets.py polyhaven search "camera" --type models`. Hand-made, CC0, consistent scale, clean UVs. The best default for props, HDRIs and materials.
2. **Meshy community library.** A very large pool of user-published Meshy models, CC0 per Meshy's terms, downloads cost no credits (section 4). Best for one-off props, characters and odd objects the CC0 libraries don't have. Quality varies a lot: curate by eye.
3. **Meshy generation** (text, image or multi-image to 3D, plus texture, remesh, rig, animate). Costs credits. Best when the object must match a specific design (the brand mascot, a concept you drew) or nothing in rungs 1-2 fits (section 5).
4. **Blender build** (procedural or modelled). Best for anything geometric or exact: 3D type, logos, packaging dielines folded into boxes, bottles from a profile curve (Screw modifier), architecture from plans, abstract brand shapes. Often faster and always cleaner than generating these.

Rungs 3 and 4 combine well: generate the organic part (a creature, a food item), build the exact part (label, cap, type) in Blender, and assemble.

## 3. Free library route (quick)

```
uv run scripts/assets.py polyhaven search "studio" --type hdris
uv run scripts/assets.py polyhaven get studio_small_03 --res 1k --out assets/
uv run scripts/assets.py polyhaven search "camera" --type models
uv run scripts/assets.py polyhaven get Camera_01 --res 4k --out assets/      # gltf + textures
uv run scripts/assets.py ambientcg search concrete --type material
uv run scripts/assets.py ambientcg get Concrete049 --res 2K-JPG --out assets/
uv run scripts/assets.py manifest assets/ && uv run scripts/assets.py verify assets/
```

Every `get` writes `provenance.json` beside the files (sha256, source page, author, licence). Pick the texture resolution from the deliverable, not the default: 1K textures on a model that fills half of a 2048 px frame are magnified ~1.3x, and `qa_gate.py` failed exactly that render as "upscaled". The same shot with 4K textures passed (section 12).

CC0 clears copyright, not trademarks. The Poly Haven camera in the worked example has a real brand name and lens markings engraved in its textures. Fine for a test; for a client deliverable, paint them out in the texture or pick another model.

## 4. Meshy community library (free, needs an account)

Facts checked on meshy.ai on 2026-12-10: community models are CC0 per Meshy's Terms of Service, and CC0 there "does not grant any rights to third-party works, characters, or trademarks". Browsing is open; downloading needs a Meshy account. Free plans get a limited number of community downloads a month, Pro and above are unlimited. Downloads spend no generation credits. Formats on offer include GLB, FBX, OBJ, STL, USDZ, 3MF.

How to use it without breaking anything:
- **The owner downloads by hand** in their own logged-in browser; the agent searches the open pages, proposes the models (URL, why, face count) and logs whatever comes back. No scripted driving of the logged-in site. Shell access to Meshy's web API is behind Cloudflare; that is a signal to ask the owner, not to work around it.
- **Never** decrypt the in-page preview (`model.meshy`), read or copy session tokens or cookies, or bulk-scrape the account. A downloader that reads the token is a credential decision for the owner, not for the agent.
- Pages: `https://www.meshy.ai/3d-models/<id>` redirects to `https://www.meshy.ai/posts/<postId>`. Tag pages: `https://www.meshy.ai/tags/<tag>`. Single lowercase tags (chair, lamp, bottle, robot) filter better than free text. `uv run scripts/meshy.py community <url>` prints the route and a provenance template.
- The download panel remembers the account's last format. Set GLB every time, or you get an FBX zip.
- Search by the object, not the theme: "ashtray", "rocks glass", "bar stool" finds more than "bar props". Add "realistic" or an era ("1970s desk lamp") because most results are cartoon or stylised.
- Curate by eye, not by title: build a numbered contact sheet of thumbnails, view it, then re-render your picks in a small verify sheet before queuing (index misreads of ±10 happen on downscaled sheets). The downloaded file can carry a different name than the post.
- Queue ~20% spares. Roughly 1 in 7-9 community picks gets dropped in processing: melted textures, million-face scans that blob when decimated, lettering or real emblems modelled into the geometry, models too low-poly for the shot.
- Raw downloads run 0.1-3M faces and 20-90 MB. Keep them in an inbox folder outside the repo; commit only the processed GLB plus its provenance row.
- Log each one in `provenance.json`: post URL, author nickname, `CC0-1.0`, face count. Flag "Uploaded model" posts as origin-unverified.

## 5. Meshy generation (paid credits)

### Two ways in
- **MCP (preferred inside an agent host that has it):** the official Hermes plugin `meshy` in NousResearch/hermes-official-plugins runs Meshy's own MCP server (`@meshy-ai/meshy-mcp-server`, pinned 0.6.5 in plugin v0.5.1; npm latest was 0.6.13 on 2026-12-10). Tools include `meshy_text_to_3d`, `meshy_image_to_3d`, `meshy_multi_image_to_3d`, `meshy_get_task_status`, `meshy_download_model`, `meshy_remesh`, `meshy_retexture`, `meshy_rig`, `meshy_animate`, `meshy_list_animations`, `meshy_convert`, `meshy_resize`, `meshy_uv_unwrap`, `meshy_check_balance`. The host asks the user before every paid call and stops at a per-chat spend limit (200 credits by default). If a call comes back "not approved", stop and say what you would run and its cost; never look for a way around the gate.
- **REST (any agent with a shell):** `scripts/meshy.py`. Dry-run by default; prints the request and a credit estimate; sends only with `--yes-spend` and refuses above `--max-credits` (default 60).

### API facts (checked against docs.meshy.ai, 2026-12-10)
- Base `https://api.meshy.ai/openapi/v2`, header `Authorization: Bearer <MESHY_API_KEY>`. The API needs a Pro plan or higher. Keys from `https://www.meshy.ai/developers/keys`.
- Create: `POST /text-to-3d`, `/image-to-3d`, `/multi-image-to-3d` return `202` with the task object (`id`, `status: PENDING`) and a `Retry-After` header.
- Read every task on `GET /tasks/{id}`; wait `Retry-After` seconds (5 if missing) between polls; stop on `SUCCEEDED`, `FAILED`, `CANCELED`. Results are in `output` (`output.model_urls.glb`, `output.thumbnail_url`, `output.face_count`). There are no per-endpoint read routes on v2.
- Signed links expire 3 days after the task finishes, and Meshy deletes API outputs after 3 days on non-Enterprise plans. Download at once.
- `GET /balance` is free. Rigging: `POST /rigging` (optional `/rigging/check` for 1 credit first), animation `POST /animations`. Remesh, retexture, convert, resize, UV unwrap are their own endpoints. `scripts/meshy.py` wraps only text-to-3D, image-to-3D, status, download and balance; rigging, animation, remesh and retexture need the Meshy MCP server or the REST API directly.
- v1 is deprecated: v1 endpoints with a v2 version stop on 2027-03-15, and so do text-to-3d `mode: preview/refine` requests. Make new models in one call.
- A create that timed out may still exist and be billed: list recent tasks (`GET /tasks?type=<type>`) before resending.

### Model pairs (Meshy's own "choose by project" table, condensed)

| Job | `ai_model` | `texture_model` | Credits (2K tex) |
|---|---|---|---|
| Product render, cinematic hero prop | `meshy-7.5` (= `latest`) | `meshy-7` (PBR, up to 8K) | 30 (8K: 35; Ultra geometry +5) |
| Character to rig and animate, budgeted game asset | `meshy-t2.5`, `target_polycount` 100-30,000 | `meshy-n1` | 15 |
| Many cheap props | `meshy-t2` (100-15,000, default 4,000) | `meshy-n1` | 15 |
| Quad mesh to edit or subdivide | `meshy-t3-preview` (quads, 100-15,000) | `meshy-7` or `meshy-6-lite` | 20 |
| Real object from 2-4 photos | `meshy-7.5` on multi-image | `meshy-7` | 30 |
| Hero plus a baked low-poly twin | `meshy-7.5` + `add_low_poly` | `meshy-7` | 40 |
| Cheap drafts | `meshy-6-lite` | `meshy-6-lite` | 15 (mesh only 5) |

Mesh-only prices: 20 for 7.5/7.1/6, 5 for 6-lite/t2/t2.5, 10 for t3-preview. Retexture 10 (8K 15), remesh 5, rig 5 (includes walk and run clips), animation 3 per action, convert 1, resize 1. Pin a fixed model name (`meshy-7.5`, not `latest`) when results must be reproducible. `meshy.py` validates the combinations the API rejects (PBR with `meshy-n1`, quads with t2/t2.5, 4K/8K textures with anything but `meshy-7`, out-of-range polycounts) before anything is sent.

### Rules (distilled from the official meshy-3d skill)
1. Pick the scenario, format and detail level before the first paid call: `target_formats` is fixed at creation.
2. State the tool, model, credits and surcharges, and get a yes. The host's approval prompt is the second gate, not the first.
3. Submit once; keep the task id; poll, never re-create on doubt.
4. Report what the file holds, not what the task claims: count triangles in the downloaded GLB, and call it rigged only if the file has skinned meshes, animated only by naming its clips.
5. A download is not "game-ready": no LODs, no collision mesh, pivot and scale may need fixing.
6. Smart Topology (t2/t2.5) holds up for game assets at distance but smooths engraving and fine bevels, can drop thin parts (cloth tails), and returns several open parts. Use Standard for close-ups, renders and print.
7. Rigging needs a textured humanoid (or a quadruped with `animation_type: quadruped`) at 300k faces or fewer. Rigs have no finger bones: grips need a separate hand pose.

### Prompt craft for generation

**Text to 3D.** Describe one object, its materials and its construction, not a scene or a mood. Up to 800 characters.
```
Subject: a pour-over coffee dripper, single object, centred, upright
Form: conical cone with 12 vertical ribs inside, flat round base 11 cm, side handle loop
Materials: matte glazed stoneware, slightly speckled, unglazed foot ring
Detail: crisp rim edge, one 4 mm drip hole, no text, no logo
Style: realistic product, not stylised, not cartoon
```
Leave out lighting, camera, background and adjectives like "beautiful". Ask for "no text, no logo": mesh generators can't hold letterforms in geometry, and the real mark goes on later as a texture or a composite from the vector master.

**Image to 3D: the input image decides the result.** Generate or shoot the input deliberately:
- One object, full silhouette in frame with ~10% margin, nothing cropped, nothing overlapping it.
- Clean front or front three-quarter view at eye height, long lens look (no wide-angle distortion), orthographic-ish.
- Plain neutral background (light grey or white), soft even light, minimal cast shadow, no strong reflections or rim glow baked in.
- Characters: full body, arms slightly away from the body (A-pose) or T-pose if it will be rigged, feet visible, neutral expression, no hair or cloth hiding the hands.
- Real product: a real photo of the real object beats any generated image of it.
- JPG/PNG/WebP, at most 20 MB, at least 32 px a side. `image_enhancement` (default on) cleans the input; turn it off when the input is already a clean render you want followed exactly.
- Crops from a busy poster or banner give clipped, cluttered models. Make a clean single-figure image first.

**Multi-image to 3D** (2-4 images): same object, same colours, front view first; with `meshy-7.5` the extra views can include top and bottom (useful for shoes, vehicles, packaging). Views that disagree give unpredictable geometry.

**Texture.** `meshy-7` with `--pbr` for metal/roughness/normal maps on products; `texture_prompt` (up to 800 chars) or `texture_image_url`, never both. `meshy-n1` paints clean stylised colour from images only (no prompt, no PBR, 2K).

**Topology and polycount.** Budget by use (section 1). Smart Topology lands near, not on, the target (15,000 requested came back 14,860 and 15,929 in the official skill's tests). For a hero close-up, use Standard and decimate a copy in Blender only for the turntable or web version.

**Two-step to save credits:** mesh only first (`--no-texture`, 5-20 credits), render it in clay (`blender_render.py --clay`), approve the form, then retexture the approved task (10 credits). `meshy.py` has no retexture command (it covers text3d, image3d, status, download and balance), so do the retexture step through the Meshy MCP server or a direct `POST` to the REST API. A bad silhouette never gets better with textures.

## 6. Processing in Blender, headless

`blender -b --factory-startup -P scripts/blender_render.py -- --model in.glb --out out/ [flags]`

What it does, in order, and the flag that controls each:
1. **Import** `.glb/.gltf/.fbx/.obj/.usd(z)/.stl` into an empty scene; all objects are parented to one root so transforms apply together.
2. **Inspect:** `render_report.json` records tris, mesh objects, materials, skinned meshes, armatures, actions and every texture size. Read it before judging anything.
3. **Real-world scale** (`--height 0.32` for a 32 cm object). Without it, source units are kept unless the size is implausible (<2 cm or >20 m), then it scales to 1 m and warns. Real scale matters: light falloff, depth of field and shadow softness all depend on it.
4. **Pivot on the floor:** X/Y centred on the origin, lowest point at z = 0. Turntables spin about this point.
5. **Budget** (`--max-tris 60000`): Decimate (collapse) modifiers sized to the budget, applied on export. Decimation is not retopology: it faceted the clay close-up of a 27k model taken to 8k. Never decimate a hero close-up.
6. **Texture cap** (`--max-tex 2048`): resizes in memory. Cut render time ~10x on dense community scans in earlier projects with no visible loss at walking distance.
7. **Export** (`--export processed.glb|.fbx|.obj`) writes the processed copy with modifiers applied. Never overwrite the raw download.

Gotchas:
- glTF imports come in with quaternion rotation; set `rotation_mode = 'XYZ'` before editing Euler angles in your own scripts, or nothing happens.
- Community scans import facing -Y. One yaw convention places them all; confirm on one QA render first.
- Characters: keep the base-colour texture. Meshy faces are painted, not sculpted; stripping to clay erases the eyes, and heavy decimation (~6k) gives shard faces. Decimate gently (~40k) with smooth normals.
- Long headless renders: make them resumable. The turntable loop skips frames that already exist, so a killed run restarts with the same command.
- Never name a script parameter `TZ` or another system variable in the environment Blender reads: an invalid `TZ` crashes Blender at startup.

## 7. Look-dev

### Light
- **Default product rig (3-point, area lights, scaled to the model):** key on the side away from the camera, ~38° up, soft (disk ~2.5x the model radius); fill near the camera side at ~25% of the key, slightly cool; rim from behind at ~100% of the key for the edge highlight. Powers scale with distance squared so exposure holds at any model size. Calibrated so a 0.42-albedo clay sits near 190/255 and a black camera reads black, not grey.
- **HDRI:** studio HDRIs from Poly Haven (`studio_small_03`, `photo_studio_01`, `brown_photostudio_*`) give real reflections on metal and glass. HDRI-only lighting from a studio HDRI gave a hard, near-black cast shadow in the test; `--hdri x.hdr --lights 3point` (HDRI at half strength for reflections and ambient, key/fill/rim on top) gave the best product read. Rotate the HDRI (`--hdri-rot`) to move the brightest reflection off the logo or the face.
- A 1K HDRI is enough when the camera never sees it (it only lights and reflects). Use 4K+ only when it is visible as a background.
- Black, chrome and glass products are shaped by what they reflect, not by light hitting them: big soft sources at grazing angles, and a dark card for a dark edge. White products need a darker background or a rim to separate.
- Colour: key 5000-5600 K neutral-warm, fill slightly cooler. Avoid coloured gels unless the brand palette asks for them.

### Materials
- PBR, metal/rough workflow. Roughness is never 0 (real polish sits ~0.05-0.2); metalness is 0 or 1, not 0.5.
- Base colours stay inside real albedo: nothing darker than ~0.03 or brighter than ~0.9 linear. Pure white or pure black albedo is the first plastic tell.
- Add micro-variation: a roughness map, faint smudges or dust on glossy surfaces, edge wear where hands touch. Perfectly uniform surfaces read CG.
- Brand colours on a product are set in the texture from the brand tokens, then checked in the render with `brand_check.py` against the tokens: AgX and lighting will shift them.

### Camera
| Lens | Use |
|---|---|
| 24-35 mm | environments, rooms, "you are here" shots; exaggerates close objects |
| 50 mm | natural, editorial, a product in context |
| 85-105 mm | product hero, characters, packaging; flattering, minimal distortion (default 85) |
| 135-200 mm | flat, graphic, catalogue-like product; compressed backgrounds |

- Camera height near the product's own eye line (5-15° down) reads premium; high top-down reads catalogue; low angles make it heroic.
- `blender_render.py` solves distance and lens shift on the real vertices, so the silhouette is centred and fills `--fill` (0.8) of the frame. Use `--fill 0.6` to leave room for type, `--aspect 4:5` or `9:16` for social.
- Depth of field: only when it helps. At product scale, f/5.6-f/11 keeps the product sharp; a shallow focus on a whole product reads miniature.

### Colour management and render settings
- View transform **AgX** (Blender 4.x/5.x), look "AgX - Medium High Contrast" by default ("AgX - Base Contrast" for softer, "Punchy" for social). Never "Standard" for lit renders: it clips highlights to flat white and skews saturated colours.
- **Cycles** for heroes, glass, liquids and anything with real reflections or caustics; adaptive sampling with OpenImageDenoise. Measured on Apple Silicon (Metal), Blender 5.2: a 27k-tri product at 2048² took 20-45 s with 128 samples; turntable frames at 32 samples ~22 s each at 2048², so preview turntables at `--res 1024`.
- **EEVEE** for previews, clay passes, stylised looks and long turntables: the same shot rendered in ~2 s at 768². It has no shadow catcher; the script builds the floor shadow from three passes instead.
- Cycles finds the GPU itself (Metal, OptiX, CUDA, HIP, oneAPI) and falls back to CPU.

### 7b. Product craft rules (what makes a render pass as a photo)

Realism is rarely lost on the big shapes. It's lost on edges, surfaces, scale and light (UFO3D; studiokalex). Check
each rule on the clay pass and again on the lit render.

1. **Bevel or fillet every hard edge.** Nothing manufactured has a zero-radius edge: moulding, machining and casting
   all leave a radius, and that radius catches a thin line of highlight. Typical sizes: 0.3-1 mm on small electronics
   and caps, 1-2 mm on boxes and housings, larger on cast or moulded parts. In Blender: a Bevel modifier (2-3
   segments, limit by angle ~30°) plus weighted or hardened normals; or the Bevel shader node for renders only (it
   doesn't export to GLB). Curved parts (straps, handles, tubes) get fillets sized to the real part: SAMCHAN's final
   crit still flagged "tight CAD corners" on the strap bends.
2. **Real-world scale, everywhere.** Model in metres at true size (`--height`), and keep texture scale true: wood
   grain or knit twice too big reads as a toy. Light falloff, depth of field and shadow softness all depend on it.
3. **Material imperfection, felt not seen.** Roughness varies: duller where hands touch, a faint fingerprint layer
   on gloss, dust on upward faces, micro-scratches on metal, slight colour variation across a large painted panel.
   The right amount is one a viewer wouldn't notice until told.
4. **Physically right materials.** Metals take their look from what they reflect: give them an environment or cards.
   Glass and liquid need real thickness and IOR (single-plane glass never works). Wax, skin, soap and thin plastic
   need subsurface scattering. Fabric needs sheen.
5. **Contact shadow and occlusion.** The object sits at z = 0 with a soft contact shadow and darker occlusion where
   it touches, plus a little colour bounce from the surface under it. A floating object or a hard black blob reads
   pasted (§9).
6. **Light like a photographer.** A large soft key close for soft shadows, a fill that doesn't erase the shadow side
   (3:1-4:1), a rim to separate; let shadows fall unevenly and let a coloured card out of frame tint one side.
   Asymmetry reads real; a preset HDRI alone reads preset.
7. **Light linking for control** (Blender 4.0+ Cycles): link a rim or a reflection card to the product only so it
   doesn't light the set, and use shadow linking so set pieces don't block the product's key. Keep the light tree on
   for speed; shadow linking traces extra rays, so expect slower renders.
8. **A camera that acts like a camera.** 50-105 mm, a little depth of field where it helps, highlights that roll off
   (AgX), and fine grain added in comp. Perfect sharpness and zero noise read as CG.

The plastic-CG slop list in §10 is the review side of the same rules.

## 8. Turntables

- `--turntable 48` renders 48 frames of a full turn about the floor centre; frames go to `out/turntable/tt_0001.png...`; with ffmpeg on PATH and 24+ frames it also writes `turntable.mp4` at 24 fps.
- Framing is solved on the swept silhouette (the model at 16 angles), so long parts like straps never clip mid-turn. The first version framed on the unrotated box and clipped the strap in 3 of 8 frames.
- The object turns under fixed lights (studio turntable). Reflections slide across the surface, which is what sells the material.
- 4-6 s per turn for social; 48 frames at 24 fps = 2 s (fast spin), 120 frames = 5 s. Check the loop seam: frame 1 must follow the last frame without a jump.
- Review the whole turn as a contact sheet before encoding: one bad angle (an open back, a missing texture, a face from behind) kills the clip.

## 9. Compositing with real type

3D output is a layer, not the finished design.
- `hero_rgba.png` is the object plus its floor shadow as alpha (straight alpha, shadow as black with density). Place it in the layout engine (HTML/CSS, Figma, a type-aware renderer) over the real background and set real type there. Never ask a generator, PIL or ffmpeg to draw the words.
- `hero.png` is the same shot composited on `--bg` (hex, exact in the output) with the shadow multiplied in linear light, so a brand background colour stays the brand colour.
- Contact shadow is what grounds the object. `--shadow 0.7` sets its density; 0.5-0.8 looks like a real sweep. A product with no contact shadow, or a hard black blob under it, reads pasted.
- Match the light direction of the render to any photo it sits next to. Grade the render toward the brand palette last, and keep whites off pure #FFFFFF.
- For reels, render the turntable with `--transparent` and add the background and type in the edit.

## 10. QA before anyone sees it

Run in this order. Any fail blocks.

1. **Clay pass** (`--clay`): form, silhouette and proportions without textures hiding problems. Lumps, melted areas and missing parts show here first.
2. **Numbers:** `render_report.json` tris vs budget, texture sizes vs on-screen size, dimensions vs the real object.
3. **Faces and hands of every human or mascot** (`--closeup 0.16` renders the top 16% of the height, front and back): judge at full size. Generated and scanned people often have waxy, smeared faces, warped eyes and fixed grins that look fine in a thumbnail and frightening up close. Reject them or push them far into the background. Hands: claymation fingers and fused grips are the usual fail.
4. **Topology and UVs:** if the `blender-asset-qa` skill is installed, run its `qa_check.py` (non-manifold, floating parts, flipped normals, z-fighting); otherwise look at a wireframe render. Stretched or overlapping UVs show as smeared texture in the close-up.
5. **Alpha:** view `hero_rgba.png` over both a dark and a magenta background: no halo, no grey fringe, shadow present but soft.
6. **The image gate:** `scripts/qa_gate.py out/hero.png` (resolution, upscale detection, palette drift, readable text). Then crit the image you viewed (`references/critique.md`).

### The plastic-CG slop list (and the fix)

| Tell | Fix |
|---|---|
| Uniform glossy surfaces, roughness 0, no smudges | roughness maps, micro-variation, edge wear |
| Pure white or pure black albedo | keep base colours inside ~0.03-0.9 linear |
| Floating object, no contact shadow, or a pasted black blob | shadow catcher / floor at 0.5-0.8 density, object resting on z = 0 |
| Flat even light from everywhere, no shadow side | 3-point with a real key-to-fill ratio (3:1 to 4:1) |
| HDRI-only lighting with a hard noon-sun shadow | soften with a large key, or drop HDRI strength under the rig |
| "Standard" view transform: clipped highlights, neon colours | AgX with a look |
| Wide-angle distortion on a product | 85-105 mm |
| Perfect centring and symmetry in every shot | intentional composition; leave space where type will go |
| Generated text, logos or labels on the model | paint them out; apply the real label as a texture from the print file |
| Waxy faces, dead eyes, fused fingers | face close-up QA; reject or recast |
| Bevel-less hard edges catching no light | small bevels (1-2 mm on a product) or weighted normals |
| Overly saturated "AI violet" glow or bloom | none; light with real sources |
| 1K textures stretched over a 2K hero | 4K textures, or frame wider |

## 11. Licence and provenance

Every model, texture and HDRI in a deliverable has a row in `provenance.json` next to it, and the folder passes `assets.py verify` before export.
- Downloads from `assets.py` log themselves (source page, author, licence, sha256).
- Meshy community models: add a row by hand (post URL, author, `CC0-1.0`, face count, "community, no credits").
- Meshy generations: `meshy.py download` writes the row with task id, model, texture model, prompt, `licence: owned` and sha256. Paid-plan users own their unpublished generations; free-plan output is CC BY 4.0 with credit to Meshy (Meshy help centre, checked 2026-12-10).
- Renders: `blender_render.py` appends a provenance entry for every still and `turntable.mp4` it writes (file, sha256, `kind: render`, Blender version and engine, source model, HDRI, settings) unless you pass `--no-provenance`, so `qa_gate.py --sold` can find each hash. Turntable frames are not listed one by one.
- `assets.py manifest <dir>` writes `manifest.json` and `LICENSES.md` (CC BY credits first). Ship `LICENSES.md` with anything that includes CC BY material.
- Trademarks are separate from licences: CC0 does not clear a brand name engraved in a texture, a car's real badge, or a character's likeness.

## 12. Worked example (test run, 2026-12-10)

```
uv run scripts/assets.py polyhaven get Camera_01 --res 1k --out jobs/camera/assets
uv run scripts/assets.py polyhaven get studio_small_03 --res 1k --out jobs/camera/assets
uv run scripts/assets.py verify jobs/camera/assets                         # PASS, 23 files CC0
blender -b --factory-startup -P scripts/blender_render.py -- \
  --model jobs/camera/assets/Camera_01/Camera_01_1k.gltf \
  --hdri jobs/camera/assets/studio_small_03/studio_small_03_1k.hdr --lights 3point \
  --out jobs/camera/out --res 2048 --turntable 8 --lens 85 --engine cycles
```
Result: a 27k-tri camera, real size 21 x 26 x 8 cm, hero at 2048² in ~45 s on Metal, 8 turntable frames. What the crit found and what changed:
- First pass framed on the bounding box: the strap made the subject small and off-centre. Fixed by solving framing and lens shift on the real vertices.
- HDRI-only light gave a hard, near-black shadow that looked pasted. Fixed with HDRI at half strength under the 3-point rig and a linear-light shadow at 0.7 density.
- The first rig was ~1 stop hot: the black camera looked fine but clay rendered near white. Recalibrated on clay; dark products now look dark, as they should.
- `qa_gate.py` failed the 1K-texture hero as upscaled ~1.33x. With 4K textures it passed (warn at 1.27x, from the plain sweep and denoising).
- The model carries a real camera brand and lens markings in its texture: CC0, but not usable on a client job without painting them out.

## Sources

- Meshy API v2 docs and pricing: https://docs.meshy.ai/api/v2/llms.txt, https://docs.meshy.ai/api/pricing (fetched 2026-12-10)
- Meshy community licence and download terms: https://www.meshy.ai/free-3d-models, https://help.meshy.ai (free plan article)
- Official Meshy plugin and `meshy-3d` skill (MIT): https://github.com/NousResearch/hermes-official-plugins/tree/main/meshy, adapted there from https://github.com/meshy-dev/meshy-mcp-server
- Poly Haven API, licence and API terms: https://polyhaven.com/llms.txt, https://github.com/Poly-Haven/Public-API
- ambientCG API v3 and licence: https://docs.ambientcg.com
- Blender agent skills (blender-core, blender-asset-qa, blender-workflow-recipes; MIT): https://github.com/EL4CTEO/blender-skills
- Local companion skills (not public) on game-asset sourcing, archviz walkthroughs, character art and photo edits: community harvest, decimation budgets, face QA, Meshy input-image lessons
- Product realism (§7b): UFO3D, "Photorealistic 3D product rendering", https://ufo3d.com/photorealistic-rendering ; studiokalex, "Why do 3D renders look fake?" (Aug 2026), https://kalex.studio/blog/why-3d-renders-look-fake-photorealism-fixes
- Light and shadow linking: Blender Manual 4.0, https://docs.blender.org/manual/en/4.0/render/cycles/object_settings/light_linking.html
