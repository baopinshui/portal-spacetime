"""Render the application's actual GLSL and CPU-packed scene offscreen."""
import pathlib,json,gzip,struct,ctypes as C,time,sys
import numpy as np
from PIL import Image
if '--angle' in sys.argv:
 from angle_gl import context,fn,program
else:
 from native_gl import context,fn,program
HERE=pathlib.Path(__file__).parent;ROOT=HERE.parent;CAP=HERE/next((x[10:] for x in sys.argv if x.startswith('--capture=')),'capture')
context();source=(HERE/'solid-before-deferred.txt' if '--reference' in sys.argv else HERE/'shaders'/('legacy-solid.txt' if '--legacy' in sys.argv else 'genericSolid.frag' if '--generic' in sys.argv else 'solid.frag')).read_text(encoding='utf8')
if '--stats' in sys.argv:
 source=source.replace('bool solidDirect=false;', 'vec4 esStats=vec4(0.);bool solidDirect=false;').replace('void esLeaf(int chart,int node,vec4 meta,vec4 X,vec4 K,float lo,float hi,inout float best){','void esLeaf(int chart,int node,vec4 meta,vec4 X,vec4 K,float lo,float hi,inout float best){esStats.x++;').replace('void esTriangle(int tri,ivec3 ids,int lod,int frame,int chart,vec4 X,vec4 K,inout float best){','void esTriangle(int tri,ivec3 ids,int lod,int frame,int chart,vec4 X,vec4 K,inout float best){esStats.y++;').replace('for(int visit=0;visit<uSolidLoops;visit++){','for(int visit=0;visit<uSolidLoops;visit++){esStats.z++;').replace('if(solidDirect&&uSolidTileSize.w!=0){','esStats.w++;if(solidDirect&&uSolidTileSize.w!=0){')
 at=source.rfind('outColor=vec4(pow(');end=source.index(';',at)+1;source=source[:end]+'outColor=esStats;'+source[end:]
if '--probe' in sys.argv:
 at=source.rfind('void main(){');source=source[:at]+source[at:].replace('void main(){','void main(){outColor=esTex(uSolidFine,2);return;',1)
p,_,_=program(source)
solidProgram=p
if '--raster' in sys.argv:
 rasterProgram,_,_=program((HERE/'shaders'/'raster.frag').read_text(encoding='utf8'),(HERE/'shaders'/'raster.vert').read_text(encoding='utf8'))
 directProgram,_,_=program((HERE/'shaders'/'direct.frag').read_text(encoding='utf8'))
if '--mapped' in sys.argv:
 mapProgram,_,_=program((HERE/'shaders'/'mapUnits.frag').read_text(encoding='utf8'))
 resolveProgram,_,_=program((HERE/'shaders'/'resolveSolid.frag').read_text(encoding='utf8'))
F=lambda name,ret,args:fn(name,ret,args)
F('glUseProgram',None,[C.c_uint])(p)
gen=F('glGenTextures',None,[C.c_int,C.POINTER(C.c_uint)]);bind=F('glBindTexture',None,[C.c_uint,C.c_uint]);active=F('glActiveTexture',None,[C.c_uint]);tex=F('glTexImage2D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p]);param=F('glTexParameteri',None,[C.c_uint,C.c_uint,C.c_int]);error=F('glGetError',C.c_uint,[])
def upload(unit,a,components=4,integer=False,width=None,height=None):
 a=np.ascontiguousarray(a,dtype=np.int32 if integer else np.float32);width=width or 4096;height=height or max(1,int(np.ceil(a.size/components/width)));pad=np.zeros(width*height*components,dtype=a.dtype);pad[:a.size]=a.ravel();t=C.c_uint();gen(1,C.byref(t));active(33984+unit);bind(3553,t);param(3553,10241,9728);param(3553,10240,9728);param(3553,10242,33071);param(3553,10243,33071);tex(3553,0,36226 if integer else 33326 if components==1 else 34836,width,height,0,36249 if integer else 6403 if components==1 else 6408,5124 if integer else 5126,pad.ctypes.data);assert error()==0;return t
data=json.loads((CAP/'render.json').read_text(encoding='utf8'));raw=gzip.decompress((ROOT/'examples'/'elastic-results'/data['asset']).read_bytes());n=struct.unpack_from('<I',raw,8)[0];m=json.loads(raw[12:12+n]);arrays={key:np.frombuffer(raw,offset=12+n+a['offset'],count=a['bytes']//4,dtype=np.int32 if a['dtype']=='int32' else np.float32).reshape(a['shape']) for key,a in m['arrays'].items()}
def rgba(a):
 x=np.zeros((*a.shape[:-1],4),dtype=a.dtype);x[...,:a.shape[-1]]=a;return x
upload(5,arrays['qstrain']);upload(6,arrays['stress'],1);upload(7,rgba(arrays['material']));upload(8,arrays['bounds']);upload(9,rgba(arrays['triangles']),integer=True);upload(10,np.zeros(4,np.int32),integer=True);upload(11,arrays.get('fineBounds',np.zeros(4,np.float32)))
lodraw=gzip.decompress((ROOT/'examples'/'elastic-results'/data['asset'].replace('.psolid.gz','.lod.gz')).read_bytes());ln=struct.unpack_from('<I',lodraw,8)[0];lm=json.loads(lodraw[12:12+ln]);upload(12,np.frombuffer(lodraw,offset=12+ln,count=lm['patchBytes']//4,dtype=np.int32),integer=True);upload(13,np.frombuffer(lodraw,offset=12+ln+lm['patchBytes'],dtype=np.float32),1)
for t in data['textures']+data['cutTextures']:
 upload(t['unit'],np.fromfile(CAP/t['file'],dtype=np.int32 if t['integer'] else np.float32),t['components'],t['integer'],t['width'],t['height'])
loc=F('glGetUniformLocation',C.c_int,[C.c_uint,C.c_char_p]);
def uniform(name,kind,args):
 l=loc(p,name.encode())
 if l<0:return
 if kind.startswith('uniformMatrix'):
  k=int(kind[13]);a=np.array(args[1],np.float32);F('glU'+kind[1:],None,[C.c_int,C.c_int,C.c_ubyte,C.c_void_p])(l,a.size//(k*k),False,a.ctypes.data)
 elif kind.endswith('v'):
  a=np.array(args[0],np.int32 if kind.endswith('iv') else np.float32);size=int(kind[7]);F('glU'+kind[1:],None,[C.c_int,C.c_int,C.c_void_p])(l,a.size//size,a.ctypes.data)
 else:F('glU'+kind[1:],None,[C.c_int,C.c_int if kind.endswith('i') else C.c_float])(l,args[0])
for name,u in data['uniforms'].items():uniform(name,u['kind'],u['args'])
uniform('uSolidPatch','uniform1i',[12]);uniform('uSolidError','uniform1i',[13]);uniform('uSolidLODPatches','uniform1i',[0 if '--exact' in sys.argv else data['uniforms'].get('uSolidLODPatches',{}).get('args',[lm['patches']])[0]]);uniform('uSolidFine','uniform1i',[11]);uniform('uSolidFineSize','uniform3iv',[[data['uniforms'].get('uSolidFineSize',{}).get('args',[[m.get('patches',0)]])[0][0],m.get('fineBlocks',0),m.get('fineBlockFrames',6)]]);assert error()==0
if '--no-tiles' in sys.argv:uniform('uSolidTileSize','uniform4iv',[[1,1,8,0]])
if '--no-solid' in sys.argv:
 uniform('uSolidFineSize','uniform3iv',[[0,0,6]]);uniform('uSolidTileSize','uniform4iv',[[1,1,8,0]])
W,H=(1,1) if '--one' in sys.argv else (80,60) if '--small' in sys.argv else data.get('resolution',(320,240));uniform('uResolution','uniform2fv',[[W,H]]);texid=upload(31,np.zeros((H,W,4),np.float32),width=W,height=H);fb=C.c_uint();F('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(fb));F('glBindFramebuffer',None,[C.c_uint,C.c_uint])(36160,fb);F('glFramebufferTexture2D',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_int])(36160,36064,3553,texid,0);assert F('glCheckFramebufferStatus',C.c_uint,[C.c_uint])(36160)==36053
vao=C.c_uint();F('glGenVertexArrays',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(vao));F('glBindVertexArray',None,[C.c_uint])(vao);F('glViewport',None,[C.c_int,C.c_int,C.c_int,C.c_int])(0,0,W,H)
draw=F('glDrawArrays',None,[C.c_uint,C.c_int,C.c_int]);finish=F('glFinish',None,[])
if '--raster' in sys.argv:
 from raster_native import pipeline
 mapped=pipeline(globals())
elif '--mapped' in sys.argv:
 mw,mh=max(4,W//8),max(4,H//8);maps=[];mapfb=C.c_uint();F('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(mapfb))
 for unit in [2,3,4,8]:
  t=C.c_uint();gen(1,C.byref(t));active(33984+unit);bind(35866,t);F('glTexStorage3D',None,[C.c_uint,C.c_int,C.c_uint,C.c_int,C.c_int,C.c_int])(35866,1,34836,mw,mh,3);param(35866,10241,9728);param(35866,10240,9728);maps.append(t)
 rb=C.c_uint();F('glGenRenderbuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(rb));F('glBindRenderbuffer',None,[C.c_uint,C.c_uint])(36161,rb);F('glRenderbufferStorage',None,[C.c_uint,C.c_uint,C.c_int,C.c_int])(36161,35056,W,H);F('glFramebufferRenderbuffer',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint])(36160,33306,36161,rb)
 def select(which,w,h):
  global p
  p=which;F('glUseProgram',None,[C.c_uint])(p)
  for name,u in data['uniforms'].items():uniform(name,u['kind'],u['args'])
  uniform('uTransferSolid','uniform1i',[8]);uniform('uResolution','uniform2fv',[[w,h]]);uniform('uProperScreenAspect','uniform1f',[H/W]);uniform('uTransferSize','uniform2fv',[[mw,mh]]);uniform('uTransferHops','uniform1i',[3]);uniform('uTransferTolerance','uniform1f',[.65]);uniform('uSolidLODPatches','uniform1i',[0 if '--exact' in sys.argv else data['uniforms']['uSolidLODPatches']['args'][0]])
  F('glViewport',None,[C.c_int,C.c_int,C.c_int,C.c_int])(0,0,w,h)
 def mapped():
  steps=[];tic=time.perf_counter()
  F('glDisable',None,[C.c_uint])(2960);F('glBindFramebuffer',None,[C.c_uint,C.c_uint])(36160,mapfb);select(mapProgram,mw,mh)
  attachments=(C.c_uint*4)(36064,36065,36066,36067)
  for layer in range(3):
   for j,t in enumerate(maps):F('glFramebufferTextureLayer',None,[C.c_uint,C.c_uint,C.c_uint,C.c_int,C.c_int])(36160,36064+j,t,0,layer)
   F('glDrawBuffers',None,[C.c_int,C.POINTER(C.c_uint)])(4,attachments);uniform('uProperMapHop','uniform1i',[layer+1]);draw(4,0,3)
  finish();steps.append(time.perf_counter()-tic);tic=time.perf_counter()
  F('glBindFramebuffer',None,[C.c_uint,C.c_uint])(36160,fb);F('glDrawBuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,attachments)
  F('glEnable',None,[C.c_uint])(2960);F('glStencilMask',None,[C.c_uint])(255);F('glClearStencil',None,[C.c_int])(0);F('glClear',None,[C.c_uint])(1024|16384);F('glStencilFunc',None,[C.c_uint,C.c_int,C.c_uint])(519,1,255);F('glStencilOp',None,[C.c_uint,C.c_uint,C.c_uint])(7680,7680,7681);select(resolveProgram,W,H);draw(4,0,3);finish();steps.append(time.perf_counter()-tic);tic=time.perf_counter()
  F('glStencilMask',None,[C.c_uint])(0);F('glStencilFunc',None,[C.c_uint,C.c_int,C.c_uint])(514,0,255);F('glStencilOp',None,[C.c_uint,C.c_uint,C.c_uint])(7680,7680,7680);select(solidProgram,W,H);draw(4,0,3);F('glDisable',None,[C.c_uint])(2960);finish();steps.append(time.perf_counter()-tic);print('Pass seconds map/resolve/fallback',steps,flush=True)
else:
 def mapped():draw(4,0,3);finish()
start=time.perf_counter();print('Drawing',data['asset'],'cut',data['cut'],flush=True);mapped();elapsed=time.perf_counter()-start;assert error()==0
start=time.perf_counter();mapped();print('Second draw',time.perf_counter()-start,flush=True)
if '--bench' in sys.argv:
 deadline=time.perf_counter()+2
 while time.perf_counter()<deadline:mapped()
 samples=[]
 for _ in range(5):
  tick=time.perf_counter();mapped();samples.append(time.perf_counter()-tick)
 print('STEADY milliseconds',np.array(samples)*1000,'median',np.median(samples)*1000,flush=True)
 report={'resolution':[W,H],'asset':data['asset'],'cut':data['cut'],'mapped':'--mapped' in sys.argv,'raster':'--raster' in sys.argv,'samplesMS':(np.array(samples)*1000).tolist(),'medianMS':float(np.median(samples)*1000),'cpuCandidateSamplesMS':data.get('raster',{}).get('cpuSamplesMS'),'backend':'Native offscreen OpenGL; not a browser FPS measurement'}
 (HERE/(pathlib.Path(sys.argv[1]).stem+'.performance.json')).write_text(json.dumps(report,indent=2))
if '--mapped' in sys.argv:
 mask=np.zeros((H,W),np.uint8);F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6401,5121,mask.ctypes.data);print('Fast pixels',np.mean(mask!=0),flush=True)
pixels=np.empty((H,W,4),np.float32);F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5126,pixels.ctypes.data);assert np.isfinite(pixels).all();print('Channel means/max',pixels.mean((0,1)),pixels.max((0,1)),flush=True);output=HERE/(sys.argv[1] if len(sys.argv)>1 else 'native-preview.png');Image.fromarray(np.uint8(np.clip(pixels[::-1,:,:3],0,1)*255)).save(output);print('Rendered',elapsed,'seconds',output,'range',pixels.min(),pixels.max(),flush=True)
np.save(output.with_suffix('.npy'),pixels)
