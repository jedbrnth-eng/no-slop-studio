"""SAMCHAN v3 hero (render v5): a Thai enamel tiffin (pinto) in Bangkok taxi colours, rendered INSIDE a livery-coloured set
(yellow wall, green floor) so the bounce light and the contact shadow are real. Blender 5.x, headless:

  blender -b --factory-startup -P scene_pinto.py -- --out hero.png [--res 2160 2700] [--samples 160] [--preview] [--clay]
         [--lens 64] [--shift -0.136 0.104] [--lmul wash key fill rim strip] [--wash x y z W] [--card 0.6]

Palette (sampled from refs, see DIRECTIONS.md): wall #EBCB2F and floor #17702A from ref 41 (taxi livery),
enamel #D81F63 from ref 40 (taxi pink, lit panel #EF4590 darkened for AgX), rims #132A8C from ref 43
(benjarong cobalt), hairline #C9A23A gold from the benjarong gilding on ref 43.
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default, n=1, cast=str):
    if name in argv:
        i = argv.index(name)
        v = [cast(x) for x in argv[i + 1:i + 1 + n]]
        return v if n > 1 else v[0]
    return default
OUT = arg("--out", "hero.png")
RES = arg("--res", [2160, 2700], 2, int)
SAMPLES = arg("--samples", 160, 1, int)
PREVIEW = "--preview" in argv

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def principled(name, hexc, rough, metal=0.0, coat=0.0, aniso=0.0, peel=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(hexc), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.10   # fired glaze is satin-dense, not a lacquer mirror (ext. crit r1)
    if aniso:
        b.inputs["Anisotropic"].default_value = aniso
    if peel:  # fired enamel: fine orange-peel in the glass, not plastic-smooth
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 700.0
        tex.inputs["Detail"].default_value = 3.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = peel
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Coat Normal"] if coat else b.inputs["Normal"])
    return m


ENAMEL = principled("enamel_taxi_pink", "#D81F63", 0.32, coat=1.0, peel=0.02)


def pooled(name, hexc, dark, H):
    """Enamel with the glaze pooling darker toward both rims of a tier (object-space z, 0..H) and a faint
    low-frequency mottle, the way dipped vitreous enamel never fires to one flat colour."""
    m = principled(name, hexc, 0.3, coat=1.0, peel=0.02)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = H
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*srgb(dark), 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*srgb(dark), 1)
    for pos in (0.16, 0.80):
        e = cr.elements.new(pos)
        e.color = (*srgb(hexc), 1)
    cr.interpolation = "EASE"
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    mot = nt.nodes.new("ShaderNodeTexNoise")
    mot.inputs["Scale"].default_value = 45.0
    mot.inputs["Detail"].default_value = 2.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.10
    nt.links.new(tc.outputs["Object"], mot.inputs["Vector"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["A"])
    nt.links.new(mot.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m
COBALT = principled("enamel_cobalt", "#132A8C", 0.3, coat=1.0, peel=0.02)
GOLD = principled("gold_line", "#C9A23A", 0.28, metal=1.0)
STEEL = principled("brushed_steel", "#C4C7CA", 0.26, metal=1.0, aniso=0.6)
IRON = principled("chip_iron", "#1A1C21", 0.45, metal=0.75)          # bare steel under a chip
GROUND = principled("chip_groundcoat", "#39415A", 0.45)                # dark blue-grey ground coat ringing the chip
WALL = principled("livery_yellow", "#EBCB2F", 0.85)
FLOOR = principled("livery_green", "#02561F", 0.88)   # albedo nudged blue so the yellow bounce lands on #17702A

R, H, GAP = 0.075, 0.064, 0.003
parts = []


def finish(o, m, bevel=0.0, seg=3, angle=None):
    o.data.materials.append(m)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = seg
        mod.harden_normals = True
        if angle:
            mod.limit_method = "ANGLE"
            mod.angle_limit = math.radians(angle)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    o.select_set(False)
    parts.append(o)
    return o


def cyl(r, depth, z, m, verts=160, bevel=0.002):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=(0, 0, z))
    return finish(bpy.context.object, m, bevel, 4)


def ring(Rr, r, z, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=Rr, minor_radius=r, location=(0, 0, z),
                                     major_segments=192, minor_segments=32)
    o = bpy.context.object
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    parts.append(o)
    return o


def box(loc, size, m, bevel=0.0012, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    return finish(o, m, bevel, 4)


POOL = pooled("enamel_pooled", "#D81F63", "#97103F", H)


def tier_body(zbase, seed, dents):
    """One tier as a real mesh: rolled-in foot, waviness from the hand-spun steel and a few soft dents.
    Displacement fades to zero at the rims (the rolled edge is the stiff part)."""
    NS = 220
    zs = [0.0, 0.0002, 0.0007, 0.0015, 0.0025, 0.0037]
    n = 46
    zs += [0.005 + (H - 0.0075) * k / n for k in range(n + 1)]
    zs += [H - 0.0012, H]
    bm = bmesh.new()
    rings = []
    for zz in zs:
        b = 0.0037
        rr = R - b + math.sqrt(max(0.0, b * b - (b - zz) ** 2)) if zz < b else R
        fade = min(1.0, max(0.0, (zz - 0.006) / 0.008)) * min(1.0, max(0.0, (H - 0.004 - zz) / 0.008))
        ring = []
        for i in range(NS):
            a = 2 * math.pi * i / NS
            off = 0.0
            if fade > 0:
                q = Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, zz * 34.0 + seed))
                off += 0.00028 * noise.noise(q) + 0.00012 * noise.noise(q * 3.1)
                for (a0, z0, rd, d) in dents:
                    da = (a - math.radians(a0) + math.pi) % (2 * math.pi) - math.pi
                    dist2 = (R * da) ** 2 + (zz - z0) ** 2
                    off -= d * math.exp(-dist2 / (rd * rd))
                off *= fade
            r2 = rr + off
            ring.append(bm.verts.new((r2 * math.cos(a), r2 * math.sin(a), zz)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(NS):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % NS], rings[j + 1][(i + 1) % NS], rings[j + 1][i]))
    for ring, zz in ((rings[0], 0.0), (rings[-1], H)):
        c = bm.verts.new((0, 0, zz))
        for i in range(NS):
            bm.faces.new((ring[i], ring[(i + 1) % NS], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("tier")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("tier", me)
    scene.collection.objects.link(o)
    o.location = (0, 0, zbase)
    o.data.materials.append(POOL)
    parts.append(o)
    return o


def rrect(w, h, r, n=8):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                       (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(pts, axis, thick, loc, m, bevel=0.00025):
    """Extrude a 2D outline (u, v) into a thin stamped plate. axis 'x': u->y, v->z; axis 'y': u->x, v->z."""
    bm = bmesh.new()
    def P(u, v, d):
        return (d, u, v) if axis == "x" else (u, d, v)
    f = [bm.verts.new(P(u, v, -thick / 2)) for u, v in pts]
    k = [bm.verts.new(P(u, v, thick / 2)) for u, v in pts]
    bm.faces.new(f)
    bm.faces.new(list(reversed(k)))
    N = len(pts)
    for i in range(N):
        bm.faces.new((f[i], f[(i + 1) % N], k[(i + 1) % N], k[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("slab")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("slab", me)
    scene.collection.objects.link(o)
    o.location = loc
    o.data.materials.append(m)
    if bevel:
        mod = o.modifiers.new("edge", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(50)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    o.select_set(False)
    parts.append(o)
    return o


def ellipsoid(loc, scale, m, rot=None, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=loc)
    o = bpy.context.object
    o.scale = scale
    if rot is not None:
        o.rotation_euler = rot
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    parts.append(o)
    return o


def bracket(sx, zc):
    """Stamped stainless ear: riveted base plate on the body, two cheeks and a front plate with a pressed rib,
    forming the loop the carry strap slides through. Rounded ends, like a real press-cut part."""
    slab(rrect(0.022, 0.031, 0.007), "x", 0.0010, (sx * (R + 0.0002), 0, zc), STEEL)
    for dz in (-0.0105, 0.0105):
        ellipsoid((sx * (R + 0.0008), 0, zc + dz), (0.0007, 0.0016, 0.0016), STEEL, seg=24)
    for sy in (-1, 1):
        cheek = rrect(0.0150, 0.018, 0.0035)
        cheek = [(sx * u, v) for u, v in cheek]
        slab(cheek, "y", 0.0010, (sx * (R + 0.0077), sy * 0.0098, zc), STEEL)
        ellipsoid((sx * (R + 0.0080), sy * 0.0104, zc), (0.0020, 0.0008, 0.0060), STEEL)  # pressed rib, cheek
    slab(rrect(0.0206, 0.018, 0.0050), "x", 0.0010, (sx * (R + 0.0152), 0, zc), STEEL)
    ellipsoid((sx * (R + 0.0155), 0, zc), (0.0013, 0.0024, 0.0066), STEEL)   # the pressed rib


def chip(a_deg, phi_deg, s, zc, Rm, r):
    """A small knock on the rolled cobalt rim: grey ground coat ringing a dot of dark bare steel."""
    a, ph = math.radians(a_deg), math.radians(phi_deg)
    Nv = Vector((math.cos(a) * math.cos(ph), math.sin(a) * math.cos(ph), math.sin(ph)))
    P = Vector((math.cos(a) * (Rm + r * math.cos(ph)), math.sin(a) * (Rm + r * math.cos(ph)), zc + r * math.sin(ph)))
    rot = Nv.to_track_quat("Z", "Y").to_euler()
    for mat, k, lift in ((GROUND, 1.0, 0.00006), (IRON, 0.74, 0.00014)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=P + Nv * (lift - 0.00030 * k))
        o = bpy.context.object
        for v in o.data.vertices:
            v.co *= 1 + 0.38 * noise.noise(v.co * 1.7 + Vector((a_deg, phi_deg, k * 9)))
        o.scale = (s * k, s * k * 0.72, 0.00036 * k)
        o.rotation_euler = rot
        o.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        parts.append(o)


# ---------------- the tiffin: three tiers, rolled cobalt rims, gold hairline, stamped steel ear brackets
DENTS = [[(-118, 0.030, 0.011, 0.0007), (40, 0.022, 0.014, 0.0009)],
         [(-96, 0.041, 0.008, 0.0005), (-150, 0.020, 0.012, 0.0006)],
         [(-128, 0.018, 0.012, 0.0010), (-82, 0.046, 0.007, 0.0004)]]
BAR = 0.0022        # centre height of the cradle bar under the bottom tier (strap is 4.4 mm thick)
z = 0.0056          # foot ring (r 2.4 mm at z + 1.2 mm) rests on the cradle bar
for i in range(3):
    tier_body(z, i * 7.3, DENTS[i])
    ring(R + 0.0008, 0.0036, z + H - 0.0025, COBALT)        # rolled rim
    ring(R - 0.0003, 0.0008, z + H - 0.0105, GOLD)          # benjarong hairline, inlaid flush (ext. crit r1: it stood proud)
    if i > 0:   # no cobalt foot on the bottom tier: under the cradle it read as a stray blue rim (ext. crit r2)
        ring(R - 0.006, 0.0024, z + 0.0012, COBALT)         # foot ring
    for sx in (-1, 1):
        bracket(sx, z + H * 0.55)
    if i == 2 and "--chips" in argv:                        # chips off by default: on a launch packshot they read as dead pixels (ext. crit r1)
        for a_deg, ph, sz in ((-127, 36, 0.0019), (-133, 8, 0.0011)):
            chip(a_deg, ph, sz, z + H - 0.0025, R + 0.0008, 0.0036)
    z += H + GAP

# lid: shallow dome, cobalt knob, rim
bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=80, radius=R, location=(0, 0, z - GAP))
lid = bpy.context.object
lid.scale = (1, 1, 0.3)
finish(lid, ENAMEL)
# (no separate lid rim: the lid seats inside the top tier's rolled rim; two stacked rims read as gaskets, ext. crit r1)
ring(R * 0.62, 0.0008, z - GAP + R * 0.3 * math.sqrt(1 - 0.62 ** 2) + 0.0004, GOLD)
cyl(0.011, 0.014, z - GAP + R * 0.3 + 0.006, COBALT, 96, 0.003)
top = z - GAP + R * 0.3

# ---------------- carry frame: ONE flat stainless bar (17 x 4.4 mm) bent like a real carrier: it runs under the bottom
# tier as the cradle, up through the ear brackets, steps in over the lid and carries the grip. Every bend is a true
# bend radius (centreline 13.5 mm, inner face 11.3 mm = 2.6 x the 4.4 mm thickness), not a CAD corner: the polyline
# is filleted with real arcs, then swept with a rounded-rectangle profile (0.7 mm edge radius = the rolled edge of
# slit strip). The path starts and ends under the tiffin's foot, so the only seam (the weld) is hidden.
xs = R + 0.0118
ht = top + 0.03
STEP, RS, RB = 0.032, R * 0.62, 0.0135      # grip step height, half-width of the grip bar, bend radius (centreline)
w, t = 0.0085, 0.0022                       # half width, half thickness
corners = [(0.0, BAR), (-xs, BAR), (-xs, ht), (-RS, ht), (-RS, ht + STEP), (RS, ht + STEP), (RS, ht), (xs, ht),
           (xs, BAR), (0.0, BAR)]


def fillet_path(P, r, n=14):
    """Polyline with 90-degree corners -> dense path with circular arcs of radius r at every interior corner."""
    out = [Vector((P[0][0], 0, P[0][1]))]
    for i in range(1, len(P) - 1):
        A, Pc, B = (Vector((q[0], 0, q[1])) for q in (P[i - 1], P[i], P[i + 1]))
        d1, d2 = (Pc - A).normalized(), (B - Pc).normalized()
        Cc = Pc - d1 * r + d2 * r
        for k in range(n + 1):
            ph = (math.pi / 2) * k / n
            out.append(Cc - d2 * r * math.cos(ph) + d1 * r * math.sin(ph))
    out.append(Vector((P[-1][0], 0, P[-1][1])))
    return out


path = fillet_path(corners, RB)
path[0].x -= 0.0004       # the two cut ends overlap by a hair at the hidden weld
path[-1].x += 0.0004
cu = bpy.data.curves.new("strap", "CURVE")
cu.dimensions = "3D"
sp = cu.splines.new("POLY")
sp.points.add(len(path) - 1)
for p, v in zip(sp.points, path):
    p.co = (v.x, v.y, v.z, 1)
prof = bpy.data.curves.new("strap_profile", "CURVE")
psp = prof.splines.new("POLY")
ppts = rrect(2 * w, 2 * t, 0.0007, 4)   # u = depth (17 mm), v = in-plane thickness (4.4 mm) for this path start
psp.points.add(len(ppts) - 1)
for p, (a_, b_) in zip(psp.points, ppts):
    p.co = (a_, b_, 0, 1)
psp.use_cyclic_u = True
prof_ob = bpy.data.objects.new("strap_profile", prof)
scene.collection.objects.link(prof_ob)
cu.bevel_mode = "OBJECT"
cu.bevel_object = prof_ob
cu.use_fill_caps = True
strap = bpy.data.objects.new("strap", cu)
scene.collection.objects.link(strap)
bpy.context.view_layer.objects.active = strap
strap.select_set(True)
bpy.ops.object.convert(target="MESH")
strap = bpy.context.object
strap.data.materials.append(STEEL)
parts.append(strap)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
strap.select_set(False)
bpy.data.objects.remove(prof_ob)
# grip: an oval cobalt enamel sleeve around the straight run of the top bar (66 mm between the bends; sleeve 58 mm)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.0108, depth=0.058, location=(0, 0, ht + STEP),
                                    rotation=(0, math.radians(90), 0))
grip = bpy.context.object
grip.scale = (0.56, 1, 1)   # local x of the rotated cylinder = world z: an oval 12 x 21.6 mm
finish(grip, COBALT, 0.003, 4)
# crimped steel ferrules where the bar enters the sleeve (ext. crit r1: the bar "clipped" into the grip)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.0118, depth=0.0042, location=(sx * 0.0305, 0, ht + STEP),
                                        rotation=(0, math.radians(90), 0))
    fer = bpy.context.object
    fer.scale = (0.56, 1, 1)
    finish(fer, STEEL, 0.0009, 3)

# lid latch (ext. crit r1: a real pinto locks its lid): a flat steel bar hinged on the left leg, crossing the lid
# just above the dome, a pressed ring around the knob, and a hooked tab clipped round the right leg
LZ = top + 0.0012        # the pressed ring rests on the dome round the knob
lw_, lt_ = 0.0055, 0.0011         # 11 x 2.2 mm bar
ring_r = 0.0138
for sx in (-1, 1):
    x0, x1 = sx * (xs - t - 0.0008), sx * (ring_r + 0.0012)
    box(((x0 + x1) / 2, 0, LZ), (abs(x1 - x0), 2 * lw_, 2 * lt_), STEEL, 0.0005)
bpy.ops.mesh.primitive_torus_add(major_radius=ring_r, minor_radius=0.0022, location=(0, 0, LZ), major_segments=96, minor_segments=16)
tor = bpy.context.object
tor.scale = (1, 1, 0.55)
finish(tor, STEEL)
# hinge barrel on the left leg, rivet pin through it
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0032, depth=0.016, location=(-(xs - t - 0.0028), 0, LZ),
                                    rotation=(math.radians(90), 0, 0))
finish(bpy.context.object, STEEL, 0.0006, 2)
# hooked catch: wraps over the outside of the right leg
box((xs, 0, LZ + 0.0012), (2 * t + 0.0034, 2 * lw_, 0.0016), STEEL, 0.0005)
box((xs + t + 0.0014, 0, LZ - 0.0012), (0.0014, 2 * lw_, 0.0062), STEEL, 0.0005)

# ---------------- the set: livery wall + floor meeting in a hard line (the split), lights, camera
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.5, 0))
floor = bpy.context.object
floor.data.materials.append(FLOOR)
# the wall is turned square to the lens so the wall/floor split is a level line, not a 3-degree accident (ext. crit r2)
YAW = math.radians(float(arg("--wallyaw", -19.85)))
bpy.ops.mesh.primitive_plane_add(size=6, location=(-0.42 * math.sin(YAW), 0.42 * math.cos(YAW), 3),
                                 rotation=(math.radians(90), 0, YAW))
wall = bpy.context.object
wall.data.materials.append(WALL)


LMUL = dict(zip(["wallwash", "key", "fill", "rim", "strip"], arg("--lmul", [1, 1, 1, 1, 1], 5, float)))


def area(name, loc, target, size, power, color=(1, 1, 1), shape="RECTANGLE", size_y=None):
    l = bpy.data.lights.new(name, "AREA")
    l.shape = shape
    l.size = size
    if size_y:
        l.size_y = size_y
    l.energy = power * LMUL.get(name, 1.0)
    l.color = color
    o = bpy.data.objects.new(name, l)
    scene.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


C = (0, 0, 0.13)
WASH = arg("--wash", [0.0, -2.6, 1.0, 72.0], 4, float)
area("wallwash", tuple(WASH[:3]), (-0.15, 0.42, 0.32), 5.0, WASH[3])        # far, broad wash: even paint, no hot spot
area("key", (-0.75, -0.7, 0.95), C, float(arg("--keysize", 0.9)), 16, size_y=0.6 * float(arg("--keysize", 0.9)) / 0.9)                 # big softbox, upper left front
area("fill", (0.9, -0.5, 0.25), C, 1.2, 2.5, color=(1.0, 0.97, 0.92))       # low right fill
rim = area("rim", (0.35, 0.32, 0.55), C, 0.35, 5)                        # behind-right rim on the steel
strip = area("strip", (-0.32, -0.25, 0.18), C, 0.06, 2.5, size_y=0.5)       # thin strip: a long highlight on the enamel
# rim + strip are flagged onto the tiffin only (light linking), like a flagged studio head: without this the rim
# light sitting 10 cm off the wall burned a hot spot into the top-right of the paint and greyed the floor
tiffin = bpy.data.collections.new("tiffin")
scene.collection.children.link(tiffin)
for o in parts:
    tiffin.objects.link(o)
for l in (rim, strip):
    l.light_linking.receiver_collection = tiffin

# a soft grey card behind the camera, upper half only: the steel and the enamel get a horizon to reflect
# instead of a flat grey void (it is behind the lens, never in frame)
bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.6, -1.9, 0.75), rotation=(math.radians(90), 0, math.radians(-20)))
card = bpy.context.object
card.scale = (2.4, 1.0, 1)
cm = bpy.data.materials.new("card")
cm.use_nodes = True
em = cm.node_tree.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (0.9, 0.9, 0.88, 1)
em.inputs["Strength"].default_value = float(arg("--card", 0.6))
cm.node_tree.links.new(em.outputs[0], cm.node_tree.nodes["Material Output"].inputs["Surface"])
card.data.materials.append(cm)
card.visible_shadow = False     # the wash light shines through it

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (*srgb("#9a9a9a"), 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.08

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = arg("--lens", 64.0, 1, float)
cam_data.sensor_fit = "VERTICAL"
cam_data.sensor_height = 30
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (-0.34, -0.9, 0.2)
look = Vector((-0.015, 0, 0.142))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.shift_x, cam_data.shift_y = arg("--shift", [-0.136, 0.104], 2, float)
scene.camera = cam

if "--clay" in argv:   # form check: every tiffin part in one mid-grey, set and light unchanged
    clay = principled("clay", "#8C8C8C", 0.55)
    for o in parts:
        o.data.materials.clear()
        o.data.materials.append(clay)

scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if PREVIEW else SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = (RES[0] // 4, RES[1] // 4) if PREVIEW else tuple(RES)
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = -0.35
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "16"
scene.render.filepath = OUT
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    pass
bpy.ops.render.render(write_still=True)
print("wrote", OUT, "parts", len(parts))
