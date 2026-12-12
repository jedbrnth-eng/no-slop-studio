# Credits: HOTLINE · สายด่วน (showcase rebuild)

HOTLINE is a fictional app. Every vendor, rider, address, rating, price and order number is sample data.
The Thai was written by the agent and still needs a native reader (needs native check).

## Generated images (Nano Banana 3, Gemini app, owner's subscription; disclosed)
- `gen/scene_table.jpg`: night stall table scene with three blank-screen phones (no text, no logos). The screens in
  `out/hero.jpg` are real HTML/CSS renders composited with `scripts/device_shot.py`; the generator never drew UI.
- `gen/krapao_hero.jpg`, `gen/grid_dishes.jpg`, `gen/grid_krapao.jpg`: the food set used inside the screens
  (kra pao, moo ping, boat noodles, khao kha moo, mango sticky rice), one consistent night-stall light.
  Cropped by `app_src/crop_gen.py`. They are generated stand-ins for dishes, not photos of a real stall.
- No real place, vendor or person is depicted.

## Type (OFL)
Kanit (Cadson Demak), IBM Plex Sans Thai (IBM), Chakra Petch (Cadson Demak). Licences in `app_src/fonts/`.

## Icons
Lucide (ISC), `app_src/icons/LICENSE.txt`.

## Replaced from round 1
The Wikimedia Commons / Flickr food photos (CC BY / BY-SA / CC0) are no longer used in these screens.

## Hero update (after the outside crit)
The final `hero.jpg` no longer uses `gen/scene_table.jpg`. It is a second Nano Banana 3 scene, `make/hand_raw.jpg`:
one hand holding one phone at a night stall, blank grey screen, no text. The real `app_src/home.html` render
(390 css px @3x) was warped onto that screen with `device_shot.py`. Prompt and hashes are in `provenance.json`.
The outside judge saw the earlier three-phone hero, not this one.
