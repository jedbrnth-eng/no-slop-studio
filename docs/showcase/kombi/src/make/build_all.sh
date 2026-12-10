#!/usr/bin/env bash
# Rebuild every OO NOI MOTO deliverable from source. Run from the job folder:
#   export PATH=~/.local/bin:$PATH; unset PYTHONPATH; bash make/build_all.sh
# Needs the no-slop-studio repo at $NSS (scripts: palette, mockup, logo_check, print_check).
set -euo pipefail
NSS=${NSS:-$HOME/Projects/no-slop-studio}
J=$(pwd)
R="uv run -q make/render.py"
PIL="uv run -q --with pillow python -c"

# 1 colour tokens (seeds: tarp from ref 10, hoist from ref 51)
(cd "$NSS" && uv run -q scripts/palette.py --seed "#2D6BB4" --seed "#F7AE2E" --name "OO NOI MOTO" --out "$J/make/colour" >/dev/null)

# 2 marks: hand-built SVG on the unit grid + shaped/outlined Thai and descriptor
uv run -q make/build_logo.py

# 3 photo bases (CC0, Mussi Katz, Flickr _k sizes) are in make/: base_gate_k.jpg (ref 10), base_wall_k.jpg (ref 49),
#   base_hoist_k.jpg (ref 51). Crops:
$PIL "from PIL import Image; Image.open('make/base_hoist_k.jpg').crop((0,700,1460,1727)).save('make/base_post_crop.jpg',quality=95)"

# 4 applications (HTML + Chromium; every word is real type)
$R make/apps/shutter.html out/apps/shutter.png --w 2400 --h 1500
$PIL "from PIL import Image; Image.open('out/apps/shutter.png').crop((250,140,1945,1365)).save('out/apps/shutter_bay.png')"
$R make/apps/invoice.html out/apps/invoice_header.png --w 2480 --h 1060 --scale 2
$R make/apps/post.html out/apps/ig_post.png --w 1080 --h 1350 --scale 1.3333334
$R out/logo/app_tile.svg out/apps/ig_avatar.png --w 2160
$R make/apps/patch.html out/apps/patch.png --w 1050 --h 675 --scale 2 --bg none
$R make/apps/card.html make/card_spread.png --w 2292 --h 720
$PIL "
from PIL import Image
s=Image.open('make/card_spread.png').convert('RGB')
for i,n in enumerate(('front','back')):
    c=s.crop((1146*i,0,1146*(i+1),720)); c.save(f'make/card_{n}.png',dpi=(300,300)); c.crop((35,35,1111,685)).save(f'make/card_{n}_trim.png')"
uv run -q make/to_cmyk.py make/card_front.png out/print/card_front_cmyk.tif
uv run -q make/to_cmyk.py make/card_back.png out/print/card_back_cmyk.tif
$R out/logo/app_tile.svg make/fav16.png --w 16
$R out/logo/app_tile.svg make/fav32.png --w 32

# 5 mockups on real photos
$R make/apps/wallsign.html make/wallsign.png --w 1230 --h 1020 --bg none
(cd "$NSS" && uv run -q scripts/mockup.py --base "$J/make/base_wall_k.jpg" --design "$J/make/wallsign.png" \
  --quad "1012,48 1424,52 1422,392 1010,388" --ink print --texture 0.6 --absorb 0.18 --shade 1.0 --edge-soften 1.2 \
  --out "$J/make/mock_wall_full.png")
$PIL "from PIL import Image; Image.open('make/mock_wall_full.png').convert('RGB').crop((700,0,1680,840)).save('make/mock_wall.jpg',quality=90)"
$R make/apps/board.html make/board_art.png --w 2090 --h 1000 --bg none
uv run -q make/board_light.py
uv run -q make/shadow_base.py
(cd "$NSS" && uv run -q scripts/mockup.py --base "$J/make/base_gate_shadow.jpg" --design "$J/make/board_art_lit.png" \
  --quad "468,70 1196,58 1200,412 472,420" --ink print --shade 0.0 --texture 0.04 --absorb 0.0 --displace 0 --edge-soften 0.7 \
  --out "$J/make/mock_gate_raw.png")
$PIL "from PIL import Image; Image.open('make/mock_gate_raw.png').convert('RGB').crop((0,0,1620,1365)).save('out/mock_gate.jpg',quality=90)"

# 6 sheets
$R make/apps/hero.html make/hero.png --w 2400 --h 1600
$R make/apps/applications.html make/applications.png --w 2400
$PIL "
from PIL import Image
Image.open('make/hero.png').convert('RGB').save('out/hero.jpg',quality=88)
Image.open('make/applications.png').convert('RGB').save('out/applications.jpg',quality=88)"
rm -f out/logo/*.render.html out/logo/variants/*.render.html
echo "build_all: done"
