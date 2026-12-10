# Credits: HOTLINE · สายด่วน

HOTLINE is a fictional app made for this showcase. Every vendor, rider, address, rating, price and order
number on the screens is sample data, not a claim. The Thai was written by the agent and has not yet been
checked by a native reader (owner decision 1 in BRIEF.md).

## Photos used inside the screens (cropped, not otherwise edited; `app/img/`, ledger in `app/img/provenance.json`)

| Used as | Title | Author | Licence | Source |
|---|---|---|---|---|
| vendor hero, home row, menu row 1 | Kao Rad Pad Kra Pao | WordRidden | CC BY 2.0 | https://www.flickr.com/photos/97844767@N00/3369547949 |
| menu row 2 | Kao Pad Kra Pao | adactio | CC BY 2.0 | https://www.flickr.com/photos/74105777@N00/5805435853 |
| menu row 3 (sold out) | Kao Rad Pad Kra-pao with chicken and fried egg | Andy Li | CC0 | https://commons.wikimedia.org/wiki/File:Kao_Rad_Pad_Kra-pao_with_chicken_and_fried_egg_-_Unithai_2025-07-30.jpg |
| home, Pa Daeng card | Moo Ping | rjw1 | CC BY-SA 2.0 | https://www.flickr.com/photos/48524258@N00/2670350119 |
| home, boat-noodle card | Boat noodles | Flickr user Alpha | CC BY-SA 2.0 | https://commons.wikimedia.org/wiki/File:Boat_noodles.jpg |
| home, pork-leg row | Khao kha moo thailand | Amin | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Khao_kha_moo_thailand.jpg |
| home, closed mango row | Mango sticy rice | Dennis Wong from Hong Kong | CC BY 2.0 | https://commons.wikimedia.org/wiki/File:Mango_sticy_rice_(3859549574).jpg |

The three CC BY-SA crops are adaptations; they stay under their CC BY-SA licence with this attribution. The
screen PNGs and hero.jpg that contain them carry the same attribution (it is also printed on the hero).

## Licensed references (public board, `board.jpg`; full list with lessons in `refs.json`)

Night markets, light and signage from Wikimedia Commons or Openverse/Flickr:
01-03 shankar s. (CC BY 2.0) · 04 Deepak-nsk (CC0) · 05, 07 Ninara from Helsinki (CC BY 2.0) · 06 Christophe95 (CC BY-SA 4.0) ·
08 Pauloleong2002 (CC BY-SA 4.0) · 10, 11 aotaro from Yokohama (CC BY 2.0) · 14 Pierrick Lemaret (CC BY 3.0) ·
15 avlxyz (CC BY-SA 2.0) · 17, 18, 20 PattayaPatrol (CC BY-SA 2.0 / 4.0) · 22 Banej (CC BY-SA 3.0) · 23 Sasha India (CC BY 2.0) ·
29 Timo Kozlowski (CC BY-SA 2.0) · 30 Brandon Fick (CC BY 2.0) · 31 Per Meistrup (CC BY-SA 4.0).

Museum open-access images (CC0), added for light and signage lessons:
54 Utagawa Hiroshige, *Junkei machi Yomise no Zu* (ca. 1828), The Met, https://www.metmuseum.org/art/collection/search/55120 ·
55 Georges de La Tour, *Saint Peter Repentant* (1645), Cleveland Museum of Art, https://clevelandart.org/art/1951.454 ·
56 Louis Vert, *La soupe aux Halles* (ca. 1900), The Met, https://www.metmuseum.org/art/collection/search/941608.

Exact file pages are in `refs.json` (`url`). Palette tokens name the ref each came from in DIRECTIONS.md.

## Looked at (look-only, not reproduced)

Pulled logged-out with `studio.py inspo pull` (thumbnails kept in the private work folder only, never on the public board):
- Pinterest search "night market food delivery app" and "neubrutalism mobile app" (https://www.pinterest.com/search/pins/?q=night%20market%20food%20delivery%20app): loaded. Kept 35 (green food-app kit), 37 (dark-mode food app), 52 ("bloom" coffee app), 53 (neubrutalism course app). Lessons: the dark food-app median is grey cards + orange pills; the neubrutalist "kit" is pastel blocks on a SaaS layout, exactly what atlas 9 calls slop; an app can carry a poster voice (52). Pins are reposts and the tool did not record makers.
- Are.na search (https://www.are.na/block/8252267, https://www.are.na/block/12279231): loaded. A New Yorker "ghost kitchen" illustration (flat colour + black cut line) and a THE CITY story on NYC delivery workers (riders are people: name and bike on the tracking screen, not just a dot).
- Cosmos search (https://www.cosmos.so/search/night%20market%20food%20delivery%20app): loaded. Two food-app case studies (green/white, red/black): both Avoid.
- Dribbble: the inspo tool's grab was ad banners and category tiles, discarded. Loaded separately in a headless browser: https://dribbble.com/search/food-delivery-app-dark, https://dribbble.com/search/neubrutalism-mobile-app, https://dribbble.com/search/thai-food-app. Lesson: page one is burger heroes on grey rounded cards; nothing night-market or Thai beyond one onboarding set.
- Behance: blocked. HTTP 400 in the headless browser (two URLs) and HTTP 403 through the inspo tool, which then saved three Adobe Stock results instead of Behance projects; those were discarded. Not seen.
- Mobbin: login wall (https://mobbin.com/search/apps/ios?...q=line%20man redirected to the marketing page). Not seen.
- Pinterest in the headless browser: login modal over the results; only the suggestion chips (Jodd Fairs, Asiatique, Chinatown) and two blurred pins were visible.
- Fonts In Use search "Kanit": the tool saved a paid ad and an unrelated site; discarded, not counted.
- App Store screenshots via `ref_search.py --source itunes`: LINE MAN (https://apps.apple.com/us/app/line-man-food-delivery-more/id1076238296) and Grab (https://apps.apple.com/us/app/grab-taxi-ride-food-delivery/id647268330), developer copyright, Avoid group, kept off the public board.

## Fonts (all SIL OFL 1.1; files and licences in `app/fonts/`)
- Kanit, Cadson Demak (google/fonts): wordmark Black Italic, headings SemiBold/Bold.
- IBM Plex Sans Thai, IBM (google/fonts): all UI text, Thai and Latin.
- Chakra Petch, Cadson Demak (google/fonts): prices, times, countdowns.

## Icons
Lucide (lucide-static 1.89.0), ISC licence, https://lucide.dev; SVGs in `app/icons/`, licence in `app/icons/LICENSE.txt`. The status-bar glyphs are drawn by hand.

## Tools
No-Slop Studio scripts: `studio.py init/refs/board/inspo/qa/status`, `ref_search.py`, `palette.py` (OKLCH tokens, both modes PASS), `fonts.py get`, `sheet.py`, `provenance.py`. Chromium 159 via Playwright for every render (screens, hero, test frame). Pillow for photo crops and the process strip only (no type). No image generation, no paid APIs.

## Thai strings and meanings (for the native reader)
สายด่วน hotline · ตีหนึ่งกว่าแล้ว ยังเปิด 38 ร้าน "past 1 a.m., 38 stalls still open" · ใกล้ปิด closing soon · ใกล้คุณ near you · ปิดแล้ว เปิดพรุ่งนี้ 17:00 closed, opens tomorrow 17:00 · คิวยาว +15 นาที long queue +15 min · เตือน remind me · ขายดีสุด best seller · เผ็ดกลาง / เผ็ดมาก medium / very spicy · หมดแล้วคืนนี้ sold out tonight · ดูตะกร้า view cart · ถึงประมาณ arriving about · ฝนตกแถวรัชดา อาจช้ากว่านี้ 5 นาที rain around Ratchada, may be 5 min later · ขึ้นกระทะ ไฟแลบ "on the wok, flames flashing" · พี่ต้นรับของแล้ว กำลังไป "P' Ton picked it up, on the way" · ถึงหน้าห้อง 4B at the door of room 4B.
