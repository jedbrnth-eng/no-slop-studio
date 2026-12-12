# Creative brief: SAOFON v2

- **Size:** M (why: one landing page rebuilt, two widths, three README images; brand already exists from v1)
- **Brand:** SAOFON · source of truth read: docs/showcase/slabcast (v1 BRIEF, CARD, CRIT, site/index.html), house/HOUSE.md (retired lime/violet; no invented stats, prices or testimonials; readable Thai + English)
- **Audience:** Isaan rice farmers and farm-school teachers on a 360-390 px Android outdoors (Thai first); makers and NGO builders on a 1440 laptop. README readers on GitHub at 880 px and on a 390 px phone.
- **The one thing:** "That post is made from the blue pipe I have, and it tells me when to plant."
- **Proposition:** Plant when the soil says so.
- **Aesthetic direction(s):** Dawn field product page: premium hardware-page structure (Framework / Raspberry Pi) with the Isaan field as the studio; twist: the cheapest material (blue PVC) shot like a precious product.
- **Mandatories:** sample data labelled as sample; project labelled fictional in the footer; no invented prices; Thai marked for native check; OFL fonts.
- **Constraints:** one HTML file, self-hosted woff2, no framework, static SVG chart; no paid tools; Gemini.app (Nano Banana 3, owner's subscription) for the photos, generated without text; headless only.
- **Must NOT look like:** v1's grey drafting sheet, glass KPI dashboards, drone stock, cream + terracotta + serif, centred-everything hero, 3-card grid, tiny spec wallpaper.
- **Deliverables:** out/site/index.html (+ fonts, img, season-sample.json); out/hero.jpg 1600x900 (the real 1440 fold); out/phone.jpg 1600x1067 (390 render in a hand, device_shot.py); out/chart.jpg 1600x900 (one plain chart).
- **Acceptance:** QA gate no FAIL, readability PASS on hero and chart, crit 4+ every line from the external judge (Gemini 4 Neon High), beat-the-ref line every round.
- **Refs plan:** v1's 40 licensed and look-only refs (Isaan paddies, PVC, weather hardware, technical drawing) carried over in refs/refs.json; new look-only research of hardware and agritech pages in RESEARCH.md.
- **Tools route:** Gemini.app Nano Banana 3 (scenes), HTML/CSS + Playwright Chromium, device_shot.py, readability.py, qa_gate, slop_score.
- **Owner decisions needed:** (1) headline "Plant when the soil says so." (recommended) vs v1's "A rain post you build from blue pipe."; (2) a native Isaan reader for the Thai lines before anything public.
