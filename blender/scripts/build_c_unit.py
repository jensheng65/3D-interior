import bpy, math, json, os
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from pathlib import Path
OUT=str(Path(__file__).resolve().parents[1])
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
 if c.name != 'Collection' and c.users==0: bpy.data.collections.remove(c)
scene=bpy.context.scene
scene.name='01_ROOM_TOUR'
scene.unit_settings.system='METRIC'
S=1.1487522872658036; H=2.75
cols={}
for name in ['01_Floors','02_Walls','03_Doors_Windows','04_Fixed_Fixtures','05_Ceilings_HIDE_for_dollhouse','06_Lighting','07_Cameras','08_Reference_Notes']:
 c=bpy.data.collections.new(name); scene.collection.children.link(c); cols[name]=c
ROOT=bpy.data.objects.new('C_UNIT | estimated 21.4 ping | scale XY to recalibrate',None); scene.collection.objects.link(ROOT)
ROOT['interior_area_target_m2']=70.743799; ROOT['area_basis']='User approximate 21.4 ping; footprint incl wall centerlines; balcony excluded'
ROOT['revision']='v2: two bathrooms; master ensuite entry from west; shared bathroom below kitchen'
ROOT['bathroom_count']=2
ROOT['ceiling_height_m']=H; ROOT['source_video']='Not inspected: uploaded MOV exceeds 32 MiB transfer cap'
ROOT['reference_geometry']='Manually traced from C floorplan; photos IMG_3179-3194'
COL='02_Walls'; solids=[]
def move(o,name,mat=None,coll=None,solid=False):
 o.name=name
 for c in list(o.users_collection): c.objects.unlink(o)
 cols[coll or COL].objects.link(o); o.parent=ROOT
 if mat: o.data.materials.append(mat)
 if solid: solids.append(o)
 return o
def mat(name,color,rough=.6,metal=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 return m
wall=mat('Warm off-white plaster / photo matched',(.78,.765,.70),.83)
white=mat('Ceiling / ceramic white',(.9,.9,.85),.4)
black=mat('Black anodised window aluminium',(.025,.032,.033),.32,.45)
oak=mat('Light natural oak',(.55,.39,.22),.68)
walnut=mat('Kitchen cabinetry warm oak',(.32,.22,.13),.52)
gray=mat('Warm grey porcelain',(.46,.46,.42),.48)
darktile=mat('Balcony charcoal tile',(.12,.15,.16),.7)
stone=mat('Off-white quartz worktop',(.84,.83,.74),.28)
steel=mat('Brushed stainless steel',(.48,.52,.54),.25,.85)
glass=mat('Clear glazing',(.5,.7,.75),.08)
p=glass.node_tree.nodes.get('Principled BSDF');p.inputs['Transmission Weight'].default_value=1;p.inputs['IOR'].default_value=1.45
mirror=mat('Mirror',(.8,.83,.86),.06,1)
woodnodes=oak.node_tree.nodes; links=oak.node_tree.links
tex=woodnodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=4; tex.inputs['Detail'].default_value=2
coord=woodnodes.new('ShaderNodeTexCoord'); mapping=woodnodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(3,85,7)
links.new(coord.outputs['Generated'],mapping.inputs[0]);links.new(mapping.outputs[0],tex.inputs['Vector'])
ramp=woodnodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.35,.23,.12,1);ramp.color_ramp.elements[1].color=(.68,.52,.33,1)
links.new(tex.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],woodnodes.get('Principled BSDF').inputs['Base Color'])
def box(name,x,y,z,dx,dy,dz,ma=wall,coll=None,solid=False,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x*S,y*S,z));o=bpy.context.object;o.dimensions=(dx*S,dy*S,dz);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 move(o,name,ma,coll,solid)
 if bevel:
  m=o.modifiers.new('Small softened edges','BEVEL');m.width=bevel;m.segments=2
  o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
 return o
def segment(name,a,b,z,height,thick=.13,ma=wall,coll=None,solid=True):
 x,y=(a[0]+b[0])/2,(a[1]+b[1])/2
 o=box(name,x,y,z,math.dist(a,b),thick,height,ma,coll,solid)
 o.rotation_euler.z=math.atan2(b[1]-a[1],b[0]-a[0]);return o
def slab(name,poly,z,depth,ma,coll):
 verts=[(x*S,y*S,z) for x,y in poly]+[(x*S,y*S,z+depth) for x,y in poly];n=len(poly)
 v=[Vector(x) for x in verts[:n]];tris=tessellate_polygon([v]); faces=[]
 for tri in tris:
  ix=[p if isinstance(p,int) else min(range(n),key=lambda i:(v[i]-p).length) for p in tri];faces+=[tuple(reversed(ix)),tuple(i+n for i in ix)]
 faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new(name,mesh);cols[coll].objects.link(o);o.parent=ROOT;o.data.materials.append(ma);return o
living=[(0,0),(3.2,0),(3.2,5.2),(0,5.2)]
kitchen=[(-2.64,0),(0,0),(0,1.6),(-2.64,1.6)]
bed1=[(2.3,5.2),(3.28,5.2),(3.28,6.55),(5.94,6.55),(5.94,9.6),(3.52,9.6),(2.3,8.53)]
bed2=[(3.2,2.64),(5.94,2.64),(5.94,5.2),(3.2,5.2)]
bed3=[(3.2,0),(5.94,0),(5.94,2.64),(3.2,2.64)]
bath=[(3.28,5.2),(5.94,5.2),(5.94,6.55),(3.28,6.55)]
bath2=[(-4,-1.44),(-1.824,-1.44),(-1.824,0),(-4,0)]
balcony=[(-1.36,1.6),(0,1.6),(0,5.2),(-.75,5.2),(-1.36,4.16)]
rooms=[('Living_Dining',living,oak),('Kitchen',kitchen,gray),('Bedroom_01',bed1,oak),('Bedroom_02',bed2,oak),('Bedroom_03',bed3,oak),('Bathroom_01_Ensuite',bath,gray),('Bathroom_02_Shared',bath2,gray),('Balcony',balcony,darktile)]
for name,poly,ma in rooms:
 o=slab(name+' / floor',poly,-.15,.15,ma,'01_Floors');o['room']=name;o['dimensions']='Estimated from plan, scaled to approx 21.4 ping interior'
 slab(name+' / ceiling',poly,H,.12,white,'05_Ceilings_HIDE_for_dollhouse')
# Walls with true openings. a,b coordinates follow the supplied C plan.
def w(name,a,b): return segment(name,a,b,H/2,H)
def opening_wall(name,a,b,openings,thick=.13,ma=wall):
 length=math.dist(a,b);u=Vector((b[0]-a[0],b[1]-a[1]))/length
 def pt(t): return (a[0]+u.x*t,a[1]+u.y*t)
 cur=0
 for lo,hi,bottom,top in sorted(openings):
  if lo>cur: segment(name+' pier',pt(cur),pt(lo),H/2,H,thick,ma)
  if bottom>0:segment(name+' sill wall',pt(lo),pt(hi),bottom/2,bottom,thick,ma)
  if top<H:segment(name+' lintel',pt(lo),pt(hi),(top+H)/2,H-top,thick,ma)
  cur=hi
 if cur<length: segment(name+' pier',pt(cur),pt(length),H/2,H,thick,ma)
 # skirting follows solid sections only
 cur=0
 for lo,hi,bottom,top in sorted(openings)+[(length,length,0,0)]:
  end=hi if bottom>0 else lo
  if end>cur: segment(name+' skirting',pt(cur),pt(end),.045,.09,thick+.018,oak,'03_Doors_Windows',False)
  cur=hi
opening_wall('South entry wall',(-2.64,0),(5.94,0),[(.10,.77,0,2.14),(2.79,3.67,0,2.2)],.18)
opening_wall('East facade',(5.94,0),(5.94,9.6),[(.65,2.15,.85,2.35),(3.02,4.45,.85,2.35)],.18)
w('Master north wall',(3.52,9.6),(5.94,9.6))
opening_wall('Master diagonal facade',(2.3,8.53),(3.52,9.6),[(.12,1.5,.62,2.4)],.18)
w('Master west wall',(2.3,5.2),(2.3,8.53))
opening_wall('Living north / master entrance',(0,5.2),(3.28,5.2),[(.5,2.1,.95,2.32),(2.4,3.16,0,2.18)])
w('Ensuite south CLOSED to Bedroom 02',(3.28,5.2),(5.94,5.2))
w('Bathroom north',(3.28,6.55),(5.94,6.55))
opening_wall('Ensuite west ENTRY from master',(3.28,5.2),(3.28,6.55),[(.08,.84,0,2.14)])
w('Shared bathroom north exterior',(-4,0),(-2.64,0))
w('Shared bathroom south',(-4,-1.44),(-1.824,-1.44))
w('Shared bathroom east',(-1.824,-1.44),(-1.824,0))
opening_wall('Shared bathroom west',(-4,-1.44),(-4,0),[(.30,1.10,1.25,2.35)],.18)
opening_wall('Living / bedrooms',(3.2,0),(3.2,5.2),[(.12,.88,0,2.18),(3.87,4.63,0,2.18)])
w('Between bedrooms',(3.2,2.64),(5.94,2.64))
opening_wall('Living west / balcony',(0,0),(0,5.2),[(.12,1.17,0,2.2),(3.3,4.88,0,2.4)])
w('Kitchen north',(-2.64,1.6),(0,1.6))
opening_wall('Kitchen west',(-2.64,0),(-2.64,1.6),[(.7,1.18,1.03,2.42)],.18)
# Structural nibs observed in floorplan / empty-room photographs
box('Bedroom 03 corner column',5.7,.28,H/2,.48,.56,H)
box('Master service duct',5.7,6.75,H/2,.48,.4,H)
# Frames and glazing in arbitrary wall direction
def frame(name,a,b,z0,z1,glaze=True,cross=True,door=False):
 width=math.dist(a,b);ux=(b[0]-a[0])/width;uy=(b[1]-a[1])/width
 def pt(t):return(a[0]+ux*t,a[1]+uy*t)
 for pos in [0,width]:segment(name+' jamb',pt(pos-.025),pt(pos+.025),(z0+z1)/2,z1-z0,.085,black,'03_Doors_Windows',False)
 for z in [z0,z1]:segment(name+' rail',a,b,z,.055,.085,black,'03_Doors_Windows',False)
 if cross:
  segment(name+' transom',a,b,z0+(z1-z0)*.36,.045,.075,black,'03_Doors_Windows',False)
  segment(name+' mullion',pt(width/2-.018),pt(width/2+.018),(z0+(z1-z0)*.36+z1)/2,(z1-z0)*.64,.075,black,'03_Doors_Windows',False)
 if glaze:
  o=segment(name+' glass',a,b,(z0+z1)/2,z1-z0,.012,glass,'03_Doors_Windows',False);o['not_collision']=True
frame('Bedroom 03 window',(5.94,.65),(5.94,2.15),.85,2.35)
frame('Bedroom 02 window',(5.94,3.02),(5.94,4.45),.85,2.35)
a=Vector((2.3,8.53));u=Vector((1.22,1.07)).normalized()
frame('Master diagonal window',a+u*.12,a+u*1.5,.62,2.4)
frame('Dining north window',(.5,5.2),(2.1,5.2),.95,2.32)
frame('Shared bathroom shower window',(-4,-1.14),(-4,-.34),1.25,2.35,cross=False)
frame('Kitchen narrow window',(-2.64,.7),(-2.64,1.18),1.03,2.42,cross=False)
# Balcony sliding panels parked together; other half is open for walking
frame('Balcony door opening',(0,3.3),(0,4.88),.025,2.4,False,False)
frame('Balcony sliding leaf A',(0,4.11),(0,4.86),.04,2.37)
frame('Balcony sliding leaf B',(-.04,4.11),(-.04,4.86),.04,2.37)
# Door surrounds; interior leaves omitted from route; entry door closed
for name,a,b in [('Bedroom 03',(3.2,.12),(3.2,.88)),('Bedroom 02',(3.2,3.87),(3.2,4.63)),('Master',(2.4,5.2),(3.16,5.2)),('Ensuite',(3.28,5.28),(3.28,6.04)),('Shared bathroom',(-2.54,0),(-1.87,0)),('Kitchen',(0,.12),(0,1.17))]:
 frame(name+' doorway',a,b,0,2.18,False,False)
segment('Entry dark door',(.15,0),(1.03,0),1.1,2.2,.06,walnut,'03_Doors_Windows',True)
frame('Entry surround',(.15,0),(1.03,0),0,2.2,False,False)
# Balcony edge low glass railing and end walls
w('Balcony north end',(-.75,5.2),(0,5.2))
w('Balcony south end',(-1.36,1.6),(0,1.6))
for i,(a,b) in enumerate([((-1.36,1.6),(-1.36,4.16)),((-1.36,4.16),(-.75,5.2))]):
 segment('Balcony curb',a,b,.09,.18,.12,darktile,'02_Walls')
 frame('Balcony railing '+str(i),a,b,.18,1.16,True,False)
 for f in [.25,.5,.75]:
  p=Vector(a).lerp(Vector(b),f);box('Railing vertical',p.x,p.y,.65,.045,.045,1.05,black,'03_Doors_Windows')
# Fixed furniture and kitchen
COL='04_Fixed_Fixtures'
box('Kitchen lower cabinets',-1.29,1.31,.43,2.42,.53,.84,walnut,bevel=.008)
box('Kitchen quartz countertop',-1.29,1.30,.88,2.47,.59,.055,stone,bevel=.008)
for x in [-2.12,-1.52,-.92,-.32]:
 box('Cabinet seam',x,1.033,.43,.012,.012,.72,black)
box('Pale green glass splashback',-1.28,1.515,1.23,2.45,.02,.64,mat('Sage glass splashback',(.5,.66,.59),.22))
box('Kitchen upper cabinets',-1.29,1.42,2.08,2.42,.35,.69,walnut)
for x in [-2.12,-1.52,-.92,-.32]:box('Upper door seam',x,1.238,2.08,.012,.01,.65,black)
box('Hob black glass',-2,1.27,.918,.65,.4,.018,black,bevel=.01)
def cyl(name,x,y,z,r,depth,ma,rot=None):
 bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=depth,location=(x*S,y*S,z));o=move(bpy.context.object,name,ma)
 if rot:o.rotation_euler=rot
 return o
for x in [-2.17,-1.83]:cyl('Gas burner',x,1.27,.94,.10,.025,steel)
box('Sink rim',-.60,1.27,.92,.64,.41,.025,steel,bevel=.025)
box('Sink dark basin',-.6,1.27,.936,.53,.32,.015,black,bevel=.04)
cyl('Faucet stem',-.59,1.48,1.08,.022,.32,steel)
segment('Faucet spout',(-.59,1.48),(-.59,1.28),1.23,.035,.035,steel,COL,False)
box('Range hood',-2,1.39,1.72,.72,.42,.10,steel)
# Master ensuite: west entry from master vestibule, south wall is closed.
# Bathroom: sink and WC along north wall, shower at east end.
box('Vanity cabinet',3.67,6.24,.44,.65,.5,.72,walnut,bevel=.01)
box('Vanity countertop',3.67,6.23,.83,.72,.56,.055,stone,bevel=.01)
box('Basin',3.67,6.21,.87,.48,.32,.05,white,bevel=.05)
cyl('Basin tap',3.67,6.43,.98,.019,.24,steel)
box('Bathroom mirror',3.67,6.477,1.59,.7,.02,.96,mirror)
box('WC tank',4.45,6.35,.58,.38,.22,.65,white,bevel=.07)
def sphere(name,x,y,z,dx,dy,dz,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=(x*S,y*S,z));o=bpy.context.object;o.scale=(dx*S/2,dy*S/2,dz/2);return move(o,name,ma)
sphere('Toilet pedestal',4.45,6.09,.24,.32,.42,.46,white)
sphere('Toilet bowl',4.45,6.05,.43,.46,.65,.25,white)
sphere('WC inner',4.45,6.00,.535,.31,.44,.018,gray)
box('Shower tray',5.38,5.88,.035,1.04,1.18,.07,gray)
frame('Shower screen',(4.85,5.27),(4.85,6.48),.07,2.16,True,False)
cyl('Shower riser',5.83,5.98,1.45,.018,1.3,steel)
box('Shower head',5.65,5.98,2.12,.28,.21,.04,steel,bevel=.025)
# Tile lining only bathroom interior
for a,b in [((3.33,6.48),(5.87,6.48)),((5.87,5.28),(5.87,6.48)),((3.35,6.08),(3.35,6.48))]:segment('Bathroom tile lining',a,b,1.35,2.7,.018,gray,COL,False)
# Second bathroom belongs to C: below kitchen, immediately above the lift on source plan.
box('Shared vanity cabinet',-2.18,-1.15,.44,.55,.44,.72,walnut,bevel=.01)
box('Shared vanity countertop',-2.18,-1.13,.83,.62,.50,.055,stone,bevel=.01)
box('Shared basin',-2.18,-1.10,.87,.46,.30,.05,white,bevel=.04)
cyl('Shared basin tap',-2.18,-1.32,.98,.019,.24,steel)
box('Shared framed mirror',-2.18,-1.365,1.59,.66,.035,.91,white)
box('Shared mirror glass',-2.18,-1.34,1.59,.57,.015,.82,mirror)
box('Shared WC tank',-2.83,-1.25,.58,.36,.22,.65,white,bevel=.06)
sphere('Shared toilet pedestal',-2.83,-1.03,.24,.32,.42,.46,white)
sphere('Shared toilet bowl',-2.83,-.94,.43,.44,.62,.25,white)
sphere('Shared WC inner',-2.83,-.90,.535,.30,.42,.018,gray)
box('Shared shower tray',-3.57,-.72,.035,.71,1.25,.07,gray)
frame('Shared shower glass screen',(-3.17,-1.35),(-3.17,-.08),.07,2.16,True,False)
cyl('Shared shower riser',-3.86,-1.29,1.45,.018,1.3,steel)
box('Shared shower head',-3.72,-1.29,2.12,.28,.21,.04,steel,bevel=.02)
for a,b in [((-3.92,-1.365),(-1.90,-1.365)),((-1.90,-1.365),(-1.90,-.08))]:segment('Shared bathroom tile lining',a,b,1.35,2.7,.018,gray,COL,False)
# Living TV built-in, seen in photos (fixed, estimate)
box('TV warm stone panel',.075,2.14,1.37,.08,1.84,2.4,stone)
box('TV floating oak low cabinet',.22,2.14,.31,.42,1.84,.34,walnut,bevel=.006)
# Cove and beams: linked to ceiling collection for easy hide
COL='05_Ceilings_HIDE_for_dollhouse'
for name,poly,ma in rooms:
 if name in ['Balcony','Bathroom_01_Ensuite','Bathroom_02_Shared','Kitchen']:continue
 for i in range(len(poly)):
  a,b=poly[i],poly[(i+1)%len(poly)]
  segment(name+' perimeter ceiling drop',a,b,H-.12,.24,.25,white,COL,False)
segment('Living cross beam',(0,1.18),(3.2,1.18),H-.18,.36,.22,white,COL,False)
# Lighting
COL='06_Lighting'
def area(name,x,y,z,power,size,color=(1,.91,.78),target=None):
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
 o=bpy.data.objects.new(name,data);cols[COL].objects.link(o);o.location=(x*S,y*S,z)
 if target:o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 return o
for name,x,y,power,size in [('Living',1.6,2.7,230,3),('Dining',1.5,4.5,110,1.5),('Kitchen',-1.3,.65,110,1.7),('Bedroom 01',4.2,8,180,2.4),('Bedroom 02',4.5,3.85,130,2),('Bedroom 03',4.5,1.3,130,2),('Ensuite',4.5,5.85,120,1.5),('Shared bathroom',-2.9,-.7,100,1.5),('Balcony',-.7,3.4,80,1.5)]:
 area(name+' ceiling light',x,y,H-.2,power,size)
 diff=cyl(name+' diffuser',x,y,H-.11,.09,.018,white)
 for c in list(diff.users_collection):c.objects.unlink(diff)
 cols['05_Ceilings_HIDE_for_dollhouse'].objects.link(diff)
for x,y,target in [(7,1.4,(3*S,1.4*S,1)),(7,3.7,(3*S,3.7*S,1)),(-2,4,(1*S,3*S,1)),(2,10,(4*S,8*S,1))]:area('Soft daylight',x,y,3.5,450,4,(.8,.9,1),target)
world=bpy.data.worlds.new('Soft daylight world');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.75,.9,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35;scene.world=world
# Cameras
COL='07_Cameras'
def camera(name,pos,target,lens=21):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_start=.035;d.clip_end=200;o=bpy.data.objects.new(name,d);cols[COL].objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
cam=camera('TOUR | Space to play | View Navigation Walk',(.65*S,.65*S,1.62),(1.5*S,4*S,1.5));scene.camera=cam
# Polyline route with ease-in/out at each waypoint: every transition stays in actual openings.
# (time seconds, x,y, look x,look y)
route=[(0, 0.65, 0.6, 1.4, 4.6), (4, 1.5, 2.6, 0, 2.5), (7, 1.5, 4, 0, 4), (9, 0, 3.7, -1, 3.7), (11, -0.65, 3.7, -1.4, 3.3), (14, 0, 3.7, 1.5, 4.8), (17, 2.78, 4.7, 2.78, 6), (19, 2.78, 5.8, 2.78, 7.2), (20.5, 2.78, 6.95, 4.6, 8.5), (22, 4.45, 7.6, 3, 9), (23.5, 2.78, 6.95, 2.78, 5.8), (25, 2.78, 5.8, 3.8, 5.66), (27, 2.78, 5.66, 4.5, 5.85), (29, 3.85, 5.66, 5.5, 6), (32, 2.78, 5.66, 2.78, 4.7), (34, 2.78, 4.25, 4.7, 4.2), (37, 4.55, 4.25, 5.8, 3.7), (40, 2.7, 4.25, 2.7, 0.5), (44, 2.7, 0.5, 4.7, 1.5), (47, 4.55, 0.5, 5.6, 2), (50, 2.7, 0.5, 0.5, 0.6), (53, 0.5, 0.65, -2, 0.65), (56, -1.4, 0.65, -2.5, 1.3), (58, -2.22, 0.55, -2.22, -0.7), (61, -2.22, -0.65, -3.2, -1.0), (64, -2.22, -0.65, -2.17, -1.35), (67, -2.22, 0.55, 0.5, 0.65), (70, 0.5, 0.65, 1.5, 4), (74, 1.5, 3.5, 1.5, 0.4)]
scene.render.fps=24;scene.frame_start=1;scene.frame_end=1777
# Dense keys avoid Bezier overshoot and camera cutting corners
lastq=None;route_samples=[]
for idx in range(len(route)-1):
 a,b=route[idx],route[idx+1];f0=round(a[0]*24)+1;f1=round(b[0]*24)+1
 for f in range(f0,f1+1):
  t=(f-f0)/(f1-f0);t=t*t*(3-2*t)
  vals=[a[k]*(1-t)+b[k]*t for k in range(1,5)]
  x,y,lx,ly=vals;cam.location=(x*S,y*S,1.62);q=(Vector((lx*S,ly*S,1.5))-cam.location).to_track_quat('-Z','Y')
  if lastq and lastq.dot(q)<0:q=-q
  cam.rotation_mode='QUATERNION';cam.rotation_quaternion=q;lastq=q.copy();cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
  if True:route_samples.append((f,x*S,y*S,1.62))
for fc in cam.animation_data.action.fcurves:
 for kp in fc.keyframe_points:kp.interpolation='LINEAR'
for sec,name in [(0,'01 Entry / Living'),(9,'02 Balcony'),(19,'03 Master bedroom'),(29,'04 Master ensuite'),(37,'05 Bedroom 02'),(47,'06 Bedroom 03'),(56,'07 Kitchen'),(61,'08 Shared bathroom'),(74,'09 Living')]:scene.timeline_markers.new(name,frame=sec*24+1)
# Static views
camera('VIEW Living from dining',(1.75*S,4.7*S,1.6),(1.4*S,.7*S,1.3),19)
camera('VIEW Kitchen',(-.05*S,.45*S,1.55),(-2*S,1.2*S,1.25),19)
camera('VIEW Bedroom 01',(2.85*S,6.95*S,1.6),(4.35*S,8.6*S,1.3),21)
camera('VIEW Bedroom 02',(3.5*S,4.4*S,1.6),(5.7*S,3.5*S,1.3),19)
camera('VIEW Bedroom 03',(3.5*S,.5*S,1.6),(5.5*S,1.8*S,1.3),19)
camera('VIEW Master ensuite',(3.35*S,5.66*S,1.6),(5.15*S,6.05*S,1.2),17)
camera('VIEW Shared bathroom',(-2.22*S,-.05*S,1.6),(-2.95*S,-1.1*S,1.15),17)
# Intro readme embedded
readme='''C UNIT v2 / C戶空間重建：兩間浴室；主臥套衛西側入口、公用浴室在廚房下方。\n\n依使用者提供平面圖與 16 張照片手動重建。\n室內約 21.4 坪 / 70.74 m²；此為依使用者暫估坪數校正之中心線投影面積，非丈量淨面積。陽台另計。\n層高暫估 2.75 m；窗台、梁、門高與設備位置均待實測。\n影片 IMG_3195.MOV 超過 32 MiB 讀取限制，未用於建模。\n\n01_ROOM_TOUR：數字鍵盤 0 進入相機，Space 播放 74 秒導覽。\n自由走動：3D 視窗 View > Navigation > Walk Navigation（Shift+`），WASD 移動、滑鼠轉向、滾輪調速，左鍵確認、Esc 離開。\n若要脫離導覽相機自由走動，先數字鍵盤 0 離開相機。\n02_DOLLHOUSE：俯看空間，天花板隱藏。\n所有房間均為真正牆面與開口；室內門片省略以保持通道開放。\n固定廚具、浴室設備與電視櫃為示意估算；活動家具省略。\n\n原點：入口牆西側與客廳西牆交點；+Y 指向圖面上方，非地理正北。\nC_UNIT 根物件可調整 XY 比例，但相機及燈光需要同步改動；建議修改腳本面積參數再生成。\n來源對照與限制詳見 README_zh-TW.md。\n'''
bpy.data.texts.new('START_HERE_使用說明').write(readme)
scene['tour_instructions']='Numpad 0, Space. Free walk: View > Navigation > Walk Navigation.'
scene.render.engine='CYCLES';scene.cycles.samples=40;scene.cycles.use_denoising=False
scene.render.resolution_x=1280;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
scene.frame_set(1)
# Dollhouse scene sharing geometry; exclude only ceiling
bpy.ops.scene.new(type='LINK_COPY');doll=bpy.context.scene;doll.name='02_DOLLHOUSE'
for lc in doll.view_layers[0].layer_collection.children:
 if lc.name=='05_Ceilings_HIDE_for_dollhouse':lc.exclude=True
# inherited collection hierarchy may be linked by scene.new; keep exclusions scene-specific
scene=bpy.data.scenes['01_ROOM_TOUR']
bpy.context.window.scene=scene
bird=camera('DOLLHOUSE Camera',(-13,-17,24),(1.0*S,4.0*S,0),45);bird.data.type='ORTHO';bird.data.ortho_scale=20.0;doll.camera=bird
bpy.context.window.scene=doll
bpy.ops.scene.new(type='LINK_COPY');plan=bpy.context.scene;plan.name='03_PLAN_CHECK'
for lc in plan.view_layers[0].layer_collection.children:
 if lc.name=='05_Ceilings_HIDE_for_dollhouse':lc.exclude=True
plan_cam=camera('PLAN Camera',(.9*S,4.0*S,30),(.9*S,4.0*S,0),45);plan_cam.data.type='ORTHO';plan_cam.data.ortho_scale=14.5;plan.camera=plan_cam
plan.render.resolution_x=1400;plan.render.resolution_y=1600
plan['orientation']='Matches source floorplan: +Y is up; not compass north'
# Save viewport as dollhouse, user can switch to TOUR scene.
bpy.context.window.scene=doll
for screen in bpy.data.screens:
 for ar in screen.areas:
  if ar.type=='VIEW_3D':
   ar.spaces.active.region_3d.view_perspective='CAMERA';ar.spaces.active.shading.type='MATERIAL'
# Verify route stays clear of wall meshes with a body clearance radius at eye level
bpy.context.view_layer.update()
violations=[]
for f,x,y,z in route_samples:
 for o in solids:
  local=o.matrix_world.inverted() @ Vector((x,y,z))
  dims=o.dimensions
  # mesh cubes already have dimensions baked, local bounds measured directly
  bounds=[v.co for v in o.data.vertices]
  lo=[min(v[i] for v in bounds) for i in range(3)];hi=[max(v[i] for v in bounds) for i in range(3)]
  if all(lo[i]-.18<local[i]<hi[i]+.18 for i in range(3)):
   violations.append({'frame':f,'object':o.name})
report={'objects':len(bpy.data.objects),'rooms':len(rooms),'tour_seconds':74,'bathroom_count':2,'ensuite_access':'west from master bedroom; south wall closed','shared_bathroom_access':'north from kitchen','sample_count':len(route_samples),'wall_clearance_violations':violations,'scale':S,'estimated_interior_m2':70.743799}
open(OUT+'/validation.json','w').write(json.dumps(report,indent=2))
open(OUT+'/route.json','w').write(json.dumps(route))
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/C_Unit_RoomTour_v2.blend')
print('BUILD_REPORT',json.dumps(report))
