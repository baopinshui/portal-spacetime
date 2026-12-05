"""Time the delivered WebGL shaders on native ANGLE/Vulkan. No browser presentation."""
import ctypes as C, gzip, hashlib, json, re, struct, subprocess, sys, time
from pathlib import Path
import numpy as np
from software_vulkan import context, program, texture, target, fn
from test_shader import bind_packet, uniform
here=Path(__file__).resolve().parent
W,H=1920,1080
folder=here.parent/'examples/material-results/slow-rim-exterior'
meta=json.loads((folder/'result.material.json').read_text(encoding='utf8'))
packet=meta['packets'][0]
blob=gzip.decompress((folder/packet['file']).read_bytes())
size=struct.unpack_from('<I',blob,8)[0];desc=json.loads(blob[12:12+size])
arrays={k:np.frombuffer(blob,'f4',count=v['bytes']//4,offset=12+size+v['offset']).reshape(v['shape']) for k,v in desc['arrays'].items()}
T=(packet['start']+packet['end'])/2
eye=[-2.73,0.,1.12];tan=.5
idle=[int(subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu','--format=csv,noheader,nounits']).strip()) for _ in range(3)]
renderer=context(True)
finish=fn('glFinish',None,[]);use=fn('glUseProgram',None,[C.c_uint]);enable=fn('glEnable',None,[C.c_uint]);disable=fn('glDisable',None,[C.c_uint]);scissor=fn('glScissor',None,[C.c_int]*4)
setmask=fn('glStencilMask',None,[C.c_uint]);stencilfunc=fn('glStencilFunc',None,[C.c_uint,C.c_int,C.c_uint]);op=fn('glStencilOp',None,[C.c_uint]*3);draw=fn('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int]);clear=fn('glClear',None,[C.c_uint])
target(W,H)
rb=C.c_uint();fn('glGenRenderbuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(rb));fn('glBindRenderbuffer',None,[C.c_uint,C.c_uint])(36161,rb)
fn('glRenderbufferStorage',None,[C.c_uint,C.c_uint,C.c_int,C.c_int])(36161,0x8D48,W,H)
fn('glFramebufferRenderbuffer',None,[C.c_uint]*4)(36160,0x8D20,36161,rb)
assert fn('glCheckFramebufferStatus',C.c_uint,[C.c_uint])(36160)==36053
texture(0,np.zeros((1,4),'f4'))
it=C.c_uint();fn('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(it));fn('glActiveTexture',None,[C.c_uint])(33984+9);fn('glBindTexture',None,[C.c_uint,C.c_uint])(3553,it)
param=fn('glTexParameteri',None,[C.c_uint,C.c_uint,C.c_int]);param(3553,10241,9728);param(3553,10240,9728)
fn('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(3553,0,0x8D82,1,1,0,0x8D99,5124,None)
ctx=dict(canvas=dict(width=W,height=H),camera=dict(state=dict(chart=0,q=eye),U=[1,0,0,0],coordinateTime=T*meta['c']),settings=dict(fov=np.rad2deg(2*np.arctan(tan))),roots=desc['roots'],treeFloats=arrays['tree'].size)
js="""const fs=require('fs'),vm=require('vm'),input=fs.readFileSync(0),params=JSON.parse(process.argv[1]);
const bytes=input.buffer.slice(input.byteOffset,input.byteOffset+input.length);
Object.assign(globalThis,params,{lightC:()=>299792458,PortalStudioCore:{rayVisual:()=>({blend:0})},solidTexture:x=>x,gl:{deleteTexture(){}}});
camera._restDirections=()=>[[1,0,0],[0,1,0],[0,0,-1]];
const d={tileTree:new Float32Array(bytes,0,params.treeFloats),roots:params.roots};
const q=new Float32Array(bytes,4*params.treeFloats);
for(const name of ['planes','tiles'])vm.runInThisContext(fs.readFileSync(name+'.js','utf8'));
d.leafBounds=materialLeafBounds(q,d.tileTree);
const first=materialTileLists(d,null);
process.stdout.write(Buffer.from(first.texture.buffer));
const times=[];
for(let i=0;i<11;i++){
 camera.state.q[0]+=.0001;
 const start=performance.now();materialTileLists(d,null);times.push(performance.now()-start);
}
process.stderr.write(JSON.stringify({tiles:first.cells,entries:first.texture.length/4-Math.ceil(canvas.width/32)*Math.ceil(canvas.height/32),movingEyeListBuildMs:times.slice(4)}));"""
packing=subprocess.run(['node','-e',js,json.dumps(ctx)],input=arrays['tree'].tobytes()+arrays['position'].tobytes(),capture_output=True,cwd=here,check=True)
tiles=np.frombuffer(packing.stdout,'f4')
cpu=json.loads(packing.stderr)
html=(here.parent/'portal_realtime_v3_3.html').read_text(encoding='utf8')
sources={'before':Path(sys.argv[1]).read_text(encoding='utf8'),'solid':re.search(r'<script id="solidFragmentShader"[^>]*>([\s\S]*?)</script>',html)[1],'direct':re.search(r'<script id="materialExteriorShader"[^>]*>([\s\S]*?)</script>',html)[1]}
compiled={}
for label,source in sources.items():
 print('linking',label,flush=True);p=program(source.strip());compiled[label]=p
 for k in ['uSolidPatch','uSolidLinks','uSolidTriangles']:uniform(p,k,[9],'i')
 bind_packet(p,arrays,desc['roots'],T,meta['start'],meta['end'],meta)
 texture(14,tiles);uniform(p,'uMaterialTiles',[14],'i');uniform(p,'uTileColumns',[(W+31)//32],'i')
 for name,v in dict(uResolution=[W,H],uCamU=[1,0,0,0],uCamRight=[0,1,0,0],uCamUp=[0,0,1,0],uCamForward=[0,0,0,-1],uCamQ=eye,uTanHalfFov=[tan],uStep=[.1],uExposure=[1],uSceneScale=[2],uFogDistance=[170],uGround=[-4]).items():uniform(p,name,v)
 for name,v in dict(uBudget=512,uCamChart=0,uMouthCount=2,uProperStages=4,uRootSteps=18,uSolidColor=0).items():uniform(p,name,[v],'i')
 loc=fn('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p]);ptr=C.POINTER(C.c_float)
 for name,v,dim in [('uCenters[0]',[-6,0,0,0,0,0],3),('uGluing[0]',[0,-1],2)]:
  a=np.array(v,'f4');fn('glUniform'+str(dim)+'fv',None,[C.c_int,C.c_int,ptr])(loc(p,name.encode()),len(v)//dim,a.ctypes.data_as(ptr))
 a=np.tile(np.eye(3,dtype='f4').ravel(),2);fn('glUniformMatrix3fv',None,[C.c_int,C.c_int,C.c_ubyte,ptr])(loc(p,b'uBases[0]'),2,0,a.ctypes.data_as(ptr))
def pass_(name):
 use(compiled[name]);enable(3089)
 for y in range(0,H,256):
  for x in range(0,W,256):scissor(x,y,min(256,W-x),min(256,H-y));draw(4,0,3)
 disable(3089)
def render(mode):
 if mode=='before':disable(2960);pass_('before')
 else:
  enable(2960);setmask(1);clear(1024);stencilfunc(519,1,1);op(7680,7680,7681);pass_('direct')
  setmask(0);stencilfunc(514,0,1);op(7680,7680,7680);pass_('solid');disable(2960)
 finish()
def pixels():
 out=np.zeros((H,W,4),'f4');fn('glReadPixels',None,[C.c_int]*4+[C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,out.ctypes.data)
 assert fn('glGetError',C.c_uint,[])()==0
 return np.round(255*np.clip(out,0,1)).astype('uint8')
for mode in ['before','after']:
 print('warm',mode,flush=True);render(mode)
times={'before':[],'after':[]};images={}
for i in range(15):
 for mode in (['before','after'] if i%2==0 else ['after','before']):
  t=time.perf_counter();render(mode);times[mode].append(1000*(time.perf_counter()-t))
  if i==0:images[mode]=pixels()
diff=np.abs(images['before'].astype('i2')-images['after'].astype('i2')).max(axis=2)
assert np.unique(images['before'][::8,::8,:3].reshape(-1,3),axis=0).shape[0]>=2
# Establish how much of the image actually shows the animated material.
use(compiled['before']);uniform(compiled['before'],'uRimNodes',[0],'i')
render('before');background=pixels()
materialPixels=int(np.any(images['before'][:,:,:3]!=background[:,:,:3],axis=2).sum())
assert materialPixels>W*H*.1,materialPixels
assert int(diff.max())==0,int(diff.max())
report=dict(renderer=renderer,initialGPUPercent=idle,size=[W,H],source=packet['file'],time=T,eye=eye,tilePreparation=cpu,materialPixels=materialPixels,prisms=desc['prisms'],mouths=2,reuse=False,scope='native EGL/Vulkan framebuffer, draw submission through glFinish, no display or browser, stationary warm frame',ms=times,median={k:float(np.median(v)) for k,v in times.items()},p95={k:float(np.percentile(v,95)) for k,v in times.items()},meanCodeDifference=float(diff.mean()),pixelsOver2=int((diff>2).sum()),maxCodeDifference=int(diff.max()))
report['shaderSha256']={k:hashlib.sha256(s.encode()).hexdigest() for k,s in sources.items()}
# Put the mouth, the nearby cube and empty exterior in the same view. Compare
# the full material tracer with its tiled/stencilled production composition.
W,H=320,180
ctx['canvas']=dict(width=W,height=H)
ctx['camera']['state']['q']=[-1.85,0,2.]
ctx['settings']['fov']=65
packed=subprocess.run(['node','-e',js,json.dumps(ctx)],input=arrays['tree'].tobytes()+arrays['position'].tobytes(),capture_output=True,cwd=here,check=True)
texture(14,np.frombuffer(packed.stdout,'f4'))
fn('glViewport',None,[C.c_int]*4)(0,0,W,H)
for name in ('solid','direct'):
    p=compiled[name];use(p)
    for key,value in [('uResolution',[W,H]),('uCamQ',ctx['camera']['state']['q']),('uTanHalfFov',[np.tan(np.deg2rad(32.5))])]:
        uniform(p,key,value)
    uniform(p,'uTileColumns',[(W+31)//32],'i')
disable(2960);clear(16384);pass_('direct');finish()
fallback=int(np.count_nonzero(pixels()[:,:,3]==0))
assert 0<fallback<W*H,fallback
render('after');composed=pixels()
use(compiled['solid']);uniform(compiled['solid'],'uTileColumns',[0],'i')
disable(2960);pass_('solid');finish()
full=pixels()
delta=np.abs(full.astype('i2')-composed.astype('i2'))
report['portalEdgeView']=dict(size=[W,H],fullTraversalPixels=fallback,maxCodeDifference=int(delta.max()),changedPixels=int(np.any(delta!=0,axis=2).sum()))
assert not np.any(delta),report['portalEdgeView']
print(json.dumps(report),flush=True);(here/'validation/near-vulkan.json').write_text(json.dumps(report,indent=2),encoding='utf8')
