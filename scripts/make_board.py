#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow"]
# ///
"""Build an inspo board from a folder of reference images.

Usage:
  python3 make_board.py <refs_dir> [--title "Board title"] [--out <dir>] [--cols 4]

Reads <refs_dir>/refs.json when present (list of objects):
  {"file": "01.jpg", "url": "https://...", "creator": "...", "source": "Dribbble",
   "lesson": "thin underline highlight", "score": 8, "licence": "inspiration only",
   "group": "Type"}
Images without an entry still appear (lesson blank, flagged in the report).

Writes to --out (default <refs_dir>/..):
  board.html  self-contained masonry board (images embedded as JPEG data URIs)
  board.png   contact sheet with captions and a 6-colour palette strip per ref
  palette.txt board-wide palette (hex + share), plus per-ref palettes
Prints a summary line: refs, missing lessons, missing urls, output paths.
"""
import argparse, base64, html, io, json, os, re, sys
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def palette(img, n=6):
    small = img.convert("RGB").copy()
    small.thumbnail((160, 160))
    q = small.quantize(n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts) or 1
    out = []
    for c, idx in counts:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        out.append(("#%02x%02x%02x" % (r, g, b), c / total))
    return out


THAI_FONTS = ("/System/Library/Fonts/Supplemental/Thonburi.ttc", "/System/Library/Fonts/Thonburi.ttc",
              "/System/Library/Fonts/Supplemental/Ayuthaya.ttf", "/System/Library/Fonts/Supplemental/Sathu.ttf",
              "/System/Library/Fonts/Supplemental/Silom.ttf", "/System/Library/Fonts/Supplemental/Krungthep.ttf",
              "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",
              "/usr/share/fonts/opentype/noto/NotoSansThai-Regular.ttf",
              "/usr/share/fonts/truetype/tlwg/Loma.ttf", "/usr/share/fonts/truetype/tlwg/Garuda.ttf")


def has_thai(text):
    return any("\u0e00" <= ch <= "\u0e7f" for ch in str(text or ""))


def font(size, text=""):
    """Latin UI face; when the text holds Thai, the first installed face with Thai coverage
    (Helvetica has none: Thai would render as boxes)."""
    if has_thai(text):
        for p in THAI_FONTS:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except OSError:
                    pass
    for p in ("/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc",
              "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def thumb_data_uri(img, max_w=900):
    im = img.convert("RGB").copy()
    im.thumbnail((max_w, max_w * 3))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def look_only(m):
    lic = str(m.get("licence", "")).lower()
    return (m.get("kind") == "look-only" or lic.startswith("look-only") or lic.startswith("look only")
            or "inspiration only" in lic or "-nc" in lic or " nc" in lic
            or "-nd" in lic or " nd" in lic or "editorial" in lic or "all rights reserved" in lic)


def load(refs_dir):
    meta_path = os.path.join(refs_dir, "refs.json")
    meta = {}
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as fh:
            for m in json.load(fh):
                meta[m["file"]] = m
    files = sorted(f for f in os.listdir(refs_dir) if os.path.splitext(f)[1].lower() in EXTS)
    # entries in refs.json that live in subfolders (e.g. synthetic/) are boarded too
    files += sorted(f for f in meta if (os.sep in f or "/" in f) and inside(refs_dir, f)
                    if os.path.splitext(f)[1].lower() in EXTS and os.path.exists(os.path.join(refs_dir, f)))
    items = []
    for f in files:
        try:
            img = Image.open(os.path.join(refs_dir, f))
            img.load()
        except Exception as e:  # unreadable file: report it, keep going
            print("skip %s: %s" % (f, e), file=sys.stderr)
            continue
        m = dict(meta.get(f, {"file": f}))
        m["_img"] = img
        m["_pal"] = palette(img)
        items.append(m)
    items.sort(key=lambda m: (m.get("group", "~"), -float(m.get("score", 0) or 0)))
    return items


def inside(root, rel):
    """refs.json names files; a name that resolves outside the refs folder is never opened."""
    base = os.path.realpath(root)
    p = os.path.realpath(os.path.join(base, rel))
    return p.startswith(base + os.sep)


def write_html(items, title, path, board_pal):
    tiles = []
    for m in items:
        chips = "".join('<i style="background:%s" title="%s"></i>' % (h, h) for h, _ in m["_pal"])
        link = m.get("url", "") or ""
        if not re.match(r"(?i)^https?://", str(link)):  # scraped data: no javascript:, data: or file: links
            link = ""
        src = html.escape(m.get("source", ""))
        cap = html.escape(m.get("creator", ""))
        a_open = '<a href="%s" target="_blank" rel="noopener">' % html.escape(link) if link else ""
        a_close = "</a>" if link else ""
        tiles.append(
            '<figure>%s<img src="%s" alt="">%s<figcaption><b>%s</b> <span>%s%s</span>'
            '<p>%s</p><div class="pal">%s</div><small>%s · score %s</small></figcaption></figure>' % (
                a_open, thumb_data_uri(m["_img"]), a_close, html.escape(m.get("group", "")), cap,
                (" · " + src) if src else "", html.escape(m.get("lesson", "(no lesson yet)")), chips,
                html.escape(m.get("licence", "licence unknown")), html.escape(str(m.get("score", "?")))))
    strip = "".join('<i style="background:%s;flex:%.3f" title="%s"></i>' % (h, max(s, .02), h) for h, s in board_pal)
    doc = """<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<meta name="referrer" content="no-referrer"><title>%s</title>
<style>
:root{--bg:#141414;--ink:#ededed;--mute:#8e8e93;--card:#1e1e1f}
body{margin:0;background:var(--bg);color:var(--ink);font:13px/1.45 'Helvetica Neue',Helvetica,Arial,sans-serif}
header{padding:40px 40px 16px}h1{font:700 40px/1 'Helvetica Neue',Helvetica,Arial,sans-serif;margin:0 0 12px;letter-spacing:-.025em}
.strip{display:flex;height:14px;overflow:hidden;margin-top:14px}.strip i{display:block}
main{columns:4 280px;column-gap:14px;padding:16px 40px 60px}
figure{break-inside:avoid;margin:0 0 14px;background:var(--card)}
img{display:block;width:100%%}figcaption{padding:9px 10px 11px}figcaption span{color:var(--mute)}
figcaption b{text-transform:uppercase;letter-spacing:.06em;font-size:11px}
p{margin:6px 0}small{color:var(--mute)}.pal{display:flex;gap:2px;margin:6px 0}.pal i{width:16px;height:16px}
</style><header><h1>%s</h1><div>%d refs · board palette</div><div class="strip">%s</div></header><main>%s</main>""" % (
        html.escape(title), html.escape(title), len(items), strip, "".join(tiles))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)


def write_png(items, title, path, cols):
    W, pad, cap_h = 420, 16, 78
    f_title, f_cap = font(30), font(13)
    cells = []
    for m in items:
        im = m["_img"].convert("RGB").copy()
        im.thumbnail((W, W * 2))
        cells.append((m, im))
    col_h = [90] * cols
    pos = []
    for m, im in cells:
        c = col_h.index(min(col_h))
        pos.append((c, col_h[c]))
        col_h[c] += im.height + cap_h + pad
    sheet = Image.new("RGB", (cols * (W + pad) + pad, max(col_h) + pad), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 28), title, fill=(237, 237, 237), font=font(30, title))
    for (m, im), (c, y) in zip(cells, pos):
        x = pad + c * (W + pad)
        sheet.paste(im, (x, y))
        cy = y + im.height + 6
        line1 = ("%s  %s" % (m.get("group", ""), m.get("creator", ""))).strip()[:52]
        line1 = line1 or m["file"]
        line2 = (m.get("lesson") or "(no lesson yet)")[:56]
        d.text((x, cy), line1, fill=(237, 237, 237), font=font(13, line1) if has_thai(line1) else f_cap)
        d.text((x, cy + 18), line2, fill=(142, 142, 147), font=font(13, line2) if has_thai(line2) else f_cap)
        for i, (h, _) in enumerate(m["_pal"]):
            d.rectangle([x + i * 22, cy + 40, x + i * 22 + 18, cy + 58], fill=h)
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("refs_dir")
    ap.add_argument("--title", default="Inspo board")
    ap.add_argument("--out")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--public", action="store_true",
                    help="leave out look-only refs (inspo.py pulls, App Store 'inspiration only', NC/ND/editorial): "
                         "for boards you publish")
    a = ap.parse_args()
    out = a.out or os.path.dirname(os.path.abspath(a.refs_dir))
    os.makedirs(out, exist_ok=True)
    items = load(a.refs_dir)
    if a.public:
        before = len(items)
        items = [m for m in items if not look_only(m)]
        if before - len(items):
            print("public: left out %d look-only refs" % (before - len(items)))
    if not items:
        sys.exit("no readable images in %s" % a.refs_dir)
    agg = Counter()
    for m in items:
        for h, s in m["_pal"]:
            agg[h] += s
    tot = sum(agg.values())
    board_pal = [(h, s / tot) for h, s in agg.most_common(8)]
    write_html(items, a.title, os.path.join(out, "board.html"), board_pal)
    write_png(items, a.title, os.path.join(out, "board.png"), a.cols)
    with open(os.path.join(out, "palette.txt"), "w") as fh:
        fh.write("board: " + " ".join("%s %.0f%%" % (h, s * 100) for h, s in board_pal) + "\n")
        for m in items:
            fh.write("%s: %s\n" % (m["file"], " ".join(h for h, _ in m["_pal"])))
    no_lesson = sum(1 for m in items if not m.get("lesson"))
    no_url = sum(1 for m in items if not m.get("url") and m.get("kind") != "synthetic")  # synthetic refs have prompts, not URLs
    print("refs=%d missing_lesson=%d missing_url=%d html=%s png=%s" % (
        len(items), no_lesson, no_url, os.path.join(out, "board.html"), os.path.join(out, "board.png")))


if __name__ == "__main__":
    main()
