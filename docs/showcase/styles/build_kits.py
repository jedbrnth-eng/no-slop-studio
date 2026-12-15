# /// script
# dependencies = ["pillow"]
# ///
"""One preview per style: desktop landing (first two screens), phone landing and the 8-slide deck, side by side
at one height, so the whole kit reads at a glance. Writes <style>/kit.jpg (1600 wide).
usage: uv run docs/showcase/styles/build_kits.py"""
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
STYLES = ["groovy", "blackletter", "tag", "psych", "pixel", "proof", "newtype", "collage"]
H, GAP, PAD, BG, OUT_W = 1200, 36, 40, (22, 22, 22), 1600

for s in STYLES:
    d = HERE / s
    desk = Image.open(d / "landing-desktop.jpg").convert("RGB")
    desk = desk.crop((0, 0, desk.width, min(desk.height, int(desk.width * 1.3))))  # first ~2 screens
    phone = Image.open(d / "landing-mobile.jpg").convert("RGB")
    deck = Image.open(d / "deck.jpg").convert("RGB")
    parts = [im.resize((round(im.width * H / im.height), H), Image.LANCZOS) for im in (desk, phone, deck)]
    W = sum(p.width for p in parts) + GAP * 2 + PAD * 2
    sheet = Image.new("RGB", (W, H + PAD * 2), BG)
    x = PAD
    for p in parts:
        sheet.paste(p, (x, PAD))
        x += p.width + GAP
    sheet = sheet.resize((OUT_W, round(sheet.height * OUT_W / sheet.width)), Image.LANCZOS)
    sheet.save(d / "kit.jpg", quality=84, optimize=True, progressive=True)
    print(s, sheet.size, (d / "kit.jpg").stat().st_size // 1024, "KB")
