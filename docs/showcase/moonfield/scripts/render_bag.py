"""MOONSLOPE pouch: procedural 250 g stand-up pouch with the real print files mapped, lit as a night product shot.

blender -b --factory-startup -P make/scripts/render_bag.py -- --out out/bag_render.png [--clay] [--samples 256]
        [--res 1600x2000] [--preview]

Mesh: front and back faces from a parametric doypack (140 x 230 mm, 8 mm side seals, flat top seal and zipper
zone, belly bulge from the beans, oval gusset bottom with lifted round-bottom corners). UVs map the trim area of
the CMYK soft proofs (make/blender/{front,back}_tex.png = what the press file will print, through the same ICC),
so the render shows printed colour, not screen colour. Bump: heat-seal ridges, zipper track, valve ring.
Light: moonlit key (cool, large, high left), low warm fill, cool rim; Poly Haven HDRI 'rogland_moonlit_night'
(CC0) at low strength for reflections. Ground: Poly Haven 'dark_rock_02' (CC0) textures on a slab.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
HERE = os.path.dirname(os.path.abspath(__file__))
MAKE = os.path.abspath(os.path.join(HERE, ".."))
BL = os.path.join(MAKE, "blender")
ASSETS = os.path.join(MAKE, "assets")
OUT = arg("--out", os.path.join(MAKE, "..", "out", "bag_render.png"))
CLAY = "--clay" in argv
SAMPLES = int(arg("--samples", "256"))
RX, RY = map(int, arg("--res", "1600x2000").split("x"))
PREVIEW = "--preview" in argv

W, H = 0.140, 0.230          # m (trim)
SEAL = 0.008
TOP_FLAT = 0.205             # above this the bag is flat (zipper + top seal)
GUSSET = 0.036               # half-depth at the bottom
BULGE = 0.008
LIFT = 0.010                 # round-bottom corner lift
BW, BH, BB = 0.146, 0.236, 0.003   # art bleed box

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def S(u):  # cross-section shape across the width (0 in the side seals)
    xm = u * W
    t = (xm - SEAL) / (W - 2 * SEAL)
    if t <= 0 or t >= 1:
        return 0.0
    return math.sin(math.pi * t) ** 0.55


def D(z):  # depth at height z
    if z >= TOP_FLAT:
        return 0.0
    k = z / TOP_FLAT
    return GUSSET * (1 - smooth(k * 1.05)) ** 1.25 + BULGE * math.sin(math.pi * k) ** 1.3


def zb(u):  # bottom edge height: corners lifted by the round-bottom seal
    return LIFT * (1 - S(u)) ** 2.2


NU, NV = 120, 200
bm = bmesh.new()
uv_layer = bm.loops.layers.uv.new("UVMap")
FILM = 0.00025
grid = {"front": [], "back": []}
shared = {}
for side, sgn in (("front", -1), ("back", 1)):
    for i in range(NV + 1):
        v = i / NV
        row = []
        for j in range(NU + 1):
            u = j / NU
            z0 = zb(u)
            z = z0 * (1 - v) + v * H
            key = None
            if j in (0, NU) or i == NV:
                key = (i, j)
            if key and key in shared:
                row.append(shared[key]); continue
            x = (u - 0.5) * W
            y = sgn * (D(z) * S(u) + (FILM if 0 < j < NU and i < NV else 0))
            vert = bm.verts.new((x, y, z))
            if key:
                shared[key] = vert
            row.append(vert)
        grid[side].append(row)

def add_faces(side, mat_index):
    g = grid[side]
    for i in range(NV):
        for j in range(NU):
            q = [g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]]
            if side == "back":
                q = q[::-1]
            try:
                f = bm.faces.new(q)
            except ValueError:
                continue
            f.material_index = mat_index
            f.smooth = True
            for loop in f.loops:
                # recover (i, j) from the vertex position on this side's grid
                pass
add_faces("front", 0)
add_faces("back", 1)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update()
# UVs from the parametric grid
idx = {}
for side in ("front", "back"):
    for i, row in enumerate(grid[side]):
        for j, vert in enumerate(row):
            idx.setdefault(side, {})[vert.index] = (i, j)
for f in bm.faces:
    side = "front" if f.material_index == 0 else "back"
    for loop in f.loops:
        i, j = idx[side].get(loop.vert.index, (None, None))
        if i is None:
            continue
        u, v = j / NU, i / NV
        uu = u if side == "front" else 1 - u
        loop[uv_layer].uv = ((BB + uu * W) / BW, 1 - (BB + (1 - v) * H) / BH)
# bottom cap: bridge the front and back bottom rows
fb = grid["front"][0]; bb_ = grid["back"][0]
for j in range(NU):
    q = [fb[j], bb_[j], bb_[j + 1], fb[j + 1]]
    try:
        f = bm.faces.new(q); f.material_index = 2; f.smooth = True
    except ValueError:
        pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new("pouch")
bm.to_mesh(me); bm.free()
bag = bpy.data.objects.new("pouch", me)
sc.collection.objects.link(bag)
# film wrinkles: very low-amplitude displacement
tex = bpy.data.textures.new("wrinkle", type="CLOUDS"); tex.noise_scale = 0.035; tex.noise_depth = 2
dm = bag.modifiers.new("wrinkle", "DISPLACE"); dm.texture = tex; dm.strength = 0.0011; dm.mid_level = 0.5
ws = bag.modifiers.new("smooth", "SUBSURF"); ws.levels = 1; ws.render_levels = 1


# ---------------- materials
def img(path, colour=True):
    im = bpy.data.images.load(path)
    if not colour:
        im.colorspace_settings.name = "Non-Color"
    return im


def film_mat(name, face):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    bsdf = n["Principled BSDF"]
    if CLAY:
        bsdf.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1); bsdf.inputs["Roughness"].default_value = 0.5
        return m
    uv = n.new("ShaderNodeTexCoord")
    t = n.new("ShaderNodeTexImage"); t.image = img(os.path.join(BL, f"{face}_tex.png")); t.interpolation = "Cubic"
    r = n.new("ShaderNodeTexImage"); r.image = img(os.path.join(BL, f"{face}_rough.png"), False)
    b = n.new("ShaderNodeTexImage"); b.image = img(os.path.join(BL, f"{face}_bump.png"), False); b.interpolation = "Cubic"
    for x in (t, r, b):
        l.new(uv.outputs["UV"], x.inputs["Vector"])
    noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 140; noise.inputs["Detail"].default_value = 6
    l.new(uv.outputs["Object"], noise.inputs["Vector"])
    mix = n.new("ShaderNodeMath"); mix.operation = "MULTIPLY_ADD"
    l.new(noise.outputs["Fac"], mix.inputs[0]); mix.inputs[1].default_value = float(arg("--rnoise", "0.05"))
    l.new(r.outputs["Color"], mix.inputs[2])
    l.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    radd = n.new("ShaderNodeMath"); radd.operation = "ADD"; radd.inputs[1].default_value = float(arg("--radd", "0.12"))
    l.new(mix.outputs["Value"], radd.inputs[0])
    l.new(radd.outputs["Value"], bsdf.inputs["Roughness"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = 0.0007
    l.new(b.outputs["Color"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # round 3: the round-2 film had sheen 0.15 + specular 0.42 on a noise-broken 0.5 roughness, so the big moon
    # key reflected as a patchy pale smear over the upper left (it read as smoke). Soft-touch matte film: no
    # sheen (that lobe is for cloth), lower specular, rougher and smoother-varying, so the key becomes one broad
    # dim falloff instead of a cloud.
    bsdf.inputs["Specular IOR Level"].default_value = float(arg("--spec", "0.30"))
    try:
        bsdf.inputs["Sheen Weight"].default_value = float(arg("--sheen", "0.0"))
    except KeyError:
        pass
    return m


def plain(name, rgb, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


night = tuple(srgb2lin(c / 255) for c in (0x1D, 0x24, 0x15))
bag.data.materials.append(film_mat("film_front", "front"))
bag.data.materials.append(film_mat("film_back", "back"))
bag.data.materials.append(plain("gusset", night if not CLAY else (0.42,) * 3, 0.45))
# round 3: -12 deg turned the left edge so far away that the title block's first letters wrapped out of view
# (the Thai name read as "อยเดือน" and crowded the M); -7 keeps the turn but shows the whole left column
bag.rotation_euler = (0, 0, math.radians(float(arg("--rotz", "-7"))))
bag.location = (-0.025, 0.0, 0.0)

# ---------------- ground slab (Poly Haven dark_rock_02, CC0)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.02, 0.10, -0.02))
slab = bpy.context.active_object; slab.scale = (0.9, 0.7, 0.04)
bpy.ops.object.transform_apply(scale=True)
bv = slab.modifiers.new("bevel", "BEVEL"); bv.width = 0.004; bv.segments = 3
rock = bpy.data.materials.new("rock"); rock.use_nodes = True
nt = rock.node_tree; n = nt.nodes; l = nt.links; bs = n["Principled BSDF"]
if CLAY:
    bs.inputs["Base Color"].default_value = (0.3, 0.3, 0.3, 1)
else:
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2, 2.2, 2.2)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    TD = os.path.join(ASSETS, "dark_rock_02", "textures")
    def ti(f, col=True):
        t = n.new("ShaderNodeTexImage"); t.image = img(os.path.join(TD, f), col); t.projection = "BOX"; t.projection_blend = 0.3
        l.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    d = ti("dark_rock_02_diff_2k.jpg"); arm = ti("dark_rock_02_arm_2k.jpg", False); nor = ti("dark_rock_02_nor_gl_2k.jpg", False)
    # pull the rock toward the brand's night green and darken (art direction: basalt at night, not grey stone)
    hsv = n.new("ShaderNodeHueSaturation"); hsv.inputs["Value"].default_value = 0.2; hsv.inputs["Saturation"].default_value = 0.8
    tint = n.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 0.85
    def sock(coll, name):  # Mix node has float/vector/colour sockets with the same name: pick the colour one
        return [x for x in coll if x.name == name and x.type == "RGBA"][0]
    sock(tint.inputs, "B").default_value = (0.55, 0.75, 0.45, 1)
    l.new(d.outputs["Color"], hsv.inputs["Color"]); l.new(hsv.outputs["Color"], sock(tint.inputs, "A"))
    l.new(sock(tint.outputs, "Result"), bs.inputs["Base Color"])
    sep = n.new("ShaderNodeSeparateColor"); l.new(arm.outputs["Color"], sep.inputs["Color"])
    rr = n.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.78; rr.inputs["To Max"].default_value = 1.0
    l.new(sep.outputs["Green"], rr.inputs["Value"]); l.new(rr.outputs["Result"], bs.inputs["Roughness"])
    bs.inputs["Specular IOR Level"].default_value = 0.12
    nm = n.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.8
    l.new(nor.outputs["Color"], nm.inputs["Color"]); l.new(nm.outputs["Normal"], bs.inputs["Normal"])
slab.data.materials.append(rock)


# ---------------- props: ripe coffee cherries (the red disc on the bag is one), procedural
import random
random.seed(11)
cm = bpy.data.materials.new("cherry"); cm.use_nodes = True
cb = cm.node_tree.nodes["Principled BSDF"]
cb.inputs["Base Color"].default_value = (0.20, 0.018, 0.024, 1) if not CLAY else (0.42, 0.42, 0.42, 1)
cb.inputs["Roughness"].default_value = 0.42
cb.inputs["Subsurface Weight"].default_value = 0.25
cb.inputs["Subsurface Radius"].default_value = (0.004, 0.001, 0.001)
cb.inputs["Coat Weight"].default_value = 0.15
cb.inputs["Coat Roughness"].default_value = 0.2
nav = bpy.data.materials.new("navel"); nav.use_nodes = True
nav.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.03, 0.02, 0.012, 1)
nav.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
spots = [(0.088, -0.050), (0.101, -0.058), (0.094, -0.040), (0.113, -0.046), (0.128, -0.071), (0.079, -0.066), (0.106, -0.030)]
for k, (x, y) in enumerate(spots):
    r = random.uniform(0.0070, 0.0084)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(x, y, r * 0.86))
    c = bpy.context.active_object
    c.scale = (random.uniform(1.04, 1.12), random.uniform(0.9, 0.97), 0.86)
    c.rotation_euler = (random.uniform(-0.5, 0.5), random.uniform(-0.4, 0.4), random.uniform(0, 6.28))
    bpy.ops.object.shade_smooth()
    c.data.materials.append(cm)
    # navel: tiny dark disc at the blossom end
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r * 0.15, depth=r * 0.06, location=(0, 0, 0))
    nv = bpy.context.active_object; nv.parent = c; nv.location = (r * 0.985, 0, 0); nv.rotation_euler = (0, math.pi / 2, 0)
    nv.data.materials.append(nav)

# ---------------- world: HDRI for light + reflections, flat night green for camera rays
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
for x in list(wn):
    if x.type != "OUTPUT_WORLD":
        wn.remove(x)
out = [x for x in wn if x.type == "OUTPUT_WORLD"][0]
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(ASSETS, "rogland_moonlit_night", "rogland_moonlit_night_2k.hdr"))
tc = wn.new("ShaderNodeTexCoord"); mp = wn.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(140))
wl.new(tc.outputs["Generated"], mp.inputs["Vector"]); wl.new(mp.outputs["Vector"], env.inputs["Vector"])
bg_light = wn.new("ShaderNodeBackground"); bg_light.inputs["Strength"].default_value = 0.2
wl.new(env.outputs["Color"], bg_light.inputs["Color"])
bg_cam = wn.new("ShaderNodeBackground")
bg_cam.inputs["Color"].default_value = tuple(srgb2lin(c / 255) for c in (0x16, 0x1F, 0x10)) + (1,)
lp = wn.new("ShaderNodeLightPath"); mx = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
wl.new(bg_light.outputs["Background"], mx.inputs[1]); wl.new(bg_cam.outputs["Background"], mx.inputs[2])
wl.new(mx.outputs["Shader"], out.inputs["Surface"])


# ---------------- lights
def area(name, loc, target, size, power, rgb, shape="DISK", spread=None):
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = shape; ld.size = size; ld.energy = power; ld.color = rgb
    if spread:
        ld.spread = math.radians(spread)   # grid on the softbox: light falls off across the slab
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o

T = (0, 0, 0.11)
area("key_moon", (-0.70, -0.25, 0.55), T, 0.6, 7, (0.80, 0.88, 1.0), spread=38)
area("fill_warm", (0.60, -0.50, 0.10), T, 0.7, 2.5, (1.0, 0.82, 0.66))
area("rim", (0.30, 0.55, 0.40), (0, 0, 0.14), 0.35, 22, (0.86, 0.93, 1.0))
area("kick", (-0.40, 0.45, 0.20), (0, 0, 0.08), 0.3, 6, (0.80, 0.95, 0.70))

# ---------------- camera
cd = bpy.data.cameras.new("cam"); cd.lens = 85; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.16, -0.80, 0.215)
d = Vector((0.0, 0.0, 0.118)) - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cd.dof.use_dof = True; cd.dof.focus_object = bag; cd.dof.aperture_fstop = float(arg("--fstop", "22"))

# ---------------- render
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"; pr.get_devices()
    for dv in pr.devices:
        dv.use = True
    sc.cycles.device = "GPU"
except Exception as e:
    print("GPU setup:", e)
sc.cycles.samples = 64 if PREVIEW else SAMPLES
sc.cycles.use_denoising = True
sc.cycles.filter_width = float(arg("--filter", "0.75"))   # sharper pixel filter; output is downsampled 2x anyway
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x, sc.render.resolution_y = (RX // 2, RY // 2) if PREVIEW else (RX, RY)
sc.render.resolution_percentage = 100
# Khronos PBR Neutral: built for product colour fidelity (AgX desaturated the lime band toward pale yellow)
VT = arg("--view", "Khronos PBR Neutral")
sc.view_settings.view_transform = VT
if VT == "AgX":
    sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.abspath(OUT)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
bpy.ops.render.render(write_still=True)
print("RENDERED", os.path.abspath(OUT), "tris~", len(bag.data.polygons) * 2, "blender", bpy.app.version_string)
