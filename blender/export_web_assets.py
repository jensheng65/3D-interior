"""Prepare PBR textures/UVs in Blender MCP and export C_Unit_v2.glb + c_unit_nav.json."""

import json
import math
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

REPO_ROOT = Path("/home/antigravity/jensheng65/3D-interior")
MODELS_DIR = REPO_ROOT / "public" / "models"
TEX_DIR = REPO_ROOT / "blender" / "generated_textures"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)

# 1. Ensure C_Unit_RoomTour_v2.blend is open and target 01_ROOM_TOUR
if "01_ROOM_TOUR" not in bpy.data.scenes:
    bpy.ops.wm.open_mainfile(filepath=str(REPO_ROOT / "blender" / "C_Unit_RoomTour_v2.blend"))
scene = bpy.data.scenes["01_ROOM_TOUR"]
bpy.context.window.scene = scene

# Switch render engine to EEVEE for fast headless cloud previews without OIDN dependency
for sc in bpy.data.scenes:
    if sc.name in ("01_ROOM_TOUR", "02_DOLLHOUSE"):
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = 32
        sc.eevee.use_gtao = True
        sc.eevee.gtao_distance = 0.6


def make_oak_texture(out_path: Path, w: int = 512, h: int = 512) -> Path:
    rng = np.random.default_rng(42)
    base = np.zeros((h, w, 3), dtype=np.float32)
    plank_w = w // 4
    y_coords = np.linspace(0, 1, h, endpoint=False)[:, None]
    for p in range(4):
        x0, x1 = p * plank_w, (p + 1) * plank_w
        tone = rng.uniform(0.93, 1.07)
        r0, g0, b0 = 0.69 * tone, 0.53 * tone, 0.35 * tone
        grain = (
            np.sin((y_coords * 26.0 + rng.uniform(0, 6)) + 0.35 * np.sin(y_coords * 7.0)) * 0.035
            + rng.normal(0, 0.012, (h, x1 - x0))
        )
        base[:, x0:x1, 0] = np.clip(r0 + grain, 0, 1)
        base[:, x0:x1, 1] = np.clip(g0 + grain * 0.85, 0, 1)
        base[:, x0:x1, 2] = np.clip(b0 + grain * 0.65, 0, 1)
        # vertical plank seam
        base[:, x0:x0 + 2, :] *= 0.72
        # horizontal plank joint staggered
        joint_y = int(((p * 0.37 + 0.21) % 1.0) * h)
        base[joint_y:joint_y + 2, x0:x1, :] *= 0.75
    img = Image.fromarray((base * 255).astype(np.uint8), "RGB")
    img.save(out_path)
    return out_path


def make_tile_texture(out_path: Path, rgb: tuple[float, float, float], grout: float, size: int = 512, grid: int = 2) -> Path:
    rng = np.random.default_rng(108)
    arr = np.zeros((size, size, 3), dtype=np.float32)
    noise = rng.normal(0, 0.012, (size, size, 1))
    for c in range(3):
        arr[:, :, c] = np.clip(rgb[c] + noise[:, :, 0], 0, 1)
    step = size // grid
    for i in range(grid):
        pos = i * step
        arr[pos:pos + 3, :, :] = grout
        arr[:, pos:pos + 3, :] = grout
    img = Image.fromarray((arr * 255).astype(np.uint8), "RGB")
    img.save(out_path)
    return out_path


oak_tex_path = make_oak_texture(TEX_DIR / "oak_planks.png")
porcelain_tex_path = make_tile_texture(TEX_DIR / "warm_porcelain.png", (0.72, 0.71, 0.67), 0.56, grid=2)
balcony_tex_path = make_tile_texture(TEX_DIR / "balcony_charcoal.png", (0.25, 0.28, 0.30), 0.16, grid=4)


def assign_image_to_material(mat_name: str, img_path: Path, roughness: float) -> None:
    mat = bpy.data.materials.get(mat_name)
    if not mat:
        return
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    if not bsdf:
        return
    # Remove non-glTF procedural links into Base Color
    for link in list(bsdf.inputs["Base Color"].links):
        links.remove(link)
    tex_node = nodes.new("ShaderNodeTexImage")
    tex_node.image = bpy.data.images.load(str(img_path), check_existing=True)
    links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness


assign_image_to_material("Light natural oak", oak_tex_path, 0.58)
assign_image_to_material("Warm grey porcelain", porcelain_tex_path, 0.45)
assign_image_to_material("Balcony charcoal tile", balcony_tex_path, 0.68)

# Make Clear glazing glTF-friendly alpha blend so windows/screens look crisp in WebGL
glass_mat = bpy.data.materials.get("Clear glazing")
if glass_mat and glass_mat.use_nodes:
    glass_mat.blend_method = "BLEND"
    bsdf = glass_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.74, 0.88, 0.93, 1.0)
        bsdf.inputs["Alpha"].default_value = 0.26
        bsdf.inputs["Roughness"].default_value = 0.08
        bsdf.inputs["Metallic"].default_value = 0.1

# Generate world-space planar/box UVs on floor & tile meshes so textures tile at real-world meter scale
for obj in scene.objects:
    if obj.type != "MESH" or not obj.data:
        continue
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    mw = obj.matrix_world
    scale = 0.65  # ~1.5m repeat
    for poly in mesh.polygons:
        n_world = (mw.to_3x3() @ poly.normal).normalized()
        for loop_idx in poly.loop_indices:
            v_world = mw @ mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            if abs(n_world.z) > 0.7:
                uv_layer[loop_idx].uv = (v_world.x * scale, v_world.y * scale)
            elif abs(n_world.x) > abs(n_world.y):
                uv_layer[loop_idx].uv = (v_world.y * scale, v_world.z * scale)
            else:
                uv_layer[loop_idx].uv = (v_world.x * scale, v_world.z * scale)

# Tag every object with its collection name in custom properties (exported as glTF extras / userData!)
col_lookup = {}
for col in bpy.data.collections:
    for o in col.objects:
        col_lookup.setdefault(o.name, []).append(col.name)

for o in scene.objects:
    cols_for_obj = col_lookup.get(o.name, [])
    o["collections_csv"] = ",".join(cols_for_obj)
    o["is_ceiling"] = any("05_Ceilings" in c for c in cols_for_obj)
    o["is_lintel"] = any("lintel" in c.lower() for c in cols_for_obj) or ("lintel" in o.name.lower())

# Extract exact navigation & collision data in Blender world coordinates (X right, Y up-plan, Z up-height)
# Note: glTF exports Blender (x, y, z) -> Three.js (x, z_three = -y_blender? Wait: glTF +Y up maps:
# Blender X -> glTF +X, Blender Z -> glTF +Y, Blender Y -> glTF -Z!)
# Let's verify exact mapping and store BOTH Blender coords and Three.js coords!
# Standard Blender glTF exporter (+Y Up):
# x_gltf = x_bl
# y_gltf = z_bl
# z_gltf = -y_bl

ROOM_LABELS_ZH = {
    "Living_Dining": "客餐廳",
    "Kitchen": "廚房",
    "Bedroom_01": "主臥",
    "Bedroom_02": "次臥（北）",
    "Bedroom_03": "次臥（南）",
    "Bathroom_01_Ensuite": "① 主臥套衛",
    "Bathroom_02_Shared": "② 公用浴室",
    "Balcony": "陽台",
}

floors_nav = []
for o in bpy.data.collections["01_Floors"].objects:
    if o.type != "MESH":
        continue
    mw = o.matrix_world
    # Top face vertices have z_world close to 0.0
    top_verts = []
    n_half = len(o.data.vertices) // 2
    # In build_c_unit.py: slab() creates bottom verts [:n] at z=-0.15 and top verts [n:] at z=0.0 in order!
    for v in o.data.vertices[n_half:]:
        vw = mw @ v.co
        # Three.js (x, z) horizontal plane: x_three = vw.x, z_three = -vw.y
        top_verts.append([round(vw.x, 4), round(-vw.y, 4)])
    room_key = o.get("room", o.name.split(" / ")[0])
    cx = sum(p[0] for p in top_verts) / len(top_verts)
    cz = sum(p[1] for p in top_verts) / len(top_verts)
    floors_nav.append({
        "name": room_key,
        "label": ROOM_LABELS_ZH.get(room_key, room_key),
        "polygon_xz": top_verts,
        "center_xz": [round(cx, 4), round(cz, 4)],
    })

# Extract Oriented Bounding Boxes (OBB) in horizontal plane for all human-height obstacles
obstacles = []
OBSTACLE_COLS = {"02_Walls", "04_Fixed_Fixtures"}
EXTRA_OBSTACLE_PREFIXES = (
    "Entry dark door",
    "Balcony sliding leaf",
    "Shower screen",
    "Shared shower glass screen",
    "Balcony railing",
)

for o in scene.objects:
    if o.type != "MESH" or not o.data or len(o.data.vertices) == 0:
        continue
    cols_set = set(col_lookup.get(o.name, []))
    is_cand = bool(cols_set & OBSTACLE_COLS) or o.name.startswith(EXTRA_OBSTACLE_PREFIXES)
    if not is_cand:
        continue
    if "tile lining" in o.name.lower() or "splashback" in o.name.lower() or "mirror" in o.name.lower():
        continue
    if "upper cabinets" in o.name.lower() or "upper door" in o.name.lower() or "range hood" in o.name.lower():
        continue
    if "shower head" in o.name.lower() or "shower tray" in o.name.lower():
        continue

    mw = o.matrix_world
    world_verts = [mw @ v.co for v in o.data.vertices]
    z_min = min(v.z for v in world_verts)
    z_max = max(v.z for v in world_verts)

    # Ignore overhead lintels (z_min >= 1.95) and low floor trims/trays (z_max <= 0.12)
    if z_min >= 1.95 or z_max <= 0.12:
        continue

    # Compute local bounds + world transform in Three.js XZ plane
    local_xs = [v.co.x for v in o.data.vertices]
    local_ys = [v.co.y for v in o.data.vertices]
    lx0, lx1 = min(local_xs), max(local_xs)
    ly0, ly1 = min(local_ys), max(local_ys)
    local_center = Vector(((lx0 + lx1) * 0.5, (ly0 + ly1) * 0.5, (z_min + z_max) * 0.5))
    world_center = mw @ local_center

    # Local X and Y axes mapped into Three.js (x, z) = (bl_x, -bl_y)
    ax_bl = (mw.to_3x3() @ Vector((1, 0, 0)))
    ay_bl = (mw.to_3x3() @ Vector((0, 1, 0)))
    hx = (lx1 - lx0) * 0.5 * ax_bl.xy.length
    hz = (ly1 - ly0) * 0.5 * ay_bl.xy.length

    # Unit axis u in Three.js XZ for local X: (ax_bl.x, -ax_bl.y)
    ux_len = math.hypot(ax_bl.x, -ax_bl.y) or 1.0
    ux, uz = ax_bl.x / ux_len, (-ax_bl.y) / ux_len

    obstacles.append({
        "name": o.name,
        "cx": round(world_center.x, 4),
        "cz": round(-world_center.y, 4),
        "hx": round(hx, 4),
        "hz": round(hz, 4),
        "ux": round(ux, 5),
        "uz": round(uz, 5),
        "yMin": round(z_min, 4),
        "yMax": round(z_max, 4),
    })

# Verify route waypoints from route.json against our obstacle OBBs in Three.js XZ!
S_SCALE = 1.1487522872658036
raw_route = json.loads((REPO_ROOT / "blender" / "route.json").read_text())
route_three = []
route_collisions = []
RADIUS = 0.18
for t_sec, rx, ry, lx, ly in raw_route:
    px, pz = rx * S_SCALE, -ry * S_SCALE
    tx, tz = lx * S_SCALE, -ly * S_SCALE
    route_three.append({
        "t": t_sec,
        "x": round(px, 4),
        "z": round(pz, 4),
        "lookX": round(tx, 4),
        "lookZ": round(tz, 4),
    })
    for ob in obstacles:
        dx = px - ob["cx"]
        dz = pz - ob["cz"]
        # Project onto OBB axes u=(ux, uz) and v=(-uz, ux)
        local_u = dx * ob["ux"] + dz * ob["uz"]
        local_v = -dx * ob["uz"] + dz * ob["ux"]
        if abs(local_u) < ob["hx"] + RADIUS and abs(local_v) < ob["hz"] + RADIUS:
            route_collisions.append((t_sec, ob["name"]))

# Compute overall apartment bounding box in Three.js XZ
all_fx = [p[0] for f in floors_nav for p in f["polygon_xz"]]
all_fz = [p[1] for f in floors_nav for p in f["polygon_xz"]]
bounds_xz = {
    "minX": round(min(all_fx), 4),
    "maxX": round(max(all_fx), 4),
    "minZ": round(min(all_fz), 4),
    "maxZ": round(max(all_fz), 4),
    "centerX": round((min(all_fx) + max(all_fx)) * 0.5, 4),
    "centerZ": round((min(all_fz) + max(all_fz)) * 0.5, 4),
    "ceilingHeight": 2.75,
}

nav_data = {
    "unitName": "C 戶（兩間浴室修正版｜約 21.4 坪）",
    "bounds": bounds_xz,
    "spawn": {
        "x": round(1.25 * S_SCALE, 4),
        "z": round(-1.10 * S_SCALE, 4),
        "yaw": 0.0,
    },
    "rooms": floors_nav,
    "obstacles": obstacles,
    "tourRoute": route_three,
}

(MODELS_DIR / "c_unit_nav.json").write_text(json.dumps(nav_data, ensure_ascii=False, indent=2))

# Export glTF (.glb) of 01_ROOM_TOUR (only mesh objects, excluding cameras/lights/annotations)
export_cols = {
    "01_Floors",
    "02_Walls",
    "03_Doors_Windows",
    "04_Fixed_Fixtures",
    "05_Ceilings_HIDE_for_dollhouse",
    "Wall lintels / omitted in plan",
}
exported_count = 0
for o in bpy.data.objects:
    o.select_set(False)
for o in scene.objects:
    if o.type == "MESH" and (set(col_lookup.get(o.name, [])) & export_cols):
        o.select_set(True)
        exported_count += 1

glb_path = MODELS_DIR / "C_Unit_v2.glb"
bpy.ops.export_scene.gltf(
    filepath=str(glb_path),
    export_format="GLB",
    use_selection=True,
    use_active_scene=True,
    export_apply=True,
    export_extras=True,
    export_yup=True,
    export_materials="EXPORT",
)

print(f"EXPORTED_MESHES={exported_count}")
print(f"GLB_BYTES={glb_path.stat().st_size}")
print(f"OBSTACLES={len(obstacles)} FLOORS={len(floors_nav)}")
print(f"ROUTE_COLLISIONS={route_collisions}")
print(f"BOUNDS={bounds_xz}")
