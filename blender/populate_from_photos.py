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
    stripes = 0.055 * np.sin(x * 26.0) + 0.03 * np.sin(x * 61.0 + 1.2)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[:, :, 0] = np.clip(0.84 + stripes, 0, 1)
    arr[:, :, 1] = np.clip(0.81 + stripes * 0.95, 0, 1)
    arr[:, :, 2] = np.clip(0.78 + stripes * 0.90, 0, 1)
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


def save_sofa_weave_tex(path: Path) -> Path:
    rng = np.random.default_rng(55)
    sz = 256
    noise = rng.normal(0, 0.022, (sz, sz))
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    arr[:, :, 0] = np.clip(0.38 + noise, 0, 1)
    arr[:, :, 1] = np.clip(0.36 + noise, 0, 1)
    arr[:, :, 2] = np.clip(0.34 + noise, 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8), "RGB").save(path)
    return path


oak_path = save_oak_tex(TEX_DIR / "oak_planks.png")
walnut_path = save_walnut_tex(TEX_DIR / "walnut_grain.png")
sofa_weave_path = save_sofa_weave_tex(TEX_DIR / "sofa_weave.png")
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
mat_taupe_cabinet = make_mat("Photo Greige Wardrobe", (0.69, 0.65, 0.61), 0.55, 0.0)
mat_walnut_wood = make_mat("Photo Medium Walnut", (0.40, 0.29, 0.20), 0.50, 0.0, walnut_path)
mat_dark_door = make_mat("Photo Espresso Entry Door", (0.14, 0.09, 0.07), 0.45, 0.05)
mat_sofa_fabric = make_mat("Photo Warm Grey Sofa Fabric", (0.38, 0.36, 0.34), 0.88, 0.0, sofa_weave_path)
mat_sofa_pillow = make_mat("Photo Sofa Cushion", (0.44, 0.41, 0.38), 0.86, 0.0, sofa_weave_path)
mat_cream_rug = make_mat("Photo Living Cream Rug", (0.80, 0.77, 0.70), 0.92, 0.0)
mat_ottoman = make_mat("Photo Boucle White Ottoman", (0.86, 0.85, 0.82), 0.90, 0.0)
mat_curtain = make_mat("Photo Sheer Ivory Curtain", (0.93, 0.90, 0.82), 0.75, 0.0, None, alpha=0.86)
mat_dining_top = make_mat("Photo Striped Stone Tabletop", (0.84, 0.81, 0.78), 0.32, 0.0, dining_stone_path)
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

# Apply polished cream tile to Kitchen floor & travertine to existing TV stone panel & espresso to entry door
if "Kitchen / floor" in bpy.data.objects:
    bpy.data.objects["Kitchen / floor"].data.materials.clear()
    bpy.data.objects["Kitchen / floor"].data.materials.append(mat_kitchen_floor)

if "TV warm stone panel" in bpy.data.objects:
    tv_p = bpy.data.objects["TV warm stone panel"]
    # Adjust width & position to match IMG_3192 (travertine left + blue mosaic right + tall side cabinet)
    tv_p.location = (0.06 * S, 1.84 * S, 1.28)
    tv_p.dimensions = (0.07 * S, 1.26 * S, 2.48)
    bpy.ops.object.select_all(action="DESELECT")
    tv_p.select_set(True)
    bpy.context.view_layer.objects.active = tv_p
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    tv_p.data.materials.clear()
    tv_p.data.materials.append(mat_travertine)

if "TV floating oak low cabinet" in bpy.data.objects:
    tv_c = bpy.data.objects["TV floating oak low cabinet"]
    tv_c.location = (0.20 * S, 2.10 * S, 0.31)
    tv_c.dimensions = (0.38 * S, 1.76 * S, 0.28)
    bpy.ops.object.select_all(action="DESELECT")
    tv_c.select_set(True)
    bpy.context.view_layer.objects.active = tv_c
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

if "Entry dark door" in bpy.data.objects:
    bpy.data.objects["Entry dark door"].data.materials.clear()
    bpy.data.objects["Entry dark door"].data.materials.append(mat_dark_door)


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
# 1. LIVING & DINING ROOM (IMG_3184, IMG_3185, IMG_3192)
# ==============================================================================
# Entry Shoe & Storage Cabinet (IMG_3184: greige tall unit + middle niche + intercom)
add_box("Entry tall shoe cabinet L", 1.22, 0.22, 1.21, 0.34, 0.40, 2.42, mat_taupe_cabinet, bevel=0.006)
add_box("Entry lower shoe cabinet R", 1.69, 0.22, 0.45, 0.60, 0.40, 0.90, mat_taupe_cabinet, bevel=0.006)
add_box("Entry niche counter", 1.69, 0.22, 0.92, 0.60, 0.41, 0.03, mat_white_lacquer)
add_box("Entry upper shoe cabinet R", 1.69, 0.20, 1.93, 0.60, 0.36, 0.98, mat_taupe_cabinet, bevel=0.006, obstacle=False)
add_box("Entry intercom screen", 1.64, 0.03, 1.24, 0.16, 0.02, 0.11, mat_ac_vent, obstacle=False)

# TV Wall Right Section: Blue mosaic tile + shelves + terracotta wall clock + greige tall side column (IMG_3192)
add_box("TV blue mosaic feature panel", 0.05, 2.72, 1.46, 0.05, 0.50, 2.10, mat_blue_mosaic, obstacle=False)
add_box("TV shelf 1", 0.14, 2.72, 1.06, 0.20, 0.48, 0.018, mat_chrome, obstacle=False)
add_box("TV shelf 2", 0.14, 2.72, 1.56, 0.20, 0.48, 0.018, mat_chrome, obstacle=False)
add_cyl("TV orange wall clock", 0.085, 2.72, 1.84, 0.14, 0.14, 0.04, mat_clock_terra, rot=(0, math.pi / 2, 0), obstacle=False)
add_box("TV right greige tall pillar cabinet", 0.20, 3.10, 1.26, 0.38, 0.26, 2.52, mat_taupe_cabinet, bevel=0.006)

# Gathered sheer ivory floor-to-ceiling curtain beside TV pillar & balcony door (IMG_3192)
for i in range(6):
    cy = 3.25 + i * 0.055
    add_cyl(f"Balcony sheer curtain pleat {i}", 0.11, cy, 1.26, 0.048, 0.042, 2.48, mat_curtain, obstacle=False, verts=16)

# Kitchen Reeded Glass Black-Framed Sliding Door parked open (IMG_3180, IMG_3192)
add_box("Kitchen sliding door frame", 0.05, 1.05, 1.10, 0.04, 0.72, 2.18, mat_ac_vent, obstacle=False)
add_box("Kitchen reeded glass panel", 0.05, 1.05, 1.10, 0.018, 0.66, 2.10, mat_reeds_glass, obstacle=False)

# Sofa Area (IMG_3184, IMG_3185: wide deep warm-grey 2-module sofa between Bedroom 03 & Bedroom 02 doors)
add_box("Living woven area rug", 1.66, 2.38, 0.007, 1.42, 2.28, 0.014, mat_cream_rug, obstacle=False)
add_box("Sofa base module S", 2.66, 1.82, 0.22, 0.90, 1.10, 0.32, mat_sofa_fabric, bevel=0.03)
add_box("Sofa base module N", 2.66, 2.93, 0.22, 0.90, 1.10, 0.32, mat_sofa_fabric, bevel=0.03)
add_box("Sofa backrest", 3.00, 2.375, 0.56, 0.22, 2.20, 0.54, mat_sofa_fabric, bevel=0.04)
add_box("Sofa armrest S", 2.68, 1.21, 0.38, 0.86, 0.15, 0.52, mat_sofa_fabric, bevel=0.03)
add_box("Sofa armrest N", 2.68, 3.54, 0.38, 0.86, 0.15, 0.52, mat_sofa_fabric, bevel=0.03)
add_box("Sofa cushion 1", 2.82, 1.68, 0.58, 0.18, 0.44, 0.42, mat_sofa_pillow, bevel=0.04, rot_z=0.12, obstacle=False)
add_box("Sofa cushion 2", 2.82, 3.08, 0.58, 0.18, 0.44, 0.42, mat_sofa_pillow, bevel=0.04, rot_z=-0.10, obstacle=False)
for sx in (2.26, 3.04):
    for sy in (1.28, 2.37, 3.46):
        add_cyl("Sofa chrome leg", sx, sy, 0.035, 0.018, 0.018, 0.07, mat_chrome, obstacle=False, verts=12)

# Round white ottoman & oval oak side table & cylinder floor lamp (IMG_3184, IMG_3185)
add_cyl("Living round white ottoman", 2.04, 1.44, 0.18, 0.24, 0.24, 0.34, mat_ottoman)
add_cyl("Sofa side table top", 2.78, 3.74, 0.51, 0.20, 0.30, 0.028, bpy.data.materials["Light natural oak"])
add_cyl("Sofa side table leg", 2.78, 3.74, 0.25, 0.045, 0.045, 0.50, bpy.data.materials["Light natural oak"], obstacle=False)
add_cyl("Sofa cylinder paper lamp", 2.98, 1.03, 0.48, 0.095, 0.095, 0.92, mat_lamp_glow, obstacle=False)

# Dining Area (IMG_3184, IMG_3192: oval striped-stone dining table + 2 curved oak chairs + UFO pendant lamp)
add_cyl("Dining oval stone tabletop", 1.28, 4.38, 0.74, 0.42, 0.66, 0.032, mat_dining_top)
for lx, ly in ((1.03, 4.02), (1.53, 4.02), (1.03, 4.74), (1.53, 4.74)):
    add_cyl("Dining table oak leg", lx, ly, 0.365, 0.026, 0.026, 0.73, bpy.data.materials["Light natural oak"], obstacle=False, verts=14)


def add_dining_chair(name_prefix, cx, cy, yaw):
    add_cyl(f"{name_prefix} seat", cx, cy, 0.45, 0.21, 0.20, 0.045, mat_leather_tan, rot=(0, 0, yaw))
    bx = cx - math.sin(yaw) * 0.19
    by = cy - math.cos(yaw) * 0.19
    add_box(f"{name_prefix} curved back", bx, by, 0.69, 0.42, 0.04, 0.14, bpy.data.materials["Light natural oak"], bevel=0.015, rot_z=yaw, obstacle=False)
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
link_photo_obj(saucer, "Dining saucer pendant shade", mat_white_lacquer, ceil_col, is_obstacle=False)
add_cyl("Dining pendant warm bulb", 1.28, 4.38, 2.09, 0.07, 0.07, 0.06, mat_lamp_glow, col=ceil_col, obstacle=False, verts=18)


# ==============================================================================
# 2. MASTER BEDROOM (IMG_3181, IMG_3182)
# ==============================================================================
# White Queen Bed along north wall (y = 9.52, x in [4.05, 5.48])
add_box("Master bed headboard", 4.76, 9.49, 0.56, 1.46, 0.08, 1.12, mat_white_lacquer, bevel=0.01)
add_box("Master bed frame", 4.76, 8.58, 0.20, 1.44, 1.76, 0.22, mat_white_lacquer, bevel=0.008)
add_box("Master quilted mattress", 4.76, 8.56, 0.42, 1.38, 1.70, 0.24, mat_mattress, bevel=0.04)
for bx, by in ((4.08, 7.73), (5.44, 7.73)):
    add_cyl("Master bed post", bx, by, 0.22, 0.025, 0.025, 0.44, mat_white_lacquer, obstacle=False, verts=14)

# Round walnut side table & signature yellow/cream runner rug (IMG_3181)
add_cyl("Master walnut side table top", 3.56, 8.85, 0.54, 0.19, 0.19, 0.022, mat_walnut_wood)
add_cyl("Master walnut side table base", 3.56, 8.85, 0.015, 0.16, 0.16, 0.025, mat_walnut_wood, obstacle=False)
add_cyl("Master walnut side table stem", 3.56, 8.85, 0.275, 0.016, 0.016, 0.52, mat_walnut_wood, obstacle=False, verts=12)
add_box("Master yellow plaid rug", 3.56, 7.92, 0.008, 0.72, 1.56, 0.014, mat_yellow_rug, rot_z=0.04, obstacle=False)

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
add_box("Master 3-door greige wardrobe", 5.06, 6.84, 1.20, 1.12, 0.54, 2.40, mat_taupe_cabinet, bevel=0.006)
for seam_x in (4.86, 5.24):
    add_box("Master wardrobe door seam", seam_x, 7.115, 1.20, 0.008, 0.01, 2.34, mat_ac_vent, obstacle=False)
add_box("Master walnut desk top", 4.18, 6.82, 0.73, 0.64, 0.48, 0.11, mat_walnut_wood, bevel=0.005)
add_cyl("Master desk grey stool", 4.18, 6.88, 0.23, 0.16, 0.16, 0.44, mat_sofa_fabric, obstacle=False)
add_open_shelf_tower("Master walnut shelf tower", 3.66, 6.83, 0.40, 0.50, 2.40, open_dir="+y")


# ==============================================================================
# 3. BEDROOM 02 NORTH (IMG_3186, IMG_3187) & BEDROOM 03 SOUTH (IMG_3190, IMG_3191)
# ==============================================================================
# Bedroom 02 Built-in Greige Wardrobe + Left Walnut Open Shelf Unit (IMG_3186: along west wall south of door)
add_open_shelf_tower("Bed02 walnut open shelf tower", 3.48, 2.86, 0.48, 0.34, 2.36, open_dir="+x")
add_box("Bed02 greige 2-door wardrobe", 3.50, 3.42, 1.18, 0.52, 0.78, 2.36, mat_taupe_cabinet, bevel=0.006)

# Open white interior door leaves parked neatly against side walls (IMG_3185, IMG_3186)
add_box("Bed02 open white door leaf", 3.56, 4.66, 1.08, 0.68, 0.045, 2.12, mat_white_lacquer, rot_z=0.12)
add_box("Bed03 open white door leaf", 3.56, 0.90, 1.08, 0.68, 0.045, 2.12, mat_white_lacquer, rot_z=-0.10)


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

    # Special planar fit UV for Master yellow plaid rug so 2-tone split aligns cleanly
    if obj.name == "Master yellow plaid rug":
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
