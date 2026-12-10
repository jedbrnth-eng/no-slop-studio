# /// script
# dependencies = ["numpy", "pillow", "scikit-image", "scipy"]
# ///
"""Build the MOONSLOPE map layers from real data.

Inputs (make/geo/): dem_z13.npy + dem_meta.json (AWS Terrain Tiles, terrarium z13, SRTM-based),
osm.json (OpenStreetMap via Overpass: streams, road 1009, peaks, villages, waterfalls; ODbL).
Outputs (make/geo/out_<frame>/): contours.svg fragment (mm units), band.png (coffee band mask with
per-layer stencil grain, 600 ppi incl. bleed), features.json (label anchors in mm), frame.json.

Projection: local equirectangular around the frame centre (fine at 10 km scale), north up.
"""
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(HERE, "..", "geo")
dem = np.load(os.path.join(GEO, "dem_z13.npy"))
meta = json.load(open(os.path.join(GEO, "dem_meta.json")))
osm = json.load(open(os.path.join(GEO, "osm.json")))
Z = meta["z"]; OX, OY = meta["tile_origin"]; CX0, CY0 = meta["crop"][:2]

def merc_px(lat, lon):
    n = 2 ** Z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return (x - OX) * 256 - CX0, (y - OY) * 256 - CY0

FRAMES = {
    # bleed-box size in mm, scale denominator, centre lat/lon
    "front": dict(w=146.0, h=236.0, scale=70000, lat=18.560, lon=98.522),
    "back": dict(w=146.0, h=236.0, scale=70000, lat=18.560, lon=98.522),
    "tote": dict(w=260.0, h=180.0, scale=66000, lat=18.547, lon=98.517, step=80, index=400),
}
STEP = 40          # contour interval, m
INDEX = 200        # index contour every 200 m
BAND = (1000, 1250)
PPI = 600

def run(name):
    f = dict(FRAMES[name])
    step, index = f.pop("step", STEP), f.pop("index", INDEX)
    out = os.path.join(GEO, f"out_{name}"); os.makedirs(out, exist_ok=True)
    km_per_mm = f["scale"] / 1e6
    kx = 111.32 * math.cos(math.radians(f["lat"]))
    ky = 110.57
    def ll(xmm, ymm):  # mm (top-left of bleed box) -> lat, lon
        return (f["lat"] - (ymm - f["h"] / 2) * km_per_mm / ky,
                f["lon"] + (xmm - f["w"] / 2) * km_per_mm / kx)
    def mm(lat, lon):
        return ((lon - f["lon"]) * kx / km_per_mm + f["w"] / 2,
                (f["lat"] - lat) * ky / km_per_mm + f["h"] / 2)
    # ---- resample DEM to a 0.2 mm grid (vector contours) and to 600 ppi (band raster)
    def sample(res_mm):
        nx, ny = int(round(f["w"] / res_mm)), int(round(f["h"] / res_mm))
        xs = (np.arange(nx) + 0.5) * res_mm; ys = (np.arange(ny) + 0.5) * res_mm
        X, Y = np.meshgrid(xs, ys)
        lat, lon = ll(X, Y)
        n = 2 ** Z
        px = (lon + 180) / 360 * n
        py = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n
        px = (px - OX) * 256 - CX0; py = (py - OY) * 256 - CY0
        return ndimage.map_coordinates(dem, [py, px], order=3, mode="nearest")
    # smooth in DEM space first (SRTM 30 m speckle), ~1.3 px = 24 m
    global_dem = dem
    res = 0.2
    g = sample(res)
    g = ndimage.gaussian_filter(g, 2.0)
    levels = list(range(600, 2600, step))
    paths = []
    for lv in levels:
        for c in measure.find_contours(g, lv):
            if len(c) < 12:
                continue
            pts = c[:, ::-1] * res + res / 2  # (x, y) mm
            # simplify: keep every point that moves > 0.15 mm
            keep = [pts[0]]
            for p in pts[1:]:
                if np.hypot(*(p - keep[-1])) > 0.15:
                    keep.append(p)
            keep.append(pts[-1])
            d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in keep)
            kind = "index" if lv % index == 0 else "inter"
            inband = BAND[0] <= lv <= BAND[1]
            paths.append(dict(level=lv, kind=kind, band=inband, d=d, n=len(keep)))
    # ---- band raster with stencil grain (riso surface: density varies inside the flat)
    res_b = 25.4 / PPI
    gb = sample(res_b * 4)  # sample at 1/4 then upscale smoothly (memory)
    gb = ndimage.gaussian_filter(gb, 2.0 * res / (res_b * 4))
    lo, hi = BAND
    # upscale the ELEVATION (not the mask) to print resolution, then threshold: crisp ink edge, no blur halo
    full = (int(round(f["w"] / res_b)), int(round(f["h"] / res_b)))
    gfull = np.asarray(Image.fromarray(gb.astype(np.float32), "F").resize(full, Image.Resampling.BICUBIC))
    slope = np.hypot(*np.gradient(gfull)) + 1e-3          # metres per pixel
    aa = 0.7 * slope                                        # ~0.7 px anti-alias in elevation units
    m = np.clip((gfull - lo) / aa + 0.5, 0, 1) * np.clip((hi - gfull) / aa + 0.5, 0, 1)
    im = Image.fromarray((m * 255).astype(np.uint8))
    a = m.astype(np.float32)
    rng = np.random.default_rng(7)
    grain = rng.normal(0, 1, (a.shape[0] // 3 + 1, a.shape[1] // 3 + 1)).astype(np.float32)
    grain = np.asarray(Image.fromarray(grain).resize((a.shape[1], a.shape[0]), Image.Resampling.BILINEAR))
    blot = ndimage.gaussian_filter(rng.normal(0, 1, (a.shape[0] // 40 + 1, a.shape[1] // 40 + 1)), 1.5)
    blot = np.asarray(Image.fromarray(blot.astype(np.float32)).resize((a.shape[1], a.shape[0]), Image.Resampling.BICUBIC))
    dens = np.clip(0.93 + 0.05 * blot / (np.abs(blot).max() + 1e-6) - 0.035 * np.clip(grain, 0, 3), 0.78, 1.0)
    Image.fromarray((a * dens * 255).astype(np.uint8)).save(os.path.join(out, "band.png"))
    # ---- OSM features
    feats = {"streams": [], "road": [], "points": []}
    for e in osm["elements"]:
        t = e.get("tags", {})
        if e["type"] == "way":
            pts = [mm(p["lat"], p["lon"]) for p in e.get("geometry", [])]
            d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)
            if "waterway" in t:
                feats["streams"].append(dict(d=d, name=t.get("name:en") or t.get("name"), name_th=t.get("name"),
                                             kind=t["waterway"]))
            elif t.get("ref") == "1009":
                feats["road"].append(dict(d=d))
        else:
            x, y = mm(e["lat"], e["lon"])
            if 0 <= x <= f["w"] and 0 <= y <= f["h"]:
                feats["points"].append(dict(x=round(x, 2), y=round(y, 2), lat=e["lat"], lon=e["lon"],
                                            name=t.get("name:en") or t.get("name"), name_th=t.get("name"),
                                            ele=t.get("ele"), kind=t.get("natural") or t.get("place") or t.get("waterway")))
    # elevation at each point from the DEM
    for p in feats["points"]:
        px, py = merc_px(p["lat"], p["lon"])
        p["dem_m"] = float(ndimage.map_coordinates(ndimage.gaussian_filter(global_dem, 1.0), [[py], [px]], order=1)[0])
    # graticule ticks every 0.02 deg
    ticks = {"lat": [], "lon": []}
    la = math.ceil(ll(0, f["h"])[0] / 0.02) * 0.02
    while la < ll(0, 0)[0]:
        ticks["lat"].append(dict(v=round(la, 2), y=round(mm(la, f["lon"])[1], 2))); la += 0.02
    lo_ = math.ceil(ll(0, 0)[1] / 0.02) * 0.02
    while lo_ < ll(f["w"], 0)[1]:
        ticks["lon"].append(dict(v=round(lo_, 2), x=round(mm(f["lat"], lo_)[0], 2))); lo_ += 0.02
    frame = dict(name=name, **f, step=step, index=index, band=BAND, km_per_mm=km_per_mm, ticks=ticks,
                 corners=dict(nw=ll(0, 0), se=ll(f["w"], f["h"])))
    json.dump(dict(paths=paths), open(os.path.join(out, "contours.json"), "w"))
    json.dump(feats, open(os.path.join(out, "features.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(frame, open(os.path.join(out, "frame.json"), "w"), indent=1)
    print(name, "contours", len(paths), "band px", im.size, "points", len(feats["points"]),
          "streams", len(feats["streams"]), "elev range", round(float(g.min())), round(float(g.max())))

if __name__ == "__main__":
    for n in (sys.argv[1:] or ["front", "tote"]):
        run(n)
