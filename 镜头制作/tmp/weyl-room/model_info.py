import bpy, mathutils as m
d=bpy.context.evaluated_depsgraph_get()
def pt(x):return tuple(round(v,4) for v in x)
for o in bpy.context.scene.objects:
 if o.type in ('MESH','CURVE'):
  e=o.evaluated_get(d)
  vs=[e.matrix_world@m.Vector(v) for v in e.bound_box]
  print(o.name,'hidden' if o.hide_render else '',len(e.data.polygons) if o.type=='MESH' else '',pt(map(min,zip(*vs))),pt(map(max,zip(*vs))),[x.name for x in o.material_slots])
 else: print(o.name,o.type)
for i in bpy.data.images:print('IMG',i.name,i.size[:])