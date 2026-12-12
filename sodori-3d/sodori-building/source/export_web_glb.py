"""
Export out/model.blend to a clean, browser-ready glTF Binary (web/sodori-building.glb)
with named section nodes (10_plinth..70_tree), glTF-native PBR materials converted from
Blender procedural trees, and web/manifest.json.
"""
import json
import os
import bpy
from mathutils import Vector

OUT_DIR = "/home/antigravity/sodori-building-project/web"
GLB_PATH = os.path.join(OUT_DIR, "sodori-building.glb")
MANIFEST_PATH = os.path.join(OUT_DIR, "manifest.json")
os.makedirs(OUT_DIR, exist_ok=True)

KEEP_SECTIONS = [
    "10_plinth",
    "20_building_shell",
    "30_facade_openings",
    "40_plan_1f",
    "50_plan_2f",
    "60_car",
    "70_tree",
]

# Remove non-shipping collections (studio set, camera rig, stand-in)
for col in list(bpy.data.collections):
    if col.name not in KEEP_SECTIONS and col.name != "Scene Collection":
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)

# Remove stray lights/cameras/empties not part of our 7 sections
keep_objs = set()
for sec_name in KEEP_SECTIONS:
    col = bpy.data.collections.get(sec_name)
    if col:
        for obj in col.objects:
            keep_objs.add(obj)

root = bpy.data.objects.get("SODORI_BUILDING")
if root:
    keep_objs.add(root)
for obj in list(bpy.data.objects):
    if obj not in keep_objs:
        bpy.data.objects.remove(obj, do_unlink=True)


def extract_color_from_node(node, visited=None):
    if visited is None:
        visited = set()
    if node in visited:
        return None
    visited.add(node)
    if node.type == "VALTORGB":
        elems = node.color_ramp.elements
        if elems:
            mid = elems[len(elems) // 2].color
            return (mid[0], mid[1], mid[2], 1.0)
    if node.type == "MIX" and node.data_type == "RGBA":
        a = node.inputs[6].default_value
        b = node.inputs[7].default_value
        return ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5, 1.0)
    if node.type == "RGB":
        c = node.outputs[0].default_value
        return (c[0], c[1], c[2], 1.0)
    for inp in node.inputs:
        if inp.is_linked:
            c = extract_color_from_node(inp.links[0].from_node, visited)
            if c is not None:
                return c
    return None


def flatten_material_for_gltf(mat):
    """Convert procedural Blender node trees into crisp glTF-native Principled BSDF."""
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    mix_sh = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not out:
        return

    name_l = mat.name.lower()
    # Handle our MixShader thin glass (Transparent + Glossy) -> glTF Principled translucent reflective glass
    if bsdf is None and mix_sh is not None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        if "car" in name_l:
            bsdf.inputs["Base Color"].default_value = (0.04, 0.06, 0.07, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.05
            bsdf.inputs["Alpha"].default_value = 0.78
        else:
            bsdf.inputs["Base Color"].default_value = (0.06, 0.09, 0.11, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.06
            bsdf.inputs["Alpha"].default_value = 0.42
        bsdf.inputs["Metallic"].default_value = 0.10
        bsdf.inputs["IOR"].default_value = 1.50
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "BLEND"
        return

    if bsdf is None:
        return

    # Extract resolved base color, roughness, metallic before stripping procedural links
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in and bc_in.is_linked:
        c = extract_color_from_node(bc_in.links[0].from_node)
        if c is None:
            c = (0.6, 0.6, 0.58, 1.0)
        for lk in list(bc_in.links):
            nt.links.remove(lk)
        bc_in.default_value = c

    r_in = bsdf.inputs.get("Roughness")
    if r_in and r_in.is_linked:
        val = 0.55
        if "brass" in name_l or "chrome" in name_l or "rim" in name_l:
            val = 0.22
        elif "paint" in name_l:
            val = 0.20
        elif "glass" in name_l:
            val = 0.05
        elif "birch_floor" in name_l or "oak" in name_l:
            val = 0.42
        for lk in list(r_in.links):
            nt.links.remove(lk)
        r_in.default_value = val

    for inp_name in ("Normal", "Metallic", "Coat Roughness", "Subsurface Weight"):
        inp = bsdf.inputs.get(inp_name)
        if inp and inp.is_linked:
            for lk in list(inp.links):
                nt.links.remove(lk)

    # Ensure birch leaves & foliage are double-sided in WebGL
    if any(k in name_l for k in ("leaf", "foliage", "bloom", "petal")):
        mat.use_backface_culling = False


for mat in bpy.data.materials:
    flatten_material_for_gltf(mat)

# Create clean named section parent empties under SODORI_BUILDING so Three.js can explode/highlight by section!
if root is None:
    root = bpy.data.objects.new("SODORI_BUILDING", None)
    bpy.context.scene.collection.objects.link(root)

manifest = {
    "name": "Nordic Olive Timber & Brass Building with Rooftop 1F & 2F Floor Plans",
    "glb": "sodori-building.glb",
    "root": "SODORI_BUILDING",
    "total_triangles": 0,
    "sections": [],
}

SECTION_LABELS = {
    "10_plinth": {"label": "기단 · 보도 · 차도", "en": "Plinth & Site", "explode": [0.0, 0.0, -0.8]},
    "20_building_shell": {"label": "2층 올리브 목조 외벽 & 황동 트림", "en": "Building Shell", "explode": [0.0, 0.0, 0.0]},
    "30_facade_openings": {"label": "전면 문 · 창문 · 목재 화단", "en": "Facade & Flowerbed", "explode": [0.0, -2.2, 0.0]},
    "40_plan_1f": {"label": "지붕 1층 3D 도면", "en": "1F Floor Plan", "explode": [-1.2, 0.0, 2.4]},
    "50_plan_2f": {"label": "지붕 2층 3D 도면", "en": "2F Floor Plan", "explode": [1.2, 0.0, 2.4]},
    "60_car": {"label": "박스형 노르딕 세단", "en": "Nordic Sedan", "explode": [1.8, -1.0, 0.0]},
    "70_tree": {"label": "긴 자작나무", "en": "Silver Birch Tree", "explode": [1.8, 1.2, 0.0]},
}

for idx, sec_name in enumerate(KEEP_SECTIONS):
    col = bpy.data.collections.get(sec_name)
    if not col:
        continue
    sec_empty = bpy.data.objects.new(sec_name, None)
    bpy.context.scene.collection.objects.link(sec_empty)
    sec_empty.parent = root

    tris = 0
    objs = 0
    bb_min = Vector((1e9, 1e9, 1e9))
    bb_max = Vector((-1e9, -1e9, -1e9))
    for obj in list(col.objects):
        if obj.type == "MESH":
            obj.parent = sec_empty
            objs += 1
            dg = bpy.context.evaluated_depsgraph_get()
            ev = obj.evaluated_get(dg)
            me = ev.to_mesh()
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            for v in me.vertices:
                w = obj.matrix_world @ v.co
                for k in range(3):
                    bb_min[k] = min(bb_min[k], w[k])
                    bb_max[k] = max(bb_max[k], w[k])
            ev.to_mesh_clear()

    manifest["total_triangles"] += tris
    meta = SECTION_LABELS[sec_name]
    manifest["sections"].append({
        "id": sec_name,
        "order": idx,
        "label": meta["label"],
        "en": meta["en"],
        "objects": objs,
        "triangles": tris,
        "explode_blender": meta["explode"],
        "bounds_min": [round(x, 3) for x in bb_min],
        "bounds_max": [round(x, 3) for x in bb_max],
    })

# Export GLB (Blender Y-up conversion enabled by default for Three.js)
bpy.ops.export_scene.gltf(
    filepath=GLB_PATH,
    export_format="GLB",
    use_selection=False,
    export_apply=True,
    export_yup=True,
    export_materials="EXPORT",
    export_normals=True,
    export_texcoords=False,
    export_draco_mesh_compression_enable=False,
)

with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print(f"[web-export] Saved {GLB_PATH} ({os.path.getsize(GLB_PATH)/1024/1024:.2f} MB), total_tris={manifest['total_triangles']}")
