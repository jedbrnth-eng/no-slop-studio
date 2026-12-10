"""SAOFON SF-1 rain post: procedural exploded view, axonometric, Freestyle line art.

blender -b --factory-startup -P station.py -- --out ../out/render [--clay] [--res 1600]

Builds the kit from primitives at real size (metres), explodes it along each part's mounting axis,
renders an orthographic axonometric view with ink outlines on a transparent background and writes
anchors.json: the 2D pixel position of every numbered part, so the page can draw its callouts in HTML.
"""
import bpy, bmesh, math, json, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else "render"
CLAY = "--clay" in argv
ASSEMBLED = "--assembled" in argv
RES = int(argv[argv.index("--res") + 1]) if "--res" in argv else 1600
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def hexrgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c] + [1]

MATS = {}
def mat(name, hexc, rough=0.6, metal=0.0):
    if CLAY:
        hexc, rough, metal = "#b9bcbb", 0.7, 0.0
    key = (name,)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(hexc)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    MATS[key] = m
    return m

PVC = mat("pvc_blue", "#2f8f9c", 0.35)        # Thai class 8.5 PVC pipe (ref 66)
PVC_D = mat("pvc_fitting", "#227c8a", 0.4)    # fittings, a step darker (ref 66)
WHITE = mat("uv_white", "#e9ecea", 0.55)      # saucers, gauge body
GALV = mat("galv", "#a9adab", 0.35, 0.7)      # galvanised clamps, bolts (ref 76)
BOX = mat("enclosure", "#cfd3d1", 0.5)        # IP65 junction box
CELL = mat("solar", "#18262b", 0.25)          # solar cell
CONC = mat("concrete", "#8f918c", 0.9)        # footing
BLACK = mat("black", "#20292b", 0.5)          # sensor plastics
PCB = mat("pcb", "#1f4d3a", 0.5)

ROOT = bpy.data.objects.new("station", None); sc.collection.objects.link(ROOT)
PARTS = {}  # id -> list of objects

def add(obj, part, m):
    obj.data.materials.append(m)
    obj.parent = ROOT
    PARTS.setdefault(part, []).append(obj)
    for p in obj.data.polygons: p.use_smooth = False
    return obj

def cyl(part, m, r, h, loc, rot=(0, 0, 0), verts=40, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=loc, rotation=rot)
    return add(bpy.context.active_object, part, m)

def box(part, m, size, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return add(o, part, m)

def sphere_cup(part, m, r, loc, rot):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=loc, rotation=rot)
    o = bpy.context.active_object
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.0001], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    sol = o.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.003
    return add(o, part, m)

# ---- explode offsets (metres) per part, along its mount axis
E = {
    "footing": Vector((0, 0, -0.30)),
    "mast_low": Vector((0, 0, -0.10)),
    "coupler": Vector((0, 0, 0.05)),
    "mast_up": Vector((0, 0, 0.22)),
    "box": Vector((0.36, 0, 0.18)),
    "shield": Vector((-0.40, 0, 0.30)),
    "gauge": Vector((0.30, 0, 0.62)),
    "arm": Vector((0, 0, 0.42)),
    "anemo": Vector((0, 0, 0.72)),
    "vane": Vector((0, 0, 0.66)),
    "solar": Vector((0, -0.10, 0.92)),
    "probe": Vector((0.42, 0, -0.30)),
}

# 1 footing: concrete cast in a 20 L bucket, 300 mm across
cyl("footing", CONC, 0.15, 0.26, (0, 0, -0.13), r2=0.13)
# 2 mast: 2 in (60 mm OD) pipe in two lengths + coupler
cyl("mast_low", PVC, 0.030, 1.00, (0, 0, 0.30))
cyl("coupler", PVC_D, 0.036, 0.12, (0, 0, 0.82))
cyl("mast_up", PVC, 0.030, 0.90, (0, 0, 1.30))
cyl("mast_up", PVC_D, 0.036, 0.06, (0, 0, 1.77))  # top cap / tee
# 3 electronics box on a galvanised clamp, side of the low mast
box("box", BOX, (0.16, 0.09, 0.20), (0.13, 0, 0.55))
box("box", BOX, (0.165, 0.095, 0.025), (0.13, 0, 0.665))       # lid lip
cyl("box", BLACK, 0.008, 0.02, (0.10, 0, 0.44))                   # cable gland
cyl("box", BLACK, 0.008, 0.02, (0.16, 0, 0.44))
box("box", GALV, (0.05, 0.075, 0.02), (0.055, 0, 0.60))          # clamp
box("box", GALV, (0.05, 0.075, 0.02), (0.055, 0, 0.50))
# 4 radiation shield: seven plant-pot saucers on threaded rod, side arm
for i in range(7):
    z = 0.95 + i * 0.032
    cyl("shield", WHITE, 0.085, 0.022, (-0.17, 0, z), r2=0.07)
cyl("shield", WHITE, 0.09, 0.012, (-0.17, 0, 0.95 + 7 * 0.032), r2=0.088)  # roof saucer
cyl("shield", GALV, 0.004, 0.30, (-0.17, 0, 1.06))                      # rod
box("shield", GALV, (0.14, 0.03, 0.012), (-0.085, 0, 1.02))             # bracket
# 5 tipping-bucket gauge, 160 mm funnel, on its own bracket
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.08, depth=0.20, location=(0.20, 0, 1.36), end_fill_type="NOTHING")
g = bpy.context.active_object; g.modifiers.new("t", "SOLIDIFY").thickness = 0.004
add(g, "gauge", WHITE)                                                     # open-topped body
cyl("gauge", WHITE, 0.079, 0.012, (0.20, 0, 1.30))                         # floor plate
cyl("gauge", PVC_D, 0.078, 0.07, (0.20, 0, 1.415), r2=0.012)              # funnel, sunk in the body
box("gauge", GALV, (0.16, 0.03, 0.012), (0.10, 0, 1.27))
# 6 cross arm (20 mm pipe) at the top tee
cyl("arm", PVC, 0.012, 0.80, (0, 0, 1.80), rot=(0, math.pi / 2, 0))
# 7 cup anemometer at +x end
cyl("anemo", BLACK, 0.012, 0.10, (0.40, 0, 1.86))
cyl("anemo", BLACK, 0.02, 0.03, (0.40, 0, 1.92))
for k in range(3):
    a = k * 2 * math.pi / 3
    d = Vector((math.cos(a), math.sin(a), 0))
    cyl("anemo", BLACK, 0.004, 0.12, Vector((0.40, 0, 1.925)) + d * 0.06, rot=(0, math.pi / 2, a))
    sphere_cup("anemo", WHITE, 0.034, Vector((0.40, 0, 1.925)) + d * 0.125, rot=(math.pi / 2, 0, a + math.pi / 2))
# 8 wind vane at -x end
cyl("vane", BLACK, 0.012, 0.10, (-0.40, 0, 1.86))
box("vane", WHITE, (0.16, 0.004, 0.08), (-0.47, 0, 1.94))
box("vane", BLACK, (0.10, 0.008, 0.008), (-0.36, 0, 1.92))
cyl("vane", BLACK, 0.010, 0.04, (-0.31, 0, 1.92), rot=(0, math.pi / 2, 0), r2=0.0)
# 9 solar panel 6 V 2 W, tilted 15 deg to the south (-y)
pan_rot = (math.radians(15), 0, 0)
box("solar", CELL, (0.22, 0.17, 0.008), (0, -0.04, 2.00), rot=pan_rot)
box("solar", GALV, (0.226, 0.176, 0.006), (0, -0.04, 1.994), rot=pan_rot)
box("solar", GALV, (0.03, 0.03, 0.12), (0, 0, 1.90))
# 10 capacitive soil probe at 150 mm depth, beside the footing
box("probe", PCB, (0.024, 0.004, 0.10), (0.28, 0, -0.15))
box("probe", BLACK, (0.028, 0.012, 0.03), (0.28, 0, -0.085))
cyl("probe", BLACK, 0.003, 0.30, (0.28, 0, 0.08))

if ASSEMBLED:
    E = {}
for part, objs in PARTS.items():
    for o in objs:
        o.location += E.get(part, Vector())

# ---- camera: orthographic axonometric, x right / y back
bpy.context.view_layer.update()
cam_d = bpy.data.cameras.new("cam"); cam_d.type = "ORTHO"
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
az, el = math.radians(-32), math.radians(27)
dirv = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
pts = [o.matrix_world @ Vector(c) for objs in PARTS.values() for o in objs for c in o.bound_box]
ctr = sum(pts, Vector()) / len(pts)
cam.location = ctr + dirv * 10
cam.rotation_euler = (-dirv).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x, sc.render.resolution_y = int(RES * 0.78), RES
bpy.context.view_layer.update()
# fit ortho scale to the projected bounds with a 6% margin
inv = cam.matrix_world.inverted()
loc = [inv @ p for p in pts]
xs = [p.x for p in loc]; ys = [p.y for p in loc]
w, h = max(xs) - min(xs), max(ys) - min(ys)
aspect = sc.render.resolution_x / sc.render.resolution_y
cam_d.ortho_scale = max(w, h * aspect) * 1.10 if w / h > aspect else h * 1.10
cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
cam.location = cam.matrix_world @ Vector((cx, cy, 0))
bpy.context.view_layer.update()

# ---- light: soft sun from the upper left plus a pale sky
sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.energy = 3.2; sun_d.angle = math.radians(8)
sun = bpy.data.objects.new("sun", sun_d); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(40), math.radians(-28), math.radians(-35))
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = hexrgb("#d8e2e2")
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9

sc.render.engine = "BLENDER_EEVEE"
sc.render.film_transparent = True
sc.render.filter_size = 0.8  # crisper line edges; the page downsamples 2x anyway
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "ABSOLUTE"
sc.render.line_thickness = RES / 1000.0
vl = bpy.context.view_layer
fs = vl.freestyle_settings
fs.crease_angle = math.radians(140)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new("ink")
ls.select_by_visibility = True; ls.visibility = "VISIBLE"
ls.select_silhouette = ls.select_border = ls.select_crease = True
if ls.linestyle is None:
    ls.linestyle = bpy.data.linestyles.new("ink")
ls.linestyle.color = hexrgb("#10343c")[:3]
ls.linestyle.thickness = RES / 1000.0 * 1.35

sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
name = ("station_clay.png" if CLAY else "station.png") if not ASSEMBLED else "station_assembled.png"
sc.render.filepath = os.path.join(OUT, name)
bpy.ops.render.render(write_still=True)

# ---- anchors: one point per part, in output pixels (top-left origin)
ANCHOR = {
    "solar": (0.0, -0.04, 2.00), "anemo": (0.40, 0.0, 1.93), "vane": (-0.47, 0.0, 1.94),
    "arm": (0.22, 0.0, 1.80), "gauge": (0.20, 0.0, 1.40), "shield": (-0.17, 0.0, 1.05),
    "mast_up": (0.0, 0.0, 1.25), "coupler": (0.0, 0.0, 0.82), "box": (0.13, 0.0, 0.55),
    "mast_low": (0.0, 0.0, 0.25), "footing": (0.0, 0.0, -0.13), "probe": (0.28, 0.0, -0.15),
}
rx, ry = sc.render.resolution_x, sc.render.resolution_y
anchors, home = {}, {}
def px(w):
    v = world_to_camera_view(sc, cam, w)
    return [round(v.x * rx, 1), round((1 - v.y) * ry, 1)]
for part, p in ANCHOR.items():
    anchors[part] = px(Vector(p) + E.get(part, Vector()))
    home[part] = px(Vector(p))
dims = {k: px(Vector(v)) for k, v in {"ground": (0, 0, 0), "top": (0, 0, 2.06), "arm_l": (-0.40, 0, 1.80),
        "arm_r": (0.40, 0, 1.80), "gauge_rim": (0.28, 0, 1.46), "gauge_ground": (0.28, 0, 0)}.items()}
json.dump({"width": rx, "height": ry, "anchors": anchors, "home": home, "dims": dims},
          open(os.path.join(OUT, "anchors_assembled.json" if ASSEMBLED else "anchors.json"), "w"), indent=1)
print("RENDERED", sc.render.filepath, rx, ry)
