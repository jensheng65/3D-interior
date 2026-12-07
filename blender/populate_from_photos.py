"""Populate C_Unit_RoomTour_v2 with real furniture, cabinetry, lighting, AC units, curtains, and finishes from IMG_3179..IMG_3193."""

import json
import math
import os
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

REPO_ROOT = Path("/home/antigravity/jensheng65/3D-interior")
BLENDER_DIR = REPO_ROOT / "blender"
MODELS_DIR = REPO_ROOT / "public" / "models"
TEX_DIR = BLENDER_DIR / "generated_textures"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)

# 1. Start cleanly from base C_Unit_RoomTour_v2.blend (rebuild base first if already modified so script is 100% idempotent)
bpy.ops.wm.open_mainfile(filepath=str(BLENDER_DIR / "C_Unit_RoomTour_v2.blend"))
scene = bpy.data.scenes["01_ROOM_TOUR"]
bpy.context.window.scene = scene

S = 1.1487522872658036
H = 2.75
ROOT = bpy.data.objects["C_UNIT | estimated 21.4 ping | scale XY to recalibrate"]

# Remove previous 09_Photo_Furniture / photo ceiling items if re-running idempotently
old_furn_col = bpy.data.collections.get("09_Photo_Furniture")
if old_furn_col:
    for o in list(old_furn_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_furn_col)

for o in list(bpy.data.objects):
    if o.get("from_photos"):
        bpy.data.objects.remove(o, do_unlink=True)

furn_col = bpy.data.collections.new("09_Photo_Furniture")
scene.collection.children.link(furn_col)
for sname in ("02_DOLLHOUSE", "03_PLAN_CHECK"):
    if sname in bpy.data.scenes and furn_col.name not in bpy.data.scenes[sname].collection.children:
        bpy.data.scenes[sname].collection.children.link(furn_col)

ceil_col = bpy.data.collections["05_Ceilings_HIDE_for_dollhouse"]


# --- Procedural Photo-Matched Textures ---
def save_oak_tex(path: Path) -> Path:
    rng = np.random.default_rng(42)
    h, w = 512, 512
    arr = np.zeros((h, w, 3), dtype=np.float32)
    plank_w = w // 5
    y = np.linspace(0, 1, h, endpoint=False)[:, None]
    for p in range(5):
        x0, x1 = p * plank_w, (p + 1) * plank_w
        tone = rng.uniform(0.95, 1.05)
        r0, g0, b0 = 0.74 * tone, 0.61 * tone, 0.45 * tone
        grain = np.sin(y * 30.0 + rng.uniform(0, 6)) * 0.028 + rng.normal(0, 0.01, (h, x1 - x0))
        arr[:, x0:x1, 0] = np.clip(r0 + grain, 0, 1)
        arr[:, x0:x1, 1] = np.clip(g0 + grain * 0.88, 0, 1)
        arr[:, x0:x1, 2] = np.clip(b0 + grain * 0.70, 0, 1)
        arr[:, x0:x0 + 2, :] *= 0.82
        jy = int(((p * 0.39 + 0.17) % 1.0) * h)
        arr[jy:jy + 2, x0:x1, :] *= 0.85
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


def save_grid_tile_tex(path: Path, rgb, grout_rgb, grid=2, streak=0.015) -> Path:
    rng = np.random.default_rng(99)
    sz = 512
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    y = np.linspace(0, 1, sz)[:, None]
    x = np.linspace(0, 1, sz)[None, :]
    vein = np.sin(x * 12.0 + np.sin(y * 9.0) * 1.6) * streak + rng.normal(0, 0.008, (sz, sz))
    for c in range(3):
        arr[:, :, c] = np.clip(rgb[c] + vein, 0, 1)
    step = sz // grid
    for i in range(grid):
        p = i * step
        arr[p:p + 3, :, :] = grout_rgb
        arr[:, p:p + 3, :] = grout_rgb
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


def save_travertine_tex(path: Path) -> Path:
    rng = np.random.default_rng(7)
    h, w = 512, 512
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    bands = (
        0.045 * np.sin(y * 34.0 + 0.4 * np.sin(x * 8.0))
        + 0.025 * np.sin(y * 83.0 + x * 3.0)
        + rng.normal(0, 0.01, (h, w))
    )
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[:, :, 0] = np.clip(0.79 + bands, 0, 1)
    arr[:, :, 1] = np.clip(0.72 + bands * 0.9, 0, 1)
    arr[:, :, 2] = np.clip(0.61 + bands * 0.75, 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


def save_blue_mosaic_tex(path: Path) -> Path:
    sz = 512
    img = Image.new("RGB", (sz, sz), (84, 98, 104))
    drw = ImageDraw.Draw(img)
    cols, rows = 16, 6
    cw, rh = sz / cols, sz / rows
    rng = np.random.default_rng(23)
    for r in range(rows):
        for c in range(cols):
            d = int(rng.integers(-12, 13))
            col = (max(0, 74 + d), max(0, 92 + d), max(0, 100 + d))
            drw.rectangle([c * cw + 2, r * rh + 2, (c + 1) * cw - 1, (r + 1) * rh - 1], fill=col)
    img.save(path)
    return path


def save_yellow_rug_tex(path: Path) -> Path:
    h, w = 512, 256
    img = Image.new("RGB", (w, h), (218, 208, 184))
    drw = ImageDraw.Draw(img)
    # Lower 58% bright yellow woven plaid (IMG_3181), upper 42% cream diagonal stripe
    split_y = int(h * 0.42)
    for y in range(0, split_y, 14):
        drw.line([(0, y), (w, y + 28)], fill=(175, 162, 138), width=4)
    drw.rectangle([0, split_y, w, h], fill=(214, 202, 38))
    for y in range(split_y, h, 26):
        drw.rectangle([0, y, w, y + 6], fill=(156, 150, 98))
    for x in range(18, w, 42):
        drw.line([(x, split_y), (x, h)], fill=(182, 174, 62), width=3)
    img.save(path)
    return path


def save_dining_stone_tex(path: Path) -> Path:
    h, w = 512, 512
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    # Diagonal/linear warm grey & cream travertine bands matching IMG_3184
    diag = x * 0.85 + y * 0.52
    stripes = (
        0.095 * np.sin(diag * 24.0)
        + 0.055 * np.sin(diag * 53.0 + 1.1)
        + 0.025 * np.cos(diag * 110.0)
    )
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[:, :, 0] = np.clip(0.80 + stripes, 0.55, 0.96)
    arr[:, :, 1] = np.clip(0.76 + stripes * 0.95, 0.52, 0.94)
    arr[:, :, 2] = np.clip(0.72 + stripes * 0.90, 0.48, 0.91)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


def save_walnut_tex(path: Path) -> Path:
    rng = np.random.default_rng(77)
    h, w = 512, 512
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    grain = 0.04 * np.sin(y * 55.0 + 0.6 * np.sin(x * 9.0)) + rng.normal(0, 0.012, (h, w))
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[:, :, 0] = np.clip(0.42 + grain, 0, 1)
    arr[:, :, 1] = np.clip(0.31 + grain * 0.85, 0, 1)
    arr[:, :, 2] = np.clip(0.22 + grain * 0.70, 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


def save_sage_sofa_tex(path: Path) -> Path:
    """Sage/olive-moss green woven fabric matching IMG_3211 & IMG_3210."""
    rng = np.random.default_rng(3211)
    sz = 256
    y = np.linspace(0, 1, sz)[:, None]
    x = np.linspace(0, 1, sz)[None, :]
    weave = 0.014 * np.sin(x * 160.0) * np.sin(y * 160.0) + rng.normal(0, 0.020, (sz, sz))
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    arr[:, :, 0] = np.clip(0.49 + weave, 0, 1)
    arr[:, :, 1] = np.clip(0.51 + weave, 0, 1)
    arr[:, :, 2] = np.clip(0.37 + weave * 0.85, 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


def save_cream_rug_tex(path: Path) -> Path:
    """Warm oatmeal/linen woven area rug matching IMG_3184 & IMG_3185."""
    rng = np.random.default_rng(3185)
    sz = 256
    y = np.linspace(0, 1, sz)[:, None]
    x = np.linspace(0, 1, sz)[None, :]
    weave = 0.015 * np.sin(x * 120.0) + 0.012 * np.sin(y * 90.0) + rng.normal(0, 0.015, (sz, sz))
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    arr[:, :, 0] = np.clip(0.76 + weave, 0, 1)
    arr[:, :, 1] = np.clip(0.73 + weave, 0, 1)
    arr[:, :, 2] = np.clip(0.65 + weave, 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


oak_path = save_oak_tex(TEX_DIR / "oak_planks.png")
walnut_path = save_walnut_tex(TEX_DIR / "walnut_grain.png")
sage_sofa_path = save_sage_sofa_tex(TEX_DIR / "sage_sofa_weave.png")
cream_rug_path = save_cream_rug_tex(TEX_DIR / "living_oatmeal_rug.png")
bath_tile_path = save_grid_tile_tex(TEX_DIR / "warm_porcelain.png", (0.76, 0.76, 0.73), (0.60, 0.60, 0.58), grid=2, streak=0.02)
kitchen_tile_path = save_grid_tile_tex(TEX_DIR / "kitchen_cream_tile.png", (0.87, 0.85, 0.79), (0.72, 0.70, 0.65), grid=2, streak=0.008)
balcony_tile_path = save_grid_tile_tex(TEX_DIR / "balcony_charcoal.png", (0.32, 0.33, 0.34), (0.52, 0.52, 0.52), grid=4, streak=0.01)
travertine_path = save_travertine_tex(TEX_DIR / "travertine_tv.png")
mosaic_path = save_blue_mosaic_tex(TEX_DIR / "blue_mosaic_tv.png")
yellow_rug_path = save_yellow_rug_tex(TEX_DIR / "master_yellow_rug.png")
dining_stone_path = save_dining_stone_tex(TEX_DIR / "dining_striped_stone.png")


def make_mat(name: str, color=(0.8, 0.8, 0.8), rough=0.6, metal=0.0, img_path: Path | None = None, alpha=1.0, emissive=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, alpha)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if alpha < 1.0:
        m.blend_method = "BLEND"
        bsdf.inputs["Alpha"].default_value = alpha
    if emissive:
        bsdf.inputs["Emission Color"].default_value = (*emissive, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.4
    if img_path:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(img_path), check_existing=True)
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# Update existing core materials
make_mat("Light natural oak", (0.72, 0.59, 0.43), 0.55, 0.0, oak_path)
make_mat("Kitchen cabinetry warm oak", (0.48, 0.36, 0.25), 0.50, 0.0, walnut_path)
make_mat("Warm grey porcelain", (0.76, 0.76, 0.73), 0.38, 0.0, bath_tile_path)
make_mat("Balcony charcoal tile", (0.32, 0.33, 0.34), 0.65, 0.0, balcony_tile_path)
make_mat("Clear glazing", (0.74, 0.88, 0.93), 0.08, 0.1, None, alpha=0.26)

mat_kitchen_floor = make_mat("Photo Kitchen Polished Tile", (0.87, 0.85, 0.79), 0.20, 0.0, kitchen_tile_path)
mat_travertine = make_mat("Photo Travertine Stone", (0.79, 0.72, 0.61), 0.48, 0.0, travertine_path)
mat_blue_mosaic = make_mat("Photo Blue Mosaic Tile", (0.33, 0.39, 0.42), 0.38, 0.0, mosaic_path)
mat_taupe_cabinet = make_mat("Photo Greige Wardrobe", (0.61, 0.57, 0.53), 0.52, 0.0)
mat_walnut_wood = make_mat("Photo Medium Walnut", (0.40, 0.29, 0.20), 0.50, 0.0, walnut_path)
mat_dark_door = make_mat("Photo Espresso Entry Door", (0.12, 0.08, 0.06), 0.45, 0.05)
mat_door_frame_light = make_mat("Photo Light Greige Door Frame", (0.79, 0.77, 0.72), 0.52, 0.0)
mat_sofa_fabric = make_mat("Photo Sage Olive Sofa Fabric", (0.49, 0.51, 0.37), 0.90, 0.0, sage_sofa_path)
mat_sofa_pillow = make_mat("Photo Sage Olive Cushion", (0.45, 0.47, 0.33), 0.88, 0.0, sage_sofa_path)
mat_cream_rug = make_mat("Photo Living Oatmeal Rug", (0.76, 0.73, 0.65), 0.94, 0.0, cream_rug_path)
mat_ottoman = make_mat("Photo Boucle White Ottoman", (0.86, 0.85, 0.81), 0.92, 0.0)
mat_curtain = make_mat("Photo Sheer Ivory Curtain", (0.94, 0.91, 0.83), 0.78, 0.0, None, alpha=0.88)
mat_dining_top = make_mat("Photo Striped Stone Tabletop", (0.80, 0.76, 0.72), 0.30, 0.0, dining_stone_path)
mat_leather_tan = make_mat("Photo Tan Chair Cushion", (0.58, 0.41, 0.29), 0.62, 0.0)
mat_white_lacquer = make_mat("Photo Matte White Furniture", (0.93, 0.93, 0.91), 0.38, 0.0)
mat_mattress = make_mat("Photo Quilted Mattress", (0.90, 0.91, 0.92), 0.72, 0.0)
mat_yellow_rug = make_mat("Photo Master Yellow Plaid Rug", (0.84, 0.79, 0.18), 0.90, 0.0, yellow_rug_path)
mat_ac_white = make_mat("Photo AC Unit White", (0.95, 0.95, 0.93), 0.30, 0.05)
mat_ac_vent = make_mat("Photo Dark Vent", (0.14, 0.15, 0.16), 0.5, 0.2)
mat_chrome = make_mat("Photo Brushed Chrome", (0.72, 0.74, 0.76), 0.22, 0.88)
mat_lamp_glow = make_mat("Photo Warm Lamp Core", (1.0, 0.95, 0.84), 0.2, 0.0, emissive=(1.0, 0.88, 0.65))
mat_clock_terra = make_mat("Photo Terracotta Clock", (0.66, 0.28, 0.16), 0.42, 0.05)
mat_reeds_glass = make_mat("Photo Reeded Glass", (0.82, 0.86, 0.85), 0.22, 0.05, None, alpha=0.52)
mat_balcony_slat = make_mat("Photo Champagne Slat Ceiling", (0.64, 0.62, 0.54), 0.42, 0.35)
mat_desk_stool = make_mat("Photo Warm Grey Stool Fabric", (0.42, 0.40, 0.38), 0.88, 0.0)

# Apply polished cream tile to Kitchen floor & travertine to existing TV stone panel & espresso to entry door
if "Kitchen / floor" in bpy.data.objects:
    bpy.data.objects["Kitchen / floor"].data.materials.clear()
    bpy.data.objects["Kitchen / floor"].data.materials.append(mat_kitchen_floor)

if "TV warm stone panel" in bpy.data.objects:
    tv_p = bpy.data.objects["TV warm stone panel"]
    # Match IMG_3184 & IMG_3192: travertine rises cleanly to the West soffit (z=2.51) and sits slightly proud of mosaic niche
    tv_p.location = (0.08 * S, 1.84 * S, 1.26)
    tv_p.dimensions = (0.09 * S, 1.26 * S, 2.50)
    bpy.ops.object.select_all(action="DESELECT")
    tv_p.select_set(True)
    bpy.context.view_layer.objects.active = tv_p
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    tv_p.data.materials.clear()
    tv_p.data.materials.append(mat_travertine)

if "TV floating oak low cabinet" in bpy.data.objects:
    tv_c = bpy.data.objects["TV floating oak low cabinet"]
    tv_c.location = (0.20 * S, 2.12 * S, 0.31)
    tv_c.dimensions = (0.38 * S, 1.78 * S, 0.28)
    bpy.ops.object.select_all(action="DESELECT")
    tv_c.select_set(True)
    bpy.context.view_layer.objects.active = tv_c
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

if "Entry dark door" in bpy.data.objects:
    bpy.data.objects["Entry dark door"].data.materials.clear()
    bpy.data.objects["Entry dark door"].data.materials.append(mat_dark_door)

# Match IMG_3184 & IMG_3185 ceiling & interior doorway frames:
# 1) Remove East-wall Living perimeter ceiling drop so sofa wall meets flat ceiling cleanly
if "Living_Dining perimeter ceiling drop.001" in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects["Living_Dining perimeter ceiling drop.001"], do_unlink=True)

# 2) Remove black floor threshold rails from interior doorways & paint bedroom/bath door frames warm light greige
INTERIOR_LIGHT_DOORWAYS = ("Bedroom 02 doorway", "Bedroom 03 doorway", "Master doorway", "Ensuite doorway", "Shared bathroom doorway")
for o in list(bpy.data.objects):
    if "doorway rail" in o.name and o.location.z < 0.05:
        bpy.data.objects.remove(o, do_unlink=True)
        continue
    if o.name.startswith(INTERIOR_LIGHT_DOORWAYS) and o.type == "MESH":
        o.data.materials.clear()
        o.data.materials.append(mat_door_frame_light)


# --- Helper Builders (coordinates x, y in unscaled floorplan units, z in meters) ---
def link_photo_obj(o, name: str, mat, target_col=furn_col, is_obstacle=True):
    o.name = name
    o["from_photos"] = True
    if not is_obstacle:
        o["no_collision"] = True
    for c in list(o.users_collection):
        c.objects.unlink(o)
    target_col.objects.link(o)
    o.parent = ROOT
    if mat:
        o.data.materials.clear()
        o.data.materials.append(mat)
    return o


def add_box(name, x, y, z, dx, dy, dz, mat, col=furn_col, bevel=0.0, rot_z=0.0, obstacle=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x * S, y * S, z))
    o = bpy.context.object
    o.dimensions = (dx * S, dy * S, dz)
    o.rotation_euler.z = rot_z
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        m = o.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
    return link_photo_obj(o, name, mat, col, obstacle)


def add_cyl(name, x, y, z, rx, ry, dz, mat, col=furn_col, rot=(0, 0, 0), obstacle=True, verts=28):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=1.0, depth=dz, location=(x * S, y * S, z))
    o = bpy.context.object
    o.scale = (rx * S, ry * S, 1.0)
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link_photo_obj(o, name, mat, col, obstacle)


# ==============================================================================
# 1. LIVING & DINING ROOM (IMG_3184, IMG_3185, IMG_3192 + NEW SOFA IMG_3210/3211)
# ==============================================================================
# Entry Shoe & Storage Cabinet (IMG_3184: looking South toward entry door,
# RIGHT side adjacent to entry door has upper+niche+intercom+lower 2-door cabinet;
# LEFT side toward Bedroom 03 has full-height tall greige cabinet door!)
# Right section (x in [1.06, 1.70], right next to entry door x=1.03):
add_box("Entry shoe toe-kick R", 1.38, 0.20, 0.05, 0.62, 0.34, 0.10, mat_taupe_cabinet, obstacle=False)
add_box("Entry lower shoe cabinet R", 1.38, 0.22, 0.51, 0.64, 0.40, 0.82, mat_taupe_cabinet, bevel=0.005)
add_box("Entry lower door seam", 1.38, 0.422, 0.51, 0.008, 0.008, 0.80, mat_ac_vent, obstacle=False)
add_box("Entry niche counter", 1.38, 0.225, 0.935, 0.64, 0.41, 0.03, mat_white_lacquer)
add_box("Entry niche back panel", 1.38, 0.10, 1.19, 0.64, 0.02, 0.48, mat_door_frame_light, obstacle=False)
add_box("Entry intercom screen", 1.44, 0.12, 1.24, 0.15, 0.02, 0.10, mat_ac_vent, obstacle=False)
add_box("Entry niche outlet", 1.22, 0.12, 1.14, 0.09, 0.015, 0.06, mat_white_lacquer, obstacle=False)
add_box("Entry upper shoe cabinet R", 1.38, 0.22, 1.93, 0.64, 0.40, 0.98, mat_taupe_cabinet, bevel=0.005, obstacle=False)
add_box("Entry upper door seam", 1.38, 0.422, 1.93, 0.008, 0.008, 0.96, mat_ac_vent, obstacle=False)
# Left section (x in [1.70, 2.06], full-height tall unit closer to East wall / Bed 03):
add_box("Entry shoe toe-kick L", 1.88, 0.20, 0.05, 0.34, 0.34, 0.10, mat_taupe_cabinet, obstacle=False)
add_box("Entry tall shoe cabinet L", 1.88, 0.22, 1.26, 0.36, 0.40, 2.32, mat_taupe_cabinet, bevel=0.005)
add_box("Entry tall cabinet seam", 1.70, 0.422, 1.26, 0.008, 0.008, 2.30, mat_ac_vent, obstacle=False)

# TV Wall Details: Fluted oak low cabinet grooves, travertine outlet, recessed blue mosaic niche + shelves + terracotta clock + greige tall pillar (IMG_3184, IMG_3192)
for fy in np.linspace(1.30, 2.94, 15):
    add_box(f"TV cabinet flute {fy:.2f}", 0.392, float(fy), 0.31, 0.006, 0.008, 0.26, mat_ac_vent, obstacle=False)
add_box("TV wall outlet plate", 0.128, 1.80, 0.86, 0.012, 0.12, 0.07, mat_white_lacquer, obstacle=False)
add_box("TV blue mosaic feature panel", 0.04, 2.72, 1.46, 0.04, 0.50, 2.12, mat_blue_mosaic, obstacle=False)
add_box("TV shelf 1", 0.14, 2.72, 1.06, 0.20, 0.48, 0.014, mat_ac_vent, obstacle=False)
add_box("TV shelf 2", 0.14, 2.72, 1.56, 0.20, 0.48, 0.014, mat_ac_vent, obstacle=False)
add_cyl("TV orange wall clock", 0.085, 2.72, 1.84, 0.14, 0.14, 0.04, mat_clock_terra, rot=(0, math.pi / 2, 0), obstacle=False)
add_box("TV right greige tall pillar cabinet", 0.20, 3.10, 1.26, 0.38, 0.26, 2.52, mat_taupe_cabinet, bevel=0.006)
add_box("TV pillar light switch", 0.392, 3.12, 1.18, 0.012, 0.09, 0.06, mat_white_lacquer, obstacle=False)

# Rich S-fold sheer ivory floor-to-ceiling curtain beside TV pillar & balcony door (IMG_3184, IMG_3192)
for i in range(14):
    cy = 3.25 + i * 0.056
    cx = 0.13 + (0.032 if i % 2 == 0 else -0.022)
    add_cyl(f"Balcony sheer curtain pleat {i}", cx, cy, 1.26, 0.048, 0.042, 2.48, mat_curtain, obstacle=False, verts=16)

# Kitchen Reeded Glass Black-Framed Sliding Door parked open (IMG_3180, IMG_3192)
add_box("Kitchen sliding door frame", 0.05, 1.05, 1.10, 0.04, 0.72, 2.18, mat_ac_vent, obstacle=False)
add_box("Kitchen reeded glass panel", 0.05, 1.05, 1.10, 0.018, 0.66, 2.10, mat_reeds_glass, obstacle=False)

# Living Room Recessed Ceiling Downlights (IMG_3185: pair over sofa + one near Bed 03 door)
for idx_dl, (dlx, dly) in enumerate(((2.15, 2.65), (2.15, 2.28), (2.15, 1.05))):
    add_cyl(f"Living downlight trim {idx_dl}", dlx, dly, H - 0.008, 0.052, 0.052, 0.014, mat_white_lacquer, col=ceil_col, obstacle=False, verts=18)
    add_cyl(f"Living downlight glow {idx_dl}", dlx, dly, H - 0.014, 0.036, 0.036, 0.008, mat_lamp_glow, col=ceil_col, obstacle=False, verts=16)

# ==============================================================================
# NEW SOFA (IMG_3211 & IMG_3210): Sage-olive low-profile modular sofa
# Exact user specs: Width = 235 cm, Depth = 90 cm, Seat Height = 33 cm, Armrest on RIGHT!
# Facing sofa (+X toward East wall x=3.2): RIGHT = South (-Y), LEFT = North (+Y).
# ==============================================================================
# Woven oatmeal area rug tucked ~28 cm under the front edge of the new sofa (IMG_3184, IMG_3185)
add_box("Living woven area rug", 1.84, 2.38, 0.007, 1.50, 2.34, 0.014, mat_cream_rug, obstacle=False)

# Exact meter-to-floorplan conversions:
SOFA_W_M = 2.35
SOFA_D_M = 0.90
SOFA_SEAT_H = 0.33
SOFA_BACK_H = 0.68
SOFA_ARM_H = 0.56
SOFA_GLIDE_H = 0.015

# Position against East wall inner face (x = 3.135) with 2 cm air gap -> back at x = 3.118
sofa_x_back = 3.118
sofa_d = SOFA_D_M / S           # 0.7835 units
sofa_x_ctr = sofa_x_back - sofa_d / 2.0
sofa_y_ctr = 2.375              # Centered between Bed 03 door (0.88) & Bed 02 door (3.87)
sofa_w = SOFA_W_M / S           # 2.0457 units
sofa_y_right = sofa_y_ctr - sofa_w / 2.0  # South (Right when facing sofa)

# Sub-component widths in meters (summing to exact 2.35 m):
# Right armrest: 0.21 m | Right seat: 0.92 m | seam: 0.01 m | Left open daybed module: 1.21 m
arm_w = 0.21 / S
seat_r_w = 0.92 / S
seam_w = 0.01 / S
seat_l_w = 1.21 / S
back_d = 0.24 / S
back_l_w = 0.76 / S  # Leaves leftmost 0.45 m completely open (daybed platform matching IMG_3211!)

y_arm_ctr = sofa_y_right + arm_w / 2.0
y_seat_r_ctr = sofa_y_right + arm_w + seat_r_w / 2.0
y_seat_l_start = sofa_y_right + arm_w + seat_r_w + seam_w
y_seat_l_ctr = y_seat_l_start + seat_l_w / 2.0
y_back_l_ctr = y_seat_l_start + back_l_w / 2.0
x_back_ctr = sofa_x_back - back_d / 2.0

# Recessed dark floor base shadow plinth (1.5 cm floor-hugging look)
add_box("Sofa recessed base plinth", sofa_x_ctr, sofa_y_ctr, SOFA_GLIDE_H / 2.0, sofa_d - 0.06, sofa_w - 0.06, SOFA_GLIDE_H, mat_ac_vent, obstacle=False)

# Right chunky square armrest (South end, height 56 cm, depth 90 cm)
add_box("Sofa armrest R", sofa_x_ctr, y_arm_ctr, SOFA_GLIDE_H + (SOFA_ARM_H - SOFA_GLIDE_H) / 2.0, sofa_d, arm_w, SOFA_ARM_H - SOFA_GLIDE_H, mat_sofa_fabric, bevel=0.032)

# Right seat module (seat top at exact z = 0.33 m)
add_box("Sofa seat module R", sofa_x_ctr, y_seat_r_ctr, SOFA_GLIDE_H + (SOFA_SEAT_H - SOFA_GLIDE_H) / 2.0, sofa_d, seat_r_w, SOFA_SEAT_H - SOFA_GLIDE_H, mat_sofa_fabric, bevel=0.032)

# Left armless daybed seat module (seat top at exact z = 0.33 m, extending 45 cm past its backrest!)
add_box("Sofa seat module L", sofa_x_ctr, y_seat_l_ctr, SOFA_GLIDE_H + (SOFA_SEAT_H - SOFA_GLIDE_H) / 2.0, sofa_d, seat_l_w, SOFA_SEAT_H - SOFA_GLIDE_H, mat_sofa_fabric, bevel=0.032)

# Two plush backrests (sitting cleanly from z = 0.31 to z = 0.68 m)
back_h = SOFA_BACK_H - (SOFA_SEAT_H - 0.02)
back_z = (SOFA_SEAT_H - 0.02) + back_h / 2.0
add_box("Sofa backrest R", x_back_ctr, y_seat_r_ctr, back_z, back_d, seat_r_w - 0.008, back_h, mat_sofa_fabric, bevel=0.038)
add_box("Sofa backrest L", x_back_ctr, y_back_l_ctr, back_z, back_d, back_l_w, back_h, mat_sofa_fabric, bevel=0.038)

# Two matching olive-sage throw pillows nestled in the right corner (matching IMG_3210!)
for pname, px, py, pz, pw, ph, pthick, rz, ry in (
    ("Sofa throw pillow back", sofa_x_back - back_d - 0.06, y_arm_ctr + arm_w * 0.5 + 0.21, SOFA_SEAT_H + 0.21, 0.43, 0.43, 0.085, 0.16, 0.18),
    ("Sofa throw pillow front", sofa_x_back - back_d - 0.14, y_arm_ctr + arm_w * 0.5 + 0.36, SOFA_SEAT_H + 0.18, 0.39, 0.39, 0.080, -0.22, 0.22),
):
    pil = add_box(pname, px, py, pz, pthick, pw, ph, mat_sofa_pillow, bevel=0.032, rot_z=rz, obstacle=False)
    pil.rotation_euler.y = ry
    for p in pil.data.polygons:
        p.use_smooth = True

# Plump rounded white boucle ottoman (IMG_3184, IMG_3185 — soft marshmallow pouf, not sharp cylinder!)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.29, depth=0.33, location=(2.04 * S, 1.36 * S, 0.165))
ott = bpy.context.object
ott.scale = (1.06, 0.96, 1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
ott_bev = ott.modifiers.new("SoftPouf", "BEVEL")
ott_bev.width = 0.085
ott_bev.segments = 4
for p in ott.data.polygons:
    p.use_smooth = True
link_photo_obj(ott, "Living round white ottoman", mat_ottoman, furn_col, is_obstacle=True)

# Oval oak side table cleanly North of sofa (IMG_3184: oval tabletop + central column + oval floor base plinth!)
add_cyl("Sofa side table top", 2.78, 3.64, 0.51, 0.19, 0.28, 0.026, bpy.data.materials["Light natural oak"])
add_cyl("Sofa side table leg", 2.78, 3.64, 0.26, 0.042, 0.042, 0.48, bpy.data.materials["Light natural oak"], obstacle=False)
add_cyl("Sofa side table base", 2.78, 3.64, 0.015, 0.16, 0.22, 0.028, bpy.data.materials["Light natural oak"], obstacle=False)

# Slim white cylinder floor lamp cleanly between right armrest and Bedroom 03 doorway (IMG_3185)
add_cyl("Sofa cylinder paper lamp", 2.96, 1.12, 0.47, 0.09, 0.09, 0.92, mat_lamp_glow, obstacle=False)

# Dining Area (IMG_3184, IMG_3192: oval striped-stone dining table + 2 curved oak chairs + UFO pendant lamp)
add_cyl("Dining oval stone tabletop", 1.28, 4.38, 0.74, 0.42, 0.66, 0.032, mat_dining_top, verts=40)
for lx, ly in ((1.03, 4.02), (1.53, 4.02), (1.03, 4.74), (1.53, 4.74)):
    add_cyl("Dining table oak leg", lx, ly, 0.365, 0.026, 0.026, 0.73, bpy.data.materials["Light natural oak"], obstacle=False, verts=14)


def add_dining_chair(name_prefix, cx, cy, yaw):
    add_cyl(f"{name_prefix} seat", cx, cy, 0.45, 0.21, 0.20, 0.045, mat_leather_tan, rot=(0, 0, yaw))
    # Smooth curved wraparound oak backrest arc (matching IMG_3184!)
    arc_r = 0.205
    for idx_s, ang_deg in enumerate((-62, -31, 0, 31, 62)):
        ang = yaw + math.radians(ang_deg)
        sx = cx - math.sin(ang) * arc_r
        sy = cy - math.cos(ang) * arc_r
        add_box(
            f"{name_prefix} back arc {idx_s}",
            sx, sy, 0.70, 0.115, 0.032, 0.13,
            bpy.data.materials["Light natural oak"],
            bevel=0.010, rot_z=-ang, obstacle=False,
        )
    # Two rear backrest uprights connecting legs to curved back
    for dx in (-0.15, 0.15):
        dy = -0.15
        rx = cx + dx * math.cos(yaw) - dy * math.sin(yaw)
        ry = cy + dx * math.sin(yaw) + dy * math.cos(yaw)
        add_cyl(f"{name_prefix} back post {dx:+.2f}", rx, ry, 0.58, 0.016, 0.016, 0.26, bpy.data.materials["Light natural oak"], obstacle=False, verts=10)
    for dx, dy in ((-0.16, -0.15), (0.16, -0.15), (-0.16, 0.15), (0.16, 0.15)):
        rx = cx + dx * math.cos(yaw) - dy * math.sin(yaw)
        ry = cy + dx * math.sin(yaw) + dy * math.cos(yaw)
        add_cyl(f"{name_prefix} leg", rx, ry, 0.225, 0.018, 0.018, 0.45, bpy.data.materials["Light natural oak"], obstacle=False, verts=10)


add_dining_chair("Dining chair S", 1.28, 3.82, 0.0)
add_dining_chair("Dining chair N", 1.28, 4.94, math.pi)

# Signature White Saucer Pendant Lamp above dining table (IMG_3184, IMG_3192 -> linked to ceiling collection!)
add_cyl("Dining pendant stem", 1.28, 4.38, 2.43, 0.012, 0.012, 0.64, mat_white_lacquer, col=ceil_col, obstacle=False, verts=14)
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.22 * S,
    minor_radius=0.095 * S,
    major_segments=32,
    minor_segments=16,
    location=(1.28 * S, 4.38 * S, 2.08),
)
saucer = bpy.context.object
saucer.scale.z = 0.62
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
for p in saucer.data.polygons:
    p.use_smooth = True
link_photo_obj(saucer, "Dining saucer pendant shade", mat_white_lacquer, ceil_col, is_obstacle=False)
add_cyl("Dining pendant warm bulb", 1.28, 4.38, 2.09, 0.07, 0.07, 0.06, mat_lamp_glow, col=ceil_col, obstacle=False, verts=18)


# ==============================================================================
# 2. MASTER BEDROOM (IMG_3181, IMG_3182)
# Headboard is flush against the EAST wall (x = 5.85), facing WEST (-X) toward the diagonal window!
# ==============================================================================
add_box("Master bed headboard", 5.81, 8.64, 0.56, 0.08, 1.48, 1.12, mat_white_lacquer, bevel=0.01)
add_box("Master bed frame", 4.94, 8.64, 0.20, 1.72, 1.44, 0.22, mat_white_lacquer, bevel=0.008)
add_box("Master bed footboard", 4.08, 8.64, 0.27, 0.045, 1.44, 0.36, mat_white_lacquer, bevel=0.008)
add_box("Master quilted mattress", 4.95, 8.64, 0.42, 1.66, 1.38, 0.24, mat_mattress, bevel=0.04)
for by in (7.93, 9.35):
    add_cyl("Master bed post", 4.08, by, 0.23, 0.025, 0.025, 0.46, mat_white_lacquer, obstacle=False, verts=14)

# Round walnut side table near window & NW corner of footboard + yellow/cream runner rug along foot of bed (IMG_3181 & IMG_3182)
add_cyl("Master walnut side table top", 3.72, 9.28, 0.54, 0.18, 0.18, 0.022, mat_walnut_wood)
add_cyl("Master walnut side table base", 3.72, 9.28, 0.015, 0.15, 0.15, 0.025, mat_walnut_wood, obstacle=False)
add_cyl("Master walnut side table stem", 3.72, 9.28, 0.275, 0.016, 0.016, 0.52, mat_walnut_wood, obstacle=False, verts=12)
add_box("Master yellow plaid rug", 3.66, 8.20, 0.008, 0.68, 1.72, 0.014, mat_yellow_rug, obstacle=False)


def add_open_shelf_tower(prefix, cx, cy, width, depth, height, open_dir="+y"):
    # Side panels, back panel, top/bottom Closed doors + open middle shelves matching IMG_3182 & IMG_3186
    t = 0.024
    if open_dir == "+y":
        add_box(f"{prefix} side L", cx - width / 2 + t / 2, cy, height / 2, t, depth, height, mat_walnut_wood)
        add_box(f"{prefix} side R", cx + width / 2 - t / 2, cy, height / 2, t, depth, height, mat_walnut_wood)
        add_box(f"{prefix} back", cx, cy - depth / 2 + t / 2, height / 2, width - 2 * t, t, height, mat_walnut_wood)
        # Upper closed cabinet door (top 0.55m)
        add_box(f"{prefix} top door", cx, cy + depth / 2 - 0.015, height - 0.28, width - 0.01, 0.03, 0.55, mat_walnut_wood, obstacle=False)
        for sz in (0.04, 0.36, 0.68, 0.78, 1.14, 1.48, 1.82):
            add_box(f"{prefix} shelf {sz:.2f}", cx, cy, sz, width - 2 * t, depth - 0.02, 0.022, mat_walnut_wood, obstacle=False)
    else:  # "+x" facing into Bedroom 02
        add_box(f"{prefix} side S", cx, cy - depth / 2 + t / 2, height / 2, width, t, height, mat_walnut_wood)
        add_box(f"{prefix} side N", cx, cy + depth / 2 - t / 2, height / 2, width, t, height, mat_walnut_wood)
        add_box(f"{prefix} back", cx - width / 2 + t / 2, cy, height / 2, t, depth - 2 * t, height, mat_walnut_wood)
        add_box(f"{prefix} top door", cx + width / 2 - 0.015, cy, height - 0.28, 0.03, depth - 0.01, 0.55, mat_walnut_wood, obstacle=False)
        add_box(f"{prefix} low door", cx + width / 2 - 0.015, cy, 0.36, 0.03, depth - 0.01, 0.68, mat_walnut_wood, obstacle=False)
        for sz in (0.72, 1.06, 1.40, 1.76):
            add_box(f"{prefix} shelf {sz:.2f}", cx, cy, sz, width - 0.02, depth - 2 * t, 0.022, mat_walnut_wood, obstacle=False)


# Built-in 3-door Greige Wardrobe + Walnut Vanity Desk + Open Shelf Tower along south wall y = 6.55 (IMG_3182)
add_box("Master 3-door greige wardrobe", 5.20, 6.89, 1.20, 1.28, 0.54, 2.40, mat_taupe_cabinet, bevel=0.006)
for seam_x in (4.98, 5.41):
    add_box("Master wardrobe door seam", seam_x, 7.165, 1.20, 0.008, 0.01, 2.34, mat_ac_vent, obstacle=False)
add_box("Master walnut desk top", 4.18, 6.86, 0.73, 0.76, 0.48, 0.11, mat_walnut_wood, bevel=0.005)
add_cyl("Master desk grey stool", 4.18, 6.92, 0.23, 0.16, 0.16, 0.44, mat_desk_stool, obstacle=False)
add_open_shelf_tower("Master walnut shelf tower", 3.60, 6.87, 0.40, 0.50, 2.40, open_dir="+y")


# ==============================================================================
# 3. BEDROOM 02 NORTH (IMG_3186, IMG_3187) & BEDROOM 03 SOUTH (IMG_3190, IMG_3191)
# (Interior door leaves omitted per user request for unobstructed view & movement)
# ==============================================================================
# Bedroom 02 Built-in Greige Wardrobe + Left Walnut Open Shelf Unit (IMG_3186: along west wall south of door)
add_open_shelf_tower("Bed02 walnut open shelf tower", 3.48, 2.86, 0.48, 0.34, 2.36, open_dir="+x")
add_box("Bed02 greige 2-door wardrobe", 3.50, 3.42, 1.18, 0.52, 0.78, 2.36, mat_taupe_cabinet, bevel=0.006)


# ==============================================================================
# 4. WALL-MOUNTED AC INDOOR UNITS, KITCHEN DISH DRYER, BATHROOM HEATERS & BALCONY
# ==============================================================================
def add_ac_unit(name, x, y, z, rot_z=0.0):
    # Linked to ceiling collection so Mode 3 floorplan stays super clean while Modes 1 & 2 show wall ACs!
    add_box(name, x, y, z, 0.82, 0.24, 0.28, mat_ac_white, col=ceil_col, bevel=0.025, rot_z=rot_z, obstacle=False)
    vx = x - math.sin(rot_z) * 0.11
    vy = y + math.cos(rot_z) * 0.11
    add_box(name + " Louver", vx, vy, z - 0.09, 0.72, 0.03, 0.035, mat_ac_vent, col=ceil_col, rot_z=rot_z, obstacle=False)


add_ac_unit("Master AC unit", 4.02, 6.72, 2.52, rot_z=0.0)
add_ac_unit("Bedroom 02 AC unit", 3.95, 5.06, 2.44, rot_z=math.pi)
add_ac_unit("Bedroom 03 AC unit", 3.82, 2.50, 2.44, rot_z=math.pi)
add_ac_unit("Dining AC unit", 1.30, 5.06, 2.48, rot_z=math.pi)

# Kitchen suspended dish dryer cabinet under upper cabinet (IMG_3180, IMG_3193)
add_box("Kitchen suspended dish dryer", -0.75, 1.38, 1.66, 0.78, 0.34, 0.30, mat_white_lacquer, obstacle=False)

# Bathroom ceiling heater/ventilator units (IMG_3179, IMG_3183)
for bname, bx, by in (("Ensuite ceiling heater", 4.25, 5.88), ("Shared bath ceiling heater", -2.65, -0.72)):
    add_box(bname + " panel", bx, by, H - 0.015, 0.44, 0.30, 0.03, mat_white_lacquer, col=ceil_col, obstacle=False)
    add_box(bname + " vent grille", bx + 0.06, by, H - 0.028, 0.16, 0.20, 0.01, mat_ac_vent, col=ceil_col, obstacle=False)

# Balcony slat ceiling, SANLUX outdoor AC unit & clothes drying rod (IMG_3188)
if "Balcony / ceiling" in bpy.data.objects:
    bpy.data.objects["Balcony / ceiling"].data.materials.clear()
    bpy.data.objects["Balcony / ceiling"].data.materials.append(mat_balcony_slat)

add_box("Balcony SANLUX AC outdoor unit", -0.68, 1.92, 0.34, 0.72, 0.30, 0.56, mat_ac_white, bevel=0.015)
add_cyl("Balcony AC fan grille", -0.76, 2.08, 0.34, 0.20, 0.20, 0.02, mat_ac_vent, rot=(math.pi / 2, 0, 0), obstacle=False, verts=24)
add_cyl("Balcony drying pole", -0.68, 3.25, 2.38, 0.014, 0.014, 1.85, mat_chrome, col=ceil_col, rot=(math.pi / 2, 0, 0), obstacle=False, verts=12)


# ==============================================================================
# 5. UV MAPPING, NAVIGATION / COLLISION EXTRACTION & GLB EXPORT
# ==============================================================================
bpy.context.view_layer.update()

for obj in scene.objects:
    if obj.type != "MESH" or not obj.data:
        continue
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    mw = obj.matrix_world

    # Special planar fit UV for Master yellow plaid rug & Dining striped stone tabletop
    if obj.name in ("Master yellow plaid rug", "Dining oval stone tabletop"):
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        x0, dx = min(xs), max(xs) - min(xs) or 1.0
        y0, dy = min(ys), max(ys) - min(ys) or 1.0
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                uv_layer[li].uv = ((co.x - x0) / dx, (co.y - y0) / dy)
        continue

    scale = 0.65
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

col_lookup = {}
for col in bpy.data.collections:
    for o in col.objects:
        col_lookup.setdefault(o.name, []).append(col.name)

for o in scene.objects:
    cols_for_obj = col_lookup.get(o.name, [])
    o["collections_csv"] = ",".join(cols_for_obj)
    o["is_ceiling"] = any("05_Ceilings" in c for c in cols_for_obj)
    o["is_lintel"] = any("lintel" in c.lower() for c in cols_for_obj) or ("lintel" in o.name.lower())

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
    n_half = len(o.data.vertices) // 2
    top_verts = []
    for v in o.data.vertices[n_half:]:
        vw = mw @ v.co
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

obstacles = []
OBSTACLE_COLS = {"02_Walls", "04_Fixed_Fixtures", "09_Photo_Furniture"}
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
    if o.get("no_collision") or o.get("is_ceiling"):
        continue
    cols_set = set(col_lookup.get(o.name, []))
    is_cand = bool(cols_set & OBSTACLE_COLS) or o.name.startswith(EXTRA_OBSTACLE_PREFIXES)
    if not is_cand:
        continue
    if any(k in o.name.lower() for k in ("tile lining", "splashback", "mirror", "upper cabinets", "upper door", "range hood", "shower head", "shower tray")):
        continue

    mw = o.matrix_world
    world_verts = [mw @ v.co for v in o.data.vertices]
    z_min = min(v.z for v in world_verts)
    z_max = max(v.z for v in world_verts)

    if z_min >= 1.95 or z_max <= 0.12:
        continue

    local_xs = [v.co.x for v in o.data.vertices]
    local_ys = [v.co.y for v in o.data.vertices]
    lx0, lx1 = min(local_xs), max(local_xs)
    ly0, ly1 = min(local_ys), max(local_ys)
    local_center = Vector(((lx0 + lx1) * 0.5, (ly0 + ly1) * 0.5, (z_min + z_max) * 0.5))
    world_center = mw @ local_center

    ax_bl = mw.to_3x3() @ Vector((1, 0, 0))
    ay_bl = mw.to_3x3() @ Vector((0, 1, 0))
    hx = (lx1 - lx0) * 0.5 * ax_bl.xy.length
    hz = (ly1 - ly0) * 0.5 * ay_bl.xy.length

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

# Spawn in Living Room walkway facing North toward Dining table, TV wall, Sofa, and Balcony!
nav_data = {
    "unitName": "C 戶（實景家具還原版｜約 21.4 坪）",
    "bounds": bounds_xz,
    "spawn": {
        "x": round(1.15 * S, 4),
        "z": round(-1.35 * S, 4),
        "yaw": 0.0,
    },
    "rooms": floors_nav,
    "obstacles": obstacles,
}

(MODELS_DIR / "c_unit_nav.json").write_text(json.dumps(nav_data, ensure_ascii=False, indent=2))

# Save updated Blender file as C_Unit_Furnished_v3.blend too!
bpy.ops.wm.save_as_mainfile(filepath=str(BLENDER_DIR / "C_Unit_Furnished_v3.blend"))

export_cols = {
    "01_Floors",
    "02_Walls",
    "03_Doors_Windows",
    "04_Fixed_Fixtures",
    "05_Ceilings_HIDE_for_dollhouse",
    "09_Photo_Furniture",
    "Wall lintels / omitted in plan",
}
for o in bpy.data.objects:
    o.select_set(False)
exported_count = 0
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

print(f"FURNISHED_EXPORTED_MESHES={exported_count}")
print(f"GLB_SIZE={glb_path.stat().st_size}")
print(f"OBSTACLES_COUNT={len(obstacles)}")
