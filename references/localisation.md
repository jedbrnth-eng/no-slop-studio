# Localisation and culture: native readers, script-aware type

Load this for any job with copy in more than one language, any non-Latin script, any name that will be heard in
another market, or any look borrowed from a culture. The cultural tiers (what never to use as decoration, what to use
with care) live in `aesthetics-atlas.md`, "Cultural respect". Type families per script live in `type-library.md`.
This file is the process and the numbers.

The rule above all: **every non-Latin string, and every name, gets a native reader before it ships, and their check is
logged.** A model can't be its own native reader. In our SAMCHAN showcase the maker shipped two rounds before a
cross-family reviewer pointed out that สามชั้น reads as หมูสามชั้น (pork belly) to every Thai reader, and that the
English line carried the message while the Thai was decoration (`docs/showcase/samchan/DIRECTIONS.md`).

## 1. The native-reader check

**Who.** A person who grew up reading the language, in the target market. Three independent readers for a name
(one reader's associations can be personal; three show what's shared), one for copy. A different model family can
do a first pass and catch a lot, but it is not the sign-off for a name or anything printed or sold.

**Ask for observations, not opinions** (Operative Words, "Red flags and red herrings"). Don't ask "do you like it".
Ask:
1. How would you say this out loud? Is there one obvious pronunciation?
2. Does it sound or look like another word, slang term, name or phrase? Which, and what does that mean?
3. Is there a regional, political, religious or historical reading in your market?
4. Does any line read as translated rather than written? Which word gives it away?
5. Is anything here rude, childish, old-fashioned or a joke you didn't intend?
6. For a pun or wordplay: does it land, and does it land on the reading we meant?

**Red flags vs red herrings.** A near-homophone is not automatically a problem: the Chevrolet Nova "no va" failure
never happened, and the car sold well in Latin America (Snopes, via Operative Words and namingstudio.ai). Weigh a hit
by how many readers raise it unprompted, how strong the association is, and whether the category makes it worse.
Real collisions do happen and get caught this way: Honda renamed "Fitta" (Jazz) before the Nordic launch; IKEA
adjusted Swedish product names before its 2012 Bangkok launch (namingstudio.ai, press sources cited there).

**Recheck before launch.** Meanings move: a name can clear every check and later collide with the news (Isis Wallet
became Softcard; same source). Date every check and redo it if launch slips by months.

**Log it** in the brief or `CREDITS.md`:
```
Native reader: <name or role>, <language/market>, <date> · checked: name, headline, body, legal · notes: <hits>
```
No log line means the string hasn't been checked, whatever anyone remembers.

## 2. Transcreate, don't translate

- Write each language natively from the brief, not line by line from the English. Copy written in one language and
  translated reads as translated, and jokes rarely survive.
- Decide which language leads. On a Thai-first brand the Thai line carries the message and the English is the
  helper, not the reverse. Size and position follow that choice.
- Never let an image or video model draw any script. Non-Latin lettering from generators is usually wrong in ways
  the maker can't see.
- No fake scripts (Latin letters dressed as Thai, Cyrillic or Chinese; "Я" for R). They read as mockery to people
  who use the script (`aesthetics-atlas.md`).
- Puns are the riskiest copy there is. A pun that works for one reader can be crude for the next. Native-check it
  specifically (question 6 above).

## 3. Script-aware type

General rule: **set the real copy in the real font at the real size before deciding anything**, and view it at 100%.
Missing glyphs fall back silently, and the fallback is the giveaway (`type-library.md`, the ฿ example).

### Thai

Thai stacks vowels and tone marks above and below each consonant, sometimes two deep (ผู้, ที่), has no spaces
between words and no case. What follows comes from a 2026 measurement of all 34 Google Fonts Thai families in
Chrome and Safari (phayan.com) and Memorable Press's Thai-on-the-web guide.

- **Line height.** Body 1.6-1.8. The median paragraph font needed 1.64 (Chrome) / 1.66 (Safari) before a box with
  hidden overflow stopped cutting marks; at 1.5, 19 of 26 paragraph fonts cut something. Range by face: Kanit 1.39,
  Anuphan 1.44, Noto Sans Thai 1.48, IBM Plex Sans Thai 1.64, IBM Plex Sans Thai Looped 1.80, Sarabun 1.89. Check
  the face you picked, not the median.
- **Headroom (the tone-mark rule).** A stacked syllable such as กี้ rises above the line box. Keep at least about 0.35
  em of clear space between the top of a Thai line and anything above it: a frame edge, a rule, a product, the
  canvas top. In posters and covers, look at the highest stacked mark in the headline at 100% and measure its gap.
  SAMCHAN r1 cut ั้ of ชั้น against the top edge; that is the failure this rule prevents.
- **Never clip.** Buttons, inputs, badges, chips and anything with `overflow: hidden` need padding, not a fixed
  height (`padding-block: 0.35em` is a good start). Test with a tall stack like ปั้น or ฟื้น in the control.
- **Collisions.** 11 of the 34 Google Thai families put a mark into a letter in some normal combination, nearly
  always the short vowel ั under a tone mark on a tall letter (ฝั่ง, ปั้น). Noto Sans Thai, Kanit and Anuphan were
  clean and need the least height. Some faces collide only in bold (Mitr, Pridi, Noto Sans Thai Looped). Test the
  weight you ship: set `ฝั่ง ปั้น น้ำ ที่ ผู้ ฎุ` at display size and look.
- **Size matching.** Thai fonts use the em box differently; TH Sarabun New draws small, which is why Thai official
  documents set it at 16 pt. Compare Thai and Latin in one mixed line and use `size-adjust` on the Thai
  `@font-face` when one family name serves both scripts.
- **Breaking.** `lang="th"` on Thai text so the browser uses its Thai dictionary. Never `word-break: break-all` (it
  splits a letter from its vowel). Don't justify Thai (it only stretches the few phrase spaces). Hint breaks in names
  with `<wbr>` or U+200B.
- **No letter-spacing, no faux italic, no caps.** Tracking breaks the letter-to-mark relation; italic isn't a Thai
  tradition and synthesised slants look broken (`font-synthesis: none`); `text-transform: uppercase` does nothing, so
  a heading system built on caps needs another device in Thai.
- **Looped vs loopless.** Loopless (Kanit, Anuphan, IBM Plex Sans Thai) reads modern and suits display and UI; looped
  (IBM Plex Sans Thai Looped, Trirong, Taviraj) reads formal and suits long text and labels people must trust.
- **Kanit Black is the first Thai face every model reaches for.** It's a good face; just make it a choice with a
  reason, the same way Inter is (`type-library.md`).

### CJK (Chinese, Japanese, Korean)

No true italics (emphasise with weight, colour or brackets); body leading 1.7-1.9; no negative tracking; Korean
wants `word-break: keep-all`; files are large, so subset or use sliced CSS. Pair a Latin face whose x-height and
weight match the CJK face's own Latin, or use the family's own Latin. Details in `type-library.md`.

### Right-to-left (Arabic, Hebrew) and other scripts

General practice, not measured here: set `dir="rtl"` and build with logical properties (`margin-inline-start`) so the
layout mirrors; mirror directional icons (back arrows) but not media controls or logos; never connect Arabic letters
by hand or set them in a font without proper shaping; check numerals (Western vs Eastern Arabic) with the native
reader. Devanagari and other scripts with a headline or stacked conjuncts need the same "real copy, real size,
look at 100%" test as Thai. When a script is new to the job, say so in the brief and plan the native read.

## 4. Culture checks

- Run the three tiers in `aesthetics-atlas.md` ("Cultural respect") on every direction that borrows from a living
  culture, the owner's own included.
- Colour and number meanings vary by market. Don't apply a meaning from a listicle; ask the native reader whether
  anything in the palette, numbers or gestures reads wrong there, and log the answer.
- Legal limits travel with the market: advertising rules for alcohol, cannabis, tobacco, health claims and royal or
  state symbols differ by country (`brand-craft.md` worked example: Thai cannabis advertising). Record who checked.
- Credit and pay living makers whose craft a look comes from (sign painters, letterers).

## 5. Checklist (add to the QA step for any multi-language or non-Latin job)

- [ ] Native-reader log line exists for every language and every name, dated.
- [ ] Each language written natively; the leading language is named in the brief and leads on the page.
- [ ] Real copy set in the shipped weight at the shipped size, viewed at 100%; no fallback glyphs.
- [ ] Thai: line height at or above the face's measured minimum; headroom of ~0.35 em above every stacked mark;
      the collision test string checked in the shipped weight; nothing clipped in buttons or chips.
- [ ] No generated lettering in any script; no fake scripts.
- [ ] Culture tiers checked; legal copy for each market signed off by a named person.

## Sources

- Phayan, "Google Fonts Thai: which of 34 stack tone marks cleanly?" (27 Nov 2026 measurement, Chrome and Safari):
  https://www.phayan.com/blog/google-fonts-thai-tone-marks
- Memorable Press, "Thai on the web: CSS for Thai text": https://memorablepress.com/guides/thai-on-the-web/
- r12a, Thai script summary (W3C i18n notes): https://r12a.github.io/scripts/tutorial/summaries/thai
- Operative Words, "Red flags and red herrings: how to check brand names in foreign languages" (three independent
  native speakers; observations not opinions):
  https://www.operativewords.com/blog/2010/02/red-flags-and-red-herrings-nuances-of.html
- NamingStudio, "10 product naming fails" (Honda Fitta, Pajero/Montero, Kia Provo, Isis Wallet, IKEA Thailand, the
  Nova myth, with press sources): https://namingstudio.ai/en/insights/10-product-naming-fails
- SAMCHAN showcase in this repo (`docs/showcase/samchan/`): the pun and the tone-mark cut.
