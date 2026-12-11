"""SOUR SOI reel v5 (early burst): the paper-theatre scene, built and animated procedurally, rendered with EEVEE.

blender -b --factory-startup -P build_scene.py -- --out frames/ [--ev '{json}'] [--frames 0-419] [--samples 32]

Everything is a pure function of time t (seconds), 30 fps. The cut points come from the music's measured beat grid
(`music.py analyze`), passed in as --ev (seconds):
  0 .. burst  hook: the pod is already straining on frame 0 (12 fps stepped tremble, a tug on every beat, it bulges),
              the crack opens on the last beat, squeezes shut for 3 frames
  burst       the hit: halves blow out, torn shell shards + fizz fly, the can pops in front-facing; the camera
              pushes to the hero can in 0.8 s
  B           torn-paper wipe (a bar line) to the chili-salt shot: camera rolled 6 deg, chili flakes and salt fall
  C           torn-paper wipe (a bar line) to the end framing; H = the last bar (kept for the overlay)
  D           whip pull-back to wide while the halves swing shut over the can, meeting just before frame 0
  end         loop length.  A (v4's first wipe) is unused since the push-in replaced it.
Default --ev = the public cut on the CC0 josefpres loop (120 BPM, bar 2.0 s): burst 2.0 s.
Palette tokens (sRGB hex, sampled from refs, see DIRECTIONS.md) are converted to linear for the shaders.
"""
import bpy, bmesh, math, os, sys, time, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "frames")))
import json
EV = dict(beat=0.5, burst=2.0, A=4.0, B=6.0, C=10.0, H=12.0, D=13.0, end=14.0)
EV.update(json.loads(arg("--ev", "{}")))
F0, F1 = [int(x) for x in arg("--frames", f"0-{int(round(EV['end'] * 30)) - 1}").split("-")]
STEP = int(arg("--step", "1"))
SAMPLES = int(arg("--samples", "32"))
RW, RH = [int(x) for x in arg("--res", "1080x1920").split("x")]
ONLY = [int(x) for x in arg("--only", "").split(",") if x]
FPS = 30
os.makedirs(OUT, exist_ok=True)

TOK = dict(chili="#A62C3C", rose="#CF4761", shell="#A77043", pulp="#5A3420", maroon="#440A17", leaf="#787C31", sugar="#E4DCBB",
           seed="#2A120A", branch="#4A2A18")

def lin(hexs):
    h = hexs.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)

# ------------------------------------------------------------------ easing
def clamp01(x): return max(0.0, min(1.0, x))
def ease_out_expo(u): u = clamp01(u); return 1.0 if u >= 1 else 1 - 2 ** (-10 * u)
def ease_out_cubic(u): u = clamp01(u); return 1 - (1 - u) ** 3
def ease_inout_quart(u):
    u = clamp01(u); return 8 * u ** 4 if u < 0.5 else 1 - (-2 * u + 2) ** 4 / 2
def ease_out_back(u, k=1.70158):
    u = clamp01(u); return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2
def ease_in_quart(u): u = clamp01(u); return u ** 4
def smooth(u): u = clamp01(u); return u * u * (3 - 2 * u)
def pulse(t, t0, up, down):
    """quick physical tug: rise (expo out) over `up`, fall back (back out) over `down`."""
    if t < t0: return 0.0
    if t < t0 + up: return ease_out_expo((t - t0) / up)
    return 1 - ease_out_back((t - t0 - up) / down)

# ------------------------------------------------------------------ scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        sc.render.engine = eng; break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RW, RH, 100
sc.render.fps = FPS
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = arg("--view", "AgX")
try:
    sc.view_settings.look = arg("--look", "AgX - Punchy")
except TypeError:
    pass
sc.view_settings.exposure = float(arg("--exposure", "-0.55"))
ee = sc.eevee
ee.taa_render_samples = SAMPLES
for attr, val in (("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2), ("shadow_step_count", 8),
                  ("use_gtao", True), ("fast_gi_method", "GLOBAL_ILLUMINATION")):
    try:
        setattr(ee, attr, val)
    except Exception:
        pass
try:
    ee.ray_tracing_options.resolution_scale = "1"
except Exception:
    pass

# world: studio HDRI at low strength, only for reflections on the can
world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bg = wn["Background"]; env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(HERE, "assets/studio_small_03/studio_small_03_1k.hdr"))
mapn = wn.new("ShaderNodeMapping"); tc = wn.new("ShaderNodeTexCoord")
mapn.inputs["Rotation"].default_value[2] = math.radians(110)
wl.new(tc.outputs["Generated"], mapn.inputs["Vector"]); wl.new(mapn.outputs["Vector"], env.inputs["Vector"])
wl.new(env.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.35

# ------------------------------------------------------------------ materials
PAPER_N = bpy.data.images.load(os.path.join(HERE, "assets/Paper005/Paper005_2K-JPG_NormalGL.jpg"))
PAPER_N.colorspace_settings.name = "Non-Color"
PAPER_C = bpy.data.images.load(os.path.join(HERE, "assets/Paper005/Paper005_2K-JPG_Color.jpg"))
PAPER_C.colorspace_settings.name = "Non-Color"

def paper_mat(name, hexs, rough=0.85, scale=6.0, nstr=0.35, gloss=False, sat=1.0, val=1.12, grain=0.22, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    p = n["Principled BSDF"]
    p.inputs["Roughness"].default_value = rough
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    tn = n.new("ShaderNodeTexImage"); tn.image = PAPER_N; tn.projection = "BOX"; tn.projection_blend = 0.3
    l.new(mp.outputs["Vector"], tn.inputs["Vector"])
    nm = n.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstr
    l.new(tn.outputs["Color"], nm.inputs["Color"]); l.new(nm.outputs["Normal"], p.inputs["Normal"])
    # fibre variation: +-6% value from the scanned paper colour map
    tcol = n.new("ShaderNodeTexImage"); tcol.image = PAPER_C; tcol.projection = "BOX"
    l.new(mp.outputs["Vector"], tcol.inputs["Vector"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = grain
    mix.inputs["A"].default_value = lin(hexs)
    l.new(tcol.outputs["Color"], mix.inputs["B"])
    # bring the multiply back up so the mean stays near the token
    br = n.new("ShaderNodeBrightContrast"); br.inputs["Bright"].default_value = 0.0
    l.new(mix.outputs["Result"], br.inputs["Color"])
    hsv = n.new("ShaderNodeHueSaturation"); hsv.inputs["Value"].default_value = val; hsv.inputs["Saturation"].default_value = sat
    l.new(br.outputs["Color"], hsv.inputs["Color"]); l.new(hsv.outputs["Color"], p.inputs["Base Color"])
    if gloss:
        p.inputs["Roughness"].default_value = 0.32
    if coat:   # sticky pulp: a wet clear coat over the paper
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.18
    return m

M = {k: paper_mat(k, v) for k, v in TOK.items()}
M["shell"] = paper_mat("shell", TOK["shell"], val=0.78, sat=1.05)
M["patch"] = paper_mat("patch", "#8C5A36", val=0.9)
M["seed"] = paper_mat("seedgloss", TOK["seed"], gloss=True)
M["vein"] = paper_mat("vein", "#6E4227", val=0.9)
M["rose"] = paper_mat("rose", TOK["rose"], scale=3.0, nstr=0.5, sat=1.25)
# v2 pod: three paper tones from the tamarind refs (ref 09 shell: lit ridge / body / shade) + the pale torn core
M["shell"] = paper_mat("shell", TOK["shell"], val=0.80, sat=1.05, scale=4.0, nstr=0.9, grain=0.38)
M["shell_lt"] = paper_mat("shell_lt", "#C99660", val=0.95, sat=1.0, scale=4.5, nstr=0.9, grain=0.38)
M["shell_dk"] = paper_mat("shell_dk", "#6B4126", val=0.9, sat=1.05, scale=4.5, nstr=0.9, grain=0.34)
M["torn"] = paper_mat("torn", "#DCC6A0", val=0.95, sat=0.9, scale=5.0, nstr=1.2, grain=0.45)
M["pulp"] = paper_mat("pulp", TOK["pulp"], val=1.0, scale=4.0, nstr=0.6, grain=0.3, coat=0.6)
M["fibre"] = paper_mat("fibre", "#96603A", val=0.95, scale=5.0, nstr=0.6, grain=0.3, coat=0.4)
def string_mat():
    m = bpy.data.materials.new("string"); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = lin("#7A4220"); p.inputs["Roughness"].default_value = 0.55
    p.inputs["Coat Weight"].default_value = 0.25; p.inputs["Coat Roughness"].default_value = 0.3   # r3: tacky, not wet plastic
    try: p.inputs["Subsurface Weight"].default_value = 0.25; p.inputs["Subsurface Radius"].default_value = (0.004, 0.002, 0.001)
    except KeyError: pass
    return m
M["string"] = string_mat()

def can_label_mat():
    m = bpy.data.materials.new("label"); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; p = n["Principled BSDF"]
    t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "label.png"))
    t.interpolation = "Cubic"
    l.new(t.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.3
    p.inputs["Metallic"].default_value = 0.0
    for nm_, v in (("Coat Weight", 0.25), ("Coat Roughness", 0.12)):
        try: p.inputs[nm_].default_value = v
        except KeyError: pass
    # faint print-varnish unevenness so the gloss is not a perfect CG mirror
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60
    rmp = n.new("ShaderNodeMapRange"); rmp.inputs["To Min"].default_value = 0.30; rmp.inputs["To Max"].default_value = 0.42
    l.new(nz.outputs["Fac"], rmp.inputs["Value"]); l.new(rmp.outputs["Result"], p.inputs["Roughness"])
    return m

def alu_mat():
    m = bpy.data.materials.new("alu"); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.62, 0.62, 0.64, 1)
    p.inputs["Metallic"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.22
    return m

# ------------------------------------------------------------------ geometry helpers
def mesh_obj(name, verts, faces, mat=None, uvs=None, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if uvs is not None:
        uvl = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if mat: ob.data.materials.append(mat)
    if parent: ob.parent = parent
    for p in me.polygons: p.use_smooth = True
    return ob

def card(name, poly2d, mat, y, thick=0.0018, parent=None):
    """A flat cut-paper piece: 2D outline in the XZ plane (x, z), filled and given thickness toward +y."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, z in poly2d]
    es = [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es, normal=(0, -1, 0))
    for f in bm.faces: f.normal_update()
    if any(f.normal.y > 0 for f in bm.faces):
        bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.y > 0])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    sol = ob.modifiers.new("thick", "SOLIDIFY"); sol.thickness = thick; sol.offset = -1.0  # grow toward +y (away)
    sol.use_even_offset = True
    if parent: ob.parent = parent
    return ob

RNG = random.Random(11)
def wobble(n, amp_lo, amp_hi, seed):
    r = random.Random(seed)
    lo = [r.uniform(-1, 1) for _ in range(8)]
    out = []
    for i in range(n):
        t = i / max(1, n - 1) * 7
        a = int(t); f = t - a; f = f * f * (3 - 2 * f)
        v = lo[a] * (1 - f) + lo[min(a + 1, 7)] * f
        out.append(v * amp_lo + r.uniform(-1, 1) * amp_hi)
    return out

# ------------------------------------------------------------------ the pod
H, W, BEND, BULGES = 0.46, 0.098, 0.022, 5
N = 120
def pod_profile(scale=1.0, seed=1):
    zs, xc, hw = [], [], []
    wl = wobble(N + 1, 0.0018 * scale, 0.0004, seed); wr = wobble(N + 1, 0.0018 * scale, 0.0004, seed + 50)
    for i in range(N + 1):
        t = i / N
        z = (t - 0.5) * H * scale
        env = math.sin(math.pi * clamp01(t * 1.01 - 0.005)) ** 0.32
        lump = 0.74 + 0.26 * abs(math.sin(math.pi * BULGES * t)) ** 0.7
        half = W / 2 * scale * env * lump
        c = BEND * math.sin(math.pi * t) * scale
        zs.append(z); xc.append(c); hw.append((max(0.0006, half + wl[i]), max(0.0006, half + wr[i])))
    return zs, xc, hw

zs, xc, hw = pod_profile()
# jagged seam (where it cracks), torn-edge zigzag
seam = []
r = random.Random(5)
for i in range(N + 1):
    zz = 0.0013 * (1 if i % 2 else -1) * r.uniform(0.2, 1.0) if 3 < i < N - 3 else 0.0   # v2: finer tear, no zipper
    seam.append(xc[i] + zz)
left_poly = [(xc[i] - hw[i][0], zs[i]) for i in range(N + 1)] + [(seam[i], zs[i]) for i in range(N, -1, -1)]
right_poly = [(seam[i], zs[i]) for i in range(N + 1)] + [(xc[i] + hw[i][1], zs[i]) for i in range(N, -1, -1)]
# dedupe the shared tips
def dedupe(p):
    o = []
    for q in p:
        if not o or (abs(o[-1][0] - q[0]) + abs(o[-1][1] - q[1])) > 1e-6: o.append(q)
    if abs(o[0][0] - o[-1][0]) + abs(o[0][1] - o[-1][1]) < 1e-6: o.pop()
    return o
left_poly, right_poly = dedupe(left_poly), dedupe(right_poly)

PIVOT_Z = 0.40
swing = bpy.data.objects.new("swing", None); sc.collection.objects.link(swing)
swing.location = (0, 0, PIVOT_Z)
podroot = bpy.data.objects.new("podroot", None); sc.collection.objects.link(podroot)
podroot.parent = swing; podroot.location = (0, 0, -PIVOT_Z)

Y_SHELL = -0.050
# hinge empties at the outer edge of each half
hingeL = bpy.data.objects.new("hingeL", None); sc.collection.objects.link(hingeL)
hingeL.parent = podroot; hingeL.location = (-W / 2, Y_SHELL, 0)
hingeR = bpy.data.objects.new("hingeR", None); sc.collection.objects.link(hingeR)
hingeR.parent = podroot; hingeR.location = (W / 2, Y_SHELL, 0)
def shift(poly, dx): return [(x + dx, z) for x, z in poly]
def strip(x0, z0, x1, z1, w, seed):
    n = 24; ww = wobble(n, w * 0.25, w * 0.08, seed)
    a = []; b = []
    for i in range(n):
        t = i / (n - 1); x = x0 + (x1 - x0) * t; z = z0 + (z1 - z0) * t
        tw = w * (0.35 + 0.65 * math.sin(math.pi * t)) / 2 + ww[i]
        L_ = math.hypot(x1 - x0, z1 - z0) or 1.0
        nx, nz = -(z1 - z0) / L_, (x1 - x0) / L_   # unit normal to the strip direction
        a.append((x + nx * tw, z + nz * tw)); b.append((x - nx * tw, z - nz * tw))
    return a + b[::-1]
def curved_strip(xoff, z0, z1, w, seed):
    n = 40; ww = wobble(n, w * 0.25, w * 0.08, seed); a = []; b = []
    for i in range(n):
        t = i / (n - 1); z = z0 + (z1 - z0) * t
        tt = z / H + 0.5
        x = xoff + BEND * math.sin(math.pi * tt)
        tw = w * (0.3 + 0.7 * math.sin(math.pi * t)) / 2 + ww[i]
        a.append((x - tw, z)); b.append((x + tw, z))
    return a + b[::-1]
def ellipse(cx, cz, rx, rz, n=40, seed=0, rot=0.0):
    ww = wobble(n, min(rx, rz) * 0.06, min(rx, rz) * 0.02, seed)
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, z = (rx + ww[i]) * math.cos(a), (rz + ww[i]) * math.sin(a)
        pts.append((cx + x * c - z * s, cz + x * s + z * c))
    return pts
def outward(poly):
    """per-vertex outward unit normals of a closed 2D polygon (x, z)"""
    area_ = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    sgn = 1.0 if area_ > 0 else -1.0
    out = []
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i - 1]; x1, z1 = poly[(i + 1) % n]
        tx, tz = x1 - x0, z1 - z0; L_ = math.hypot(tx, tz) or 1.0
        out.append((sgn * tz / L_, -sgn * tx / L_))
    return out

def torn(poly, lo, hi, seed, sub=3):
    """Densify a closed outline and push each vertex out by a ragged amount: a hand-torn paper edge
    (low-frequency wander + high-frequency fibre teeth). Negative lo/hi tears inward."""
    dense = []
    for i in range(len(poly)):
        x0, z0 = poly[i]; x1, z1 = poly[(i + 1) % len(poly)]
        for k in range(sub):
            f = k / sub; dense.append((x0 + (x1 - x0) * f, z0 + (z1 - z0) * f))
    nrm = outward(dense); r = random.Random(seed)
    wl = wobble(len(dense), 1.0, 0.0, seed)
    out = []
    for (x, z), (nx, nz), w_ in zip(dense, nrm, wl):
        d = lo + (hi - lo) * (0.5 + 0.35 * w_ + 0.35 * r.uniform(-1, 1))
        if r.random() < 0.08: d += (hi - lo) * r.uniform(0.4, 1.0)    # the odd long fibre tooth
        out.append((x + nx * d, z + nz * d))
    return out

halves = {}
for side, poly, hinge, dx in (("L", left_poly, hingeL, W / 2), ("R", right_poly, hingeR, -W / 2)):
    sp_ = shift(poly, dx)
    # pale torn core behind the body (paper torn by hand shows its white-ish fibre edge), on a 3 mm foam step
    card(f"torn{side}", torn(sp_, 0.0010, 0.0032, 600 + len(side) * 7 + (side == "R")), M["torn"], 0.0030, 0.0012, hinge)
    body_ = card(f"shell{side}", torn(sp_, -0.0002, 0.0004, 610 + (side == "R")), M["shell"], 0.0, 0.0022, hinge)
    halves[side] = body_
shellL, shellR = halves["L"], halves["R"]

# tone bands that follow the lobes: a lit band down the left half (key light side) and a shade band down the
# right half, each a torn strip raised on a foam step so it casts its own paper shadow. Together with the body and
# the pale torn core that is three paper tones plus the core.
def band(side, f_out, f_in, seed, i0=5, i1=N - 5):
    r = wobble(N + 1, 0.10, 0.03, seed)
    if side == "L":
        outer = [(xc[i] - hw[i][0] * f_out, zs[i]) for i in range(i0, i1 + 1)]
        inner = [(xc[i] - hw[i][0] * (f_in + r[i]), zs[i]) for i in range(i1, i0 - 1, -1)]
    else:
        outer = [(xc[i] + hw[i][1] * f_out, zs[i]) for i in range(i0, i1 + 1)]
        inner = [(xc[i] + hw[i][1] * (f_in + r[i]), zs[i]) for i in range(i1, i0 - 1, -1)]
    return outer + inner
card("litband", shift(torn(band("L", 0.90, 0.38, 720), -0.0003, 0.0005, 721, 2), W / 2), M["shell_lt"], -0.0035, 0.0008, hingeL)
card("shadeband", shift(torn(band("R", 0.92, 0.50, 760), -0.0003, 0.0005, 761, 2), -W / 2), M["shell_dk"], -0.0028, 0.0008, hingeR)
# a narrow second lit sliver on the right half along the seam, so the right lobes read round too
card("litR", shift(torn(band("R", 0.05, 0.22, 740, 12, N - 12), -0.0002, 0.0004, 741, 2), -W / 2), M["shell_lt"], -0.0030, 0.0007, hingeR)
# the necks between lobes: a dark torn sliver across each half
for k in range(1, BULGES):
    tc_ = k / BULGES
    zc = (tc_ - 0.5) * H
    i = int(tc_ * N)
    for side, hinge, dx, x0, x1 in (("L", hingeL, W / 2, xc[i] - hw[i][0] * 0.92, seam[i] - 0.002),
                                     ("R", hingeR, -W / 2, seam[i] + 0.002, xc[i] + hw[i][1] * 0.92)):
        pts = strip(x0, zc + 0.003, x1, zc - 0.003, 0.0034, 780 + k * 2 + (side == "R"))
        card(f"neck{side}{k}", shift(pts, dx), M["shell_dk"], -0.0042, 0.0006, hinge)

# pulp card behind the can, with seeds and curling fibres (tamarind strings, not sticks)
zs2, xc2, hw2 = pod_profile(0.93, seed=9)
pulp_poly = dedupe([(xc2[i] - hw2[i][0], zs2[i]) for i in range(N + 1)] + [(xc2[i] + hw2[i][1], zs2[i]) for i in range(N, -1, -1)])
card("pulp", torn(pulp_poly, -0.0006, 0.0010, 66, 2), M["pulp"], 0.040, 0.002, podroot)
for k, (cx_, cz_) in enumerate(((0.016, 0.088), (0.020, 0.170), (0.022, -0.090), (0.016, -0.172))):
    card(f"seed{k}", ellipse(cx_, cz_, 0.012, 0.0085, seed=70 + k, rot=0.3 * (k % 2 * 2 - 1)), M["seed"], 0.036, 0.003, podroot)
def curl(x0, z0, z1, amp, freq, ph, w, seed):
    """a sinuous, tapering fibre following the pod bend: two wavelengths, the width breathes along it"""
    n = 90; a = []; b = []; r = random.Random(seed)
    for i in range(n):
        u = i / (n - 1); z = z0 + (z1 - z0) * u
        tt = z / H + 0.5
        x = x0 + BEND * math.sin(math.pi * tt) + amp * math.sin(freq * u * 2 * math.pi + ph) + 0.4 * amp * math.sin(2.7 * freq * u * 2 * math.pi + 2 * ph)
        tw = w * (0.25 + 0.75 * math.sin(math.pi * u) ** 0.6) * (0.75 + 0.25 * math.sin(9 * u + ph)) / 2
        # tangent-normal offset so the curls keep their width
        dz = (z1 - z0) / (n - 1)
        a.append((x - tw, z)); b.append((x + tw, z))
    return a + b[::-1]
fr_ = random.Random(91)
for k in range(6):
    x0 = -0.030 + 0.060 * k / 5 + fr_.uniform(-0.003, 0.003)
    z0 = -0.19 + fr_.uniform(0, 0.05); z1 = 0.19 - fr_.uniform(0, 0.05)
    card(f"fibre{k}", curl(x0, z0, z1, fr_.uniform(0.002, 0.005), fr_.uniform(1.2, 2.6), fr_.uniform(0, 6.28),
                          fr_.uniform(0.0008, 0.0014), 90 + k), M["fibre"], 0.0375 - 0.0004 * (k % 3), 0.0005, podroot)

# sticky strings: glossy pulp threads that stretch across the crack while the halves pull apart (rebuilt per frame)
STRINGS = []
for k, tz in enumerate((0.14, 0.24, 0.33, 0.45, 0.55, 0.66, 0.76, 0.87)):
    i = int(tz * N)
    cu_ = bpy.data.curves.new(f"string{k}", "CURVE"); cu_.dimensions = "3D"
    cu_.bevel_depth = 0.0028; cu_.bevel_resolution = 4; cu_.use_fill_caps = True
    sp_ = cu_.splines.new("POLY"); sp_.points.add(11)
    ob = bpy.data.objects.new(f"string{k}", cu_); sc.collection.objects.link(ob)
    ob.data.materials.append(M["string"])
    STRINGS.append(dict(ob=ob, sp=sp_, zL=zs[i] + random.Random(k).uniform(-0.008, 0.008),
                        zR=zs[i] + random.Random(k + 9).uniform(-0.012, 0.012), xs=seam[i],
                        th=random.Random(k + 3).uniform(0.7, 1.25), sag=random.Random(k + 5).uniform(0.18, 0.4), snap=random.Random(k + 7).uniform(0.07, 0.15)))

# stem from the pod tip up to the branch
card("stem", strip(0.0, 0.205, 0.004, PIVOT_Z + 0.02, 0.007, 3), M["branch"], 0.042, 0.002, podroot)

# ------------------------------------------------------------------ the can (real 330 ml: 66 x 115 mm)
R = 0.033; CAN_H = 0.115; Z0 = -CAN_H / 2
canroot = bpy.data.objects.new("canroot", None); sc.collection.objects.link(canroot)
canroot.parent = podroot; canroot.location = (BEND, 0, 0)
SEG = 192
def lathe(name, prof, mat, uv=False, v0=0.0, v1=1.0):
    verts, faces, uvs = [], [], []
    cols = SEG + 1
    for j, (rr, zz) in enumerate(prof):
        for i in range(cols):
            u = i / SEG
            phi = -math.pi / 2 + (u - 0.5) * 2 * math.pi
            verts.append((rr * math.cos(phi), rr * math.sin(phi), Z0 + zz))
            uvs.append((u, (zz - v0) / (v1 - v0)))
    for j in range(len(prof) - 1):
        for i in range(SEG):
            a = j * cols + i; b = a + 1; c = a + cols + 1; d = a + cols
            faces.append((a, b, c, d))
    return mesh_obj(name, verts, faces, mat, uvs if uv else None, canroot)
LZ0, LZ1 = 0.008, 0.104
body = [(R, LZ0 + (LZ1 - LZ0) * k / 40) for k in range(41)]
lathe("can_label", body, can_label_mat(), uv=True, v0=LZ0, v1=LZ1)
alu = alu_mat()
bottom = [(0.0, 0.011), (0.012, 0.009), (0.020, 0.004), (0.0235, 0.0005), (0.0255, 0.0), (0.0275, 0.0006),
          (0.0305, 0.003), (0.0322, 0.0055), (R, LZ0)]
top = [(R, LZ1), (0.0326, 0.1065), (0.0300, 0.1100), (0.0287, 0.1125), (0.0290, 0.1142), (0.0284, 0.1150),
       (0.0274, 0.1140), (0.0268, 0.1105), (0.0200, 0.1100), (0.0, 0.1098)]
lathe("can_bottom", bottom, alu); lathe("can_top", top, alu)

# ------------------------------------------------------------------ branch, leaves, backdrop
def leaf_spray(name, base, length, ang, pairs, y, seed, mat, scale=1.0, parent=None):
    """Tamarind leaf: a thin rachis with `pairs` pairs of oblong leaflets, cut from one sheet."""
    piv = bpy.data.objects.new(name, None); sc.collection.objects.link(piv)
    piv.location = (base[0], y, base[1])
    if parent: piv.parent = parent
    c, s = math.cos(ang), math.sin(ang)
    rach = strip(0, 0, length * c, length * s, 0.0026 * scale, seed)
    card(name + "_r", rach, mat, 0.0, 0.0012, piv)
    rr = random.Random(seed)
    for k in range(pairs):
        t = 0.12 + 0.86 * k / max(1, pairs - 1)
        px, pz = length * c * t, length * s * t
        for side in (-1, 1):
            la = ang + side * math.radians(62 + rr.uniform(-6, 6))
            ll = (0.0125 + rr.uniform(-0.001, 0.001)) * scale * (1.0 - 0.25 * t)
            lw = 0.0042 * scale
            cx_, cz_ = px + math.cos(la) * ll * 0.95, pz + math.sin(la) * ll * 0.95
            card(f"{name}_l{k}{side}", ellipse(cx_, cz_, ll, lw, n=22, seed=seed * 7 + k * 2 + side, rot=la),
                 mat, 0.0002 * side, 0.0010, piv)
    return piv

Y_LEAF = 0.062
branch_poly = strip(-0.40, PIVOT_Z + 0.050, 0.40, PIVOT_Z + 0.012, 0.034, 4)
card("branch", branch_poly, M["branch"], Y_LEAF + 0.004, 0.003)
sprays = []
spec = [((-0.26, PIVOT_Z + 0.04), 0.26, math.radians(-62), 13, Y_LEAF, 1.5),
        ((-0.10, PIVOT_Z + 0.03), 0.22, math.radians(-118), 12, Y_LEAF + 0.002, 1.4),
        ((0.12, PIVOT_Z + 0.025), 0.24, math.radians(-58), 13, Y_LEAF, 1.5),
        ((0.27, PIVOT_Z + 0.02), 0.26, math.radians(-112), 13, Y_LEAF + 0.002, 1.5),
        # foreground sprays in the bottom zone, closer to camera (front layer)
        ((-0.30, -0.47), 0.30, math.radians(52), 14, -0.085, 1.8),
        ((0.30, -0.45), 0.28, math.radians(122), 13, -0.083, 1.8),
        ((-0.30, -0.05), 0.20, math.radians(-150), 11, Y_LEAF, 1.4),
        ((0.30, 0.06), 0.20, math.radians(-30), 11, Y_LEAF, 1.4)]
for k, (b, L_, a, n_, y_, s_) in enumerate(spec):
    sprays.append((leaf_spray(f"spray{k}", b, L_, a, n_, y_, 200 + k, M["leaf"], s_), RNG.uniform(0, 6.28), k))

back = card("backdrop", [(-2, -2), (2, -2), (2, 2), (-2, 2)], M["rose"], 0.080, 0.002)

# chili-salt flakes: small cut-paper bits that fall past the can on the send-trigger line (9.3-12.7 s)
FLAKES = []
# ext crit r6: chili-salt read as pink confetti on the pink field -> dark dried-chili red and stark salt white
M["chiliflake"] = paper_mat("chiliflake", "#6A0E18", val=0.95, sat=1.1, scale=6.0, nstr=0.5)
M["salt"] = paper_mat("salt", "#F2EFE6", val=1.05, sat=0.6, scale=8.0, nstr=0.4, grain=0.12)
fr = random.Random(77)
for k in range(110):
    salt = k % 3 == 0
    mat = M["salt"] if salt else M["chiliflake"]
    if salt:     # salt: small blocky crystals
        sz = fr.uniform(0.0016, 0.0030); stretch = fr.uniform(0.9, 1.2); n = 4
    else:        # dried chili: longer torn flakes
        sz = fr.uniform(0.0030, 0.0065); stretch = fr.uniform(1.3, 2.6); n = fr.choice((5, 6, 7))
    pts = []
    for i in range(n):
        a_ = 2 * math.pi * i / n + fr.uniform(-0.3, 0.3) + (math.pi / 4 if salt else 0)
        rr = sz * fr.uniform(0.6, 1.0)
        pts.append((rr * math.cos(a_) * stretch, rr * math.sin(a_)))
    ob = card(f"flake{k}", pts, mat, 0.0, 0.0012 if salt else 0.0008)
    side_ = -1 if k % 2 else 1
    fx = BEND + side_ * fr.uniform(0.038, 0.075)     # ext crit r6: nothing falls across the wordmark
    FLAKES.append(dict(ob=ob, x=fx, y=fr.uniform(-0.075, -0.045), t0=EV["B"] - 0.6 + fr.uniform(0, 0.55 * (EV["C"] - EV["B"])),
                       v=fr.uniform(0.11, 0.17) * (1.25 if salt else 1.0), ph=fr.uniform(0, 6.28), w=fr.uniform(2, 5), spin=fr.uniform(-6, 6)))

# v5 burst (ext. crit r3: "the burst has no burst"): torn shell shards and pink/sugar fizz bits blow out of the seam
# on the hit, ballistic with spin, gone in ~1 s. Pure function of time like everything else.
SHARDS = []
sr = random.Random(313)
for k in range(62):
    fizz = k >= 40
    mat = (M["rose"] if k % 2 else M["sugar"]) if fizz else (M["shell"], M["shell_lt"], M["shell_dk"], M["torn"])[k % 4]
    sz = sr.uniform(0.003, 0.007) if fizz else sr.uniform(0.010, 0.028)
    n = sr.choice((5, 6, 7)); pts = []
    for i in range(n):
        a_ = 2 * math.pi * i / n + sr.uniform(-0.35, 0.35)
        pts.append((sz * sr.uniform(0.45, 1.0) * math.cos(a_) * sr.uniform(0.8, 1.6), sz * sr.uniform(0.45, 1.0) * math.sin(a_)))
    ob = card(f"shard{k}", torn(pts, -0.0004, 0.0006, 900 + k, 2) if not fizz else pts, mat, 0.0, 0.0012 if not fizz else 0.0008)
    side_ = -1 if k % 2 else 1
    z0 = sr.uniform(-0.19, 0.19)
    SHARDS.append(dict(ob=ob, x0=BEND * math.sin(math.pi * (z0 / H + 0.5)) + side_ * sr.uniform(0.036, 0.046), z0=z0,
                       y0=sr.uniform(-0.060, -0.045), vx=side_ * sr.uniform(0.30, 0.85) * (1.3 if fizz else 1.0),
                       vz=sr.uniform(-0.15, 0.45), vy=sr.uniform(-0.25, -0.05), dly=sr.uniform(0.0, 0.06),
                       rx=sr.uniform(-14, 14), ry=sr.uniform(-18, 18), life=sr.uniform(0.8, 1.2)))

# ------------------------------------------------------------------ light
def area(name, loc, size, energy, col, target=(0, 0, 0)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size; ld.color = col
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc); ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob
area("key", (-0.65, -0.85, 0.75), 0.14, 70, (1.0, 0.93, 0.84))
area("fill", (0.75, -0.9, 0.05), 1.2, 9, (0.90, 0.94, 1.0))
area("top", (0.15, -0.25, 0.75), 0.5, 7, (1.0, 0.97, 0.92), target=(0, 0.02, 0))
# v5 (ext. crit r5: "maroon can on brown pulp, no separation"): a narrow warm rim from behind-left, aimed past the
# can toward the lens side so it lights the can's edge, not the pulp
RIM = area("rim", (-0.16, 0.025, 0.06), 0.04, float(arg("--rim", "6")), (1.0, 0.90, 0.80), target=(0.03, -0.05, 0.0))
# light linking: the rim lights the can only (the backdrop and pulp must not get a hotspot)
CAN_COLL = bpy.data.collections.new("can_only"); sc.collection.children.link(CAN_COLL)
for ob_ in [o for o in bpy.data.objects if o.name.startswith("can_")]:
    CAN_COLL.objects.link(ob_)
RIM.light_linking.receiver_collection = CAN_COLL
RIM.light_linking.blocker_collection = CAN_COLL
# v5 (ext. crit r3: "pitch-black can underside, no pink bounce"): a low rose bounce card under the set
area("bounce", (0.05, -0.45, -0.40), 0.5, float(arg("--bounce", "5")), (1.0, 0.62, 0.66), target=(0.02, 0, -0.02))

# ------------------------------------------------------------------ camera
cd = bpy.data.cameras.new("cam"); cd.lens = 85; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36
cd.clip_start = 0.05; cd.clip_end = 10
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_euler = (math.radians(90), 0, 0)
VFOV_K = 2 * math.tan(math.atan(18 / 85))  # visible height = K * distance
WIDE_H, CLOSE_H = 0.80, 0.30
def cam_pose(vis_h, centre_px, subject_z):
    d = vis_h / VFOV_K
    z = subject_z - (960 - centre_px) / 1920 * vis_h
    return d, z
WIDE = cam_pose(WIDE_H, 1000, 0.0)
CLOSE = cam_pose(CLOSE_H, 890, 0.0)
# v2 payoff framings, cut behind paper wipes on the beat: TIGHT (can 58% -> 61% of frame height, 8.0-11.5 s)
# and END (can low and big under the end-card slips, 11.5-13.0 s)
TIGHT_H0, TIGHT_H1, TIGHT_PX = 0.215, 0.205, 1060   # v5: can top clears the 2-row slip, bottom lifted out of the caption zone
END_H0, END_H1, END_PX = 0.270, 0.262, 1115   # r3: can above the IG caption zone, type in the upper third
TIGHT2_H0, TIGHT2_H1, TIGHT2_PX = 0.235, 0.225, 1100   # v5: the send-trigger shot after wipe B, a touch wider

# ------------------------------------------------------------------ paper wipes (foreground, ride with the camera)
WIPE_D = 0.12                     # distance in front of the lens
def wipe_set(name, cols, seed):
    """one wipe = a big torn sheet + two thinner torn strips running ahead of it; built in frame-width units
    (leading edge at x=0, sheet to -x) and scaled to the frame each frame"""
    obs = []
    r = random.Random(seed)
    for k, (col, x0, x1, dy) in enumerate(((cols[0], -2.4, 0.0, 0.0), (cols[1], 0.05, 0.20, -0.0012), (cols[2], 0.27, 0.33, -0.0024))):
        n = 40
        left = [(x0 + 0.03 * r.uniform(-1, 1) + 0.02 * math.sin(i * 0.7 + seed), 1.15 - 2.3 * i / (n - 1)) for i in range(n)]
        right = [(x1 + 0.03 * r.uniform(-1, 1) + 0.025 * math.sin(i * 0.45 + seed * 2), -1.15 + 2.3 * i / (n - 1)) for i in range(n)]
        ob = card(f"{name}{k}", left + right, M[col], 0.0, 0.0005)
        obs.append((ob, dy))
    return obs
# v5 after ext crit r5 ("keep wipes to 1-2 motivated cuts"): the push-in replaces wipe A and the pod closing on
# camera replaces the seam wipe; two wipes remain, on bars
WIPES = [dict(tc=EV["B"], dirn=-1, tilt=-4.0, obs=wipe_set("wipeB", ("chili", "sugar", "maroon"), 4)),
         dict(tc=EV["C"], dirn=1, tilt=-5.0, obs=wipe_set("wipeC", ("pulp", "sugar", "chili"), 5))]
WIPE_LEN = 0.48
# a small softbox that rides with the camera and only switches on while a wipe crosses, so the wipe paper is lit
# the same in every framing (the set lights sit behind the lens in the wide shot)
wl_ = bpy.data.lights.new("wipelight", "AREA"); wl_.size = 0.06; wl_.color = (1.0, 0.95, 0.88)
WIPE_LIGHT = bpy.data.objects.new("wipelight", wl_); sc.collection.objects.link(WIPE_LIGHT)
WIPE_LIGHT_E = float(arg("--wipe-e", "0.35"))

# ------------------------------------------------------------------ animation as a function of t
T_END = EV["end"]
BEAT = EV["beat"]; TB = EV["burst"]; BAR = 4 * BEAT
NB = max(1, int(round(TB / BEAT)))           # beats in the hook
CRACK = 30.0                                 # degrees the halves crack on the last beat before the hit
def tugs(t):
    """the pod strains on every beat of the hook, harder each beat; the first one is already mid-rise on frame 0"""
    v = 0.0
    for k in range(NB - 1):
        v += pulse(t, k * BEAT - 0.08, 0.10, 0.32) * (0.55 + 0.45 * k / max(1, NB - 2))
    return v
def state(t):
    s = {}
    # pod swing (pendulum, one bar period) through the hook, gone after the hit, back for the loop; same phase at
    # t=0 and t=T_END so the seam is continuous in position and speed
    A, T = math.radians(6.0), BAR
    env_in = 1.0 if t < TB else math.exp(-(t - TB) / 0.25)
    env_out = smooth((t - (T_END - 1.2)) / 1.2)
    phase = 0.6
    s["swing"] = A * (env_in * math.sin(2 * math.pi * t / T + phase) + env_out * math.sin(2 * math.pi * (t - T_END) / T + phase))
    # ext crit r5: "the pod barely shifts". A stepped 12 fps tremble (stop-motion cadence) that grows toward the hit
    q = math.floor(t * 12)
    trem = (0.35 + 0.65 * clamp01(t / TB) ** 2) if t < TB else (0.35 * smooth((t - (T_END - 0.5)) / 0.5))
    s["trem"] = math.radians(1.6) * trem * random.Random(4000 + q).uniform(-1, 1)
    tugk = tugs(t) + tugs(t - T_END)
    s["bulge"] = 0.06 * min(1.0, tugk) + (0.05 * clamp01((t - (TB - BEAT)) / BEAT) if TB - BEAT <= t < TB else 0.0)
    tug = 16 * tugk
    t_cr = TB - BEAT                         # last beat of the hook: the crack opens, strings stretch
    if t_cr <= t < TB - 0.10:
        crack = CRACK * ease_out_cubic((t - t_cr) / (BEAT * 0.8))
    elif TB - 0.10 <= t < TB:                # anticipation: the halves squeeze back in for 3 frames before the hit
        crack = CRACK * (1 - 0.55 * smooth((t - (TB - 0.10)) / 0.10))
    else:
        crack = 0.0
    door = tug + crack
    slide = 0.009 * tugk + 0.012 * crack / CRACK
    if t >= TB:
        d0 = CRACK * 0.45
        u = ease_out_expo((t - TB) / 0.55)
        door = d0 + (34 - d0) * u; slide = 0.006 + (0.36 - 0.006) * u
        t_home0, t_home1 = EV["D"], T_END - 0.10
        if t >= t_home0:    # halves come home behind the seam wipe, meet just before frame 0's first tug
            v = ease_inout_quart((t - t_home0) / (t_home1 - t_home0))
            door = 34 * (1 - v); slide = 0.36 * (1 - v)
    s["door"], s["slide"] = math.radians(door), slide
    # can: pops out of the seed bed on the hit already facing camera (front mark), overshoot, then a slow sway
    if t < TB:
        spin, pop = 0.0, 0.0
    else:
        u = (t - TB) / 0.5
        spin = -1.1 * (1 - ease_out_back(u, 1.2)) + 0.07 * math.sin(2 * math.pi * (t - TB) / (4 * BAR)) * smooth((t - TB - 0.5) / 1.0)
        pop = 0.55 + 0.45 * ease_out_back((t - TB) / 0.35, 2.0)
    s["spin"], s["pop"] = spin, pop
    # camera (ext crit r5: "9 s of the same static can shot", "the loop hides behind a wipe"): wide hook; a fast
    # push from the hit to the hero can in 0.8 s; hero hold with a slow push to wipe B; chili-salt shot rolled 6 deg
    # under falling chili and salt to wipe C; end framing; from D a whip pull-back to wide while the halves shut
    s["cam_x"] = 0.0; s["roll"] = 0.0
    T_PUSH = 0.8; T_PULL = 0.55
    if t < TB:
        d, z = WIDE
    elif t < TB + T_PUSH:
        k = ease_inout_quart((t - TB) / T_PUSH)
        dh, zh = cam_pose(TIGHT_H0, TIGHT_PX, 0.0)
        d = WIDE[0] + (dh - WIDE[0]) * k; z = WIDE[1] + (zh - WIDE[1]) * k; s["cam_x"] = BEND * k
    elif t < EV["B"]:
        u = smooth((t - TB - T_PUSH) / (EV["B"] - TB - T_PUSH))
        d, z = cam_pose(TIGHT_H0 + (TIGHT_H1 - TIGHT_H0) * u, TIGHT_PX, 0.0); s["cam_x"] = BEND
    elif t < EV["C"]:
        u = smooth((t - EV["B"]) / (EV["C"] - EV["B"]))
        d, z = cam_pose(TIGHT2_H0 + (TIGHT2_H1 - TIGHT2_H0) * u, TIGHT2_PX, 0.0); s["cam_x"] = BEND
        s["roll"] = math.radians(6.0 - 1.5 * u)
    elif t < EV["D"]:
        u = smooth((t - EV["C"]) / (EV["D"] - EV["C"]))
        d, z = cam_pose(END_H0 + (END_H1 - END_H0) * u, END_PX, 0.0); s["cam_x"] = BEND
    else:
        k = ease_inout_quart((t - EV["D"]) / T_PULL)
        de, ze = cam_pose(END_H1, END_PX, 0.0)
        d = de + (WIDE[0] - de) * k; z = ze + (WIDE[1] - ze) * k; s["cam_x"] = BEND * (1 - k)
    # impact: a 4-frame camera kick on the hit
    if TB <= t < TB + 0.3:
        k = math.exp(-(t - TB) / 0.07)
        z += 0.006 * k * math.cos(2 * math.pi * (t - TB) / 0.12); d -= 0.010 * k
    s["cam_d"], s["cam_z"] = d, z
    return s

def apply(t):
    s = state(t)
    swing.rotation_euler = (0, s["swing"] + s["trem"], 0)
    podroot.scale = (1 + s["bulge"], 1, 1 - 0.3 * s["bulge"])
    tilt = s["slide"] / 0.36 * math.radians(28)
    hingeL.rotation_euler = (0, -tilt, s["door"]); hingeL.location.x = -W / 2 - s["slide"]
    hingeR.rotation_euler = (0, tilt, -s["door"]); hingeR.location.x = W / 2 + s["slide"]
    canroot.rotation_euler = (0, 0, s["spin"])
    # the can is not in the pod until the hit (the crack shows pulp), then pops in
    pp = s["pop"] if t >= TB else 0.001
    if t >= EV["D"] and s["door"] < math.radians(6):   # pod shut again: the seed is back inside, frame 0 has no can
        pp = 0.001
    canroot.scale = (pp, pp, pp)
    cam.location = (s["cam_x"], -s["cam_d"], s["cam_z"])
    cam.rotation_euler = (math.radians(90), s["roll"], 0)
    vis_h = VFOV_K * WIPE_D; fw = vis_h * RW / RH
    WIPE_LIGHT.location = cam.location + Vector((-0.05, 0.03, 0.06))
    tgt = cam.location + Vector((0, WIPE_D, 0))
    WIPE_LIGHT.rotation_euler = (tgt - WIPE_LIGHT.location).to_track_quat("-Z", "Y").to_euler()
    active = any(abs(t - wp["tc"]) < WIPE_LEN / 2 for wp in WIPES)
    wl_.energy = WIPE_LIGHT_E if active else 0.0
    for wp in WIPES:
        u = (t - (wp["tc"] - WIPE_LEN / 2)) / WIPE_LEN
        for ob, dy in wp["obs"]:
            if u <= 0 or u >= 1:
                ob.location = (0, 5, 0); continue
            lead = -0.9 + 3.9 * smooth(u)       # frame = [-0.5, 0.5]; fully covered while lead is in [0.5, 1.9]
            ob.scale = (fw * wp["dirn"], 1, fw)
            ob.rotation_euler = (0, math.radians(wp["tilt"]) + s["roll"], 0)
            ob.location = (cam.location.x + wp["dirn"] * lead * fw, cam.location.y + WIPE_D + dy, cam.location.z)
    # sticky strings between the seam edges while the halves pull apart (tugs, the setback, the first frames of the burst)
    bpy.context.view_layer.update()
    opening = (s["door"] > math.radians(0.6)) and t < TB + 0.35
    for k, st in enumerate(STRINGS):
        if not opening:
            st["ob"].location = (0, 5, 0); st["ob"].hide_render = True; continue
        st["ob"].hide_render = False; st["ob"].location = (0, 0, 0)
        A = hingeL.matrix_world @ Vector((st["xs"] + W / 2 - 0.0012, 0.0011, st["zL"]))
        B = hingeR.matrix_world @ Vector((st["xs"] - W / 2 + 0.0012, 0.0011, st["zR"]))
        L_ = (B - A).length
        if L_ > st["snap"]:              # each string lets go at its own length during the burst
            st["ob"].location = (0, 5, 0); st["ob"].hide_render = True; continue
        stretch = clamp01(L_ / 0.04)
        for j, pt in enumerate(st["sp"].points):
            u = j / 11
            P = A.lerp(B, u)
            P.z -= st["sag"] * L_ * 4 * u * (1 - u) * (0.6 + 0.4 * stretch)
            P.y += 0.004 * math.sin(math.pi * u)
            pt.co = (P.x, P.y, P.z, 1)
            # thick blobs at the walls, necking thin in the middle as it stretches
            pt.radius = st["th"] * (1.0 - (0.55 * stretch + 0.1) * math.sin(math.pi * u) ** 0.8)
    for fl in FLAKES:
        dt = t - fl["t0"]
        top = 0.20
        if dt < 0 or t >= EV["C"] or t < EV["B"]:
            fl["ob"].location = (0, 5, 0); continue   # parked out of view
        z = top - fl["v"] * dt - 0.02 * dt * dt
        fl["ob"].location = (fl["x"] + 0.008 * math.sin(fl["w"] * dt + fl["ph"]), fl["y"], z)
        fl["ob"].rotation_euler = (fl["spin"] * dt * 0.3, fl["spin"] * dt, 0)
    for sh in SHARDS:
        dt = t - TB - sh["dly"]
        if dt < 0 or dt > sh["life"]:
            sh["ob"].location = (0, 5, 0); continue
        drag = (1 - math.exp(-2.2 * dt)) / 2.2          # air drag on paper: fast out, then float
        sh["ob"].location = (sh["x0"] + sh["vx"] * drag, sh["y0"] + sh["vy"] * drag, sh["z0"] + sh["vz"] * drag - 0.35 * dt * dt)
        sh["ob"].rotation_euler = (sh["rx"] * drag, sh["ry"] * drag, 0.5 * sh["rx"] * drag)
    for ob, ph, k in sprays:
        per = T_END / (3 + k % 2)
        ob.rotation_euler = (0, math.radians(1.8 + 0.4 * k % 3) * math.sin(2 * math.pi * t / per + ph), 0)

frames = ONLY or list(range(F0, F1 + 1, STEP))
t_start = time.time(); done = 0
for f in frames:
    path = os.path.join(OUT, f"f{f:04d}.png")
    if os.path.exists(path):
        continue
    apply(f / FPS)
    sc.frame_set(f)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    done += 1
    if done % 10 == 1:
        el = time.time() - t_start
        print(f"[sour-soi] frame {f} done={done} avg={el / done:.2f}s", flush=True)
print(f"[sour-soi] rendered {done} frames in {time.time() - t_start:.1f}s", flush=True)
