# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Thumbnail-stage rough: a wobbly marker plate + 'NOI', drawn with jitter as a stand-in for a paper sketch.
It only feeds vectorize.py to get a first trace; the shipped mark is redrawn on the grid in build_logo.py."""
import math, random
from PIL import Image, ImageDraw
random.seed(7)
W, H = 900, 380
im = Image.new("L", (W, H), 245); d = ImageDraw.Draw(im)
def wob(pts, w):
    q = [(x + random.uniform(-4, 4), y + random.uniform(-4, 4)) for x, y in pts]
    d.line(q + [q[0]], fill=20, width=w, joint="curve")
for cx in (150, 330):
    wob([(cx + 120 * math.cos(t / 40 * 2 * math.pi), 190 + 115 * math.sin(t / 40 * 2 * math.pi)) for t in range(40)], 26)
    d.ellipse([cx - 40, 150, cx + 40, 230], fill=245)
d.polygon([(150, 100), (330, 100), (330, 280), (150, 280)], fill=20)
for cx in (150, 330):
    d.ellipse([cx - 52 + random.uniform(-3, 3), 138, cx + 52, 242], fill=245)
d.line([(520, 300), (520, 80), (630, 300), (630, 80)], fill=20, width=44, joint="curve")
d.ellipse([665, 75, 805, 305], outline=20, width=44)
d.line([(850, 80), (850, 300)], fill=20, width=40)
im.save("make/sketch/rough.png"); print("rough.png")
