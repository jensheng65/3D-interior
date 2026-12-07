import bpy,os,time
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]
s=bpy.data.scenes['01_ROOM_TOUR'];bpy.context.window.scene=s
s.camera=bpy.data.objects['TOUR | Space to play | View Navigation Walk']
s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=800;s.render.resolution_y=500;s.render.resolution_percentage=100
s.display.render_aa='FXAA'
s.display.shading.light='STUDIO';s.display.shading.studiolight_rotate_z=.4
s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=True;s.display.shading.show_cavity=True
s.display.shading.cavity_type='BOTH';s.display.shading.show_specular_highlight=True
s.display.shading.background_type='WORLD';s.world.color=(.4,.45,.5)
# Open glass is transparent in architectural preview; solid mode cannot shade transmission.
for o in bpy.data.objects:
 if o.type=='MESH' and any(m and m.name=='Clear glazing' for m in o.data.materials):o.hide_render=True
os.makedirs(OUT/'tour_frames',exist_ok=True)
for f in range(1,1778,2):
 s.frame_set(f);s.render.filepath=str(OUT/'tour_frames'/f'{f:04d}.png');bpy.ops.render.render(write_still=True)
 print('TOUR_FRAME',f,flush=True)
