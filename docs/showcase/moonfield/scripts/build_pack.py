# /// script
# dependencies = ["playwright"]
# ///
"""MOONSLOPE pack + tote artwork: writes HTML (real type, Chromium layout) and renders PNG at print ppi.

  uv run make/scripts/build_pack.py [--ppi 600] [front back tote]

Each face renders twice: art.png (everything except the 100K layer) and k.png (only the 100K layer:
legal text, barcode), so the CMYK step can set type as 100K overprint instead of a 4-colour black.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ean13

HERE = os.path.dirname(os.path.abspath(__file__))
MAKE = os.path.abspath(os.path.join(HERE, ".."))
GEO = os.path.join(MAKE, "geo")
FONTS = os.path.join(MAKE, "fonts")
OUT = os.path.join(MAKE, "pack")
os.makedirs(OUT, exist_ok=True)

C = dict(night="#141A0C", rice="#BADE09", cherry="#C13D40", wood="#B4C98A", white="#FFFFFF", k="#000000")
W, H, BLEED = 146.0, 236.0, 3.0          # bag face incl. bleed (trim 140 x 230)

FONT_CSS = f"""
@font-face{{font-family:'BC';src:url('file://{FONTS}/Barlow Condensed/BarlowCondensed-ExtraBold.ttf');font-weight:800}}
@font-face{{font-family:'BSC';src:url('file://{FONTS}/Barlow Semi Condensed/BarlowSemiCondensed-Regular.ttf');font-weight:400}}
@font-face{{font-family:'BSC';src:url('file://{FONTS}/Barlow Semi Condensed/BarlowSemiCondensed-Medium.ttf');font-weight:500}}
@font-face{{font-family:'BSC';src:url('file://{FONTS}/Barlow Semi Condensed/BarlowSemiCondensed-SemiBold.ttf');font-weight:600}}
@font-face{{font-family:'BSC';src:url('file://{FONTS}/Barlow Semi Condensed/BarlowSemiCondensed-Bold.ttf');font-weight:700}}
@font-face{{font-family:'BSC';src:url('file://{FONTS}/Barlow Semi Condensed/BarlowSemiCondensed-Italic.ttf');font-weight:400;font-style:italic}}
@font-face{{font-family:'BSC';src:url('file://{FONTS}/Barlow Semi Condensed/BarlowSemiCondensed-MediumItalic.ttf');font-weight:500;font-style:italic}}
@font-face{{font-family:'ANU';src:url('file://{FONTS}/Anuphan/Anuphan[wght].ttf');font-weight:100 700}}
"""

BASE_CSS = FONT_CSS + """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:%(w)smm;height:%(h)smm;overflow:hidden;background:%(night)s}
body{position:relative;font-family:'BSC','ANU';color:%(wood)s;-webkit-font-smoothing:antialiased;font-kerning:normal}
.abs{position:absolute}
.th{font-family:'ANU';line-height:1.55}
svg{position:absolute;left:0;top:0}
/* 100K layer switches */
body.no-k .k{visibility:hidden}
body.k-only *{visibility:hidden}
body.k-only{background:#fff}
body.k-only .k, body.k-only .k *{visibility:visible;color:#000 !important;fill:#000 !important}
body.k-only .k-box{border-color:#000 !important}
body.no-k .k .wbox{visibility:visible}
body.k-only .wbox{visibility:hidden !important}
"""


def load(frame):
    d = os.path.join(GEO, f"out_{frame}")
    return (json.load(open(os.path.join(d, "contours.json")))["paths"],
            json.load(open(os.path.join(d, "features.json"))),
            json.load(open(os.path.join(d, "frame.json"))), os.path.join(d, "band.png"))


def path_points(d):
    return [tuple(map(float, p.split(","))) for p in d[1:].replace(" L", " ").split()]


def contour_svg(paths, band_png, w, h, clip_h, slip=0.35, lw=(0.16, 0.4), fade=False, band=True):
    """Map layers: band (young-rice ink, slipped like a riso drum), contours (cherry; inside the band the
    lines are knocked out to the ground), index labels."""
    out = [f'<svg width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">',
           f'<defs><clipPath id="map"><rect x="0" y="0" width="{w}" height="{clip_h}"/></clipPath>',
           f'<mask id="band" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
           f'<image href="file://{band_png}" x="{slip}" y="{slip}" width="{w}" height="{h}" preserveAspectRatio="none"/></mask></defs>',
           '<g clip-path="url(#map)">']
    if band:
        out.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{C["rice"]}" mask="url(#band)"/>')
    for p in paths:
        if fade and p["kind"] != "index":
            continue
        col = C["night"] if (p["band"] and band) else (C["wood"] if fade else C["cherry"])
        sw = lw[1] if p["kind"] == "index" else lw[0]
        op = ' opacity="0.42"' if fade else ""
        out.append(f'<path d="{p["d"]}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linejoin="round"{op}/>')
    return out


def index_labels(paths, w, clip_h, want, colour, size=1.9, avoid=()):
    """Put elevation numbers on a few index contours, rotated along the line, ground-coloured halo."""
    out = []
    placed = []
    for lv, frac in want:
        cands = [p for p in paths if p["level"] == lv and p["n"] > 60]
        if not cands:
            continue
        p = max(cands, key=lambda q: q["n"])
        pts = path_points(p["d"])
        i = int(len(pts) * frac)
        (x0, y0), (x1, y1) = pts[max(0, i - 3)], pts[min(len(pts) - 1, i + 3)]
        x, y = pts[i]
        if not (8 < x < w - 8 and 40 < y < clip_h - 4):
            continue
        if any(math.hypot(x - a, y - b) < 14 for a, b in placed + list(avoid)):
            continue
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        placed.append((x, y))
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" transform="rotate({ang:.1f} {x:.2f} {y:.2f})" '
                   f'font-family="BSC" font-weight="600" font-size="{size}" fill="{colour}" text-anchor="middle" '
                   f'dominant-baseline="central" stroke="{C["night"]}" stroke-width="0.9" paint-order="stroke">{lv}</text>')
    return out


def graticule(frame, clip_h, x_min=14, x_max=132, y_min=40):
    out = []
    t = frame["ticks"]
    for la in t["lat"]:
        for lo in t["lon"]:
            x, y = lo["x"], la["y"]
            if x_min - 2 < x < x_max + 2 and y_min < y < clip_h - 3:
                out.append(f'<path d="M{x-1.3:.2f},{y:.2f} H{x+1.3:.2f} M{x:.2f},{y-1.3:.2f} V{y+1.3:.2f}" stroke="{C["wood"]}" stroke-width="0.2"/>')
    return out, t


def dms(v, pos, neg):
    d = int(abs(v)); m = round((abs(v) - d) * 60)
    if m == 60: d, m = d + 1, 0
    return f"{d}°{m:02d}′{pos if v >= 0 else neg}"


def stream_label(feats, name, frac, dy=-1.2, size=2.2, colour=None):
    for s in feats["streams"]:
        if s.get("name") == name:
            pts = path_points(s["d"])
            if len(pts) < 8:
                continue
            i = int(len(pts) * frac)
            (x0, y0), (x1, y1) = pts[max(0, i - 4)], pts[min(len(pts) - 1, i + 4)]
            x, y = pts[i]
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            return (f'<text x="{x:.2f}" y="{y+dy:.2f}" transform="rotate({ang:.1f} {x:.2f} {y:.2f})" font-family="BSC" '
                    f'font-style="italic" font-weight="500" font-size="{size}" fill="{colour or C["wood"]}" text-anchor="middle" '
                    f'stroke="{C["night"]}" stroke-width="0.7" paint-order="stroke" letter-spacing="0.08">{name}</text>')
    return ""


def pt(name, feats):
    for p in feats["points"]:
        if p.get("name") == name:
            return p
    raise KeyError(name)


# ------------------------------------------------------------------ front
# round 3 title block: Thai name on its own line, 4 mm under the wordmark's glyphs (round 2 had ~1 mm and the
# curved bag pushed them together); the whole block indented to 18 mm so the doypack's belly curve doesn't
# wrap its first letters out of view
TITLE = {"WM_SIZE": "21.6", "WM_TOP": "176.2", "WM_X": "17.3", "TL_X": "18", "TH_TOP": "197.4", "NET_TOP": "197.0",
         "LEG_TOP": "204.6", "LEGR_TOP": "204.8"}


def front():
    paths, feats, frame, band = load("front")
    clip_h = 166.0
    svg = contour_svg(paths, band, W, H, clip_h)
    village = pt("Mae Klang Luang", feats)
    summit = pt("Doi Inthanon", feats)
    falls = pt("Pha Dok Siew Waterfall", feats)
    khunklang = pt("Ban Khun Klang", feats)
    phamon = pt("Ban Pha Mon", feats)
    svg += index_labels(paths, W, clip_h, [(1600, .35), (2000, .5), (2400, .5), (1800, .2), (1400, .6)],
                        C["cherry"], avoid=[(village["x"], village["y"]), (summit["x"], summit["y"]), (70, 50)])
    # streams (water: italic labels, thin line)
    for s in feats["streams"]:
        svg.append(f'<path d="{s["d"]}" fill="none" stroke="{C["wood"]}" stroke-width="0.24" stroke-dasharray="1.2 0.5" opacity="0.9"/>')
    svg.append(stream_label(feats, "Nam Mae Klang", 0.55))
    g, ticks = graticule(frame, clip_h)
    svg += g
    svg.append("</g>")  # end clip
    # summit: triangle + label
    sx, sy = summit["x"], summit["y"]
    svg.append(f'<path d="M{sx:.2f},{sy-1.6:.2f} L{sx+1.5:.2f},{sy+1:.2f} L{sx-1.5:.2f},{sy+1:.2f} Z" fill="{C["cherry"]}" stroke="{C["night"]}" stroke-width="0.4" paint-order="stroke"/>')
    # cherry moon over the village: the locator disc
    vx, vy = village["x"], village["y"]
    svg.append(f'<circle cx="{vx:.2f}" cy="{vy:.2f}" r="5.95" fill="{C["night"]}"/>')
    svg.append(f'<circle cx="{vx:.2f}" cy="{vy:.2f}" r="5.5" fill="{C["cherry"]}"/>')
    svg.append(f'<circle cx="{vx:.2f}" cy="{vy:.2f}" r="0.55" fill="{C["night"]}"/>')
    # small place marks
    for p in (khunklang, phamon):
        svg.append(f'<circle cx="{p["x"]:.2f}" cy="{p["y"]:.2f}" r="0.6" fill="{C["wood"]}" stroke="{C["night"]}" stroke-width="0.35" paint-order="stroke"/>')
    # neatline + lon ticks along it
    svg.append(f'<path d="M0,{clip_h} H{W}" stroke="{C["wood"]}" stroke-width="0.3"/>')
    for lo in ticks["lon"]:
        if 14 < lo["x"] < 132:
            svg.append(f'<path d="M{lo["x"]:.2f},{clip_h} v-2" stroke="{C["wood"]}" stroke-width="0.3"/>')
    svg.append("</svg>")
    lon_labels = "".join(
        f'<div class="abs tick" style="left:{lo["x"]-8}mm;top:{clip_h+0.9}mm;width:16mm;text-align:center">{dms(lo["v"], "E", "W")}</div>'
        for lo in ticks["lon"] if 18 < lo["x"] < 128)
    lat_labels = "".join(
        f'<div class="abs tick" style="left:14mm;top:{la["y"]-3.1}mm">{dms(la["v"], "N", "S")}</div>'
        for la in ticks["lat"] if 44 < la["y"] < clip_h - 6 and abs(la["y"] - sy) > 9)
    km_mm = 1.0 / frame["km_per_mm"]
    css = BASE_CSS % dict(w=W, h=H, **C) + f"""
.halo,.halo .th{{-webkit-text-stroke:.55mm {C['rice']};paint-order:stroke fill}}
.tick{{font-size:1.85mm;font-weight:500;letter-spacing:.04em;color:{C['wood']}}}
.lbl{{font-weight:600;font-size:2.25mm;letter-spacing:.06em;text-transform:uppercase;color:{C['wood']};line-height:1.15}}
.lbl .th{{text-transform:none;letter-spacing:0;font-weight:500;font-size:2.3mm;line-height:1.3}}
.wm{{font-family:'BC';font-weight:800;font-size:WM_SIZEmm;line-height:.8;letter-spacing:.005em;color:{C['rice']};white-space:nowrap}}
.wm .moon{{display:inline-block;width:.536em;height:.536em;border-radius:50%;background:{C['cherry']};vertical-align:0;margin:0 .028em 0 .028em;transform:translateY(-0.002em)}}
.cap{{font-size:2.45mm;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:{C['wood']}}}
.th-name{{font-family:'ANU';font-weight:600;font-size:4.6mm;color:{C['rice']};line-height:1.2}}
.net{{font-family:'BC';font-weight:800;font-size:8.2mm;color:{C['rice']};line-height:.9;text-align:right}}
.legend{{font-size:2.1mm;font-weight:500;color:{C['wood']};line-height:1.35}}
.legend .th{{font-size:2.05mm}}
.sw{{display:inline-block;vertical-align:-0.35mm;margin-right:1.3mm}}
"""
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{css}</style></head>
<body>
{"".join(svg)}
{lon_labels}{lat_labels}
<div class="abs lbl" style="left:{sx+2.6}mm;top:{sy-2.4}mm">Doi Inthanon<br>2,565 m<br><span class="th"><span style="white-space:nowrap">ดอยอินทนนท์</span></span></div>
<div class="abs lbl halo" style="left:{vx-30}mm;top:{vy-15.6}mm;width:60mm;text-align:center;color:{C['night']}">Ban Mae Klang Luang<br><span class="th" style="color:{C['night']}"><span style="white-space:nowrap">บ้านแม่กลางหลวง</span> · 1,065 m</span></div>
<div class="abs lbl" style="left:{khunklang['x']-30}mm;top:{khunklang['y']-1.4}mm;width:28.5mm;text-align:right;font-weight:500">Ban Khun Klang</div>
<div class="abs lbl halo" style="left:{phamon['x']-31.6}mm;top:{phamon['y']-1.2}mm;width:30mm;text-align:right;font-weight:600;color:{C['night']}">Ban Pha Mon</div>

<div class="abs cap" style="left:TL_Xmm;top:171mm">Washed arabica · Whole bean</div>
<div class="abs" style="left:{128-2*km_mm}mm;top:171.2mm;width:{2*km_mm}mm">
  <svg width="{2*km_mm}mm" height="4mm" viewBox="0 0 {2*km_mm} 4" style="position:static;display:block">
   <rect x="0" y="0.3" width="{km_mm}" height="1.1" fill="{C['wood']}"/><rect x="{km_mm}" y="0.3" width="{km_mm}" height="1.1" fill="none" stroke="{C['wood']}" stroke-width="0.25"/>
  </svg>
  <div class="tick" style="position:absolute;top:1.9mm;left:-1mm">0</div><div class="tick" style="position:absolute;top:1.9mm;left:{km_mm-1}mm">1</div><div class="tick" style="position:absolute;top:1.9mm;right:0">2 km</div>
</div>
<div class="abs wm" style="left:WM_Xmm;top:WM_TOPmm">M<span class="moon"></span>ONSLOPE</div>
<div class="abs th-name" style="left:TL_Xmm;top:TH_TOPmm">ดอยเดือน <span style="font-family:'BSC';font-weight:600;font-size:2.45mm;letter-spacing:.09em;color:{C['wood']};text-transform:uppercase;vertical-align:.5mm">&nbsp;coffee roasters, Chiang Mai</span></div>
<div class="abs legend" style="left:TL_Xmm;top:LEG_TOPmm">
  <span class="sw" style="width:4.2mm;height:2.2mm;background:{C['rice']}"></span>Coffee band 1,000–1,250 m · <span class="th">แถบปลูกกาแฟ</span><br>
  <span class="sw" style="width:4.2mm;height:0;border-top:.4mm solid {C['cherry']};vertical-align:.6mm"></span>Contours 40 m · Sheet 1:70,000
</div>
<div class="abs net" style="right:TL_Xmm;top:NET_TOPmm">250 g</div>
<div class="abs legend" style="right:TL_Xmm;top:LEGR_TOPmm;text-align:right">Net wt 8.8 oz<br><span class="th">น้ำหนักสุทธิ 250 กรัม</span></div>
</body></html>"""
    # round 3: the Thai name got its own line with a measured 2.5 mm gap under the wordmark (round 2 had the
    # Thai ascenders touching the M's baseline, and on the curved bag they overlapped)
    for k, v in TITLE.items():
        html = html.replace(k, v)
    return html


# ------------------------------------------------------------------ back
def back():
    paths, feats, frame, band = load("front")
    clip_h = 36.5
    svg = contour_svg(paths, band, W, H, clip_h, fade=True, band=False)
    svg.append("</g>")
    d12 = "200045601250"   # GS1 restricted-circulation prefix 200: placeholder until the client's GTIN exists
    bc, bw, bh, code = ean13.svg(d12, X=0.33)
    svg.append("</svg>")
    css = BASE_CSS % dict(w=W, h=H, **C) + f"""
.story{{font-size:2.95mm;line-height:1.38;color:{C['wood']};font-weight:500}}
.story b{{color:{C['rice']};font-weight:600}}
.story .th{{font-size:2.8mm;line-height:1.6;font-weight:400}}
.panel{{position:absolute;left:11mm;top:71mm;width:124mm;padding:3mm 3mm 3.2mm;background:{C['wood']}}}
.k{{color:#000}}
.h{{font-family:'BC';font-weight:800;font-size:3.6mm;letter-spacing:.04em;text-transform:uppercase;line-height:1}}
.tbl{{border-collapse:collapse;width:100%}}
.tbl td{{font-size:2.5mm;line-height:1.28;padding:.55mm 0;vertical-align:top;border-top:.18mm solid #000}}
.tbl td.l{{width:19mm;font-weight:700;text-transform:uppercase;letter-spacing:.05em;font-size:2.15mm;padding-top:.85mm}}
.tbl .th{{font-size:2.45mm;line-height:1.45;display:block}}
.txt{{font-size:2.5mm;line-height:1.3}}
.txt .th{{font-size:2.45mm;line-height:1.45}}
.small{{font-size:2.2mm;line-height:1.3}}
.k-box{{border:.25mm solid #000;height:7mm;margin-top:.8mm}}
.cells{{display:flex;gap:.35mm;margin-top:.8mm}} .cells i{{display:block;width:2.35mm;height:3.6mm;border:.18mm solid #000}} .cells b{{width:.9mm}}
"""
    html = f"""<!doctype html><html lang="th"><head><meta charset="utf-8"><style>{css}</style></head>
<body>
{"".join(svg)}
<div class="abs story" style="left:14mm;top:39mm;width:118mm">
 The <b>bright band</b> on the front of this bag is 1,000–1,250 m on the east slope of Doi Inthanon, drawn from real elevation data. Our coffee grows inside it, under shade trees, in the Pga K’nyau (Karen) village of Ban Mae Klang Luang. The red disc is the village.
 <div class="th" style="margin-top:1.2mm">แถบสีเขียวสว่างบนหน้าถุง คือระดับความสูง 1,000–1,250 เมตร บนไหล่เขาด้านตะวันออกของ<span style="white-space:nowrap">ดอยอินทนนท์</span> กาแฟของเราปลูกในแถบนี้ ใต้ร่มไม้ ที่<span style="white-space:nowrap">บ้านแม่กลางหลวง</span> ชุมชน<span style="white-space:nowrap">ปกาเกอะญอ</span> วงกลมสีแดงคือหมู่บ้าน</div>
</div>
<div class="panel"><div class="k">
 <div style="display:flex;justify-content:space-between;align-items:baseline"><div class="h">Moonslope · Mae Klang Luang</div><div class="h" style="font-family:'ANU';font-weight:700;font-size:3.3mm;letter-spacing:0">ดอยเดือน · แม่กลางหลวง</div></div>
 <div class="txt" style="margin:1.1mm 0 1.4mm">Roasted arabica coffee, whole bean · <span class="th">กาแฟอาราบิก้าคั่ว ชนิดเมล็ด</span></div>
 <table class="tbl">
  <tr><td class="l">Village</td><td>Ban Mae Klang Luang, Chom Thong, Chiang Mai<span class="th"><span style="white-space:nowrap">บ้านแม่กลางหลวง</span> อ.จอมทอง จ.เชียงใหม่</span></td></tr>
  <tr><td class="l">Altitude</td><td>1,000–1,250 m · <span class="th" style="display:inline">ความสูง 1,000–1,250 เมตร</span></td></tr>
  <tr><td class="l">Variety</td><td>Arabica (Catimor) · <span class="th" style="display:inline">อาราบิก้า (คาติมอร์)</span></td></tr>
  <tr><td class="l">Process</td><td>Washed, dried on raised beds · <span class="th" style="display:inline">แปรรูปแบบเปียก ตากบนแคร่</span></td></tr>
  <tr><td class="l">Harvest</td><td>Dec 2025 – Feb 2026 · <span class="th" style="display:inline">ธ.ค. 2568 – ก.พ. 2569</span></td></tr>
  <tr><td class="l">Roast · cup</td><td>Medium · brown sugar, red plum, black tea<span class="th">คั่วกลาง · น้ำตาลทรายแดง พลัมแดง ชาดำ</span></td></tr>
  <tr><td class="l">Brew</td><td>15 g to 250 ml water at 93 °C · <span class="th" style="display:inline">กาแฟ 15 กรัม ต่อน้ำ 250 มล. ที่ 93 °C</span></td></tr>
 </table>
 <div style="display:flex;gap:4mm;margin-top:2mm">
  <div style="flex:1">
   <div class="txt"><b>Ingredients:</b> 100% roasted arabica coffee beans. <b>Allergens:</b> none.
    <div class="th"><b>ส่วนประกอบ:</b> เมล็ดกาแฟอาราบิก้าคั่ว 100% <b>สารก่อภูมิแพ้:</b> ไม่มี</div></div>
   <div class="txt" style="margin-top:1.2mm"><b>Storage:</b> close the zip, keep cool and dry, out of sunlight. Best within 4 weeks of opening.
    <div class="th">ปิดซิปให้สนิท เก็บในที่แห้งและเย็น พ้นแสงแดด ควรใช้ให้หมดภายใน <span style="white-space:nowrap">4 สัปดาห์</span>หลังเปิด</div></div>
   <div class="txt" style="margin-top:1.2mm"><b>Valve:</b> one-way, lets roast gas out and keeps air out.
    <div class="th">วาล์วทางเดียว ปล่อยก๊าซจากการคั่วออก และกันอากาศเข้า</div></div>
  </div>
  <div style="width:41mm">
   <div class="small"><b>Roasted on · Best before</b><br><span class="th">วันที่คั่ว · ควรบริโภคก่อน</span></div>
   <div class="k-box"></div>
   <div class="small" style="margin-top:1.6mm"><b class="th" style="font-size:2.3mm">เลขสารบบอาหาร</b></div>
   <div class="cells"><i></i><i></i><b></b><i></i><b></b><i></i><i></i><i></i><i></i><i></i><b></b><i></i><b></b><i></i><i></i><i></i><i></i></div>
  </div>
 </div>
 <div style="display:flex;gap:4mm;margin-top:2.2mm;align-items:flex-end">
  <div style="flex:1" class="small">
   <b>Net weight 250 g (8.8 oz)</b> · <span class="th" style="font-weight:600">น้ำหนักสุทธิ 250 กรัม</span><br>
   Roasted and packed by Moonslope Coffee Roasters Co., Ltd., Chiang Mai 50200, Thailand. Product of Thailand.
   <span class="th" style="display:block">ผลิตและบรรจุโดย บริษัท มูนสโลป คอฟฟี่ โรสเตอร์ส จำกัด เชียงใหม่ 50200 ผลิตใน<span style="white-space:nowrap">ประเทศไทย</span></span>
   <span style="display:block;margin-top:.8mm;font-size:1.95mm">Map: SRTM elevation via AWS Terrain Tiles; names © OpenStreetMap contributors (ODbL). Contours 40 m, local projection, 1:70,000. Pouch: multi-layer film, general waste.</span>
  </div>
  <div style="width:{bw:.2f}mm;height:{bh+1.5:.2f}mm;position:relative;flex:none">
   <div class="wbox" style="position:absolute;inset:-1.4mm -1.4mm -1.4mm -1.4mm;background:#fff"></div>
   <svg width="{bw:.2f}mm" height="{bh+1.5:.2f}mm" viewBox="0 0 {bw:.2f} {bh+1.5:.2f}" style="position:absolute;left:0;top:0">{bc}</svg>
  </div>
 </div>
</div></div>
<div class="abs" style="left:14mm;top:195mm;font-size:2.2mm;letter-spacing:.09em;text-transform:uppercase;font-weight:600">Made in Chiang Mai · <span class="th" style="letter-spacing:0;text-transform:none">ผลิตใน<span style="white-space:nowrap">ประเทศไทย</span></span></div>
</body></html>"""
    return html, code


# ------------------------------------------------------------------ tote (2 spot inks on natural canvas)
TW, TH = 260.0, 180.0
CANVAS = "#FFFFFF"   # unprinted = canvas (white in the art file; the mockup supplies the real cotton)
def tote():
    """Ink 2 young-rice (printed first): the coffee band + the wordmark moon. Ink 1 terrace-night on top:
    every line, label and the wordmark, overprinting ink 2 inside the band (no knock-out needed, trap free)."""
    paths, feats, frame, band = load("tote")
    ink1, ink2 = C["night"], C["rice"]
    mx0, my0, mx1, my1 = 4.0, 4.0, TW - 4.0, 122.0
    out = [f'<svg width="{TW}mm" height="{TH}mm" viewBox="0 0 {TW} {TH}" xmlns="http://www.w3.org/2000/svg">',
           f'<defs><clipPath id="m"><rect x="{mx0}" y="{my0}" width="{mx1-mx0}" height="{my1-my0}"/></clipPath>',
           f'<mask id="b" maskUnits="userSpaceOnUse" x="0" y="0" width="{TW}" height="{TH}">'
           f'<image href="file://{band}" x="0" y="0" width="{TW}" height="{TH}" preserveAspectRatio="none"/></mask></defs>',
           '<g clip-path="url(#m)">',
           f'<rect class="i2" x="0" y="0" width="{TW}" height="{TH}" fill="{ink2}" mask="url(#b)"/>']
    for q in paths:
        sw = 0.72 if q["kind"] == "index" else 0.42
        out.append(f'<path class="i1" d="{q["d"]}" fill="none" stroke="{ink1}" stroke-width="{sw}" stroke-linejoin="round"/>')
    out.append("</g>")
    out.append(f'<rect class="i1" x="{mx0}" y="{my0}" width="{mx1-mx0}" height="{my1-my0}" fill="none" stroke="{ink1}" stroke-width="0.9"/>')
    v = pt("Mae Klang Luang", feats); s_ = pt("Doi Inthanon", feats)
    out.append(f'<circle class="i1" cx="{v["x"]:.2f}" cy="{v["y"]:.2f}" r="7.1" fill="{ink1}"/>'
               f'<circle class="i2" cx="{v["x"]:.2f}" cy="{v["y"]:.2f}" r="1.1" fill="{ink2}"/>')
    sx, sy = s_["x"], s_["y"]
    out.append(f'<path class="i1" d="M{sx:.2f},{sy-2.8:.2f} L{sx+2.6:.2f},{sy+1.8:.2f} L{sx-2.6:.2f},{sy+1.8:.2f} Z" fill="{ink1}"/>')
    out.append("</svg>")
    css = BASE_CSS % dict(w=TW, h=TH, **C) + f"""
html,body{{background:{CANVAS}}}
body.only-i1 .i2, body.only-i2 .i1{{visibility:hidden}}
.wm{{font-family:'BC';font-weight:800;font-size:40mm;line-height:.8;color:{ink1};white-space:nowrap;letter-spacing:.004em}}
.wm .moon{{display:inline-block;width:.536em;height:.536em;border-radius:50%;background:{ink2};margin:0 .028em}}
.t{{font-weight:700;font-size:5.2mm;letter-spacing:.08em;text-transform:uppercase;color:{ink1};line-height:1.25}}
.t .th{{text-transform:none;letter-spacing:0;font-weight:600}}
.lab{{font-weight:700;font-size:4.2mm;letter-spacing:.07em;text-transform:uppercase;color:{ink1};line-height:1.2}}
.lab .th{{text-transform:none;letter-spacing:0;font-weight:600}}
.halo{{background:{ink2};padding:.6mm 1.2mm .4mm}}
"""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{css}</style></head><body>
{"".join(out)}
<div class="abs" style="left:{sx+3}mm;top:{sy-5.3}mm;width:41mm;height:11.4mm;background:#fff"></div>
<div class="abs lab i1" style="left:{sx+4}mm;top:{sy-4.5}mm;white-space:nowrap">Doi Inthanon 2,565 m<br><span class="th">ดอยอินทนนท์</span></div>
<div class="abs i2 halo-box" style="left:{v['x']-9.5-52}mm;top:{v['y']-5.4}mm;width:52mm;height:11.4mm;background:{ink2}"></div>
<div class="abs lab i1" style="left:{v['x']-9.5-52}mm;top:{v['y']-4.8}mm;width:50.8mm;text-align:right;white-space:nowrap">Ban Mae Klang Luang<br><span class="th">บ้านแม่กลางหลวง</span></div>
<div class="abs wm" style="left:3mm;top:131mm"><span class="i1">M</span><span class="moon i2"></span><span class="i1">ONSLOPE</span></div>
<div class="abs i1" style="left:203mm;top:129mm;width:53mm;text-align:right;font-family:'ANU';font-weight:700;font-size:11.5mm;line-height:1;color:{ink1}">ดอยเดือน</div>
<div class="abs t i1" style="left:190mm;top:147mm;width:66mm;text-align:right;font-size:3.7mm">Coffee from the<br>1,000–1,250 m band<br>of Doi Inthanon<br><span style="font-weight:600;letter-spacing:.06em">Contours 80 m · 1:66,000</span></div>
</body></html>"""


def render(name, html, w_mm, h_mm, ppi, layers=("art", "k")):
    from playwright.sync_api import sync_playwright
    p = os.path.join(OUT, f"{name}.html")
    open(p, "w").write(html)
    dsf = ppi / 96.0
    vw, vh = w_mm / 25.4 * 96, h_mm / 25.4 * 96
    outs = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": math.ceil(vw), "height": math.ceil(vh)}, device_scale_factor=dsf)
        pg.goto("file://" + p)
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(500)
        for layer in layers:
            cls = {"art": "no-k", "k": "k-only", "full": "", "i1": "only-i1", "i2": "only-i2"}[layer]
            pg.evaluate(f"document.body.className = '{cls}'")
            pg.wait_for_timeout(150)
            o = os.path.join(OUT, f"{name}_{layer}.png")
            pg.screenshot(path=o, clip={"x": 0, "y": 0, "width": vw, "height": vh}, scale="device")
            outs[layer] = o
        fonts = pg.evaluate("[...document.fonts].filter(f=>f.status=='loaded').map(f=>f.family+' '+f.weight)")
        b.close()
    print(name, "rendered", outs, "fonts loaded:", sorted(set(fonts)))
    return outs


if __name__ == "__main__":
    ppi = 600
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--ppi" in sys.argv:
        ppi = int(sys.argv[sys.argv.index("--ppi") + 1]); args = [a for a in args if a != str(ppi)]
    todo = args or ["front", "back", "tote"]
    if "tote" in todo:
        render("tote", tote(), TW, TH, ppi, layers=("full", "i1", "i2"))
    if "front" in todo:
        render("front", front(), W, H, ppi, layers=("full",))
    if "back" in todo:
        html, code = back()
        render("back", html, W, H, ppi, layers=("full", "art", "k"))
        print("EAN-13", code)
