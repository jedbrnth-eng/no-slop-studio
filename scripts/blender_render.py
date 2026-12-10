# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Headless product / prop / character render for design work. Runs INSIDE Blender (5.x, 4.2+ likely works).

  blender -b --factory-startup -P scripts/blender_render.py -- --model x.glb --out out/
        [--hdri studio.hdr] [--hdri-strength 1.0] [--hdri-rot 0]
        [--turntable 48] [--res 2048] [--aspect 1:1|4:5|16:9|9:16|3:2]
        [--engine cycles|eevee] [--samples 128] [--bg "#808080"] [--transparent]
        [--lens 85] [--azimuth 30] [--elevation 12] [--fill 0.8]
        [--look "AgX - Medium High Contrast"] [--exposure 0] [--clay]
        [--lights auto|3point|none] [--shadow 0.7]
        [--height 0.12] [--max-tris 300000] [--max-tex 2048] [--export processed.glb]
        [--closeup 0.16] [--no-provenance]

What it does
  1. Imports .glb/.gltf/.fbx/.obj/.usd(z) into an empty scene and parents everything to one root.
  2. Scale: --height sets real-world height in metres; otherwise real units are kept, unless the
     model is implausibly tiny or huge (<2 cm or >20 m), then it is scaled to 1 m and a warning printed.
     Centres X/Y on the origin and puts the lowest point on the floor (z = 0).
  3. Optional processing for speed: --max-tris adds Decimate (collapse) modifiers to hit a budget,
     --max-tex downsizes textures in memory, --export writes the processed model (glb/fbx/obj).
  4. Camera: real lens in mm (default 85), placed at --azimuth/--elevation (0 deg = model front, -Y).
     Distance and lens shift are solved on the real vertices so the silhouette is centred and fills
     --fill of the frame; turntables are framed on the swept silhouette so nothing clips mid-turn.
  5. Colour: AgX view transform with a chosen look. Light: 3-point area rig (key, fill, rim) scaled to
     the model, or --hdri for image-based light (camera never sees the HDRI; background is --bg).
  6. Floor: Cycles uses a shadow-catcher plane; EEVEE renders three passes (object with holdout floor,
     floor with shadows, floor without) and builds the shadow matte from their ratio.
  7. Writes hero.png (on --bg), hero_rgba.png (object + shadow in alpha, for layout over real type),
     optional turntable/tt_####.png (+ turntable.mp4 if ffmpeg is on PATH), optional closeup_front.png /
     closeup_back.png (top --closeup fraction of the height, the face check for characters), and
     render_report.json with dimensions, tris, materials, textures, timings and settings.
  8. Provenance (on by default; --no-provenance skips): appends one entry per still and turntable.mp4 to
     <out>/provenance.json in the shared list format (scripts/provenance.py): file, sha256, kind=render,
     provider=blender, model ("blender <version> <engine>"), date, refs (source model + HDRI), source_model,
     hdri, settings. qa_gate.py --sold finds the hash there. Turntable frames are not listed one by one.
  --clay overrides every material with matte grey for form review (silhouette, proportions, topology lumps).
"""
import json
import math
import os
import shutil
import subprocess
import sys
import time

try:
    import bpy
    import mathutils
    import numpy as np
except ImportError:
    sys.exit("Run this inside Blender: blender -b --factory-startup -P scripts/blender_render.py -- --model x.glb --out out/")

import argparse


# ---------------------------------------------------------------- args
def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="blender_render.py")
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hdri")
    ap.add_argument("--hdri-strength", type=float, default=1.0)
    ap.add_argument("--hdri-rot", type=float, default=0.0, help="degrees around Z")
    ap.add_argument("--turntable", type=int, default=0, help="number of frames for a 360 turn")
    ap.add_argument("--res", type=int, default=2048, help="long side in px")
    ap.add_argument("--aspect", default="1:1")
    ap.add_argument("--engine", default="cycles", choices=["cycles", "eevee"])
    ap.add_argument("--samples", type=int, default=0, help="0 = engine default (cycles 128, eevee 64)")
    ap.add_argument("--tt-samples", type=int, default=0, help="turntable samples, 0 = 1/4 of hero")
    ap.add_argument("--bg", default="#808080", help="backdrop hex; mid grey is the neutral look-dev default, set the brand field for finals")
    ap.add_argument("--transparent", action="store_true", help="only write RGBA outputs")
    ap.add_argument("--lens", type=float, default=85.0)
    ap.add_argument("--azimuth", type=float, default=30.0)
    ap.add_argument("--elevation", type=float, default=12.0)
    ap.add_argument("--fill", type=float, default=0.8, help="fraction of the frame the model fills")
    ap.add_argument("--look", default="AgX - Medium High Contrast")
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--clay", action="store_true")
    ap.add_argument("--lights", default="auto", choices=["auto", "3point", "none"],
                    help="auto = 3-point unless --hdri; 3point with --hdri keeps the HDRI at half strength")
    ap.add_argument("--shadow", type=float, default=0.7, help="floor shadow density 0-1")
    ap.add_argument("--height", type=float, default=0.0, help="real-world height in metres")
    ap.add_argument("--max-tris", type=int, default=0)
    ap.add_argument("--max-tex", type=int, default=0)
    ap.add_argument("--export")
    ap.add_argument("--closeup", type=float, default=0.0,
                    help="also render the top FRACTION of the height, front and back (face check)")
    ap.add_argument("--no-hero", action="store_true")
    ap.add_argument("--provenance", dest="provenance", action="store_true", default=True,
                    help="append render entries to <out>/provenance.json (default on)")
    ap.add_argument("--no-provenance", dest="provenance", action="store_false")
    return ap.parse_args(argv)


# ---------------------------------------------------------------- utils
def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def log(*a):
    print("[render]", *a, flush=True)


def set_enum(obj, prop, value, fallback=None):
    try:
        setattr(obj, prop, value)
        return True
    except (TypeError, AttributeError) as e:
        if fallback is not None:
            try:
                setattr(obj, prop, fallback)
                return True
            except Exception:
                pass
        log(f"WARN could not set {prop}={value}: {e}")
        return False


# ---------------------------------------------------------------- import + normalise
def import_model(path):
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext in (".usd", ".usda", ".usdc", ".usdz"):
        bpy.ops.wm.usd_import(filepath=path)
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=path)
    else:
        sys.exit(f"unsupported model type {ext}")
    new = [o for o in bpy.data.objects if o not in before]
    if not any(o.type == "MESH" for o in new):
        sys.exit("import produced no mesh objects")
    return new


def world_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type != "MESH":
            continue
        oe = o.evaluated_get(dg)
        pts += [oe.matrix_world @ mathutils.Vector(c) for c in oe.bound_box]
    lo = mathutils.Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = mathutils.Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def normalise(objs, height):
    root = bpy.data.objects.new("ROOT", None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            mw = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = mw
    bpy.context.view_layer.update()
    lo, hi = world_bbox(objs)
    dims = hi - lo
    s, note = 1.0, "kept source units"
    if height > 0:
        s = height / max(dims.z, 1e-9)
        note = f"scaled to --height {height} m"
    elif max(dims) < 0.02 or max(dims) > 20:
        s = 1.0 / max(dims)
        note = f"WARN source size {max(dims):.4g} m is implausible; scaled longest side to 1 m (pass --height)"
    root.scale = (s, s, s)
    bpy.context.view_layer.update()
    lo, hi = world_bbox(objs)
    c = (lo + hi) / 2
    root.location = (root.location.x - c.x, root.location.y - c.y, root.location.z - lo.z)
    bpy.context.view_layer.update()
    lo, hi = world_bbox(objs)
    log(note, "dims m:", tuple(round(v, 4) for v in (hi - lo)))
    return root, lo, hi, note


def stats(objs):
    tris = 0
    mats, skinned = set(), 0
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.data
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        mats.update(m.name for m in me.materials if m)
        if any(m.type == "ARMATURE" for m in o.modifiers):
            skinned += 1
    imgs = [{"name": i.name, "size": list(i.size)} for i in bpy.data.images if i.size[0] > 0]
    return {"tris": tris, "mesh_objects": sum(1 for o in objs if o.type == "MESH"),
            "materials": sorted(mats), "skinned_meshes": skinned,
            "armatures": sum(1 for o in objs if o.type == "ARMATURE"),
            "actions": [a.name for a in bpy.data.actions], "images": imgs}


def process(objs, max_tris, max_tex):
    notes = []
    if max_tris:
        total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == "MESH")
        if total > max_tris:
            ratio = max_tris / total
            for o in objs:
                if o.type == "MESH":
                    m = o.modifiers.new("budget_decimate", "DECIMATE")
                    m.decimate_type = "COLLAPSE"
                    m.ratio = ratio
                    m.use_collapse_triangulate = True
            notes.append(f"decimate ratio {ratio:.3f} ({total} -> ~{max_tris} tris)")
    if max_tex:
        for img in bpy.data.images:
            w, h = img.size
            if max(w, h) > max_tex:
                k = max_tex / max(w, h)
                img.scale(max(1, int(w * k)), max(1, int(h * k)))
                notes.append(f"{img.name} {w}x{h} -> {img.size[0]}x{img.size[1]}")
    return notes


def export(path, objs):
    for o in bpy.data.objects:
        o.select_set(o in objs)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True,
                                  export_format="GLB" if ext == ".glb" else "GLTF_SEPARATE")
    elif ext == ".fbx":
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, use_mesh_modifiers=True,
                                 path_mode="COPY", embed_textures=True)
    elif ext == ".obj":
        bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, apply_modifiers=True)
    else:
        log(f"WARN unknown export type {ext}")
        return None
    return path


# ---------------------------------------------------------------- scene
def setup_render(a):
    s = bpy.context.scene
    num, den = (float(x) for x in a.aspect.split(":"))
    if num >= den:
        s.render.resolution_x, s.render.resolution_y = a.res, int(round(a.res * den / num))
    else:
        s.render.resolution_x, s.render.resolution_y = int(round(a.res * num / den)), a.res
    s.render.resolution_percentage = 100
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.color_depth = "8"
    set_enum(s.view_settings, "view_transform", "AgX", "Filmic")
    set_enum(s.view_settings, "look", a.look, "None")
    s.view_settings.exposure = a.exposure
    s.view_settings.gamma = 1.0
    device = "CPU"
    if a.engine == "cycles":
        s.render.engine = "CYCLES"
        s.cycles.samples = a.samples or 128
        s.cycles.use_adaptive_sampling = True
        s.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for t in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
                try:
                    prefs.compute_device_type = t
                except TypeError:
                    continue
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type == t]
                if gpus:
                    for d in prefs.devices:
                        d.use = d.type == t
                    s.cycles.device = "GPU"
                    device = t
                    break
        except Exception as e:
            log("GPU setup skipped:", e)
        s.cycles.max_bounces = 8
    else:
        s.render.engine = "BLENDER_EEVEE"
        s.eevee.taa_render_samples = a.samples or 64
        try:
            s.eevee.use_raytracing = True
            s.eevee.shadow_ray_count = 2
            s.eevee.shadow_step_count = 8
        except AttributeError:
            pass
        device = "GPU (EEVEE)"
    return device


def ensure_nodes(idblock):
    if getattr(idblock, "node_tree", None) is None:
        try:
            idblock.use_nodes = True
        except Exception:
            pass
    return idblock.node_tree


def setup_world(a, radius):
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    nt = ensure_nodes(w)
    nodes, links = nt.nodes, nt.links
    bg = next(n for n in nodes if n.type == "BACKGROUND")
    if a.hdri:
        env = nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.abspath(a.hdri))
        mapn = nodes.new("ShaderNodeMapping")
        tc = nodes.new("ShaderNodeTexCoord")
        mapn.inputs["Rotation"].default_value[2] = math.radians(a.hdri_rot)
        links.new(tc.outputs["Generated"], mapn.inputs["Vector"])
        links.new(mapn.outputs["Vector"], env.inputs["Vector"])
        links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = a.hdri_strength
    else:
        bg.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
        bg.inputs["Strength"].default_value = 0.06  # faint ambient so shadows are not dead black


def add_area(name, target, az_deg, el_deg, dist, size, power, color=(1, 1, 1)):
    L = bpy.data.lights.new(name, "AREA")
    L.shape = "DISK"
    L.size = size
    L.energy = power
    L.color = color
    o = bpy.data.objects.new(name, L)
    bpy.context.scene.collection.objects.link(o)
    az, el = math.radians(az_deg), math.radians(el_deg)
    d = mathutils.Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    o.location = target + d * dist
    o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
    try:
        o.visible_camera = False
    except AttributeError:
        pass
    return o


def three_point(a, target, radius):
    """Key from the side opposite the camera, soft fill near camera, rim from behind. Powers scale with
    distance squared so exposure stays the same at any model size."""
    k_d, f_d, r_d = radius * 4.0, radius * 5.0, radius * 4.0
    key = add_area("key", target, a.azimuth - 55, 38, k_d, radius * 2.5, 24 * k_d ** 2, (1.0, 0.97, 0.93))
    fill = add_area("fill", target, a.azimuth + 60, 12, f_d, radius * 4.0, 24 * 0.25 * f_d ** 2, (0.93, 0.96, 1.0))
    rim = add_area("rim", target, a.azimuth + 165, 42, r_d, radius * 1.6, 24 * 1.0 * r_d ** 2)
    return [key, fill, rim]


def add_floor(radius, engine):
    bpy.ops.mesh.primitive_plane_add(size=radius * 60, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "floor"
    mat = bpy.data.materials.new("floor_white")
    nt = ensure_nodes(mat)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
        bsdf.inputs["Roughness"].default_value = 1.0
    floor.data.materials.append(mat)
    if engine == "cycles":
        floor.is_shadow_catcher = True
    return floor


def clay_override():
    mat = bpy.data.materials.new("clay")
    nt = ensure_nodes(mat)
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.42, 0.42, 0.40, 1)
    bsdf.inputs["Roughness"].default_value = 0.6
    bpy.context.view_layer.material_override = mat


def make_camera(a):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = a.lens
    cam_data.sensor_width = 36
    cam_data.sensor_fit = "AUTO"
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def world_points(objs, max_pts=60000):
    """World-space vertex positions of the evaluated meshes (subsampled), as an (N, 3) array."""
    dg = bpy.context.evaluated_depsgraph_get()
    chunks = []
    for o in objs:
        if o.type != "MESH":
            continue
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        n = len(me.vertices)
        if n:
            co = np.empty(n * 3, dtype=np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(n, 3)
            M = np.array(oe.matrix_world, dtype=np.float32)
            chunks.append(co @ M[:3, :3].T + M[:3, 3])
        oe.to_mesh_clear()
    pts = np.concatenate(chunks) if chunks else np.zeros((1, 3), np.float32)
    if len(pts) > max_pts:
        pts = pts[np.random.default_rng(0).choice(len(pts), max_pts, replace=False)]
    return pts


def swept(pts, steps=16):
    """Points of the model at `steps` rotations about Z: framing that holds for a whole turntable."""
    out = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s_ = math.cos(t), math.sin(t)
        R = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]], dtype=np.float32)
        out.append(pts @ R.T)
    allp = np.concatenate(out)
    if len(allp) > 120000:
        allp = allp[np.random.default_rng(1).choice(len(allp), 120000, replace=False)]
    return allp


def frame(cam, pts, az_deg, el_deg, fill):
    """Aim along (azimuth, elevation) at the points' bbox centre, then solve distance and lens shift
    so the real silhouette (not the bbox) is centred and fills `fill` of the frame's limiting axis."""
    s = bpy.context.scene
    W, H = s.render.resolution_x, s.render.resolution_y
    tan_long = (cam.data.sensor_width / 2) / cam.data.lens
    tan_h, tan_v = (tan_long, tan_long * H / W) if W >= H else (tan_long * W / H, tan_long)
    lo, hi = pts.min(0), pts.max(0)
    target = (lo + hi) / 2
    az, el = math.radians(az_deg), math.radians(el_deg)
    D = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)], dtype=np.float32)
    right = np.cross(-D, np.array([0, 0, 1], dtype=np.float32))
    right /= np.linalg.norm(right)
    up = np.cross(right, -D)
    v = pts - target
    x, y, z = v @ right, v @ up, v @ D

    def extents(d):
        depth = np.maximum(d - z, 1e-6)
        u, w = x / depth / tan_h, y / depth / tan_v
        return u.min(), u.max(), w.min(), w.max()

    r = float(np.linalg.norm(hi - lo)) / 2 + 1e-6
    lo_d, hi_d = float(z.max()) + 1e-4, r / min(tan_h, tan_v) * 50 + float(z.max())
    for _ in range(50):  # bisection on distance until the centred half-extent equals fill
        d = (lo_d + hi_d) / 2
        u0, u1, w0, w1 = extents(d)
        half = max((u1 - u0) / 2, (w1 - w0) / 2)
        lo_d, hi_d = (d, hi_d) if half > fill else (lo_d, d)
    d = hi_d
    u0, u1, w0, w1 = extents(d)
    big = max(W, H)
    cam.data.shift_x = float((u0 + u1) / 4 * (W / big))
    cam.data.shift_y = float((w0 + w1) / 4 * (H / big))
    cam.location = mathutils.Vector((target + D * d).tolist())
    cam.rotation_euler = mathutils.Vector((-D).tolist()).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_start = max(d * 0.005, 0.0005)
    cam.data.clip_end = d * 200
    return d, target


# ---------------------------------------------------------------- image IO + composite
def load_px(path, linear=False):
    img = bpy.data.images.load(path, check_existing=False)
    if not linear:
        img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def save_png(arr, path, alpha=True):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=alpha)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def composite_bg(layers, bg_rgb, strength):
    """layers = (obj_rgb, obj_a, shadow_a). The shadow darkens the background in linear light
    (a real shadow on a real sweep), then the object goes over it."""
    rgb, a_o, sh = layers
    bg_lin = srgb_to_lin(bg_rgb).astype(np.float32)
    floor = lin_to_srgb(bg_lin[None, None, :] * (1 - strength * sh))
    out = np.empty(rgb.shape[:2] + (4,), dtype=np.float32)
    out[..., :3] = rgb * a_o + floor * (1 - a_o)
    out[..., 3] = 1.0
    return out


def to_rgba(layers, strength):
    """Straight-alpha RGBA for layout: object colour, plus a black shadow whose alpha is its density."""
    rgb, a_o, sh = layers
    alpha = a_o + strength * sh * (1 - a_o)
    col = np.where(alpha > 1e-6, rgb * a_o / np.maximum(alpha, 1e-6), 0)
    return np.concatenate([col, alpha], axis=-1)


def render_to(path):
    s = bpy.context.scene
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def render_frame(a, base, meshes, floor, tmpdir):
    """Render one view. Returns (obj_rgb, obj_alpha, shadow_alpha), display-referred object colour."""
    s = bpy.context.scene
    if a.engine == "cycles":
        full = load_px(render_to(os.path.join(tmpdir, base + "_raw.png")))
        # cheap coverage pass with the floor held out gives the object's own alpha
        keep, den = s.cycles.samples, s.cycles.use_denoising
        s.cycles.samples, s.cycles.use_denoising = 16, False
        floor.is_holdout = True
        obj_a = load_px(render_to(os.path.join(tmpdir, base + "_mask.png")))[..., 3:4]
        floor.is_holdout = False
        s.cycles.samples, s.cycles.use_denoising = keep, den
        a_t = full[..., 3:4]
        sh = np.clip((a_t - obj_a) / np.maximum(1 - obj_a, 1e-4), 0, 1)
        return full[..., :3], obj_a, sh
    # EEVEE: object pass with holdout floor, then floor-with-shadow and floor-without-shadow in linear EXR
    floor.is_holdout = True
    obj = load_px(render_to(os.path.join(tmpdir, base + "_obj.png")))
    floor.is_holdout = False
    fmt = s.render.image_settings
    fmt.file_format, fmt.color_depth = "OPEN_EXR", "16"
    keep = s.eevee.taa_render_samples
    s.eevee.taa_render_samples = max(8, keep // 4)
    for m in meshes:
        m.visible_camera = False
    shad = load_px(render_to(os.path.join(tmpdir, base + "_shad.exr")), linear=True)
    for m in meshes:
        m.visible_shadow = False
    ref = load_px(render_to(os.path.join(tmpdir, base + "_ref.exr")), linear=True)
    for m in meshes:
        m.visible_camera = True
        m.visible_shadow = True
    s.eevee.taa_render_samples = keep
    fmt.file_format, fmt.color_depth = "PNG", "8"
    lum = lambda x: x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722
    u = lum(ref)
    ratio = np.where(u > 1e-5, np.clip(lum(shad) / np.maximum(u, 1e-5), 0, 1), 1.0)
    return obj[..., :3], obj[..., 3:4], (1 - ratio)[..., None]


def write_outputs(a, layers, name):
    paths = {}
    if not a.transparent:
        p = os.path.join(a.out, name + ".png")
        save_png(composite_bg(layers, hex_to_rgb(a.bg), a.shadow), p, alpha=False)
        paths["rgb"] = p
    p = os.path.join(a.out, name + "_rgba.png")
    save_png(to_rgba(layers, a.shadow), p)
    paths["rgba"] = p
    return paths


# ---------------------------------------------------------------- provenance
def render_files(outputs):
    """Every deliverable path in the outputs dict (stills + turntable mp4), frames excluded."""
    files = []
    for key, val in outputs.items():
        if key == "turntable":
            if val.get("mp4"):
                files.append(val["mp4"])
        elif isinstance(val, dict):
            files += [p for p in val.values() if isinstance(p, str)]
    return files


def render_entries(out_dir, files, model, hdri, settings, version, engine, sha_fn, date):
    """Provenance entries for rendered files, in the shared provenance.py list format (pure; tested offline)."""
    # relative to the ledger folder, like `file`, so the ledger survives moving the job folder
    refs = [os.path.relpath(os.path.abspath(x), out_dir) for x in [model] + ([hdri] if hdri else [])]
    entries = []
    for f in files:
        entries.append({"file": os.path.relpath(f, out_dir), "sha256": sha_fn(f), "kind": "render",
                        "provider": "blender", "model": f"blender {version} {engine}", "date": date,
                        "prompt": None, "refs": refs, "source_model": refs[0],
                        "hdri": os.path.basename(hdri) if hdri else None, "settings": settings})
    return entries


def write_provenance(a, outputs, settings):
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import provenance as provlib
    except Exception as e:  # never lose a finished render over the ledger
        log(f"provenance skipped: cannot import provenance.py ({e})")
        return None
    files = [f for f in render_files(outputs) if os.path.exists(f)]
    if not files:
        return None
    entries = render_entries(a.out, files, a.model, a.hdri, settings, bpy.app.version_string, a.engine,
                             provlib.sha256_file, provlib.now_iso())
    try:
        return provlib.upsert(a.out, entries)
    except Exception as e:
        log(f"provenance skipped: {e}")
        return None


# ---------------------------------------------------------------- main
def main():
    a = parse()
    t0 = time.time()
    a.out = os.path.abspath(a.out)
    os.makedirs(a.out, exist_ok=True)
    tmpdir = os.path.join(a.out, "_passes")
    os.makedirs(tmpdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = import_model(os.path.abspath(a.model))
    meshes = [o for o in objs if o.type == "MESH"]
    src_stats = stats(objs)
    root, lo, hi, scale_note = normalise(objs, a.height)
    turn = bpy.data.objects.new("TURN", None)  # pivot at the world origin = the model's floor centre
    bpy.context.scene.collection.objects.link(turn)
    root.parent = turn
    proc_notes = process(objs, a.max_tris, a.max_tex)
    exported = export(os.path.abspath(a.export), objs) if a.export else None
    device = setup_render(a)
    dims = hi - lo
    radius = max(dims.length / 2, 1e-4)
    setup_world(a, radius)
    use_rig = a.lights == "3point" or (a.lights == "auto" and not a.hdri)
    if use_rig and a.hdri:
        a.hdri_strength *= 0.5  # HDRI becomes reflections + ambient under the key
    lights = three_point(a, (lo + hi) / 2, radius) if use_rig else []
    floor = add_floor(radius, a.engine)
    if a.clay:
        clay_override()
    cam = make_camera(a)
    pts = world_points(objs)
    dist, target = frame(cam, pts, a.azimuth, a.elevation, a.fill)
    log(f"engine={a.engine} device={device} res={bpy.context.scene.render.resolution_x}x"
        f"{bpy.context.scene.render.resolution_y} lens={a.lens}mm cam_dist={dist:.3f}m tris={src_stats['tris']}")
    outputs, timings = {}, {}
    if not a.no_hero:
        t = time.time()
        outputs["hero"] = write_outputs(a, render_frame(a, "hero", meshes, floor, tmpdir), "clay" if a.clay else "hero")
        timings["hero_s"] = round(time.time() - t, 1)
        log("hero", outputs["hero"], f"{timings['hero_s']} s")
    if a.closeup > 0:
        h = hi.z - lo.z
        top_pts = pts[pts[:, 2] >= hi.z - h * a.closeup]
        res_keep = (bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y)
        s = bpy.context.scene
        s.render.resolution_x = s.render.resolution_y = min(a.res, 1024)
        for nm, az in (("closeup_front", 0.0), ("closeup_back", 180.0)):
            frame(cam, top_pts, az, 5.0, 0.85)
            outputs[nm] = write_outputs(a, render_frame(a, nm, meshes, floor, tmpdir), nm)
        s.render.resolution_x, s.render.resolution_y = res_keep
        frame(cam, pts, a.azimuth, a.elevation, a.fill)
    if a.turntable > 0:
        s = bpy.context.scene
        ttdir = os.path.join(a.out, "turntable")
        os.makedirs(ttdir, exist_ok=True)
        if a.engine == "cycles":
            s.cycles.samples = a.tt_samples or max(16, (a.samples or 128) // 4)
        else:
            s.eevee.taa_render_samples = a.tt_samples or max(16, (a.samples or 64) // 2)
        frame(cam, swept(pts), a.azimuth, a.elevation, a.fill)  # holds for every angle
        t = time.time()
        frames = []
        base_rot = turn.rotation_euler.z
        for i in range(a.turntable):
            turn.rotation_euler.z = base_rot + 2 * math.pi * i / a.turntable
            bpy.context.view_layer.update()
            name = f"tt_{i + 1:04d}"
            dst = os.path.join(ttdir, name + ".png")
            if os.path.exists(dst) and os.path.getsize(dst) > 0:
                frames.append(dst)
                continue  # resumable
            layers = render_frame(a, name, meshes, floor, tmpdir)
            if a.transparent:
                save_png(to_rgba(layers, a.shadow), dst)
            else:
                save_png(composite_bg(layers, hex_to_rgb(a.bg), a.shadow), dst, alpha=False)
            frames.append(dst)
            log(f"turntable {i + 1}/{a.turntable}")
        turn.rotation_euler.z = base_rot
        timings["turntable_s"] = round(time.time() - t, 1)
        outputs["turntable"] = {"dir": ttdir, "frames": len(frames)}
        ff = shutil.which("ffmpeg")
        if ff and a.turntable >= 24:
            mp4 = os.path.join(a.out, "turntable.mp4")
            subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", "24", "-i",
                            os.path.join(ttdir, "tt_%04d.png"), "-c:v", "libx264", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", mp4])
            if os.path.exists(mp4):
                outputs["turntable"]["mp4"] = mp4
    shutil.rmtree(tmpdir, ignore_errors=True)
    report = {
        "model": os.path.abspath(a.model), "source_stats": src_stats, "scale": scale_note,
        "dimensions_m": [round(v, 4) for v in dims], "processing": proc_notes, "exported": exported,
        "engine": a.engine, "device": device, "samples": a.samples or (128 if a.engine == "cycles" else 64),
        "view_transform": bpy.context.scene.view_settings.view_transform,
        "look": bpy.context.scene.view_settings.look, "lens_mm": a.lens,
        "camera": {"azimuth": a.azimuth, "elevation": a.elevation, "distance_m": round(dist, 4), "fill": a.fill},
        "lighting": " + ".join(x for x in (("hdri:" + os.path.basename(a.hdri)) if a.hdri else "",
                                            "3-point area (key/fill/rim)" if lights else "") if x),
        "shadow": a.shadow,
        "bg": None if a.transparent else a.bg, "clay": a.clay, "outputs": outputs, "timings": timings,
        "total_s": round(time.time() - t0, 1), "blender": bpy.app.version_string,
    }
    with open(os.path.join(a.out, "render_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    log("report", os.path.join(a.out, "render_report.json"), f"total {report['total_s']} s")
    if a.provenance:
        settings = {k: report[k] for k in ("engine", "samples", "view_transform", "look", "lens_mm", "camera",
                                           "lighting", "shadow", "bg", "clay", "scale", "processing")}
        settings.update({"res": a.res, "aspect": a.aspect, "exposure": a.exposure,
                         "hdri_strength": a.hdri_strength, "hdri_rot": a.hdri_rot})
        lp = write_provenance(a, outputs, settings)
        if lp:
            log("provenance", lp)


if __name__ == "__main__":
    main()
