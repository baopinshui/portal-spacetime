"""Blender 4.1 --factory-startup -b --disable-autoexec portal_gun.blend -P export_prop.py
Only the two visible prop meshes and their packed maps are used. See 道具/来源.md.
"""
import bpy, struct, json
from pathlib import Path
dest=Path(__file__).resolve().parent/'道具'
cache=Path(bpy.data.filepath).parent
for img in bpy.data.images:
    if img.packed_file and img.name.startswith('portal_gun_') and img.name.count('_')==2:
        (cache/img.name).write_bytes(img.packed_file.data)
dg=bpy.context.evaluated_depsgraph_get()
mesh=bytearray()
lookup={}
indices=[]
for objname in ('PortalGun','PortalGun_Glass'):
    glass=objname.endswith('_Glass')
    source=bpy.data.objects[objname]
    tri=source.modifiers.new('Film triangles','TRIANGULATE')
    tri.keep_custom_normals=True
    dg.update()
    obj=source.evaluated_get(dg)
    m=obj.to_mesh()
    m.calc_loop_triangles()
    m.calc_tangents()
    normals=obj.matrix_world.to_3x3().inverted().transposed()
    for tri in m.loop_triangles:
        for idx in tri.loops:
            loop=m.loops[idx]
            vert=m.vertices[loop.vertex_index]
            x,y,z=obj.matrix_world @ vert.co
            nx,ny,nz=(normals @ loop.normal).normalized()
            tx,ty,tz=(obj.matrix_world.to_3x3() @ loop.tangent).normalized()
            u,v=m.uv_layers.active.data[idx].uv
            bone=0
            if not glass and vert.groups:
                name=obj.vertex_groups[max(vert.groups,key=lambda x:x.weight).group].name
                if name.startswith('prong_'):bone=int(name[6])
            vals=[-x,z,-y,-nx, nz,-ny,-tx,tz,-ty,-loop.bitangent_sign,u,v]
            assert max(map(abs,vals))<1.8
            # Signed little-endian. 1 unit = 1/16384 m, normals use the same grid.
            row=struct.pack('<12h2h',*(round(x*16384) for x in vals),bone,int(glass))
            if row not in lookup:
                lookup[row]=len(lookup)
                mesh+=row
            indices.append(lookup[row])
    obj.to_mesh_clear()
assert len(lookup)<65536
(dest/'prop.bin').write_bytes(struct.pack('<II',len(lookup),len(indices))+mesh+struct.pack('<%dH'%len(indices),*indices))
print('vertices',len(lookup),'triangles',len(indices)//3)