import bpy,os,json
def pt(x):return tuple(round(v,5) for v in x)
o=bpy.data.objects['PortalGun']
a=bpy.data.objects['PortalGun_Armature']
for b in a.pose.bones:print(b.name,pt(a.matrix_world@b.head),pt(a.matrix_world@b.tail),b.rotation_mode,pt(b.rotation_quaternion))
print([v.name for v in o.vertex_groups],o.data.uv_layers.active.name)
for name in ['portal_gun','glass']:
 for n in bpy.data.materials[name].node_tree.nodes:
  if n.type=='TEX_IMAGE':print(n.name,n.image.name,n.image.colorspace_settings.name)
for i in bpy.data.images:
 if i.name.startswith('portal_gun_') and not any(x in i.name for x in ['blue','green','orange']):
  print(i.name,i.filepath,i.packed_file)
  if i.packed_file:open(i.name,'wb').write(i.packed_file.data)