<h1><img src="docs/brand/chalkboard.jpg" width="100%" alt="No Slop, card XXII, the one that isn't in the deck: blackletter chalk title on a green chalkboard beside a deadpan hooded fool in donkey ears who pours out a bowl of slop and holds up a palm to refuse it. An agent skill that makes your AI design like a small studio, not a prompt box."></h1>

**No-Slop Studio** is an agent skill that makes your AI design like a small studio, not a prompt box: real references, one idea, real type, and scripted checks before it shows you anything.

Works with Claude Code, Codex, Hermes Agent and any agent that reads `SKILL.md` skills.

<a href="#same-studio-eight-looks"><img src="docs/brand/eight-looks-strip.jpg" width="100%" alt="Eight covers for the same brief: a 70s soft serif, a blackletter, a marker tag, a warped 60s circle, a pixel wordmark, a red-pen proof sheet, a 90s anime magazine masthead and a museum-object collage with an eye-bead o"></a>

[Quick start](#quick-start) · [How it works](#how-it-works) · [A/B test](#does-it-beat-a-plain-agent) · [Limits](#limits) &nbsp; [![tests](https://github.com/jedbrnth-eng/no-slop-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/jedbrnth-eng/no-slop-studio/actions/workflows/tests.yml) [![MIT licence](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

## Same studio, eight looks

One brief, eight style worlds, each with a landing page, a deck and QA notes ([files](docs/showcase/styles)). Each weak spot is quoted from its own notes.

<table>
<tr>
<td width="50%" valign="top"><a href="docs/showcase/styles/groovy/"><img src="docs/showcase/styles/groovy/cover.jpg" alt="noslop in a soft 70s serif, cream on chocolate brown"></a><br>
<b>Groovy 70s.</b> "Taste is a thing you collect": a record shop in late sun.<br>
<sub>Weak spot: Fraunces Soft sits close to the Cooper Black look retro templates overuse.</sub></td>
<td width="50%" valign="top"><a href="docs/showcase/styles/blackletter/"><img src="docs/showcase/styles/blackletter/cover.jpg" alt="noslop in white blackletter on black"></a><br>
<b>Blackletter streetwear.</b> "Wear the rule": the four rules sewn in as a care label.<br>
<sub>Weak spot: blackletter on a black hoodie is still the genre's median move.</sub></td>
</tr>
<tr>
<td valign="top"><a href="docs/showcase/styles/tag/"><img src="docs/showcase/styles/tag/cover.jpg" alt="noslop as a black marker tag on white"></a><br>
<b>Graffiti tag.</b> "Study everything. Bite nothing": the street's rule about copying.<br>
<sub>Weak spot: the tag fails OCR, and a generated tag has no writer behind it.</sub></td>
<td valign="top"><a href="docs/showcase/styles/psych/"><img src="docs/showcase/styles/psych/cover.jpg" alt="noslop warped into a plum circle on orange, beside the line Loud is fine. Unreadable isn't."></a><br>
<b>Liquid 60s.</b> "Loud is fine. Unreadable isn't": the mark never appears without the plain name.<br>
<sub>Weak spot: the mark is a purple blob at 16 px.</sub></td>
</tr>
<tr>
<td valign="top"><a href="docs/showcase/styles/pixel/"><img src="docs/showcase/styles/pixel/cover.jpg" alt="noslop in hand-placed black pixels on white: Every pixel placed on purpose."></a><br>
<b>Pixel.</b> 63 hand-placed pixels on a 9-row grid, on a lit 1-bit 1984 Mac screen.<br>
<sub>Weak spot: a pixel logo is the expected answer for a coding-agent tool.</sub></td>
<td valign="top"><a href="docs/showcase/styles/proof/"><img src="docs/showcase/styles/proof/cover.jpg" alt="A proof sheet: the line Elevate your workflow struck through in red pen, then Most of it gets crossed out."></a><br>
<b>Proof sheet.</b> "Most of it gets crossed out": the red pen is the crit, made visible.<br>
<sub>Weak spot: big black grotesk on pale paper is close to the type-poster median.</sub></td>
</tr>
<tr>
<td valign="top"><a href="docs/showcase/styles/newtype/"><img src="docs/showcase/styles/newtype/cover.jpg" alt="Red noslop masthead with a pencil for the l, a small brass diving-helmet robot holding a long red pencil like a sword"></a><br>
<b>Newtype, 1993.</b> A 90s anime magazine where every frame goes back in red pencil.<br>
<sub>Weak spot: the diver is a generated cel traced in code; the Japanese is OCR-checked only.</sub></td>
<td valign="top"><a href="docs/showcase/styles/collage/"><img src="docs/showcase/styles/collage/cover-banner.jpg" alt="no slop with a glass eye bead for the o, on a teal collage of CC0 museum scraps: halftone marble heads, a hand, buzzword strips, and the line Wards off the average."></a><br>
<b>Collage.</b> "Wards off the average": every scrap a CC0 museum object, nothing generated. Now the <a href="docs/brand/alt-collage/README.md">runner-up identity</a>.<br>
<sub>Weak spot: the emblem reads as a bullseye at 16 px.</sub></td>
</tr>
</table>

## Every look, in full

Each style got the whole kit, not just a cover: a desktop landing page, a phone landing page and an 8-slide deck. Left to right: desktop (first two screens), phone, deck. The links open the full-size files.

**Groovy 70s** · [desktop page](docs/showcase/styles/groovy/landing-desktop.jpg) · [phone page](docs/showcase/styles/groovy/landing-mobile.jpg) · [deck](docs/showcase/styles/groovy/deck.jpg) · [plan and QA notes](docs/showcase/styles/groovy/)

<a href="docs/showcase/styles/groovy/"><img src="docs/showcase/styles/groovy/kit.jpg" width="100%" alt="Groovy 70s: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

**Blackletter streetwear** · [desktop page](docs/showcase/styles/blackletter/landing-desktop.jpg) · [phone page](docs/showcase/styles/blackletter/landing-mobile.jpg) · [deck](docs/showcase/styles/blackletter/deck.jpg) · [plan and QA notes](docs/showcase/styles/blackletter/)

<a href="docs/showcase/styles/blackletter/"><img src="docs/showcase/styles/blackletter/kit.jpg" width="100%" alt="Blackletter streetwear: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

**Graffiti tag** · [desktop page](docs/showcase/styles/tag/landing-desktop.jpg) · [phone page](docs/showcase/styles/tag/landing-mobile.jpg) · [deck](docs/showcase/styles/tag/deck.jpg) · [plan and QA notes](docs/showcase/styles/tag/)

<a href="docs/showcase/styles/tag/"><img src="docs/showcase/styles/tag/kit.jpg" width="100%" alt="Graffiti tag: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

**Liquid 60s** · [desktop page](docs/showcase/styles/psych/landing-desktop.jpg) · [phone page](docs/showcase/styles/psych/landing-mobile.jpg) · [deck](docs/showcase/styles/psych/deck.jpg) · [plan and QA notes](docs/showcase/styles/psych/)

<a href="docs/showcase/styles/psych/"><img src="docs/showcase/styles/psych/kit.jpg" width="100%" alt="Liquid 60s: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

**Pixel** · [desktop page](docs/showcase/styles/pixel/landing-desktop.jpg) · [phone page](docs/showcase/styles/pixel/landing-mobile.jpg) · [deck](docs/showcase/styles/pixel/deck.jpg) · [plan and QA notes](docs/showcase/styles/pixel/)

<a href="docs/showcase/styles/pixel/"><img src="docs/showcase/styles/pixel/kit.jpg" width="100%" alt="Pixel: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

**Proof sheet** · [desktop page](docs/showcase/styles/proof/landing-desktop.jpg) · [phone page](docs/showcase/styles/proof/landing-mobile.jpg) · [deck](docs/showcase/styles/proof/deck.jpg) · [plan and QA notes](docs/showcase/styles/proof/)

<a href="docs/showcase/styles/proof/"><img src="docs/showcase/styles/proof/kit.jpg" width="100%" alt="Proof sheet: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

**Newtype, 1993** · [desktop page](docs/showcase/styles/newtype/landing-desktop.jpg) · [phone page](docs/showcase/styles/newtype/landing-mobile.jpg) · [deck](docs/showcase/styles/newtype/deck.jpg) · [plan and QA notes](docs/showcase/styles/newtype/)

<a href="docs/showcase/styles/newtype/"><img src="docs/showcase/styles/newtype/kit.jpg" width="100%" alt="Newtype, 1993: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

**Collage** · [desktop page](docs/showcase/styles/collage/landing-desktop.jpg) · [phone page](docs/showcase/styles/collage/landing-mobile.jpg) · [deck](docs/showcase/styles/collage/deck.jpg) · [plan and QA notes](docs/showcase/styles/collage/)

<a href="docs/showcase/styles/collage/"><img src="docs/showcase/styles/collage/kit.jpg" width="100%" alt="Collage: the desktop landing page, the phone landing page and the 8-slide deck side by side"></a>

## The poster it threw away

<table>
<tr>
<td><img src="docs/showcase/samchan/v1-poster.jpg" width="380" alt="SAMCHAN v1 poster: cream paper field, rust serif numeral, mono captions"></td>
<td><img src="docs/showcase/samchan/poster.jpg" width="380" alt="SAMCHAN v3 poster: pink tiffin on a yellow and green set painted like a Bangkok taxi"></td>
</tr>
<tr><td>v1, retired</td><td>v3, final</td></tr>
</table>

SAMCHAN is a fictional storage brand built on the Thai enamel tiffin. The agent's own crit gave v1's colour a 5. The owner said it "seems a bit Claude like": cream paper, a rust serif numeral and mono micro-caps, the look models fall back on when nobody hands them a palette. No reference had supplied that paper, so the crit had only agreed with itself.

v1 was retired and three rules came out of it: briefs ban that look by name, the image gate's `house-default` check flags it (74% of v1's frame), and every palette token must be sampled from a reference in the subject's own world. v3's yellow and green come from a photo of a Bangkok taxi; the headline สามชั้น ไม่ใช่หมู ("three tiers, not pork belly") answers the joke every Thai reader makes about the name.

## Does it beat a plain agent?

A blind A/B on four briefs: same model, same tools, one arm with the skill and one told to do its best without it. Each pair was judged in both left/right orders.

<table>
<tr><th align="left">Brief</th><th align="left">Model judges picked</th><th align="left">Owner picked</th></tr>
<tr><td>Launch poster</td><td>skill</td><td>skill, clearly</td></tr>
<tr><td>Carousel cover</td><td>skill</td><td>skill, clearly</td></tr>
<tr><td>Minimal logo + banner</td><td>skill</td><td>plain agent, as good or cleaner</td></tr>
<tr><td>Clean landing hero</td><td>skill</td><td>plain agent, as good or cleaner</td></tr>
</table>

The owner's verdict outranks the models, so the honest result is two wins and two briefs where the plain agent held its own, even after a second round. The losses became rules: a finish pass against the plain version, plain charts for data, and minimal as a valid answer. Scores, judges and caveats: [`docs/ab/`](docs/ab/README.md).

## Quick start

You need [uv](https://docs.astral.sh/uv/) and git. Every script declares its own dependencies.

```bash
git clone https://github.com/jedbrnth-eng/no-slop-studio
cd no-slop-studio
./install.sh                      # links into ~/.claude/skills and ~/.hermes/skills
uv run scripts/studio.py doctor   # keys present (names only), Blender, ffmpeg, routes
```

Then brief your agent like a studio:

> Poster for my rave night, 4:5, Bangkok, no neon slop.

The agent sizes the job first. A bug fix gets no moodboard; a rebrand gets the whole loop.

- **Your brands.** `cp house/HOUSE.example.md house/HOUSE.md` and add your brands, taste notes and retired looks. It is git-ignored.
- **Claude.ai.** `git archive --format=zip --prefix=no-slop-studio/ -o no-slop-studio.zip HEAD`, then upload the zip under Settings → Capabilities → Skills.
- **Without uv.** Python 3.9+ with Pillow and numpy runs the core.

## How it works

The agent opens a job folder and works through a fixed loop:

```
research → brief → refs → board → directions → make → finish pass → QA gates → crit → status
```

`studio.py status` reads the folder and won't call the job shippable until every step has really happened: 8+ renowned works researched, 15+ licensed references from 3+ source families on a mid-size job, filled directions, QA reports newer than the files, and crit rounds scoring 4+ on every line, one of them from a different model family.

```
$ uv run scripts/studio.py init jobs/poster --size M --brand "Night Shift"
$ uv run scripts/studio.py status jobs/poster
FAIL  0 research    0/8 linked works under Best work; 0/3 distinct sites; ...
FAIL  1 brief       13 unfilled: <<fill: one line>>, ...
FAIL  3 refs        0/15 counted refs (look-only count up to 5); ...
...
NEXT: 0 research -> ...
```

Every tool runs through `uv run scripts/studio.py <command>`; `--help` lists them. Where the references come from: [`docs/sources.md`](docs/sources.md).

The gates are scripts, so they flag the same thing every time. A WARN asks for a look; a FAIL blocks the job.

- `qa_gate.py`: the "tasteful AI" cream-and-clay look, soft upscales, violet gradients, glow orbs, fake lettering in generated art, colours off the brand tokens
- `text_contrast.py`: text measured against the worst 10% of the real pixels behind it
- `page_probe.py`: uses the page like a visitor and catches sideways scroll, text that never appears, missing focus rings, script errors and motion that ignores reduced-motion
- `originality.py`: a picture in `out/` reused from one of the job's own look-only references, even cropped, mirrored or recoloured ([how it was calibrated](docs/originality.md))
- `fonts.py audit`: AI-default faces (Inter, Poppins, Montserrat) and fonts with unclear licences
- `logo_check.py`: marks that turn to mush at 16 px or need colour to read
- `readability.py`: text too small at GitHub's 880 px and a phone's 440 px
- `print_check.py`: low ppi, missing bleed, ink over the limit, out-of-gamut colour
- `video_qa.py`: wrong size or frame rate, loudness off target, freezes, a black first frame

## More work

Four fictional brands, made end to end. Each folder holds the brief, refs, crit log, QA reports, provenance and credits. None has passed an outside crit yet.

**HOTLINE · สายด่วน**, a late-night street-food app. After 1 a.m. it shows which stalls are still lit, each in its tarp colour.

<img src="docs/showcase/hotline-v2/hero.jpg" width="100%" alt="One phone held in a hand at a Bangkok night food stall, showing the HOTLINE home screen: 38 stalls still lit, each stall card in its tarp colour">

<sub>Outside crit 2-3 on every line; Thai needs a native reader. [Files](docs/showcase/hotline-v2/CRIT.md)</sub>

**OO NOI MOTO · อู่น้อย**, a motorbike garage. The chain side-plate's two pin holes spell the OO; the blue is the tarp every soi workshop hangs.

<img src="docs/showcase/oonoi-v2/hero.jpg" width="100%" alt="The OO NOI chain-plate mark painted white on a blue roller shutter under a blue-and-white tarp awning, with อู่น้อย ซ่อม·แต่ง in navy on an amber band below">

<sub>Outside crit 2-3 on every line; Thai needs a native reader. [Files](docs/showcase/oonoi-v2/CRIT.md)</sub>

**SAOFON · เสาฝน**, a DIY rain and soil post. The headline is the farmer's decision, not the gadget: "Plant when the soil says so."

<img src="docs/showcase/saofon-v2/hero.jpg" width="100%" alt="SAOFON landing page at 1440: a blue PVC rain post on the bund of a flooded rice paddy at sunrise; Thai headline ลงนาเมื่อดินพร้อม above the English line Plant when the soil says so.">

<sub>Outside crit 2-3 on every line; Thai needs a native reader. [Files](docs/showcase/saofon-v2/CRIT.md)</sub>

**MOONSLOPE · ดอยเดือน**, a coffee pouch. The pack is a real contour map of Doi Inthanon; the only bright ink marks the band where the coffee grows.

<img src="docs/showcase/moonfield/hero.jpg" width="420" alt="MOONSLOPE coffee pouch: dark contour map with one lime band, coffee cherries beside it">

<sub>Print-ready PDF/X-4; no outside crit yet. [Files](docs/showcase/moonfield/)</sub>

## Limits

- The tarot identity is not finished: an outside crit scored its craft and spacing 2 ([crit log](docs/brand/CRIT.md)).
- Model crits are not taste. SAMCHAN v1 and the A/B both show a person catching what the models missed.
- Gates catch measurable habits. A clean QA report on a dull idea is still a dull idea.
- Copy in Thai, Japanese or any language nobody on the job reads needs a native reader before it goes public.
- Image generation needs your own keys or subscriptions. Paid routes are dry runs unless you pass `--yes-spend`.

## Project

- **Inside:** `SKILL.md` (the loop the agent follows), `references/` (33 craft files, including a 48-entry aesthetics atlas), `scripts/` (the tools), `templates/`, `house/`, `docs/`.
- **Tests:** 588, all offline; 2 skip when an optional tool (vtracer, skia-pathops) is missing. CI runs them on every push. `uv run --with pytest --with pillow --with numpy --with pypdf --with cairosvg --with playwright==1.65.3 python -m pytest tests -q`
- **Security:** [SECURITY.md](SECURITY.md). **Contributing:** [CONTRIBUTING.md](CONTRIBUTING.md). **Changes:** [CHANGELOG.md](CHANGELOG.md).
- **Credits:** the references distil ideas from open skills and resources, credited in each file, including Anthropic's `frontend-design`, pbakaus/impeccable, MengTo/Skills (technique index and removal test), Moddingflow/better-design, Nutlope/hallmark, tasteskill, ui-ux-pro-max, dominikmartn/hue, Meshy's MCP server and skill, Poly Haven, ambientCG and the open-access programmes of The Met, the Art Institute of Chicago and the Cleveland Museum of Art. The text is rewritten, not copied.
- **Licence:** code and docs are [MIT](LICENSE). Showcase images, fonts and reference photos keep their own licences; each showcase folder has a `CREDITS.md`.
