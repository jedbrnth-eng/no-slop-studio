# Prompt craft: from a vague ask to a shot list

Use this file for two things: turning a rough ask ("make a sick banner", "less AI", "make this prompt better" on an image idea) into a brief, and writing prompts for image, video and 3D generators.

## 1. Rewrite the ask (show it, then run it)

1. Show the improved brief first, in under 12 lines, so the owner can see what you're about to run. Then run it in the same turn. Don't stop to ask unless a one-way door is involved (money, publishing, deleting).
2. Fill in `templates/brief.md`. Turn every vague word into something you can check:
   - "insane" or "award-winning" means it beats the best ref on a named line and scores 4+ on every critique line
   - "less AI" or "not slop" means it passes `anti-slop.md` for that medium and gets no QA gate FAIL
   - "high quality" means native resolution at least 2x the largest display size, never upscaled, viewed at a 100% crop
   - "on brand" means tokens read from the live source, with the path named
   - "use my branding" means the owner's personal brand only. For a product, use that product's brand book.
3. Fold in any refinements the owner sends mid-run. Don't restart.
4. Prompt hygiene, from Anthropic's prompting playbook: separate role, brand data, rules and output format, ideally with tags; state the source of truth instead of defensive bans; give both sides of a trade-off; use a tool or script for anything measurable instead of "CRITICAL: be precise". Split one giant prompt into generate, evaluate and repair steps.

## 2. Shot-list prompts for image models

Write a prompt like a photographer's shot list, not a wish. Use this order:

```
[STYLE REF: image 1]  [IDENTITY / PRODUCT REF: image 2, 3 - labelled]
Subject: <who/what, doing what, specific>
Composition: <framing, rule, negative space, where the type will go later>
Camera: <lens mm, height, angle, distance, depth of field>
Light: <source, direction, time of day, quality, colour temp>
Materials and texture: <paper, grain, chrome, cloth, wear, real-world surfaces>
Palette: <hex or named pigments from the brand tokens; one accent with a job>
Era / movement / technique: <Swiss poster, risograph, 90s rap cover, 35mm Portra>
Exclude: <text, logos, extra fingers, plastic skin, glow, bokeh orbs, gradient mesh>
```

Rules:
- Name movements, eras, techniques, film stocks and printing processes. Don't name living artists.
- Put the style ref first and identity refs after, labelled.
- By default, leave words, logos and UI out of the generated frame: generate the scene or illustration blank, then composite the real vector mark and set copy in real type (HTML/CSS, Figma, a type-aware renderer). Why: the mark stays exact and the copy stays editable, and text drawn by PIL or ffmpeg has no kerning. The trade-off: some looks (hand-lettering, a painted sign) only read as real when the lettering is part of the image. Generated lettering is allowed when it passes OCR letter for letter and a 100% crop, and is then vectorized or kept beside a typeset master (`generators.md` §0). Small print under ~24 px still garbles on most models, so set that in real type.
- Make 3-4 variants that differ on purpose (lens, light, composition), not 4 rerolls of the same prompt.
- View every variant at a 100% crop. Regenerate anything with fake lettering, warped hands, melted jewellery, logo-like marks, plastic skin or symmetric "AI faces".
- Real photos of the real subject (the owner's own shots, product photos) as inputs beat a generated person or product every time.
- If the owner pastes the prompt into a free app themselves, give a short version first, because free tiers cap prompt length. Keep the full shot list as an optional upgrade.

## 3. Video and motion prompts

- One shot per prompt by default (timed multi-shot briefs: `directed-video.md`): subject, action, camera move (dolly, orbit or handheld, with speed), lens, light, duration, and how the shot ends.
- Describe the motion beats with timings ("0-1 s hold, 1-2.5 s slow push, 2.5 s cut on the hand").
- Ask for no on-screen text. Add titles and captions in the edit, with designed type.
- Every graphic is tied to a word or a beat. Nothing sits on a face. Use one style pack for the whole edit.

- A cast, a story or more than one clip: use `directed-video.md` and its template, and run `studio.py promptcheck`.

## 4. 3D prompts

- Check existing asset libraries first (Sketchfab, Poly Haven, Kenney, Quixel, community model libraries).
- For image-to-3D, use a clean front view on a neutral background, specify the material, and mention the topology and rigging needs.
- Look at the rig and animation suitability separately from how the model looks.

## 5. Model routing

Full atlas with current model ids, strengths, reference-image support and consistency tricks: `generators.md`.
Run `scripts/studio.py doctor` to see which routes this machine really has, and `scripts/gen_image.py` to call
them with provenance written automatically. The house file lists the generators the owner actually has, with their
quotas and costs. General defaults:
- Clean text, UI and style matching from a reference image: a GPT-image-class model.
- A free or quota alternative: a Gemini-image-class model (small text often garbles).
- Photoreal people, motion and ads: a video and ads platform (Higgsfield-class), within budget.
- On a quota error, switch models. Don't sleep until the quota resets.
- Paid credits beyond the job's size need the owner's yes first. Check the balance before and after, and log each run.

## 6. Provenance (anything sold: merch, store listings, print)

For each asset, record the model, date, full prompt, input refs and SHA-256 of the raw output in `provenance.json` next to the asset. Make every asset at the highest setting and at least 2-3x its largest on-screen size, and only ever downscale. Check alpha edges on both dark and magenta backgrounds. Keep third-party logos and trade dress out entirely.
