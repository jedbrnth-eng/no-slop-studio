#!/usr/bin/env python3
"""Copy and compress the eight style worlds from the brand9 work dir into docs/showcase/styles/.

Re-run whenever the work dir changes (e.g. new device shots):

    python docs/showcase/styles/build.py --src ~/Projects/no-slop-studio-work/brand9

Needs Pillow. Writes per style: cover.jpg, landing-desktop.jpg, landing-mobile.jpg, device.jpg,
deck.jpg (contact sheet of the 8 slides), identity.jpg (brand7 logo sheet, if any), deck.pdf (only if under 3 MB), PLAN.md, NOTES.md.
Absolute home paths are stripped from the markdown. Never copies refs/ or side_by_side images.
"""
import argparse
import os
import re
import shutil
import sys

from PIL import Image

STYLES = ["groovy", "blackletter", "tag", "psych", "pixel", "proof", "newtype", "collage"]
HERE = os.path.dirname(os.path.abspath(__file__))
MAX_PDF = 3 * 1024 * 1024
Q = 82
# The deck covers of these three carry a 12 px running head and folio that are unreadable at README size (~400 px
# wide). On a flat field they are blanked for cover.jpg only; the deck sheet keeps them.
TRIM_COVER = {"groovy", "blackletter", "tag"}
TRIM_BOXES = [(50, 35, 720, 112), (1490, 800, 1570, 875)]  # in 1600x900 cover px
# Logo sheets that show retired art (the first newtype robot read too close to an existing mecha design).
NO_SHEET = {"newtype"}


def first(root, *rels):
    for r in rels:
        p = os.path.join(root, r)
        if os.path.exists(p):
            return p
    return None


def save_jpg(src, dst, width, max_h=None):
    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    if max_h and im.height > max_h:
        im = im.crop((0, 0, im.width, max_h))
    im.save(dst, "JPEG", quality=Q, optimize=True, progressive=True)


def trim_cover(path):
    im = Image.open(path).convert("RGB")
    if im.size != (1600, 900):
        return
    px = im.load()
    for x0, y0, x1, y1 in TRIM_BOXES:
        ring = [px[x, y0] for x in range(x0, x1)] + [px[x, y1 - 1] for x in range(x0, x1)]
        ring += [px[x0, y] for y in range(y0, y1)] + [px[x1 - 1, y] for y in range(y0, y1)]
        bg = max(set(ring), key=ring.count)
        # only blank a box whose whole border is flat field, so no artwork is ever cut
        if sum(1 for c in ring if sum(abs(a - b) for a, b in zip(c, bg)) > 24) > len(ring) // 50:
            print(f"  {os.path.basename(os.path.dirname(path))}: box {x0, y0, x1, y1} not on a flat field, kept")
            continue
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[x, y] = bg
    im.save(path, "JPEG", quality=Q, optimize=True, progressive=True)


def contact(slides, dst, width=1600, cols=2, gap=12, bg=(24, 24, 24)):
    ims = [Image.open(s).convert("RGB") for s in slides]
    cw = (width - gap * (cols + 1)) // cols
    ch = round(ims[0].height * cw / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (width, rows * ch + gap * (rows + 1)), bg)
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        sheet.paste(im.resize((cw, ch), Image.LANCZOS), (gap + c * (cw + gap), gap + r * (ch + gap)))
    sheet.save(dst, "JPEG", quality=Q, optimize=True, progressive=True)


def clean_md(src, dst):
    text = open(src, encoding="utf-8").read()
    for home in ("Users", "home"):  # macOS and Linux home dirs
        text = re.sub(r"(file://)?/" + home + r"/[^/\s]+/", "~/", text)
    open(dst, "w", encoding="utf-8").write(text)


def build(src_root, style):
    s = os.path.join(src_root, style)
    out = os.path.join(HERE, style)
    os.makedirs(out, exist_ok=True)
    deck = first(s, "deck/out", "deck")
    slides = [os.path.join(deck, f"slide_{i:02d}.jpg") for i in range(1, 9)]
    slides = [p for p in slides if os.path.exists(p)]
    if not slides:
        sys.exit(f"{style}: no slides under {deck}")
    save_jpg(slides[0], os.path.join(out, "cover.jpg"), 1600)
    if style in TRIM_COVER:
        trim_cover(os.path.join(out, "cover.jpg"))
    # slide 6 is the landing-on-device slide in every deck
    save_jpg(slides[5] if len(slides) > 5 else slides[-1], os.path.join(out, "device.jpg"), 1600)
    contact(slides, os.path.join(out, "deck.jpg"))
    desk = first(s, "landing/shots/desktop_1440_full.png", "landing/desktop_1440_full.png")
    mob = first(s, "landing/shots/mobile_390_hero.png", "landing/mobile_390_hero.png")
    save_jpg(desk, os.path.join(out, "landing-desktop.jpg"), 1200, max_h=5200)
    save_jpg(mob, os.path.join(out, "landing-mobile.jpg"), 780)
    # brand7 logo sheet (newtype, collage), the sibling of brand9 in the work dir
    sheet = os.path.join(os.path.dirname(os.path.abspath(src_root)), "brand7", style, "presentation.jpg")
    if style in NO_SHEET:
        if os.path.exists(os.path.join(out, "identity.jpg")):
            os.remove(os.path.join(out, "identity.jpg"))
    elif os.path.exists(sheet):
        save_jpg(sheet, os.path.join(out, "identity.jpg"), 1600)
    pdf = first(s, "deck/out/deck.pdf", "deck/deck.pdf")
    dst_pdf = os.path.join(out, "deck.pdf")
    if pdf and os.path.getsize(pdf) < MAX_PDF:
        shutil.copyfile(pdf, dst_pdf)
    elif os.path.exists(dst_pdf):
        os.remove(dst_pdf)
    for md in ("PLAN.md", "NOTES.md"):
        if os.path.exists(os.path.join(s, md)):
            clean_md(os.path.join(s, md), os.path.join(out, md))
    size = sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out))
    print(f"{style:12s} {size / 1e6:5.2f} MB  pdf={'yes' if os.path.exists(dst_pdf) else 'skipped'}")
    return size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.expanduser("~/Projects/no-slop-studio-work/brand9"))
    ap.add_argument("styles", nargs="*", default=STYLES)
    a = ap.parse_args()
    total = sum(build(a.src, st) for st in a.styles)
    print(f"total {total / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
