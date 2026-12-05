"""Compare recorded PSOLID triangle hits and event caches with the scene's double-precision worldlines."""
import gzip
import json
import struct
import subprocess
from pathlib import Path

import numpy as np
from software_vulkan import context, program, target, texture, draw
from test_shader import uniform

here = Path(__file__).resolve().parent
folder = here.parent / 'examples/material-results'
renderer = context(True)
source = (here / 'validation/material.frag').read_text(encoding='utf8')
p = program(source[:source.rindex('void main(){')] + '''
uniform int mode,chart,frame;
uniform vec4 testX,testK;
void main(){
 int id=int(gl_FragCoord.x);
 vec3 q=esTex(uSolidQ,frame*uSolidSize.x+id).xyz;
 if(mode<2){
   outColor=mode==0?esEvent(q,frame,chart):materialNodeEvent(id,q,frame,chart);
 }else{
   float best=FAR;esTriangle(0,ivec3(0,1,2),-1,frame,chart,testX,testK,best);
   outColor=vec4(best,solidNearest?1.:0.,0.,1.);
 }
}''')

# esNode may access the section-link integer sampler, even with real node IDs.
import ctypes as C
from software_vulkan import fn
handle=C.c_uint()
fn('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(handle))
fn('glActiveTexture',None,[C.c_uint])(33984+9)
fn('glBindTexture',None,[C.c_uint,C.c_uint])(3553,handle)
param=fn('glTexParameteri',None,[C.c_uint,C.c_uint,C.c_int])
param(3553,10241,9728);param(3553,10240,9728)
fn('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,0x8D82,1,1,0,0x8D99,5124,None)
uniform(p,'uSolidLinks',[9],'i')
report = {}
for name in ('rel_center','rel_roll','hard_center'):
    scene=json.loads((folder/(name+'.scene.json')).read_text(encoding='utf8'))
    with gzip.open(folder/(name+'.psolid.gz'),'rb') as stream:
        assert stream.read(8)==b'PSOLID01'
        header=json.loads(stream.read(struct.unpack('<I',stream.read(4))[0]))
        start=stream.tell()
        count=header['vertices']; frames=14
        stream.seek(start+header['arrays']['qstrain']['offset'])
        q=np.frombuffer(stream.read(16*count*frames),'<f4').reshape(frames,count,4)
        stream.seek(start+header['arrays']['triangles']['offset'])
        tri=np.frombuffer(stream.read(12),'<i4')
    ids=[*tri,*np.linspace(0,count-1,9,dtype=int)]
    q=q[:,ids,:].copy()
    meta={k:header[k] for k in ('start','dt','c','a','h')}
    meta.update(frames=frames,vertices=len(ids))
    args=dict(meta=meta,scene=scene,vertices=q.tolist(),observerFrame=7.3)
    packed=json.loads(subprocess.check_output(['node',str(here/'test_frame_data.cjs')],input=json.dumps(args).encode()))
    assert packed['active']
    expected=np.asarray(packed['expected'])
    target(len(ids),1)
    for unit,key,data in [(5,'uSolidQ',q),(8,'uWorldNodes',packed['window']),(15,'uMaterialFrames',packed['table'])]:
        texture(unit,np.asarray(data).reshape(-1,4));uniform(p,key,[unit],'i')
    uniform(p,'uSolidSize',[len(ids),frames,0,0],'i')
    uniform(p,'uParams',[scene['params']['R'],meta['a'],meta['h']])
    uniform(p,'uGluing[0]',[0,-1 if scene['mouths'][0]['gluing']['handedness']=='preserve' else 1])
    uniform(p,'uWorldWindow',[*packed['starts'],6,packed['width']],'i')
    uniform(p,'uSolidWork',[3,4],'i')
    errors=np.zeros(4);hits=[]
    for frame in (0,2,6,7,11):
        uniform(p,'frame',[frame],'i');uniform(p,'uSolidFrame',[frame],'i')
        for chart in (0,1):
            uniform(p,'chart',[chart],'i')
            for mode in (0,1):
                uniform(p,'mode',[mode],'i')
                errors=np.maximum(errors,np.max(np.abs(draw(len(ids),1)[0]-expected[chart,frame]),axis=0))
        # The recorded initial face is on the moving mouth side. Aim at the
        # interior of its first spacetime simplex, using double-precision events.
        vertices=expected[1,frame,:3].copy()
        top=expected[1,frame+1,2].copy();top[3]+=1
        point=(vertices.sum(axis=0)+top)/4
        normal=np.cross(vertices[1,:3]-vertices[0,:3],vertices[2,:3]-vertices[0,:3])
        normal/=np.linalg.norm(normal)
        K=np.r_[normal,-1/(meta['c']*meta['dt'])]
        uniform(p,'testX',point-.02*K);uniform(p,'testK',K)
        uniform(p,'mode',[2],'i')
        pixel=draw(len(ids),1)[0,0]
        assert pixel[1]==1,(name,frame,pixel)
        hits.append(abs(float(pixel[0])-.02))
    assert np.max(errors[:3])<5e-6 and errors[3]<1e-4 and max(hits)<5e-6,(name,errors,hits)
    report[name]=dict(maxPositionErrorM=float(max(errors[:3])),maxTimeErrorSeconds=float(errors[3]*meta['dt']),
                      maxHitDistanceErrorM=max(hits),hitRays=len(hits))
result=dict(renderer=renderer,scenes=report)
(here/'validation/legacy-hits.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))
