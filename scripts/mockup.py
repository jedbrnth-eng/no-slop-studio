# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow", "numpy"]
# ///
"""mockup: put a flat design onto a product photo so it looks printed, not pasted.

  uv run scripts/mockup.py --base tee.jpg --design art.png --quad "812,640 1290,655 1275,1240 798,1222" --out mock.png
  uv run scripts/mockup.py --base tote.jpg --design art.png --rect 400,500,600,700 --ink print --out mock.png
  uv run scripts/mockup.py --base tee.jpg --design logo.png --quad ... --ink embroidery --out chest.png
  uv run scripts/mockup.py --base wall.jpg --design sign.png --quad ... --solid --out sign.png   # rigid board
  uv run scripts/mockup.py --blank                      # how to get a licence-clean blank or a Blender render
  uv run scripts/mockup.py --make-test-base base.png [--test-colour "#1C1B19"]   # synthetic shirt base, for tests

How it works (the same moves a retoucher makes by hand):
  1. Perspective: the design's 4 corners go to --quad (TL TR BR BL, base-image pixels), a real homography,
     bicubic. --rect x,y,w,h is a flat shortcut. --fit contain|cover|stretch keeps the art's aspect inside the quad.
  2. Displacement: the base's low-frequency luminance (folds, drape) bends the design by up to --displace px,
     so stripes and type follow the fabric instead of floating flat over it.
  3. Shading transfer: the base's luminance divided by its own heavy blur gives a shading map around 1.0
     (shadow < 1, highlight > 1). The design colour is multiplied by it (--shade strength), so folds and
     light fall across the ink the way they fall across the cloth. Works on dark garments too, unlike plain
     multiply, because the map is relative.
  4. Fabric texture: the base's fine detail (weave, paper tooth) is added back on top of the ink (--texture
     strength), or an external tile via --texture-file. Real ink sits IN the surface.
  5. Ink: 'print' (default) slightly sinks the ink into the substrate colour (--absorb), 'multiply' is a
     water-based/discharge look on light cloth, 'embroidery' adds a raised edge shadow and thread sheen,
     'foil' boosts the highlights. Edges get a 0.5-1 px soften so they don't look cut out.
  6. --mask product_mask.png (white = product) clips the design to the product, e.g. at a seam or under a strap.

--solid: rigid boards, signs, panels, framed prints, cards on a table. No displacement and no luminance or
texture transfer through the design (a rigid printed board does not take the wall's folds or grain). Only the
perspective warp, a light match from the base's average colour and brightness under the quad (the board sits in
the same light), and a soft contact shadow under and behind it (--shadow strength, 0 = none).

Writes the PNG and <out>.json (inputs, sha256, quad, settings) so the mockup can be redone exactly.
A mockup is a sales picture, not a proof: run print_check.py on the real print file separately.
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BLANK_GUIDE = """\
Getting a blank to mock up on (no download is done by this script)

A. Shoot it (best). Real product, real light, real fabric drape: nothing beats it.
   - Daylight from one side or one large soft source; no on-camera flash (it flattens folds).
   - Phone or camera at the height of the print area, 50 mm equivalent or longer (no wide-angle bulge).
   - Garment steamed, then one or two honest folds; flat lay or on a person/hanger as the brief needs.
   - Shoot a white/grey card in the same light so you can neutralise the colour later.
   - Keep the RAW/max-quality JPEG; mark the print-area corners with 4 tiny tape dots if you like.

B. Licence-clean photos (check the licence on the file page every time; reuse needs CC0/public domain or CC BY
   with credit, and no third-party logos visible on the product):
   - `uv run scripts/ref_search.py --query "blank white t-shirt" --source openverse,commons --licence cc0`
   - Wikimedia Commons and Openverse both filter by licence. Unsplash and Pexels have their own licences
     (not CC0): read them before using a photo in anything sold.
   - Avoid "mockup template" sites as bases: their lighting and folds are the median every shop already uses.

C. Render it in Blender (controlled light, any colourway, matches a 3D brand world):
   1. Get a garment/tote/box model: a free community model (Meshy community library, Poly Haven if it has one,
      Sketchfab filtered to CC0/CC BY) or model a simple box/bag in Blender. Log it with `assets.py`.
   2. Render the BLANK product: `blender -b --factory-startup -P scripts/blender_render.py -- --model tee.glb
      --out renders/ --aspect 4:5 --lens 85 --hdri studio.hdr`  -> renders/hero.png
   3. Put the art on with this script: `uv run scripts/mockup.py --base renders/hero.png --design art.png
      --quad "..."`. The render's real shading drives the shading transfer.
   4. For hero shots, instead UV-map the art as an image texture in Blender itself (the art follows the mesh
      exactly, including seams); this script is the fast route for flat-ish print areas.

D. Find the quad: open the base in any viewer that shows pixel coordinates and read the 4 print-area corners
   clockwise from top-left. For a chest print on a tee, the top edge sits ~3 in (75 mm) below the collar seam.
"""


# ------------------------------------------------------------------ geometry
def homography(src, dst):
    """3x3 H with dst ~ H @ src for 4 point pairs."""
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = np.linalg.solve(np.array(A, float), np.array(b, float))
    return np.append(h, 1.0).reshape(3, 3)


def parse_quad(s):
    pts = [tuple(float(v) for v in p.split(",")) for p in s.replace(";", " ").split()]
    if len(pts) != 4 or any(len(p) != 2 for p in pts):
        raise ValueError("--quad needs 4 points 'x,y x,y x,y x,y' (TL TR BR BL)")
    return pts


def fit_quad(quad, art_w, art_h, mode):
    """Shrink the quad (in its own parametric space) so the art keeps its aspect."""
    if mode == "stretch":
        return quad
    tl, tr, br, bl = [np.array(p) for p in quad]
    qw = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2
    qh = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2
    qa, aa = qw / qh, art_w / art_h
    if mode == "contain":
        # contain: art narrower than quad -> shrink width; wider -> shrink height
        sx, sy = (aa / qa, 1.0) if aa < qa else (1.0, qa / aa)
        u0, u1 = (1 - sx) / 2, 1 - (1 - sx) / 2
        v0 = 0.0  # top-anchored, like a real print placement measured from the collar
        v1 = sy
        H = homography([(0, 0), (1, 0), (1, 1), (0, 1)], quad)
        out = []
        for u, v in [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]:
            p = H @ np.array([u, v, 1.0])
            out.append((float(p[0] / p[2]), float(p[1] / p[2])))
        return out
    return quad  # cover is handled by cropping the art before warping


def crop_cover(art, quad):
    tl, tr, br, bl = [np.array(p) for p in quad]
    qa = ((np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2) / ((np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2)
    aa = art.width / art.height
    if aa > qa:
        nw = int(round(art.height * qa)); x0 = (art.width - nw) // 2
        return art.crop((x0, 0, x0 + nw, art.height))
    nh = int(round(art.width / qa)); y0 = (art.height - nh) // 2
    return art.crop((0, y0, art.width, y0 + nh))


def warp(art, quad, size):
    """Warp RGBA art so its corners land on quad, onto a transparent canvas of base size."""
    w, h = art.size
    # PIL wants the map from OUTPUT (base) coords back to INPUT (art) coords.
    Hinv = homography(quad, [(0, 0), (w, 0), (w, h), (0, h)])
    coeffs = (Hinv / Hinv[2, 2]).flatten()[:8]
    # Premultiply so transparent edges don't drag in black fringes.
    a = np.asarray(art).astype(np.float32) / 255
    pre = a.copy(); pre[..., :3] *= pre[..., 3:4]
    pre_img = Image.fromarray((pre * 255 + 0.5).astype(np.uint8), "RGBA")
    out = pre_img.transform(size, Image.Transform.PERSPECTIVE, tuple(coeffs), Image.Resampling.BICUBIC,
                            fillcolor=(0, 0, 0, 0))
    o = np.asarray(out).astype(np.float32) / 255
    alpha = o[..., 3:4]
    rgb = np.where(alpha > 1e-4, o[..., :3] / np.maximum(alpha, 1e-4), 0)
    return np.clip(rgb, 0, 1), np.clip(alpha[..., 0], 0, 1)


def bilinear_remap(img, mx, my):
    """Sample img (H,W,C) at float coords (mx, my), edge-clamped."""
    H, W = img.shape[:2]
    x0 = np.clip(np.floor(mx).astype(int), 0, W - 1); y0 = np.clip(np.floor(my).astype(int), 0, H - 1)
    x1 = np.clip(x0 + 1, 0, W - 1); y1 = np.clip(y0 + 1, 0, H - 1)
    fx = np.clip(mx - np.floor(mx), 0, 1)[..., None]; fy = np.clip(my - np.floor(my), 0, 1)[..., None]
    top = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    bot = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return top * (1 - fy) + bot * fy


def _box(a, r, axis):
    """Mean over a window of 2r+1 along axis, edge-clamped, via cumulative sums."""
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(arr, sigma):
    """Gaussian-ish blur of a float (H,W) array: three box passes per axis (numpy only, any sigma)."""
    arr = np.asarray(arr, np.float32)
    if sigma <= 0.3:
        return arr
    r = max(1, int(round((np.sqrt(12 * sigma * sigma / 3 + 1) - 1) / 2)))
    if sigma < 1.2:  # small radius: one 3-tap pass weighted to the sigma
        k = np.exp(-1 / (2 * sigma * sigma))
        w = np.array([k, 1, k], np.float32) / (1 + 2 * k)
        out = arr
        for ax in (0, 1):
            p = np.pad(out, [(1, 1) if i == ax else (0, 0) for i in range(2)], mode="edge")
            sl = lambda o: tuple(slice(o, o + out.shape[ax]) if i == ax else slice(None) for i in range(2))
            out = w[0] * p[sl(0)] + w[1] * p[sl(1)] + w[2] * p[sl(2)]
        return out
    out = arr
    for _ in range(3):
        out = _box(_box(out, r, 0), r, 1)
    return out


def luminance(rgb):
    """Gamma-encoded luma (Rec. 709 weights): shading ratios then match how the photo already looks."""
    return rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)


# ------------------------------------------------------------------ compositing
def compose(base_img, art_img, quad, a):
    base = np.asarray(base_img.convert("RGB")).astype(np.float32) / 255
    H, W = base.shape[:2]
    art = art_img.convert("RGBA")
    if a.fit == "cover":
        art = crop_cover(art, quad)
    q = fit_quad(quad, art.width, art.height, a.fit)
    rgb, alpha = warp(art, q, (W, H))

    # print-area size, used to scale every effect to the product, not to the photo resolution
    qa = np.array(q)
    d1, d2 = qa[2] - qa[0], qa[3] - qa[1]
    span = max(8.0, float(np.sqrt(abs(d1[0] * d2[1] - d1[1] * d2[0]) / 2)))  # ~sqrt(quad area)

    Y = luminance(base)
    inside = alpha > 0.5
    # Which pixels are product? The --mask if given, else pixels whose colour is close to the print area's
    # median colour. Blurs are normalised by this weight so the background never leaks into the shading.
    if a.mask:
        prod = np.asarray(Image.open(a.mask).convert("L").resize((W, H), Image.Resampling.BILINEAR)).astype(np.float32) / 255
    else:
        med = np.median(base[inside], axis=0) if inside.any() else np.median(base.reshape(-1, 3), axis=0)
        dist = np.abs(base - med).sum(-1)
        prod = np.clip(1.0 - (dist - 0.25) / 0.2, 0, 1).astype(np.float32)
    prod = np.maximum(prod, inside.astype(np.float32))

    def nblur(x, sg):
        return blur(x * prod, sg) / np.maximum(blur(prod, sg), 1e-3)

    big = nblur(Y, max(2.0, span * 0.35))                # lighting gradient across the product
    mid = nblur(Y, max(1.0, span * 0.012))               # folds and drape, fine weave removed
    ref = float(np.median(big[inside])) if inside.any() else float(np.median(big))
    eps = 0.01 + 0.15 * ref                              # keeps dark-garment noise from exploding the ratio
    shade = np.clip((mid + eps) / (big + eps), 0.15, 2.2) ** a.shade   # ~1 on flat cloth, <1 in fold shadows
    light = np.clip((big + eps) / (ref + eps), 0.3, 1.8) ** (a.shade * 0.5)

    # Displacement: a smooth vector field = gradient of the drape map, so the warp never tears at a ridge.
    if a.displace > 0:
        field = nblur(Y, max(2.0, span * 0.04))
        gy, gx = np.gradient(field)
        g = float(np.percentile(np.hypot(gx, gy)[inside], 99)) if inside.any() else 0.0
        # Cap by the print size (a 3 cm chest logo can't ripple like a full-front print); thread barely moves.
        amount = min(a.displace, span * 0.012) * (0.3 if a.ink == "embroidery" else 1.0)
        if g > 1e-6 and amount > 0.2:
            dx = blur(np.clip(gx / g, -1, 1), max(1.0, span * 0.02)) * amount
            dy = blur(np.clip(gy / g, -1, 1), max(1.0, span * 0.02)) * amount
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            stack = np.concatenate([rgb * alpha[..., None], alpha[..., None]], -1)
            warped = bilinear_remap(stack, xx - dx, yy - dy)
            alpha = np.clip(warped[..., 3], 0, 1)
            rgb = np.where(alpha[..., None] > 1e-4, warped[..., :3] / np.maximum(alpha[..., None], 1e-4), 0)

    # soften the cut edge (ink spreads ~0.5 px; thread has a soft edge too)
    alpha = blur(alpha, a.edge_soften) if a.edge_soften > 0 else alpha
    alpha = alpha * a.opacity
    if a.mask:
        alpha = alpha * prod

    ink = rgb.copy()
    if a.ink == "multiply":
        out_ink = base * ink
    else:
        if a.ink == "print":
            # ink takes on a little of the substrate colour (absorption) and the cloth's fine texture
            ink = ink * (1 - a.absorb) + base * a.absorb
        out_ink = ink * shade[..., None] * light[..., None]
        if a.ink == "foil":
            spec = np.clip((shade - 1.0) * 3.0, 0, 1)[..., None]
            out_ink = out_ink * 0.85 + spec * 0.6
        if a.ink == "embroidery":
            # Raised satin thread: bevel lit from the top-left, a soft drop shadow on the cloth, and a
            # diagonal stitch sheen. Thread is opaque and sits ON the fabric, so no weave goes on top.
            r = max(1.0, span * 0.01)
            sa = blur(alpha, r)
            gy, gx = np.gradient(sa)
            gm = float(np.percentile(np.hypot(gx, gy)[alpha > 0.05], 95)) if (alpha > 0.05).any() else 1.0
            bevel = np.clip((gx + gy) / (1.414 * max(gm, 1e-6)), -1, 1)   # >0 on edges facing the light
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            period = max(2.5, span * 0.015)
            satin = 0.10 * np.sin((xx - yy) * (2 * np.pi / period))
            out_ink = out_ink * (1 + 0.35 * bevel[..., None] + satin[..., None])
            sh = np.zeros_like(sa)
            o = int(round(r))
            sh[o:, o:] = sa[:-o or None, :-o or None]
            base = base * (1 - 0.45 * np.clip(blur(sh, r) - alpha, 0, 1)[..., None])
    # weave / paper tooth on top of the ink
    if a.texture > 0 and a.ink != "embroidery":
        fine = Y - blur(Y, 1.5)
        out_ink = out_ink + fine[..., None] * a.texture * 4
    if a.texture_file:
        t = Image.open(a.texture_file).convert("L")
        tiles = Image.new("L", (W, H))
        for ty in range(0, H, t.height):
            for tx in range(0, W, t.width):
                tiles.paste(t, (tx, ty))
        tt = np.asarray(tiles).astype(np.float32) / 255
        out_ink = out_ink * (0.85 + 0.3 * tt[..., None])
    out = base * (1 - alpha[..., None]) + np.clip(out_ink, 0, 1) * alpha[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB"), q


def compose_solid(base_img, art_img, quad, a):
    """Rigid mode: perspective + light match from the base average + soft contact shadow. No displacement,
    no shading/texture transfer through the design."""
    base = np.asarray(base_img.convert("RGB")).astype(np.float32) / 255
    H, W = base.shape[:2]
    art = art_img.convert("RGBA")
    if a.fit == "cover":
        art = crop_cover(art, quad)
    q = fit_quad(quad, art.width, art.height, a.fit)
    rgb, alpha = warp(art, q, (W, H))
    qa = np.array(q)
    d1, d2 = qa[2] - qa[0], qa[3] - qa[1]
    span = max(8.0, float(np.sqrt(abs(d1[0] * d2[1] - d1[1] * d2[0]) / 2)))

    inside = alpha > 0.5
    region = base[inside] if inside.any() else base.reshape(-1, 3)
    avg = region.mean(0)
    Yavg = float(luminance(avg[None])[0])
    # Light match: the board takes the scene's exposure and colour cast, not its texture.
    gain = float(np.clip((Yavg + 0.05) / 0.80, 0.45, 1.1)) ** a.shade
    cast = avg / max(Yavg, 1e-3)
    cast = 1.0 + 0.25 * (np.clip(cast, 0.6, 1.4) - 1.0)
    out_ink = np.clip(rgb * gain * cast[None, None, :], 0, 1)

    # Soft contact shadow: blurred silhouette, nudged down and right, darkening the base around the board.
    if a.shadow > 0:
        r = max(1.5, span * 0.035)
        off = int(round(max(1.0, span * 0.02)))
        sh = np.zeros_like(alpha)
        sh[off:, off // 2:] = alpha[:-off or None, :W - off // 2]
        sh = blur(sh, r)
        base = base * (1 - a.shadow * 0.55 * np.clip(sh - alpha, 0, 1)[..., None])

    alpha = blur(alpha, a.edge_soften) if a.edge_soften > 0 else alpha
    alpha = alpha * a.opacity
    if a.mask:
        prod = np.asarray(Image.open(a.mask).convert("L").resize((W, H), Image.Resampling.BILINEAR)).astype(np.float32) / 255
        alpha = alpha * prod
    out = base * (1 - alpha[..., None]) + out_ink * alpha[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB"), q


# ------------------------------------------------------------------ test base
def make_test_base(path, w=1600, h=2000, colour=(232, 230, 225)):
    """A shirt-like base: body + sleeves silhouette, soft key light from the left, diagonal folds."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bg = np.ones((h, w, 3), np.float32) * np.array([0.80, 0.78, 0.75])
    bg *= (0.9 + 0.1 * (1 - yy / h))[..., None]
    sil = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(sil)
    d.polygon([(w * .30, h * .12), (w * .42, h * .09), (w * .58, h * .09), (w * .70, h * .12), (w * .92, h * .30),
               (w * .84, h * .40), (w * .75, h * .34), (w * .76, h * .92), (w * .24, h * .92), (w * .25, h * .34),
               (w * .16, h * .40), (w * .08, h * .30)], fill=255)
    d.ellipse([w * .42, h * .06, w * .58, h * .15], fill=0)  # neck hole
    sil = sil.filter(ImageFilter.GaussianBlur(2))
    m = np.asarray(sil).astype(np.float32)[..., None] / 255
    c = np.array(colour, np.float32) / 255
    key = 0.80 + 0.28 * (1 - xx / w)                          # light from the left
    # Folds: a few soft diagonal ridges (lit flank + shadowed flank) and gentle hem ripples.
    folds = np.zeros_like(xx)
    for cx, cy, ang, length, depth in [(.55, .45, .9, .45, .16), (.40, .70, -.6, .35, .12),
                                       (.62, .78, .3, .30, .10), (.30, .30, 1.2, .25, .08)]:
        ca, sa = np.cos(ang), np.sin(ang)
        u = ((xx / w - cx) * ca + (yy / h - cy) * sa)        # along the fold
        v = (-(xx / w - cx) * sa + (yy / h - cy) * ca)       # across the fold
        env = np.exp(-(u / length) ** 2)
        folds += depth * env * (-np.tanh(v / 0.012) * np.exp(-(v / 0.03) ** 2) - 0.6 * np.exp(-(v / 0.018) ** 2))
    folds += 0.03 * np.sin(xx / w * 2 * np.pi * 7) * np.clip((yy / h - .80) / .12, 0, 1)
    rng = np.random.default_rng(7)
    weave = (rng.normal(0, 1, (h, w)).astype(np.float32))
    weave = 0.018 * blur(weave, 0.6)
    weave += 0.012 * np.sin(xx * 2.1) * np.sin(yy * 2.1)
    shirt = c * (key + folds + weave)[..., None]
    out = bg * (1 - m) + shirt * m
    # contact shadow under the shirt
    sh = np.asarray(sil.filter(ImageFilter.GaussianBlur(25))).astype(np.float32)[..., None] / 255
    out = out * (1 - 0.18 * np.clip(sh - m, 0, 1))
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(path)
    quad = [(w * .36, h * .22), (w * .64, h * .22), (w * .64, h * .56), (w * .36, h * .56)]
    return [(float(x), float(y)) for x, y in quad]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base", help="product photo or render")
    ap.add_argument("--design", help="flat art, PNG with transparency preferred")
    ap.add_argument("--quad", help="'x,y x,y x,y x,y' TL TR BR BL in base pixels")
    ap.add_argument("--rect", help="x,y,w,h flat placement")
    ap.add_argument("--fit", default="contain", choices=["contain", "cover", "stretch"])
    ap.add_argument("--ink", default="print", choices=["print", "multiply", "embroidery", "foil"])
    ap.add_argument("--shade", type=float, default=1.0, help="shading transfer strength 0-1.5")
    ap.add_argument("--displace", type=float, default=6.0, help="max fold displacement in px")
    ap.add_argument("--texture", type=float, default=0.6, help="base fine-detail strength on the ink 0-1")
    ap.add_argument("--texture-file", help="optional greyscale texture tile (CC0 fabric/paper scan)")
    ap.add_argument("--absorb", type=float, default=0.06, help="print: share of substrate colour in the ink")
    ap.add_argument("--opacity", type=float, default=1.0)
    ap.add_argument("--edge-soften", type=float, default=0.7, help="alpha blur radius px")
    ap.add_argument("--mask", help="product mask, white = printable surface")
    ap.add_argument("--solid", action="store_true",
                    help="rigid board/sign: perspective + light match + contact shadow; no displacement or "
                         "luminance/texture transfer through the design")
    ap.add_argument("--shadow", type=float, default=0.6, help="--solid: contact shadow strength 0-1")
    ap.add_argument("--out", default="mockup.png")
    ap.add_argument("--blank", action="store_true", help="print how to source a blank or render one; no download")
    ap.add_argument("--make-test-base", metavar="PNG", help="write a synthetic shirt base and print its quad")
    ap.add_argument("--test-colour", default="#E8E6E1", help="garment colour for --make-test-base")
    a = ap.parse_args(argv)

    if a.blank:
        print(BLANK_GUIDE)
        return 0
    if a.make_test_base:
        hx = a.test_colour.lstrip("#")
        q = make_test_base(a.make_test_base, colour=tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4)))
        print(f"wrote {a.make_test_base}; chest quad: " + " ".join(f"{x:.0f},{y:.0f}" for x, y in q))
        return 0
    if not (a.base and a.design and (a.quad or a.rect)):
        ap.error("need --base, --design and --quad or --rect (or --blank / --make-test-base)")
    if a.rect:
        x, y, w, h = [float(v) for v in a.rect.split(",")]
        quad = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    else:
        quad = parse_quad(a.quad)
    base = Image.open(a.base)
    art = Image.open(a.design)
    img, q = (compose_solid if a.solid else compose)(base, art, quad, a)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    img.save(a.out)
    meta = {"out": a.out, "sha256": sha256(a.out), "base": a.base, "base_sha256": sha256(a.base),
            "design": a.design, "design_sha256": sha256(a.design), "quad_requested": quad,
            "quad_used": [[round(x, 1), round(y, 1)] for x, y in q],
            "settings": {k: getattr(a, k) for k in ("fit", "ink", "shade", "displace", "texture", "texture_file",
                                                     "absorb", "opacity", "edge_soften", "mask", "solid", "shadow")}}
    with open(os.path.splitext(a.out)[0] + ".json", "w") as f:
        json.dump(meta, f, indent=2)
    print(f"wrote {a.out} ({img.width}x{img.height}), quad used {meta['quad_used']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
