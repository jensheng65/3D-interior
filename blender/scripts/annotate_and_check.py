import bpy,math,json
from mathutils import Vector
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]
S=bpy.data.objects['C_UNIT | estimated 21.4 ping | scale XY to recalibrate']['interior_area_target_m2']
S=(70.743799/(50.4753+2.176*1.44))**.5
plan=bpy.data.scenes['03_PLAN_CHECK'];bpy.context.window.scene=plan
ann=bpy.data.collections.new('PLAN_ONLY / Bathroom corrections');plan.collection.children.link(ann)
def material(n,c):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);return m
ink=material('Plan ink',(.025,.09,.12));blue=material('Ensuite highlight',(.25,.72,.81));orange=material('Shared bath highlight',(.98,.66,.30));arrowmat=material('Door access arrows',(.85,.11,.06))
def only(o,name,ma):
 o.name=name
 for c in list(o.users_collection):c.objects.unlink(o)
 ann.objects.link(o);o.data.materials.append(ma)
 return o
for name,x,y,dx,dy,ma in [('01 Master ensuite location',4.61,5.875,2.45,1.13,blue),('02 Shared bathroom location',-2.912,-.72,1.98,1.24,orange)]:
 bpy.ops.mesh.primitive_plane_add(size=1,location=(x*S,y*S,.025));o=only(bpy.context.object,name,ma);o.scale=(dx*S,dy*S,1)
font=bpy.data.fonts.load('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def label(text,x,y,size=.25):
 d=bpy.data.curves.new(text,'FONT');d.body=text;d.font=font;d.size=size;d.align_x='CENTER';d.align_y='CENTER'
 o=bpy.data.objects.new(text,d);ann.objects.link(o);o.location=(x*S,y*S,3.15);d.materials.append(ink)
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH')
 bpy.context.object['label_text']=text
label('C戶｜兩間浴室修正版',.4,10.6,.48)
for text,x,y,size in [('主臥',4.3,8.1,.38),('① 主臥套衛',4.65,5.93,.28),('由主臥進入',4.65,5.57,.19),('次臥',4.65,3.75,.31),('次臥',4.5,1.25,.31),('客餐廳',1.65,2.75,.37),('廚房',-1.3,.70,.31),('② 公用浴室',-2.88,-.64,.27),('由廚房側進入',-2.88,-1.03,.18),('陽台',-.72,2.6,.24)]:label(text,x,y,size)
label('新增公用浴室；主臥套衛入口改至左側',.4,-2.0,.28)
label('約 21.4 坪｜尺寸仍為估算｜圖面方向與原圖一致',.4,-2.5,.22)
def arrow(name,a,b):
 a=Vector((a[0]*S,a[1]*S,3.05));b=Vector((b[0]*S,b[1]*S,3.05));u=(b-a).normalized()
 bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.032,depth=(b-a).length-.1,location=(a+b)/2-u*.05);o=only(bpy.context.object,name,arrowmat);o.rotation_euler=u.to_track_quat('Z','Y').to_euler()
 bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=.10,radius2=0,depth=.24,location=b-u*.12);o=only(bpy.context.object,name+' head',arrowmat);o.rotation_euler=u.to_track_quat('Z','Y').to_euler()
arrow('Ensuite access west',(2.74,5.66),(3.68,5.66))
arrow('Shared bathroom access north',(-2.22,.42),(-2.22,-.35))
if font.users==0:bpy.data.fonts.remove(font)
# Actual wall visibility checks: entry segments clear, mistaken old south entrance closed.
tour=bpy.data.scenes['01_ROOM_TOUR'];bpy.context.window.scene=tour;bpy.context.view_layer.update()
walls=[o for o in bpy.data.collections['02_Walls'].objects if o.type=='MESH']
def hits(a,b):
 a=Vector((a[0]*S,a[1]*S,1.4));b=Vector((b[0]*S,b[1]*S,1.4));results=[]
 for o in walls:
  inv=o.matrix_world.inverted();aa=inv@a;bb=inv@b;dd=bb-aa;h,pt,normal,idx=o.ray_cast(aa,dd.normalized(),distance=dd.length)
  if h:results.append(o.name)
 return results
checks={
 'ensuite_west_entry_clear':not hits((2.78,5.66),(3.85,5.66)),
 'ensuite_south_old_entry_closed':bool(hits((3.8,4.75),(3.8,5.6))),
 'shared_bathroom_north_entry_clear':not hits((-2.22,.55),(-2.22,-.65)),
 'shared_bathroom_east_wall_closed':bool(hits((-1.5,-.7),(-2.1,-.7)))
}
assert all(checks.values()),checks
r=json.loads((OUT/'validation.json').read_text());r['bathroom_access_checks']=checks;(OUT/'validation.json').write_text(json.dumps(r,indent=2))
bpy.context.window.scene=plan
for screen in bpy.data.screens:
 for ar in screen.areas:
  if ar.type=='VIEW_3D':
   ar.spaces.active.region_3d.view_perspective='CAMERA';ar.spaces.active.shading.type='SOLID';ar.spaces.active.shading.color_type='MATERIAL'
bpy.data.texts['START_HERE_使用說明'].write('\n修正 v2：主臥套衛由左側主臥前室進入；新增廚房下方之公用浴室。03_PLAN_CHECK 可看位置與入口標示。\n')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C_Unit_RoomTour_v2.blend'))
# An annotated overhead render for direct comparison with source plan.
plan.render.engine='BLENDER_WORKBENCH';plan.display.render_aa='8';plan.display.shading.light='FLAT';plan.display.shading.color_type='MATERIAL';plan.display.shading.show_shadows=False;plan.display.shading.show_cavity=True;plan.display.shading.cavity_type='BOTH';plan.display.shading.background_type='WORLD';plan.world.color=(.94,.94,.92);plan.view_settings.view_transform='Standard'
plan.render.filepath=str(OUT/'renders/01_bathroom_locations.png');bpy.ops.render.render(write_still=True)
print('ACCESS_CHECKS',json.dumps(checks))
