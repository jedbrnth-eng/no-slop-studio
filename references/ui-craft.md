# UI craft: the rulebook for screens, sites and apps

Load this for any UI, web, app, dashboard or landing-page work, after the brief and the direction exist. It holds the numbers. `anti-slop.md` says what slop looks like; `critique.md` scores the result; `type-library.md` picks the faces. This file is how a senior product designer sets the values in between.

Two rules sit above everything here:
1. **The brief and the brand's live tokens win.** These numbers are defaults for when an axis is free. Never override a shipped system with them; fix how its values are used instead.
2. **Decide once, then repeat the decision.** Most "AI look" is not one bad choice but fifty unrelated ones: 13px here, 15px there, three greys, four radii. A small set of values used everywhere reads as designed.

## 1. Mode first, then dials

Name the surface's mode before anything else, because it sets how much expression is allowed:

| Mode | The visitor wants to | Examples | Expression lives in |
|---|---|---|---|
| Persuade | decide and act | landing, pricing, campaign | composition, display type, imagery, one authored motion |
| Operate | finish a task | app UI, dashboard, editor, settings | precision: spacing, states, numerals, speed |
| Read | understand | docs, articles, changelog | measure, leading, rhythm, navigation |
| Experience | be inside the work | portfolio, gallery, showcase | the artefact itself; chrome recedes |

A product's marketing page is Persuade even if the product is a dense tool. A fashion brand's docs are still Read.

### Design dials

Set three dials from 1 to 10 in the brief and write them down. Each level changes real values, so two agents given the same dials make compatible screens.

| Dial | 1-3 | 4-6 | 7-10 |
|---|---|---|---|
| **Variance** (symmetry → asymmetry) | 12-col symmetric, centred hero allowed, equal gutters | offset grid (e.g. 7/5 split), mixed image ratios (4:3 next to 16:9), left-aligned heads over centred data | fractional grids (`2fr 1fr 1fr`), 20vw empty zones, overlaps, broken baselines; must collapse to 1 clean column under 768px |
| **Motion** (static → choreographed) | hover/press/focus feedback only | + one entrance sequence per page, menus and sheets animate, shared-element transitions | + one scroll-linked moment tied to content meaning; still one focal sequence, not effects everywhere |
| **Density** (gallery → cockpit) | section gaps 96-160px, body 18px, 1-2 ideas per viewport | section gaps 48-96px, body 16px, rows 40-44px | section gaps 24-48px, body 13-14px, rows 28-32px, 1px rules instead of cards, tabular mono figures |

Starting points by mode: Persuade 6/5/3, Operate 2/2/7, Read 2/1/4, Experience 8/6/2. Move them with the brief ("calm", "data-heavy", "playful"), not with taste habit. Above density 7, cards are banned as grouping devices: use rules, whitespace and alignment, because 40 bordered boxes on one screen is noise, not structure.

## 2. Layout and grids

- **Pick a named grid and write it down**: "12 columns, 24px gutter, 1280px max, 7/5 hero split". If you can't name it, you don't have one.
- **Max widths:** marketing content 1200-1440px with the background allowed to bleed; app shells fluid up to 1440-1600px; prose 60-75ch. Above 1920px hold the column count and let margins grow, because stretched rows break the ratio you designed.
- **Gutters/margins by width:** 16px under 640px, 24px to 960px, 32-48px above (CSS `clamp(16px, 4vw, 48px)` covers it). Use `max(16px, env(safe-area-inset-left))` on notched phones.
- **Two breakpoints in rem, not five in px:** about 40rem (type steps down) and 60rem (layout collapses). Rem breakpoints follow the user's font size, so a reader at 200% zoom gets the mobile layout instead of a broken desktop one. Add a third only where the content breaks.
- **Grid for pages, flex inside components.** Flex children that must shrink need `min-width: 0`; icons and avatars need `flex-shrink: 0`. Never `calc(33% - 1rem)` widths; that's what `grid-template-columns` is for.
- **No orphans on the last row.** 7 cards in a 3-col grid leaves one alone; change the count or the column number.
- **Proportions are statements.** A 240-280px sidebar says "navigation serves content"; 360px says "peers". A 7/5 split says "text leads"; 1/1 says "equal". Choose the number for what it says.
- **Primary axis.** Every composition leans: left, right, top-heavy or bottom-weighted. Centre-everything is the absence of a decision, and it's the median of generated pages.
- **Squint test:** blur the screenshot. You should still see the one primary element, then the secondary, then the groups, in that order. If you see a parking lot of equal boxes, the hierarchy is missing, not the decoration.
- **Viewport units:** `min-height: 100dvh` for full-height heroes, never `100vh` (mobile browser chrome makes `vh` jump); `width: 100%`, never `100vw` (it includes the scrollbar and causes horizontal scroll).
- **Use `overflow-x: clip`** to stop sideways scroll; `overflow: hidden` breaks `position: sticky` on descendants.

## 3. Spacing scale

Base unit 4px. Scale: **2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96, 128, 160**. A 4px base gives the 12 and 20-ish middle steps that a pure 8px scale lacks for dense UI; steps above 48 roughly follow ×1.5 so section gaps stay visibly different.

| Relationship | Gap | Why |
|---|---|---|
| inside a control (icon ↔ label) | 6-8 | reads as one object |
| related items (rows, label ↔ field) | 4-12 | the group holds together |
| between groups | 16-32 | at least 2× the inside gap, or the groups blur together |
| between sections (app) | 32-64 | |
| between sections (landing) | 80-160, mixed | identical gaps at every seam is the template tell; vary by the weight of the break |

- **Proximity before boxes.** Group by spacing first; add a hairline only if spacing can't do it; add a card only for content that is independently interactive.
- **Space above a heading ≈ 2× the space below it**, so the heading belongs to what follows.
- **Padding is symmetric** unless content demands otherwise. Optical exceptions: icon-side padding in a button ≈ text-side − 2px; a play triangle shifts ~2px right.
- **At most three off-scale nudges per screen**, each an optical fix you can name. Arbitrary values (`mt-[13px]`) are the clearest sign of no system.

## 4. Type in UI

(Faces and pairings: `type-library.md`.)

- **Ratio by density:** 1.125-1.2 for dense tools, 1.25 for most product UI, 1.333-1.5 for marketing. From a 16px body at 1.25: 13 · 16 · 20 · 25 · 31 · 39 · 49. Round to whole pixels. Adjacent steps must look different at a glance; 15/16/17 is mush.
- **Hierarchy uses three levers, not one:** size, weight, colour. One 14px size can hold three tiers: value 600/ink, label 500/ink-2, meta 400/muted. Size alone makes giant H1s and a flat page below them.
- **Three weights maximum** across the page, chosen as clear steps (400/600 or 400/700, plus one display weight). Two weights 100 apart read as an error.
- **Body:** 16px floor on web (inputs too, or iOS Safari zooms the page on focus), line-height 1.45-1.6, measure 45-75ch. Dense app text may go to 13-14px with 1.4 leading; never below 12px for anything a user must read.
- **Display:** line-height 1.0-1.15, tighter as it grows; tracking −0.01 to −0.03em on regular widths, 0 on condensed/heavy faces (letters touching is a fault). Never track body text negatively.
- **Labels:** sentence case, body face one step smaller, untracked. Tracked all-caps eyebrow labels above headings are the single most common generated-UI tell; delete them and let the heading carry its own weight.
- **Numerals:** `font-variant-numeric: tabular-nums` on anything that compares, counts or updates (tables, prices, timers), or the layout jitters as digits change.
- **Wrapping:** `text-wrap: balance` on headings, `pretty` on paragraphs; hand breaks only between phrases, checked at 375px.
- **Dark surfaces:** light-on-dark text reads heavier and tighter. Drop body weight ~50 units if the face allows (400 → 350), add 0.01-0.02em tracking and a touch more leading.
- **Real typography:** `font-synthesis: none` (no fake bold/italic), real quotes and apostrophes, a true ellipsis, non-breaking space in `10 MB` and `⌘ K`. No em-dash strings in UI copy.

## 5. Colour in OKLCH

Use OKLCH for new palettes: its L channel is perceptual, so a neutral ramp with even L steps looks even, and you can shift hue without lightness jumping (HSL's "50% lightness" yellow and blue differ hugely in real luminance).

**Build roles, not swatches:** paper (canvas) · paper-2/3 (raised or inset surfaces) · rule (hairlines) · border (input boundaries) · ink · ink-2 · muted · accent · accent-ink (text on accent) · focus · positive / warning / negative.

**Tinted neutrals:** every grey carries the brand's anchor hue at chroma 0.005-0.015. Below 0.005 it reads as dead grey; above ~0.02 the surface reads as a colour of its own. Never pure #000 or #fff as a surface: pure black makes text halate on OLED and kills elevation; pure white glares next to tinted content.

**Worked example** (a tide-table app: sea-grey neutrals at hue 210, a buoy-red accent from the real object). Contrast values computed from the converted sRGB, WCAG 2.x ratio:

| Token | Light | Dark | Check |
|---|---|---|---|
| paper | `oklch(0.975 0.008 210)` #f1f8fa | `oklch(0.16 0.012 210)` #070f10 | |
| paper-2 | `oklch(0.945 0.010 210)` #e6eff0 | `oklch(0.20 0.013 210)` #0f1819 | dark elevation goes lighter |
| rule | `oklch(0.88 0.012 210)` #cfdadc | `oklch(0.31 0.014 210)` #283234 | 1.3-1.5:1, decorative only |
| border (inputs) | `oklch(0.64 0.014 210)` #838f91 | `oklch(0.50 0.014 210)` #5a6668 | 3.1 / 3.3:1, passes 1.4.11 |
| ink | `oklch(0.22 0.014 210)` | `oklch(0.93 0.010 210)` | 16.1 / 15.8:1 |
| ink-2 | `oklch(0.42 0.014 210)` | `oklch(0.78 0.010 210)` | 7.9 / 9.7:1 |
| muted | `oklch(0.53 0.012 210)` | `oklch(0.68 0.010 210)` | 4.88:1 on paper, **4.49:1 on paper-2: fails** |
| accent | `oklch(0.56 0.19 27)` #cc3430 | `oklch(0.66 0.16 27)` #e3655a | 4.8 / 5.8:1 as text |
| accent-ink | `oklch(0.985 0.006 210)` | `oklch(0.16 0.012 210)` | 4.9 / 5.8:1 on accent |

Two lessons are in that table. The muted grey passes on the page and fails by 0.01 on the raised card, so check every text/surface pair, not just text on canvas. And the hairline that looks right (1.33:1) is far too weak for an input boundary, which WCAG 1.4.11 wants at 3:1; that's why rule and border are separate tokens.

**Accent with a job.** One accent, taken from a real object in the brand's world (a buoy, a stamp, a jersey), not from a "tech" palette. It marks the primary action, selection, focus and the one series a chart argues from; it covers under ~5-10% of a viewport in Operate/Read modes. When everything is accented, nothing is. A brand may own a large region in colour ("committed" posture, 30-60% of the surface) on Persuade pages; the accent is still a separate signal.

**Contrast targets:** body text 4.5:1 (aim for 7:1 on long reads), large text (24px, or 18.66px bold) 3:1, icons, input borders and focus indicators 3:1 against what they sit on. If you also check APCA (the WCAG 3 draft method), treat Lc 75 as a body-text floor and Lc 45 as the headline floor.

**Dark mode is re-derived, never inverted:**
- paper at L 0.12-0.18, each elevation step +0.03-0.05 L (cards lighter than canvas; a darker card reads as a hole).
- ink at L 0.90-0.95, tinted; never #fff.
- accent: chroma down 0.02-0.04, L up 0.05-0.10, or it vibrates on dark.
- shadows mostly off: depth comes from L steps plus a 1px inset ring (`inset 0 0 0 1px` at ~8% white).
- hue never moves between modes. Re-check every contrast pair in both modes; light-mode passes prove nothing about dark.
- Set `color-scheme: light dark` so native controls and scrollbars follow, and read the saved mode in a tiny inline script before first paint, or the page flashes.

**Banned when the axis is free:** violet-to-blue or purple-to-pink gradients, cyan or acid green on near-black, glow shadows, gradient text, alpha as a colour's definition (alpha is for overlays and shadows), red/green as the only status signal, warm cream (#F4F1EA-ish) + high-contrast serif + terracotta (#D97757-ish) as a "tasteful" default. Each is fine when the brief asks for it.

## 6. Depth, shadows, radii

**Pick one depth strategy per product** and say which: borders-only (dense tools), surface steps (calm apps, dark mode), soft shadows (approachable consumer), layered shadows (premium, physical). Mixing them is the "assembled from three kits" look.

- **Elevation ladder:** whitespace → hairline → tinted well (paper-2, no border) → card (border OR shadow, never both). Never white cards on a tinted page by default, never a card inside a card, never a bordered box inside a well.
- **Shadow recipe (light):** tint shadows toward the anchor hue, layer them, keep them small.
  `0 0 0 1px oklch(0.3 0.02 210 / .06), 0 1px 2px oklch(0.3 0.02 210 / .06), 0 4px 12px -4px oklch(0.3 0.02 210 / .08)` for a raised card; a floating menu doubles the last layer's offset and blur. A grey `rgba(0,0,0,.1)` drop under every card is the SaaS-kit tell.
- **Dark:** single ring `inset 0 0 0 1px rgb(255 255 255 / .08)` plus an L step; a top highlight `inset 0 1px 0 rgb(255 255 255 / .06-.12)` on buttons gives material without glow.
- **Zero-blur offset shadows** (`4px 4px 0`) only in a world that is really neo-brutalist. Zero-offset coloured halos are decoration, never depth.
- **Radius scale by element size:** 4-6px tags and keycaps, 8-10px buttons and inputs, 12-16px cards, 16-24px sheets and dialogs. Pill (999px) only for true chips and toggles. A pill search, pill cards and pill buttons together is the all-pill tell.
- **Concentric radii:** inner = outer − padding, floor 2-4px. A 16px card with 8px padding holds 8px-radius children. Same radius on parent and child is the most common "something's off" detail.
- **Images:** 1px inset outline at `rgb(0 0 0 / .1)` (light) or `rgb(255 255 255 / .1)` (dark) so photos don't bleed into same-tone surfaces.
- **z-index is a scale**, not a guess: base 0, raised 10, dropdown 100, sticky 200, overlay/modal 400, toast 500, tooltip 600.

## 7. Motion

Motion explains a change (feedback, state, spatial continuity) or creates one authored moment the page has earned. Everything else is animation debt.

| Duration | Use |
|---|---|
| 0 ms | actions repeated 100+ times a day: command palette, keyboard shortcuts, tab switches in a power tool (animation there just makes the tool feel slow) |
| 100-160 ms | press, toggle, checkbox, colour change |
| 150-250 ms | hover, tooltip, dropdown, popover |
| 250-400 ms | modal, drawer, accordion, layout change |
| 400-800 ms | the one authored entrance or reveal per page, stagger included |

- **Exits run at 60-75% of the entrance** (a 240ms open closes in ~160ms), because the user has already decided.
- **Easing:** ease-out for arrivals `cubic-bezier(0.16, 1, 0.3, 1)` or the slightly softer `cubic-bezier(0.22, 1, 0.36, 1)`; ease-in-out `cubic-bezier(0.65, 0, 0.35, 1)` for things moving on screen; `linear` only for progress and scrubbing. Never the browser's default `ease`, never ease-in for entrances (it delays the frame the user is watching), no bounce or overshoot on routine UI.
- **Distances:** rise 6-12px on enter; press scale 0.97-0.98 (never below 0.95); popovers scale from 0.95 with `transform-origin` at the trigger, never from 0.
- **Stagger** 30-60ms between list items, cap the whole cascade near 400-500ms and at about 6 items; later items appear together.
- **Properties:** transform and opacity are the safe base. Blur, clip-path, mask and shadow are allowed when the element is isolated and you measured it on a mid phone. Never `transition: all`; name the properties.
- **Never animate:** layout properties (width, height, top, left, margin), focus rings, text the user is reading, anything on a 100+/day action, parallax by default, cursor followers or custom cursors, infinite pulses on things that aren't live, auto-rotating carousels, scroll-jacking.
- **Loops:** only a loader, or one ambient loop slower than 8s; stop it off-screen, and give anything over 5 seconds a pause control (WCAG 2.2.2).
- **Reduced motion:** `prefers-reduced-motion: reduce` removes movement and keeps opacity and colour changes that carry meaning. Content must be visible with JS off; never hide the page behind an entrance animation.

## 8. Component states

Generated UI ships the happy path. Design the whole matrix before calling a component done.

| State | Rule |
|---|---|
| hover | one signal: a colour/surface step, or a 1px lift. Only under `@media (hover: hover)`, never the only way to reveal an action |
| focus-visible | 2px outline in the focus colour, 2px offset, 3:1 against both the control and the page. Never removed, never animated, never hidden behind a sticky header (WCAG 2.4.11) |
| active/pressed | scale 0.97-0.98 or a darker step within 100ms |
| disabled | native `disabled`, reduced emphasis (about 0.5 opacity), no hover; if users need to know why, show why |
| loading | under ~300ms show nothing; past that, a skeleton matching the final layout (spinners for unknown shapes only); past ~2s add words ("Loading invoices…"); past ~10s show progress or let them leave |
| empty | what is empty, why it matters, one action to fill it. First-run empty differs from "no results" and from "all done" |
| error | what happened, why if known, what to do now; inline beside the field, focus moved to the first invalid field on submit; no "Oops", no blame, no exclamation marks |
| success | confirm with the action's own verb ("Published"), then get out of the way |
| overflow | long names, 40% longer translations, 0 and 10,000 items, missing avatar: test with real worst cases |

Timing thresholds come from response-time research: ~100ms feels instant, ~1s keeps flow, ~10s loses attention.

**Controls:** one filled primary per view (dialogs count as their own view). Hit area 44×44px for touch even when the visible control is smaller (extend with padding or a pseudo-element); 24×24px is the WCAG 2.2 AA floor (2.5.8). Two button heights at most per product. Buttons are labelled with the verb ("Book a fitting", "Save changes"), and the same verb follows the flow ("Publish" → "Published").

**Forms:** label above the field, helper text under it with space reserved so errors don't shift the layout, input height equal to the button beside it, `autocomplete`/`type`/`inputmode` set, paste never blocked, submit enabled until the request starts.

**Use what exists:** native element first (`button`, `dialog`, `details`, `input`), then a proven headless primitive (Radix, React Aria, Ark) for menus, comboboxes, dialogs and tooltips, styled to the direction. Hand-roll only with the full keyboard, focus-trap and ARIA contract. If a design system is installed (shadcn and friends), use its components and retheme radii, colour and shadow; never ship its untouched defaults.

## 9. Responsive checks

The gate widths are **360, 390, 768 and 1440** CSS px (the same four everywhere in this skill, and `refmatch.py`'s default). For layout-heavy work also look at 320 (the WCAG 1.4.10 reflow width, and what 1280px at 400% zoom becomes), 1024 and 1920 (catches stretched rows).

- No horizontal scroll at any width. Buttons, nav links and CTAs never wrap: shorten the label, then `nowrap`, then collapse the row into a menu.
- Asymmetric desktop layouts collapse to one clean column below ~768px; sticky panes unstick; sidebars and filter columns become a disclosure.
- Body-adjacent UI (nav, meta, controls) is larger on a phone, not smaller.
- Tables: on a phone, keep the column that names the row and the one that acts on it; restack rows as labelled blocks or pin the first column. Ten columns on a phone needs a redesign, not a squeeze.
- Use `@media (hover: hover)` and `(pointer: coarse)` for capability, never width. 48px min-height on coarse pointers.
- Images: `width`/`height` attributes on every `<img>` (prevents layout shift), `srcset`, `loading="lazy"` below the fold and never on the largest above-the-fold image.
- Logical properties (`margin-inline-start`) and room for 30-40% longer strings if the product will be translated.

## 10. Accessibility floor

Not optional and not a final pass: build it in, then verify with axe or Lighthouse and a keyboard.
- Contrast as in §5, checked in both modes, including placeholder, disabled-but-informative, text on images and hover states.
- Full keyboard path in visual order; visible focus everywhere; Escape closes overlays and returns focus to the trigger.
- Semantic structure: one `h1`, heading levels step by one, landmarks (`header`, `nav`, `main`, `footer`), `lang` on `<html>`, a `<title>` in the page's own words.
- Colour is never the only signal: pair status colours with an icon, label or shape.
- Every meaningful image has alt text; decorative ones get `alt=""`; icon-only buttons get an accessible name.
- 200% text zoom and 320px reflow keep everything usable; nothing is fixed-height around text.
- Motion and autoplay respect user settings (§7).

### Text on photos

Contrast against a photo is measured on the real pixels, worst 10% of the background inside each text box, never on
an average: a dark foreground hides the sun under three letters. `studio.py qa` does it (`text_contrast.py`, 1440
and 390 px) and a FAIL blocks UI jobs; the owner caught white text on a sunrise shot that every other gate passed.
Fixes in order: put the text where the photo is calm and dark; in app UI, a solid surface (sheet, card, band) for
the text; a tight directional scrim only behind the text; dark text on a light area. Never a global grey wash.
Text over the sun, sky glare or water needs a surface. Details and cost: `finish-pass.md`, "Text on photos".

## 11. Dashboards and data density

A dashboard is for a decision. Start from the question it answers, then pick the form:

| The data is | Use |
|---|---|
| one value | a stat: large tabular figure, a worded qualifier, the comparison ("+4.2% vs last week"), never a one-bar chart or gauge |
| 2-5 values compared | a stat row or horizontal bars |
| a series over time | a line; a sparkline only inside another component |
| more than ~7 categories | a table, not more colours |
| parts of a whole | a stacked horizontal bar; not pie, donut or gauge (angles are judged worse than lengths) |

- **The bar:** one hero figure, one supporting chart, one table. A wall of six KPI cards with sparklines and donuts is the generated-dashboard tell.
- **Main chart** spans at least two thirds of the content width at 280-360px tall; whatever sits beside it is a list or table, not a second chart.
- **Construction:** bars at most 24px thick with 2-4px gaps and a zero baseline; lines 2px; 3-5 horizontal gridlines at 1px in the rule colour, never dashed; one y-axis (dual axes fake correlations: use small multiples); no 3D, no shadows on marks.
- **Colour:** the accent for the one series that matters, neutrals for context; multiple series as a lightness ramp on one hue (L steps of 0.12-0.15) in fixed order. Labels and values stay in ink/muted; mark the series with a swatch, don't dye the text.
- **Density:** rows 32px compact, 36-40px default, 44px touch; tabular mono or tabular-nums for every figure; right-align numbers, left-align text; units in the header, not repeated in each cell.
- **Honesty:** real numbers or a visible placeholder. Annotate a truncated axis ("axis starts at 94%"). Never invent a metric for a demo screen that a viewer could read as a claim; use obviously sample values.

## 12. Landing pages that are not the median hero

The median generated landing page: centred eyebrow pill, two-line headline with one gradient or italic word, grey subhead, two pill buttons, floating product mockup, logo row "Trusted by 10,000+ teams", three equal feature cards with icons, testimonial carousel, gradient CTA band. Every part of it can be right for some brief; together and by default they say nobody decided.

Design the page for this product, then name its shape. Structures that work, and what each needs:

| Structure | Hero is | Needs | Fits |
|---|---|---|---|
| Workbench | the product in use, real captures with short captions | real screens or a coded demo | tools, devtools, B2B |
| Stat-led | one true figure the owner gave + what it means | a real, sourced number | fintech, infra, impact |
| Spec sheet first | limits, formats, versions, prices in a table | facts | APIs, hardware, hosting |
| Worked example | one real job done start to finish (command → output) | a real input | CLIs, AI tools, converters |
| Long document / letter | prose: a memo or founder letter | a voice and something to say | small studios, manifestos, personal |
| Photographic | one huge real image per fold, type as annotation | real photography | food, fashion, places, objects |
| Index-first | a list of links, no hero image | many destinations | studios, archives, personal sites |
| Split studio | text one side, proof the other, every row | paired proof per claim | agencies, services |
| Feature stack | sticky heading left, scroll-synced captures right | 3-6 captures | multi-feature products |
| Changelog-led | the last 4 dated releases as the proof of life | a real changelog | dev tools, SaaS |
| Manifesto | polemical large type, the belief before the product | a real belief | causes, launches |

Rules that travel with any structure:
- **Hero shows the real thing** (product, place, person, output) or is typographic; never a styled-div fake UI, abstract blobs or a stock "team" photo.
- **One primary action**, at most one quieter secondary. No three-button heroes.
- **Headline passes the swap test:** if a competitor's name fits, rewrite it with a noun only this product has ("Invoices that chase themselves", not "Software that works for you"). 7 words or fewer is a good default.
- **Open sections without eyebrows:** the heading names its subject; or a caption below the content; or a change of surface; or a real numbered list when sequence matters. 01/02/03 markers only on real sequences.
- **Social proof only if real:** supplied quotes with name, role and company, permitted customer logos. Otherwise the section doesn't exist.
- **Copy budget:** about 450 visible words; section intros one line; the headings alone should tell the story.
- **Rotate structures across jobs.** If the last two pages were Bento grids, this one isn't.

## 13. Anti-pattern table

| You see | Why it reads generated | Do instead |
|---|---|---|
| Tracked caps eyebrow above every heading | template chrome, carries no information | delete; let the heading speak |
| One italic/coloured word in the headline | the 2024-26 landing tell | emphasis by line break or a second size |
| 01 / 02 / 03 section numbers | decoration posing as structure | numbers only on real sequences |
| `A · B · C` meta strings and `→` on every link | template punctuation | plain labels; arrows only where something moves |
| Gradient text, glows, purple-blue washes | the default model palette | solid ink; accent from the brand's world |
| Cream + serif + terracotta, or black + acid green | the two "tasteful" defaults of generated sites | palette derived from the product's real materials |
| Identical rounded cards, same grey shadow, one radius | SaaS card kit | proximity and rules; cards only for interactive items; radius by size |
| Colored `border-left` callouts and alerts | kit default | tinted well, or an icon + heading |
| Nested cards | no hierarchy plan | one surface level per seam |
| Everything a pill | no radius scale | radius by element size, concentric |
| Emoji as icons, mixed icon sets | font-dependent, untokenisable | one line set (Lucide, Phosphor, Radix), one stroke width (1.5 or 2), one size per tier |
| Sparkline + delta pill on every stat card | filler visuals | the number, its label, its comparison |
| `hover:scale-105` and `transition-all` on cards | motion without meaning | colour/surface step; press feedback only |
| Pulsing dots, shimmer on static text | fake liveness | animate only what is live |
| "Welcome back, Sam! 👋" page titles | chat voice in UI | the page or period as the title |
| "Trusted by 10,000+", five stars, no source | unverifiable claims | real, specific, attributed, or remove |
| John Doe, Acme, 99.9%, $123,456 | placeholder thinking | believable sample data that reads as sample |
| `h-screen` hero, `100vw` sections | mobile jump, sideways scroll | `100dvh`, `100%` |
| Untouched shadcn/Tailwind defaults | everyone's starting point | retheme tokens: radius, colour, shadow, type |
| Browser-default selection, scrollbar, caret, focus | parts nobody designed | theme `::selection`, `caret-color`, `accent-color`, scrollbar, focus ring from the palette |

## 14. Pre-flight checklist

Run against the rendered result at real sizes, not the code you meant to write. Batch the checks per screenshot round.

**Decisions on paper**
- [ ] Mode named; dials set (variance/motion/density) and visible in the values.
- [ ] Grid named (columns, gutter, max width); spacing scale and radius scale written as tokens.
- [ ] Type roles with sizes, weights, leading; ratio stated; three weights or fewer.
- [ ] Palette as OKLCH roles; neutrals tinted toward one anchor hue; one accent with a named job.
- [ ] One depth strategy named; one icon set at one stroke.

**Rendered checks**
- [ ] Squint test: primary → secondary → groups read in order. One primary action per view.
- [ ] Every text/surface pair ≥ 4.5:1 (large 3:1), input borders and focus ≥ 3:1, in both modes.
- [ ] 360 / 390 / 768 / 1440 (plus 320 and 1920 for layout-heavy pages): no sideways scroll, no wrapped buttons, no clipped text.
- [ ] Hover, focus-visible, active, disabled, loading, empty, error, success all exist and were seen.
- [ ] Keyboard-only pass works; focus visible and never covered by sticky UI.
- [ ] `prefers-reduced-motion` path checked; no layout-property animation; nothing loops without a reason.
- [ ] Tabular figures on numbers; real quotes and ellipses; no eyebrows, no gradient text, no emoji icons.
- [ ] Real content and worst cases: long names, empty lists, 10,000 rows, translated strings.
- [ ] `fonts.py audit --strict` passes, or every WARN is justified in the brief.
- [ ] Swap test: replace the type with Inter and the layout with a template. If nothing changes, the design is still the default.

## Sources

Distilled and paraphrased (no verbatim blocks) from:
- impeccable (craft-floor, layout, typeset, animate, colorize): Paul Bakaus, https://github.com/pbakaus/impeccable (Apache-2.0)
- hallmark (craft, macrostructures, dark-mode, data-viz, responsive): https://github.com/Nutlope/hallmark
- design-taste-frontend (dial system, bias corrections, pre-flight): Leonxlnx, https://github.com/Leonxlnx/taste-skill
- interface-design (hierarchy levers, subtle layering, depth strategies, motion essentials): https://github.com/Dammyjay93/interface-design
- frontend-design (generated-design calibration traits, restraint): Anthropic, https://github.com/anthropics/skills
- unslop / unslop-ui (signs and token tables): Damir Sokolovsky, CC BY 4.0, https://x.com/heydamir
- ui-ux-pro-max (pro rules, pre-delivery checklist): https://github.com/nextlevelbuilder/ui-ux-pro-max-skill
- Skimmed for overlap: shadcn (github.com/shadcn-ui/ui), hue (github.com/dominikmartn/hue), claude-design and popular-web-designs (github.com/NousResearch/hermes-agent), design-md (github.com/google-labs-code/stitch-skills), and a local typography skill (not public)
- WCAG 2.2 success criteria 1.4.3, 1.4.10, 1.4.11, 2.2.2, 2.4.11, 2.5.8: https://www.w3.org/TR/WCAG22/
- Response-time limits (0.1 s / 1 s / 10 s): Jakob Nielsen, https://www.nngroup.com/articles/response-times-3-important-limits/
- OKLCH values in §5 converted and contrast-checked by script during this build (Björn Ottosson's OKLab matrices).

## Generated art on a textured page

- **Lift the art onto your own surface.** If the page has a texture (slate, paper, concrete), generate the art on
  that medium's native ground, then estimate the ground in code (min filter about 31 px, then a 40 px blur), map
  "brighter than the ground" (or darker, for ink on paper) to alpha and keep the art's tone. It then sits on the
  page's texture with no rectangle edge and no second shade of background. Check it on the real page colour.
- **Make textures in code.** Tileable FFT-filtered noise gives dust, mottling and a fill mask for type
  (`mask-image` tiled at 200-340 px) with no stock licence and no visible seam. Prove the tile with a 2x1 paste.
- **Test SVG stroke animations in WebKit.** `pathLength="1"` together with `vector-effect: non-scaling-stroke`
  gives the wrong dash length in iOS Safari, so a drawn-on line stops partway. Use dashes in user units (from
  `getTotalLength()`) and screenshot the end state in Playwright WebKit as well as Chromium.

- **Strike-throughs and highlights on text that wraps.** A text element inside a flex or grid row becomes a block,
  so a background stripe (an animated strike or highlight) is drawn once across the whole box and lands between
  the two lines. Put the stripe on an inline `<span>` with `box-decoration-break: clone` (plus the `-webkit-`
  prefix) so every line gets its own. Check a row that wraps at 390, 1024 and 1440 px.
- **Never `background-attachment: fixed` on a long page.** It repaints the whole viewport on every scroll frame,
  and every SVG filter and mask on screen gets repainted with it. Put a fixed background on a `position: fixed`
  layer (`body::before`) instead. Skip `backdrop-filter` on a sticky header over textured pages for the same
  reason. Measure paint events over a fixed scroll from a trace, not fps: fps is noise when the machine is busy.
