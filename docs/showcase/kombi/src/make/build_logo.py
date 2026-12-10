# /// script
# dependencies = ["fonttools", "uharfbuzz"]
# ///
"""OO NOI MOTO logo system, hand-built on a unit grid.

Unit u = 10 SVG units. Construction (see DIRECTIONS.md, refs 11/13 chain side plate):
  plate   two lobes R = 5.5u on a pitch P = 12u, pin holes r = 2.5u -> ring 3u = the stroke unit.
          the waist is cut by two cutter circles tangent to both lobes; waist half-height h = 3.6u.
  letters cap height 10.7u (rounds overshoot to 11u, ~1.4% each side);
          verticals 2.7u, N diagonal 3.0u measured perpendicular (diagonals read thinner),
          so every stem sits within 10% of the 3u ring.
Text in the lockups (Thai + descriptor) is shaped with HarfBuzz and outlined with fontTools,
so every SVG is pure paths. Run: uv run make/build_logo.py
"""
import math, os, io
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.varLib import instancer

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out", "logo")
os.makedirs(OUT, exist_ok=True)
F = os.path.join(HERE, "fonts")

TOK = dict(tarp="#2D6BB4", tarpwhite="#E6EFF7", grease="#16181B", hoist="#F7AE2E",
           drum="#4F5E57", zinc="#8E9690")

u = 10.0
R, P, r, h = 5.5 * u, 12 * u, 2.5 * u, 3.6 * u
CAP = 10.7 * u          # flat letters
OV = (2 * R - CAP) / 2  # round overshoot each side


def f(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


# ---------- plate (OO) ----------
def plate_path(cx, cy, holes=True, R=R, P=P, r=r, h=h):
    """Outer outline: lobe arcs + concave waist arcs (cutters tangent to both lobes)."""
    a = P / 2
    Rc = (a * a + h * h - R * R) / (2 * (R - h))      # cutter radius
    cyc = h + Rc                                         # cutter centre height above axis
    # tangent point on right lobe (centre (+a,0)) toward top cutter (0, -cyc) in SVG coords (y down)
    d = math.hypot(a, cyc)
    tx, ty = a + (-a) / d * R, (-cyc) / d * R            # top-right tangent, relative to plate centre
    # path: start at top-left tangent, concave arc to top-right tangent, big arc round right lobe,
    # concave arc along bottom, big arc round left lobe.
    p = []
    p.append(f"M{f(cx - tx)},{f(cy + ty)}")
    p.append(f"A{f(Rc)},{f(Rc)} 0 0 0 {f(cx + tx)},{f(cy + ty)}")
    p.append(f"A{f(R)},{f(R)} 0 1 1 {f(cx + tx)},{f(cy - ty)}")
    p.append(f"A{f(Rc)},{f(Rc)} 0 0 0 {f(cx - tx)},{f(cy - ty)}")
    p.append(f"A{f(R)},{f(R)} 0 1 1 {f(cx - tx)},{f(cy + ty)}Z")
    if holes:
        for hx in (cx - a, cx + a):
            # counter-clockwise circle so nonzero fill punches it; we also use evenodd
            p.append(f"M{f(hx - r)},{f(cy)}a{f(r)},{f(r)} 0 1 0 {f(2*r)},0a{f(r)},{f(r)} 0 1 0 {f(-2*r)},0Z")
    return "".join(p)


def ring_path(cx, cy, R=R, r=r):
    return (f"M{f(cx - R)},{f(cy)}a{f(R)},{f(R)} 0 1 0 {f(2*R)},0a{f(R)},{f(R)} 0 1 0 {f(-2*R)},0Z"
            f"M{f(cx - r)},{f(cy)}a{f(r)},{f(r)} 0 1 0 {f(2*r)},0a{f(r)},{f(r)} 0 1 0 {f(-2*r)},0Z")


# ---------- letters ----------
STEM = 2.7 * u
DIAG = 3.0 * u
N_W = 9.4 * u


def N_path(x, base):
    top = base - CAP
    w, s = N_W, STEM
    # diagonal runs from top-left to bottom-right; its horizontal thickness = DIAG / sin(angle)
    ang = math.atan2(CAP, w - s)
    dx = DIAG / math.sin(ang)
    # ink trap: diagonal meets the stems slightly inside so joints don't clot at 16 px / embroidery
    return (f"M{f(x)},{f(base)}V{f(top)}H{f(x + dx)}L{f(x + w - s)},{f(base - CAP*0.42)}V{f(top)}H{f(x + w)}"
            f"V{f(base)}H{f(x + w - dx)}L{f(x + s)},{f(top + CAP*0.42)}V{f(base)}Z")


def I_path(x, base):
    return f"M{f(x)},{f(base)}V{f(base - CAP)}H{f(x + STEM*1.04)}V{f(base)}Z"


def wordmark(x0=0.0, base=None):
    """OO NOI. Returns (path, width). Spacing set by eye in threes (round-straight tighter)."""
    base = base if base is not None else R + CAP / 2 + 0  # vertical centre of plate = cy
    cy = base - CAP / 2
    parts = []
    # plate lobes centred so its outer left edge sits at x0
    pcx = x0 + R + P / 2
    parts.append(plate_path(pcx, cy))
    x = pcx + P / 2 + R
    x += 4.6 * u                     # word space (wide: two words, the plate already reads 'OO')
    parts.append(N_path(x, base)); x += N_W
    x += 1.25 * u                    # straight -> round
    parts.append(ring_path(x + R, cy)); x += 2 * R
    x += 1.25 * u                    # round -> straight
    parts.append(I_path(x, base)); x += STEM * 1.04
    return "".join(parts), x - x0, cy


# ---------- shaped text to outline ----------
_fonts = {}


def load(path, wght=None, opsz=None):
    key = (path, wght, opsz)
    if key in _fonts:
        return _fonts[key]
    tt = TTFont(path)
    data = open(path, "rb").read()
    if "fvar" in tt:
        loc = {}
        if wght: loc["wght"] = wght
        if opsz: loc["opsz"] = opsz
        tt = instancer.instantiateVariableFont(tt, loc)
        b = io.BytesIO(); tt.save(b); data = b.getvalue(); tt = TTFont(io.BytesIO(data))
    _fonts[key] = (tt, data)
    return _fonts[key]


def text_path(text, font, size, x, y, track=0.0, wght=None, opsz=None, lang=None):
    """Shape `text` with HarfBuzz; return (svg path d, advance width). y is the baseline."""
    tt, data = load(font, wght, opsz)
    upem = tt["head"].unitsPerEm
    face = hb.Face(data); hf = hb.Font(face)
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    if lang: buf.language = lang
    hb.shape(hf, buf, {"kern": True, "liga": True})
    gs = tt.getGlyphSet(); order = tt.getGlyphOrder()
    sc = size / upem
    pen = SVGPathPen(gs)
    cx = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        g = order[info.codepoint]
        tp = TransformPen(pen, (sc, 0, 0, -sc, x + (cx + pos.x_offset) * sc, y - pos.y_offset * sc))
        gs[g].draw(tp)
        cx += pos.x_advance + track * upem
    return pen.getCommands(), (cx - track * upem) * sc


KANIT_BLACK = os.path.join(F, "Kanit", "Kanit-Black.ttf")
KANIT_SB = os.path.join(F, "Kanit", "Kanit-SemiBold.ttf")
STENCIL = os.path.join(F, "Big Shoulders Stencil", "BigShouldersStencil[opsz,wght].ttf")


def svg(w, h, body, bg=None, pad=0):
    bgr = f'<rect width="100%" height="100%" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{f(-pad)} {f(-pad)} {f(w + 2*pad)} {f(h + 2*pad)}" '
            f'width="{f(w + 2*pad)}" height="{f(h + 2*pad)}">{bgr}{body}</svg>\n')


def write(name, s):
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(s)


def build():
    # ---- monogram: the plate alone ----
    W, H = P + 2 * R, 2 * R
    mono = plate_path(W / 2, H / 2)
    for name, fill, bg in [("monogram.svg", TOK["tarp"], None), ("monogram_onecolour.svg", "#000", None),
                           ("monogram_reversed.svg", TOK["tarpwhite"], TOK["grease"])]:
        write(name, svg(W, H, f'<path fill-rule="evenodd" fill="{fill}" d="{mono}"/>', bg, pad=0 if not bg else 1.2*u))

    # small-size plate (16-32 px): bigger holes, shallower waist so the bridge stays solid
    small = plate_path(W / 2, H / 2, R=R, r=2.75 * u, h=3.9 * u)
    write("monogram_small.svg", svg(W, H, f'<path fill-rule="evenodd" fill="{TOK["tarp"]}" d="{small}"/>'))

    # ---- app tile: plate in a square, tarp field (avatar / favicon master) ----
    S = 24 * u
    tile = plate_path(S / 2, S / 2 - 0.15 * u, r=2.75 * u, h=3.9 * u)
    write("app_tile.svg", svg(S, S, f'<rect width="{f(S)}" height="{f(S)}" fill="{TOK["tarp"]}"/>'
                                   f'<path fill-rule="evenodd" fill="{TOK["tarpwhite"]}" d="{tile}"/>'))

    # ---- wordmark ----
    wd, ww, cy = wordmark(0, base=R + CAP / 2)
    WH = 2 * R
    for name, fill, bg in [("wordmark.svg", TOK["grease"], None), ("wordmark_onecolour.svg", "#000", None),
                           ("wordmark_reversed.svg", TOK["tarpwhite"], TOK["tarp"])]:
        write(name, svg(ww, WH, f'<path fill-rule="evenodd" fill="{fill}" d="{wd}"/>', bg, pad=0 if not bg else 2*u))

    # ---- primary lockup: wordmark / rule / Thai + descriptor (Thai sized by stroke weight, not cap) ----
    gap = 2.2 * u
    th_size = 6.4 * u
    th_base = WH + gap + th_size * 0.86
    thai, thw = text_path("อู่น้อย", KANIT_BLACK, th_size, 0, th_base, lang="th")
    d_size = 4.1 * u
    DESC = "MOTO · TALAT NOI"
    desc, dw = text_path(DESC, STENCIL, d_size, 0, 0, track=0.07, wght=800, opsz=72)
    # descriptor right-aligned to the I, baseline on the Thai baseline
    dx = ww - dw
    desc, _ = text_path(DESC, STENCIL, d_size, dx, th_base, track=0.07, wght=800, opsz=72)
    TH = th_base + 2.4 * u
    rule_y = WH + gap * 0.40
    rule = f'<rect x="0" y="{f(rule_y)}" width="{f(ww)}" height="{f(0.5*u)}"/>'
    body = lambda c1, c2: (f'<path fill-rule="evenodd" fill="{c1}" d="{wd}"/>'
                           f'<g fill="{c2}">{rule}<path d="{thai}"/><path d="{desc}"/></g>')
    write("primary.svg", svg(ww, TH, body(TOK["tarp"], TOK["grease"])))
    write("primary_onecolour.svg", svg(ww, TH, body("#000", "#000")))
    write("primary_reversed.svg", svg(ww, TH, body(TOK["tarpwhite"], TOK["tarpwhite"]), TOK["grease"], pad=3*u))
    write("primary_on_tarp.svg", svg(ww, TH, body(TOK["tarpwhite"], TOK["hoist"]), TOK["tarp"], pad=3*u))
    print("wordmark width", round(ww), "lockup", round(ww), "x", round(TH), "thai w", round(thw), "desc w", round(dw))

    # ---- colour variants used by the application pages (make/apps) ----
    V = os.path.join(OUT, "variants"); os.makedirs(V, exist_ok=True)
    for k, c in TOK.items():
        open(os.path.join(V, f"plate_{k}.svg"), "w").write(svg(W, H, f'<path fill-rule="evenodd" fill="{c}" d="{mono}"/>'))
        open(os.path.join(V, f"plate_small_{k}.svg"), "w").write(svg(W, H, f'<path fill-rule="evenodd" fill="{c}" d="{small}"/>'))
        open(os.path.join(V, f"wordmark_{k}.svg"), "w").write(svg(ww, WH, f'<path fill-rule="evenodd" fill="{c}" d="{wd}"/>'))
        open(os.path.join(V, f"thai_{k}.svg"), "w").write(
            svg(thw, th_size * 1.25, f'<path fill="{c}" d="{text_path("อู่น้อย", KANIT_BLACK, th_size, 0, th_size*0.86, lang="th")[0]}"/>'))
    for a, b in [("tarp", "grease"), ("tarpwhite", "tarpwhite"), ("tarpwhite", "hoist"), ("grease", "grease"), ("tarp", "tarp")]:
        open(os.path.join(V, f"primary_{a}_{b}.svg"), "w").write(svg(ww, TH, body(TOK[a], TOK[b])))


if __name__ == "__main__":
    build()
