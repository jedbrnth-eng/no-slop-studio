# /// script
# dependencies = ["numpy", "pillow", "pypdf"]
# ///
"""RGB render -> press CMYK TIFF + PDF/X-4-style PDF with a vector dieline on its own layer.

  uv run make/scripts/make_print.py [front back]

CMYK: ICC conversion sRGB -> CMYK (relative colorimetric + black point compensation) with the press profile
(--icc, default: macOS Generic CMYK; replace with the printer's FOGRA/GRACoL profile). Then:
  * total ink capped at --tac (default 300 %) by pulling CMY down where needed,
  * the 100K layer (legal type, rules, barcode) is set as K 100 over whatever is underneath (overprint),
    never a 4-colour black,
  * TIFF: CMYK, LZW, ICC embedded, ppi tag set.
PDF: one page, MediaBox = BleedBox = trim + 3 mm, TrimBox = trim; the CMYK image (Flate); an optional-content
group "Dieline" holding cut / seal / zipper / notch / valve / gusset / safe-zone paths in a Separation colour named
"Dieline" (alternate 100 M), overprint on, so it never knocks out the art; output intent with the ICC profile.
"""
import io, os, sys, zlib, json
import numpy as np
from PIL import Image, ImageCms

HERE = os.path.dirname(os.path.abspath(__file__))
MAKE = os.path.abspath(os.path.join(HERE, ".."))
JOB = os.path.abspath(os.path.join(MAKE, ".."))
PACK = os.path.join(MAKE, "pack")
OUTD = os.path.join(JOB, "out")
ICC = "/System/Library/ColorSync/Profiles/Generic CMYK Profile.icc"
TAC = 300.0
TRIM = (140.0, 230.0)
BLEED = 3.0
PT = 72 / 25.4


def to_cmyk(rgb_png, k_png=None, tac=TAC):
    rgb = Image.open(rgb_png).convert("RGB")
    srgb = ImageCms.createProfile("sRGB")
    cmyk_p = ImageCms.getOpenProfile(ICC)
    tr = ImageCms.buildTransform(srgb, cmyk_p, "RGB", "CMYK", renderingIntent=1,
                                 flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
    cm = np.asarray(ImageCms.applyTransform(rgb, tr)).astype(np.float32)
    # TAC cap: scale CMY down (keep K) where the sum is over the limit
    lim = tac / 100 * 255
    tot = cm.sum(-1)
    over = tot > lim
    if over.any():
        cmy = cm[..., :3]
        k = cm[..., 3]
        room = np.clip(lim - k, 0, None)
        s = np.where(over, room / np.maximum(cmy.sum(-1), 1e-3), 1.0)
        cm[..., :3] = cmy * s[..., None]
    if k_png:
        km = np.asarray(Image.open(k_png).convert("L").resize(rgb.size, Image.Resampling.LANCZOS)).astype(np.float32)
        ink = 1 - km / 255  # 1 = full black
        cm[..., 3] = np.maximum(cm[..., 3], ink * 255)  # K overprint
        # keep TAC after overprint: thin CMY under solid K
        tot = cm.sum(-1)
        over = tot > lim
        if over.any():
            room = np.clip(lim - cm[..., 3], 0, None)
            s = np.where(over, room / np.maximum(cm[..., :3].sum(-1), 1e-3), 1.0)
            cm[..., :3] *= s[..., None]
    out = Image.fromarray(np.clip(cm + 0.5, 0, 255).astype(np.uint8), "CMYK")
    return out, open(ICC, "rb").read()


# ---- dieline in trim coordinates (mm, origin top-left of trim)
def dieline(face):
    W, H = TRIM
    p = []  # (kind, pathdata in mm with ops), kinds -> dash styles
    p.append(("cut", [("re", 0, 0, W, H)]))
    p.append(("seal", [("l", 8, 0, 8, H), ("l", W - 8, 0, W - 8, H), ("l", 0, 12, W, 12)]))
    p.append(("zip", [("l", 8, 30, W - 8, 30)]))
    p.append(("notch", [("l", 0, 20, 4, 20), ("l", W - 4, 20, W, 20)]))
    # doypack bottom: round-bottom seal where face meets the gusset (quarter curves at the corners);
    # the gusset's top edge sits 40 mm up, behind the face (guide only)
    import math as _m
    for side in (0, 1):
        pts = []
        for i in range(13):
            t = i / 12 * _m.pi / 2
            x = 30 - 30 * _m.cos(t); y = H - 30 + 30 * _m.sin(t) - 30 * (1 - _m.cos(t)) * 0  # quarter arc, r 30
            x, y = 30 - 30 * _m.sin(t), H - 30 * (1 - _m.cos(t)) - 0
            pts.append((W - x if side else x, y))
        p.append(("seal", [("l", *pts[i], *pts[i + 1]) for i in range(12)]))
    p.append(("safe", [("l", 8, H - 40, W - 8, H - 40)]))
    p.append(("safe", [("re", 11, 36, W - 22, H - 36 - 20)]))
    if face == "front":
        p.append(("valve", [("circle", 70, 50, 9.5), ("circle", 70, 50, 4.0)]))
    return p


def pdf_ops(face, off):
    """Content stream ops for the dieline, PDF user space (pt, origin bottom-left of the bleed box)."""
    W, H = TRIM
    ox = oy = off
    def X(x): return (x + ox) * PT
    def Y(y): return ((H - y) + oy) * PT
    dash = {"cut": "[] 0 d", "seal": "[4 2] 0 d", "zip": "[6 2 1 2] 0 d", "notch": "[] 0 d",
            "gusset": "[2 2] 0 d", "safe": "[1 3] 0 d", "valve": "[] 0 d"}
    width = {"cut": 0.5, "seal": 0.35, "zip": 0.35, "notch": 0.5, "gusset": 0.35, "safe": 0.25, "valve": 0.35}
    tint = {"safe": 0.5}
    ops = []
    for kind, items in dieline(face):
        ops.append(f"{dash[kind]} {width[kind]} w /CS_D CS {tint.get(kind, 1.0)} SCN")
        for it in items:
            if it[0] == "re":
                _, x, y, w, h = it
                ops.append(f"{X(x):.2f} {Y(y + h):.2f} {w * PT:.2f} {h * PT:.2f} re S")
            elif it[0] == "l":
                _, x0, y0, x1, y1 = it
                ops.append(f"{X(x0):.2f} {Y(y0):.2f} m {X(x1):.2f} {Y(y1):.2f} l S")
            elif it[0] == "circle":
                _, cx, cy, r = it
                k = 0.5523 * r
                cxp, cyp, rp, kp = X(cx), Y(cy), r * PT, k * PT
                ops.append(f"{cxp + rp:.2f} {cyp:.2f} m "
                           f"{cxp + rp:.2f} {cyp + kp:.2f} {cxp + kp:.2f} {cyp + rp:.2f} {cxp:.2f} {cyp + rp:.2f} c "
                           f"{cxp - kp:.2f} {cyp + rp:.2f} {cxp - rp:.2f} {cyp + kp:.2f} {cxp - rp:.2f} {cyp:.2f} c "
                           f"{cxp - rp:.2f} {cyp - kp:.2f} {cxp - kp:.2f} {cyp - rp:.2f} {cxp:.2f} {cyp - rp:.2f} c "
                           f"{cxp + kp:.2f} {cyp - rp:.2f} {cxp + rp:.2f} {cyp - kp:.2f} {cxp + rp:.2f} {cyp:.2f} c S")
    return "\n".join(ops)


def write_pdf(path, cmyk_img, icc, face, ppi):
    bw, bh = (TRIM[0] + 2 * BLEED) * PT, (TRIM[1] + 2 * BLEED) * PT
    trim = [BLEED * PT, BLEED * PT, (BLEED + TRIM[0]) * PT, (BLEED + TRIM[1]) * PT]
    raw = cmyk_img.tobytes()
    img_stream = zlib.compress(raw, 6)
    icc_stream = zlib.compress(icc, 9)
    content = (f"q {bw:.3f} 0 0 {bh:.3f} 0 0 cm /Im0 Do Q\n"
               f"/OC /oc1 BDC q /GS_OP gs\n{pdf_ops(face, BLEED)}\nQ EMC\n").encode()
    content_z = zlib.compress(content, 9)
    objs = []
    def add(b):
        objs.append(b if isinstance(b, bytes) else b.encode()); return len(objs)
    # 1 catalog, 2 pages, 3 page, ...
    n_icc = 4
    n_img = 5
    n_cont = 6
    n_ocg = 7
    n_gs = 8
    n_oi = 9
    n_info = 10
    n_tint = 11
    objs = [None] * 11
    objs[0] = (f"<< /Type /Catalog /Pages 2 0 R /OutputIntents [{n_oi} 0 R] "
               f"/OCProperties << /OCGs [{n_ocg} 0 R] /D << /Order [{n_ocg} 0 R] /ON [{n_ocg} 0 R] /Name (Default) >> >> >>").encode()
    objs[1] = b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"
    objs[2] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {bw:.3f} {bh:.3f}] /BleedBox [0 0 {bw:.3f} {bh:.3f}] "
               f"/TrimBox [{trim[0]:.3f} {trim[1]:.3f} {trim[2]:.3f} {trim[3]:.3f}] "
               f"/Resources << /XObject << /Im0 {n_img} 0 R >> /ExtGState << /GS_OP {n_gs} 0 R >> "
               f"/ColorSpace << /CS_D [/Separation /Dieline /DeviceCMYK {n_tint} 0 R] >> "
               f"/Properties << /oc1 {n_ocg} 0 R >> >> /Contents {n_cont} 0 R >>").encode()
    objs[3] = f"<< /N 4 /Alternate /DeviceCMYK /Length {len(icc_stream)} /Filter /FlateDecode >>\nstream\n".encode() + icc_stream + b"\nendstream"
    objs[4] = (f"<< /Type /XObject /Subtype /Image /Width {cmyk_img.width} /Height {cmyk_img.height} "
               f"/ColorSpace /DeviceCMYK /BitsPerComponent 8 /Interpolate false /Length {len(img_stream)} /Filter /FlateDecode >>\nstream\n").encode() + img_stream + b"\nendstream"
    objs[5] = f"<< /Length {len(content_z)} /Filter /FlateDecode >>\nstream\n".encode() + content_z + b"\nendstream"
    objs[6] = b"<< /Type /OCG /Name (Dieline) /Usage << /Print << /PrintState /OFF >> /View << /ViewState /ON >> >> >>"
    objs[7] = b"<< /Type /ExtGState /OP true /op true /OPM 1 >>"
    objs[8] = (f"<< /Type /OutputIntent /S /GTS_PDFX /OutputConditionIdentifier (Generic CMYK - replace with the printer's condition) "
               f"/Info (Apple Generic CMYK Profile; proof only) /DestOutputProfile {n_icc} 0 R >>").encode()
    objs[9] = (b"<< /Title (MOONSLOPE 250 g pouch " + face.encode() + b") /Creator (no-slop-studio moonfield make_print.py) "
               b"/GTS_PDFXVersion (PDF/X-4) /Trapped /False >>")
    objs[10] = b"<< /FunctionType 2 /Domain [0 1] /C0 [0 0 0 0] /C1 [0 1 0 0] /N 1 >>"
    out = io.BytesIO()
    out.write(b"%PDF-1.6\n%\xe2\xe3\xcf\xd3\n")
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + o + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for o in offs:
        out.write(f"{o:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info {n_info} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    open(path, "wb").write(out.getvalue())


def dieline_preview(face, png_in, png_out):
    """RGB proof with the dieline drawn on top (magenta), for viewing only."""
    from PIL import ImageDraw
    im = Image.open(png_in).convert("RGB")
    s = im.width / (TRIM[0] + 2 * BLEED)
    d = ImageDraw.Draw(im)
    col = (236, 0, 140)
    def P(x, y): return ((x + BLEED) * s, (y + BLEED) * s)
    for kind, items in dieline(face):
        w = max(1, int(s * (0.35 if kind != "cut" else 0.5)))
        for it in items:
            if it[0] == "re":
                _, x, y, ww, hh = it
                d.rectangle([P(x, y), P(x + ww, y + hh)], outline=col if kind != "safe" else (120, 180, 255), width=w)
            elif it[0] == "l":
                d.line([P(it[1], it[2]), P(it[3], it[4])], fill=col, width=w)
            else:
                _, cx, cy, r = it
                d.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)], outline=col, width=w)
    im.save(png_out)


if __name__ == "__main__":
    faces = sys.argv[1:] or ["front", "back"]
    os.makedirs(OUTD, exist_ok=True)
    for f in faces:
        art = os.path.join(PACK, f"{f}_full.png" if f == "front" else f"{f}_art.png")
        k = None if f == "front" else os.path.join(PACK, f"{f}_k.png")
        cm, icc = to_cmyk(art, k)
        ppi = round(cm.width / ((TRIM[0] + 2 * BLEED) / 25.4))
        tif = os.path.join(OUTD, f"moonslope_{f}.tif")
        cm.save(tif, compression="tiff_lzw", icc_profile=icc, dpi=(ppi, ppi))
        write_pdf(os.path.join(OUTD, f"moonslope_{f}_x4.pdf"), cm, icc, f, ppi)
        a = np.asarray(cm).astype(np.float32) / 255 * 100
        tot = a.sum(-1)
        print(f, cm.size, f"{ppi} ppi", f"TAC max {tot.max():.0f}% p99 {np.percentile(tot, 99):.0f}%",
              "ground CMYK", [round(float(v)) for v in a[40, 40]])
        dieline_preview(f, os.path.join(PACK, f"{f}_full.png"), os.path.join(PACK, f"{f}_dieline_proof.png"))
