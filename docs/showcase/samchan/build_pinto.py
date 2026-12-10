"""Procedural Thai enamel tiffin carrier (pinto) for the SAMCHAN showcase. Blender 5.x, headless:
blender -b --factory-startup -P build_pinto.py -- out.glb
"""
import bpy, sys, math

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgb, rough, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if coat:  # enamel: orange-peel bump + slight roughness variation, so it reads as fired glass, not plastic
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = 900.0
        tex.inputs["Detail"].default_value = 4.0
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.035
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.inputs["To Min"].default_value = rough * 0.7; rmap.inputs["To Max"].default_value = rough * 1.6
        tex2 = nt.nodes.new("ShaderNodeTexNoise"); tex2.inputs["Scale"].default_value = 40.0
        nt.links.new(tex2.outputs["Fac"], rmap.inputs["Value"])
        nt.links.new(rmap.outputs["Result"], b.inputs["Roughness"])
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


CREAM = mat("enamel_cream", srgb("#E4D9C0"), 0.3, coat=0.5)
GREEN = mat("enamel_green", srgb("#0F3D27"), 0.3, coat=0.5)
STEEL = mat("stainless", srgb("#8F9397"), 0.34, metal=1.0)

R, H, GAP = 0.075, 0.062, 0.004
parts = []


def cyl(r, depth, z, m, verts=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=(0, 0, z))
    o = bpy.context.object
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    mod = o.modifiers.new("bevel", "BEVEL"); mod.width = 0.0025; mod.segments = 3
    parts.append(o)
    return o


def torus(R_, r_, z, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r_, location=(0, 0, z),
                                     major_segments=96, minor_segments=16)
    o = bpy.context.object
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    parts.append(o)


z = 0.0
for i in range(3):
    cyl(R, H, z + H / 2, CREAM)
    torus(R + 0.0005, 0.0032, z + H - 0.002, GREEN)   # enamel rim line, the brand's device
    torus(R - 0.004, 0.0022, z + 0.003, STEEL)        # foot ring
    z += H + GAP

# lid: shallow dome + knob
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=R, location=(0, 0, z))
lid = bpy.context.object
lid.scale = (1, 1, 0.28)
lid.data.materials.append(CREAM)
bpy.ops.object.shade_smooth()
parts.append(lid)
torus(R + 0.0005, 0.0032, z + 0.001, GREEN)
cyl(0.012, 0.012, z + R * 0.28 + 0.004, GREEN, 48)

top = z + R * 0.28
# side rails: flat steel bars on both sides running from the bottom tier to above the lid
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * (R + 0.006), 0, (top + 0.03) / 2))
    bar = bpy.context.object
    bar.scale = (0.004, 0.016, top + 0.03)
    bar.data.materials.append(STEEL)
    mod = bar.modifiers.new("bevel", "BEVEL"); mod.width = 0.0012; mod.segments = 2
    parts.append(bar)
    for k in range(3):  # clips at each tier
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * (R + 0.0095), 0, k * (H + GAP) + H * 0.62))
        clip = bpy.context.object
        clip.scale = (0.004, 0.022, 0.014)
        clip.data.materials.append(STEEL)
        mod = clip.modifiers.new("bevel", "BEVEL"); mod.width = 0.0015; mod.segments = 2
        parts.append(clip)

# carry handle: flat bent strap like the real thing (synthetic ref 19): rails rise, step in, cross over the lid
ht = top + 0.03
def bar(loc, scale):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = scale; o.data.materials.append(STEEL)
    mod = o.modifiers.new("bevel", "BEVEL"); mod.width = 0.001; mod.segments = 2
    parts.append(o)
for sx in (-1, 1):
    bar((sx * (R * 0.55), 0, ht + 0.012), (0.004, 0.016, 0.024))                     # inner riser
    bar((sx * (R * 0.55 + (R + 0.006 - R * 0.55) / 2), 0, ht), (R + 0.006 - R * 0.55 + 0.004, 0.016, 0.004))  # shoulder
bar((0, 0, ht + 0.024), (R * 1.1 + 0.004, 0.022, 0.005))                                  # grip
for o in parts:
    for m in o.modifiers:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=m.name)

bpy.ops.export_scene.gltf(filepath=out, export_format="GLB")
print("wrote", out, "parts", len(parts))
