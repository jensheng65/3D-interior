import bpy
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]
plan=bpy.data.scenes['03_PLAN_CHECK'];bpy.context.window.scene=plan
bpy.data.objects['PLAN Camera'].data.ortho_scale=17.6
for o in bpy.data.collections['PLAN_ONLY / Bathroom corrections'].objects:
 if 'label_text' in o:
  factor=2.3 if '修正版' in o['label_text'] else 2.0
  o.scale=(factor,factor,factor)
# Door/window lintels remain in 3D scenes, but are omitted from the plan to expose openings.
lintels=bpy.data.collections.get('Wall lintels / omitted in plan') or bpy.data.collections.new('Wall lintels / omitted in plan')
for sn in ['01_ROOM_TOUR','02_DOLLHOUSE']:
 if lintels.name not in bpy.data.scenes[sn].collection.children:bpy.data.scenes[sn].collection.children.link(lintels)
for o in list(bpy.data.collections['02_Walls'].objects):
 if 'lintel' in o.name:
  bpy.data.collections['02_Walls'].objects.unlink(o);lintels.objects.link(o)
plan.render.engine='BLENDER_WORKBENCH';plan.display.render_aa='8';plan.display.shading.light='FLAT';plan.display.shading.color_type='MATERIAL';plan.display.shading.show_shadows=False;plan.display.shading.show_cavity=True;plan.display.shading.cavity_type='BOTH';plan.display.shading.background_type='WORLD';plan.world.color=(.94,.94,.92);plan.view_settings.view_transform='Standard'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C_Unit_RoomTour_v2.blend'))
plan.render.filepath=str(OUT/'renders/01_bathroom_locations.png');bpy.ops.render.render(write_still=True)
