#!/usr/bin/env python3
"""Copy and compress the brand files from the brand7 work dir into docs/brand/ (tarot) and docs/brand/alt-collage/.

    python docs/brand/build_brand.py --src ~/Projects/no-slop-studio-work/brand7

Needs Pillow. Banners are quantised to 256 colours (median cut + Floyd-Steinberg), which is visually lossless on
these print-textured images and keeps banner.png < 1.2 MB and banner@2x.png < 3 MB. icon-1024/128.png are rendered
from icon.svg separately (cairosvg). Never copies refs/ or side_by_side.jpg (they hold the owner's look-only refs).
"""
import argparse
import os
import shutil

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def png256(src, dst):
    im = Image.open(src).convert("RGB")
    q = im.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    q.save(dst, optimize=True)


def jpg(src, dst, width, q=86):
    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(dst, "JPEG", quality=q, optimize=True, progressive=True)


def tarot(src):
    t = os.path.join(src, "tarot")
    png256(os.path.join(t, "banner/banner-1280x640.png"), os.path.join(HERE, "banner.png"))
    png256(os.path.join(t, "banner/banner-2560x1280.png"), os.path.join(HERE, "banner@2x.png"))
    for a, b in [("logo/master_colour.svg", "mark.svg"), ("logo/onecolour.svg", "mark-one-colour.svg"),
                 ("logo/icon_onecolour.svg", "icon.svg"), ("logo/icon_small_onecolour.svg", "icon-small.svg"),
                 ("logo/icon-512.png", "icon-512.png"), ("logo/icon-32.png", "favicon-32.png"),
                 ("logo/icon-16.png", "favicon-16.png"), ("CRIT.md", "CRIT.md")]:
        shutil.copyfile(os.path.join(t, a), os.path.join(HERE, b))
    jpg(os.path.join(t, "out/card.png"), os.path.join(HERE, "card.jpg"), 1200)
    jpg(os.path.join(t, "presentation.jpg"), os.path.join(HERE, "presentation.jpg"), 1600)


def collage(src):
    c = os.path.join(src, "collage")
    out = os.path.join(HERE, "alt-collage")
    os.makedirs(out, exist_ok=True)
    png256(os.path.join(c, "banner/banner_1280x640.png"), os.path.join(out, "banner.png"))
    png256(os.path.join(c, "banner/banner_2560x1280.png"), os.path.join(out, "banner@2x.png"))
    for f in ["noslop_master.svg", "noslop_onecolour.svg", "emblem.svg", "emblem_onecolour.svg",
              "emblem_reversed.svg", "emblem_512.png"]:
        shutil.copyfile(os.path.join(c, "logo", f), os.path.join(out, f))
    jpg(os.path.join(c, "presentation.jpg"), os.path.join(out, "presentation.jpg"), 1636)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.expanduser("~/Projects/no-slop-studio-work/brand7"))
    a = ap.parse_args()
    tarot(a.src)
    collage(a.src)
    for root, _, files in os.walk(HERE):
        if "archive" in root:
            continue
        for f in sorted(files):
            if f.endswith((".png", ".jpg")):
                p = os.path.join(root, f)
                print(f"{os.path.relpath(p, HERE):40s} {os.path.getsize(p) / 1e6:6.2f} MB")


if __name__ == "__main__":
    main()
