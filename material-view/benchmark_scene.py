"""Warm, same-pose comparison of complete visible passes on native ANGLE/Vulkan."""
import ctypes as C
import gzip, json, re, struct, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
from software_vulkan import context, program, texture, target, fn
from test_shader import bind_packet, uniform

here=Path(__file__).resolve().parent
baseline=Path(tempfile.gettempdir())/'portal-mixed-before-nov18'
report_path=here/'validation/mixed-vulkan.json'
folder=here.parent/'examples/material-results/slow-rim-exterior'
manifest=json.loads((folder/'result.material.json').read_text(encoding='utf8'))
html=(here.parent/'portal_realtime_v3_3.html').read_text(encoding='utf8')
fast='--quick' in sys.argv
W,H=(960,500) if fast else (1912,994)
N=3 if fast else 9
views=[
 ('side-initial',0,.00001,[-1.698,.010,.239],[-1,-.018,-.40]),
 ('portal-edge',0,.00001,[-1.698,.010,.239],[-.74,.07,-.71]),
 ('across-mouth',0,.00001,[-4.29,.06,.82],[-.40,0,-1]),
 ('direct-near',0,.04166666667,[-2.73,0,1.12],[0,0,-1]),
 ('side-contact',3,.125,[-1.698,.010,.239],[-1,-.018,-.40]),
 ('wide-contact',3,.125,[-3.1,1.1,3],[1.1,-1.1,-3]),
 ('fragment-view',90,6.45,[-14.,2.,7.],[-.3,-.12,-1.]),
 ('inside-rim',9,.223,[.015,.2,.04],[1,.3,-.2]),
]
if '--first' in sys.argv:views=views[:2]
idle=int(subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu','--format=csv,noheader,nounits']).strip())
renderer=context(True)
ui=C.c_uint;ii=C.c_int;fp=C.POINTER(C.c_float)
def gl(n,types=[],result=None):return fn('gl'+n,result,types)
use=gl('UseProgram',[ui]);enable=gl('Enable',[ui]);disable=gl('Disable',[ui]);finish=gl('Finish')
scissor=gl('Scissor',[ii]*4);clear=gl('Clear',[ui]);mask=gl('StencilMask',[ui]);stencil=gl('StencilFunc',[ui,ii,ui]);op=gl('StencilOp',[ui]*3)
draw=gl('DrawArrays',[ui,ii,ii]);bind=gl('BindTexture',[ui,ui]);active=gl('ActiveTexture',[ui])
target(W,H);rb=ui();gl('GenRenderbuffers',[ii,C.POINTER(ui)])(1,C.byref(rb));gl('BindRenderbuffer',[ui,ui])(36161,rb)
gl('RenderbufferStorage',[ui,ui,ii,ii])(36161,0x8D48,W,H);gl('FramebufferRenderbuffer',[ui]*4)(36160,0x8D20,36161,rb)
assert gl('CheckFramebufferStatus',[ui],ui)(36160)==36053
texture(0,np.zeros((1,4),'f4'));it=ui();gl('GenTextures',[ii,C.POINTER(ui)])(1,C.byref(it));active(33993);bind(3553,it)
param=gl('TexParameteri',[ui,ui,ii]);param(3553,10241,9728);param(3553,10240,9728)
gl('TexImage2D',[ui,ii,ii,ii,ii,ii,ui,ui,C.c_void_p])(3553,0,0x8D82,1,1,0,0x8D99,5124,None)
def shader_source(version,name):
 if version=='before':return (baseline/(name+'.frag')).read_text(encoding='utf8')
 return re.search(r'<script id="'+name+r'"[^>]*>([\s\S]*?)</script>',html)[1]
programs={}
for ver in ['before','after']:
 for stage,shader in [('direct','materialExteriorShader'),('full','solidFragmentShader')]:
  if ver=='after' and stage=='full' and 'id="atlasFragmentShader"' in html:shader='atlasFragmentShader'
  if ver=='after' and stage=='direct' and 'id="atlasExteriorShader"' in html:shader='atlasExteriorShader'
  source=shader_source(ver,shader).strip()
  if '--profile' in sys.argv and ver=='after' and stage=='full':
   source=source.replace('void rmQuery(', 'uniform int profileSkip;\nvoid rmQuery(')
   source=source.replace('if(sceneChart>3||','if((profileSkip&(1<<sceneChart))!=0)return;\n if(sceneChart>3||')
  p=program(source);programs[ver,stage]=p
  for k in ['uSolidPatch','uSolidLinks','uSolidTriangles']:uniform(p,k,[9],'i')
  for k,v in dict(uResolution=[W,H],uCamU=[1,0,0,0],uTanHalfFov=[np.tan(np.deg2rad(32.5))],uStep=[.1],uExposure=[1.1],uSceneScale=[2],uFogDistance=[170],uGround=[-4]).items():uniform(p,k,v)
  for k,v in dict(uBudget=512,uCamChart=0,uMouthCount=2,uProperStages=4,uRootSteps=18,uSolidColor=0).items():uniform(p,k,[v],'i')
  loc=gl('GetUniformLocation',[ui,C.c_char_p],ii)
  for k,v,dim in [('uCenters[0]',[-6,0,0,0,0,0],3),('uGluing[0]',[0,-1],2)]:
   a=np.array(v,'f4');gl('Uniform'+str(dim)+'fv',[ii,ii,fp])(loc(p,k.encode()),len(v)//dim,a.ctypes.data_as(fp))
  a=np.tile(np.eye(3,dtype='f4').ravel(),2);gl('UniformMatrix3fv',[ii,ii,C.c_ubyte,fp])(loc(p,b'uBases[0]'),2,0,a.ctypes.data_as(fp))
def submit(p):
 use(p);enable(3089)
 for y in range(0,H,256):
  for x in range(0,W,256):scissor(x,y,min(256,W-x),min(256,H-y));draw(4,0,3)
 disable(3089)
def direct(v):
 enable(2960);mask(1);clear(1024);stencil(519,1,1);op(7680,7680,7681);submit(programs[v,'direct'])
def rest(v):
 mask(0);stencil(514,0,1);op(7680,7680,7680);p=programs[v,'full'];use(p);uniform(p,'uAtlasContinuation',[1],'i');submit(p);uniform(p,'uAtlasContinuation',[0],'i');disable(2960)
def image():
 a=np.zeros((H,W,4),'f4');gl('ReadPixels',[ii]*4+[ui,ui,C.c_void_p])(0,0,W,H,6408,5126,a.ctypes.data)
 assert gl('GetError',[],ui)()==0
 return np.rint(np.clip(a,0,1)*255).astype('u1')
def unit(v):return np.array(v)/np.linalg.norm(v)
def render(v):
 if staged[v]:direct(v);rest(v)
 else:disable(2960);submit(programs[v,'full'])
 finish()
def bind_view(v,basis,eye,T,desc,arrays):
 source=baseline if v=='before' else here
 js="""const fs=require('fs'),vm=require('vm'),p=JSON.parse(process.argv[1]),b=fs.readFileSync(0),bytes=b.buffer.slice(b.byteOffset,b.byteOffset+b.length);
 Object.assign(globalThis,{canvas:p.canvas,camera:{state:{chart:0,q:p.eye},U:[1,0,0,0],coordinateTime:p.T*299792458,_restDirections:()=>p.basis},lightC:()=>299792458,settings:{fov:65},PortalStudioCore:{rayVisual:()=>({blend:0})},solidTexture:x=>x});
 for(const name of ['planes','tiles'])vm.runInThisContext(fs.readFileSync(p.dir+'/'+name+'.js','utf8'));
 const tree=new Float32Array(bytes,0,p.n),q=new Float32Array(bytes,4*p.n),d={tileTree:tree,roots:p.roots,leafBounds:materialLeafBounds(q,tree)};
 const r=materialTileLists(d,null);if(r)process.stdout.write(Buffer.from(r.texture.buffer));"""
 args=dict(canvas=dict(width=W,height=H),eye=eye,basis=basis.tolist(),T=T,n=arrays['tree'].size,roots=desc['roots'],dir=str(source))
 b=subprocess.check_output(['node','-e',js,json.dumps(args)],input=arrays['tree'].tobytes()+arrays['position'].tobytes(),cwd=here)
 tile=texture(14,np.frombuffer(b,'f4') if b else np.zeros(4,'f4'))
 for stage in ('direct','full'):
  p=programs[v,stage];use(p)
  uniform(p,'uMaterialTiles',[14],'i');uniform(p,'uTileColumns',[(W+31)//32 if b else 0],'i')
  uniform(p,'uRimTime',[T,manifest['start'],manifest['end']])
  uniform(p,'uCamQ',eye)
  for k,val in zip(('uCamRight','uCamUp','uCamForward'),basis):uniform(p,k,[0,*val])
 return tile,bool(b)
def bind_objects(T):
 doc=json.loads(subprocess.check_output(['node',str(here/'benchmark_objects.cjs'),str(T)]))
 a=np.asarray(doc['data'],'f4');texture(0,a)
 gl('TexImage2D',[ui,ii,ii,ii,ii,ii,ui,ui,C.c_void_p])(3553,0,34836,doc['width'],doc['height'],0,6408,5126,a.ctypes.data)
 heads=np.asarray(doc['heads'],'i4');ip=C.POINTER(ii)
 for p in programs.values():
  use(p);uniform(p,'uObjects',[0],'i');uniform(p,'uObjectCount',[doc['height']-2],'i')
  gl('Uniform1iv',[ii,ii,ip])(loc(p,b'uObjectHeads[0]'),heads.size,heads.ctypes.data_as(ip))
 return doc['height']-2
results={};last=None;packet_textures={}
for label,packet,T,eye,forward in views:
 if packet!=last:
  for k,t in packet_textures.items():
   if isinstance(k,int):gl('DeleteTextures',[ii,C.POINTER(ui)])(1,C.byref(t))
  packet_textures.clear()
  blob=gzip.decompress((folder/manifest['packets'][packet]['file']).read_bytes());n=struct.unpack_from('<I',blob,8)[0];desc=json.loads(blob[12:12+n])
  arrays={k:np.frombuffer(blob,'f4',count=a['bytes']//4,offset=12+n+a['offset']).reshape(a['shape']) for k,a in desc['arrays'].items()}
  for p in programs.values():
   use(p);bind_packet(p,arrays,desc['roots'],T,manifest['start'],manifest['end'],manifest,packet_textures);uniform(p,'uSolidColor',[0],'i')
  last=packet
 f=unit(forward);r=unit(np.cross(f,[0,1,0]));basis=np.array([r,np.cross(r,f),f])
 cam_chart=3 if label=='inside-rim' else 0
 tiles={};staged={}
 for v in ['before','after']:
  tiles[v],has_tiles=bind_view(v,basis,eye,T,desc,arrays)
  staged[v]=cam_chart==0 and (v=='before' or has_tiles)
  for stage in ('direct','full'):
   p=programs[v,stage];use(p);uniform(p,'uCamChart',[cam_chart],'i')
   if cam_chart:uniform(p,'uTileColumns',[0],'i')
 objects=bind_objects(T)
 def select(v):active(33984+14);bind(3553,tiles[v])
 times={v:[] for v in tiles};images={};stageTimes={}
 for v in tiles:
  select(v);render(v);images[v]=image()
  if staged[v]:
   clear(16384);start=time.perf_counter();direct(v);finish();a=time.perf_counter();rest(v);finish()
   stageTimes[v]=[round((a-start)*1000,2),round((time.perf_counter()-a)*1000,2)]
 for i in range(N):
  for v in (['before','after'] if i%2==0 else ['after','before']):
   select(v);start=time.perf_counter();render(v);times[v].append((time.perf_counter()-start)*1000)
 delta=np.abs(images['before'].astype('i2')-images['after'].astype('i2')).max(axis=2)
 if np.any(delta):
  y,x=np.unravel_index(np.argmax(delta),delta.shape);select('after')
  disable(2960);submit(programs['after','full']);finish();whole=image()
  clear(16384);direct('after');finish();first=image()
  print('pixel',x,y,'before',images['before'][y,x],'after',images['after'][y,x],'full',whole[y,x],'first',first[y,x],flush=True)
 row=dict(eye=eye,chart=cam_chart,forward=f.tolist(),time=T,packet=packet,medianMs={k:round(np.median(t),3) for k,t in times.items()},p95Ms={k:round(np.percentile(t,95),3) for k,t in times.items()},directAndRemainingMs=stageTimes,maxCodeDifference=int(delta.max()),changedPixels=int((delta>0).sum()),overTwoCodes=int((delta>2).sum()),samplesMs=times)
 if '--pixels' in sys.argv:
  (Path(tempfile.gettempdir())/('portal-mixed-'+label+'.ppm')).write_bytes(f'P6\n{W} {H}\n255\n'.encode()+images['after'][::-1,:,:3].tobytes())
 results[label]=row;print(label,row['medianMs'],stageTimes,'difference',row['maxCodeDifference'],row['changedPixels'],flush=True)
 if '--profile' in sys.argv:
  p=programs['after','full'];select('after')
  for skip in [0,1,8,15]:
   use(p);uniform(p,'profileSkip',[skip],'i');render('after')
   start=time.perf_counter();render('after');print('skip',skip,round(1000*(time.perf_counter()-start),1),flush=True)
  use(p);uniform(p,'profileSkip',[0],'i')
report=dict(renderer=renderer,initialGPUPercent=idle,resolution=[W,H],samples=N,ordinaryMarkerRows=objects,scope='native EGL ANGLE Vulkan, warm draw submission to glFinish; no browser, compositor, disk IO or decoding',views=results)
out=Path(tempfile.gettempdir())/'mixed-quick.json' if fast else report_path
out.write_text(json.dumps(report,indent=2),encoding='utf8')
if any(view['changedPixels'] for view in results.values()):
 raise AssertionError('The optimized image differs from the reference; see '+str(out))

