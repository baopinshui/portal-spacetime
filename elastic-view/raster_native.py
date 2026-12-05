"""Native equivalent of the WebGL raster/resolve/fallback command sequence."""
import ctypes as C,time
import numpy as np
def pipeline(g):
 F=g['F'];W,H=g['W'],g['H'];upload=g['upload'];uniform=g['uniform'];data=g['data'];bind=g['bind'];active=g['active'];gen=g['gen'];param=g['param'];draw=g['draw'];finish=g['finish']
 inst=upload(15,np.fromfile(g['CAP']/'instances.bin',np.int32),integer=True)
 hits=C.c_uint();gen(1,C.byref(hits));active(33984+14);bind(35866,hits);F('glTexStorage3D',None,[C.c_uint,C.c_int,C.c_uint,C.c_int,C.c_int,C.c_int])(35866,1,34836,W,H,4);param(35866,10241,9728);param(35866,10240,9728)
 colors=[];fbos=[];depth=C.c_uint();F('glGenRenderbuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(depth));F('glBindRenderbuffer',None,[C.c_uint,C.c_uint])(36161,depth);F('glRenderbufferStorage',None,[C.c_uint,C.c_uint,C.c_int,C.c_int])(36161,33190,W,H)
 bindfb=F('glBindFramebuffer',None,[C.c_uint,C.c_uint]);attach=F('glFramebufferRenderbuffer',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint])
 for j in range(2):
  colors.append(upload(30,np.zeros((H,W,4),np.float32),width=W,height=H));f=C.c_uint();F('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(f));fbos.append(f);bindfb(36160,f);F('glFramebufferTexture2D',None,[C.c_uint,C.c_uint,C.c_uint,C.c_uint,C.c_int])(36160,36064,3553,colors[-1],0);attach(36160,36096,36161,depth);assert F('glCheckFramebufferStatus',C.c_uint,[C.c_uint])(36160)==36053
 rb=C.c_uint();F('glGenRenderbuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(rb));F('glBindRenderbuffer',None,[C.c_uint,C.c_uint])(36161,rb);F('glRenderbufferStorage',None,[C.c_uint,C.c_uint,C.c_int,C.c_int])(36161,35056,W,H);bindfb(36160,g['fb']);attach(36160,33306,36161,rb)
 def select(p):
  g['p']=p;F('glUseProgram',None,[C.c_uint])(p)
  for name,u in data['uniforms'].items():uniform(name,u['kind'],u['args'])
  uniform('uSolidLODPatches','uniform1i',[0]);uniform('uSolidTileSize','uniform4iv',[[1,1,8,0]])
  uniform('uSolidHits','uniform1i',[14]);uniform('uSolidHitLayers','uniform1i',[4]);active(33984+14);bind(35866,hits)
 select(g['rasterProgram']);uniform('uSolidInstances','uniform1i',[15]);uniform('uSolidPrevious','uniform1i',[14]);uniform('uSolidDepthFar','uniform1f',[data['raster']['far']])
 for p in [g['directProgram'],g['solidProgram']]:select(p)
 enable=F('glEnable',None,[C.c_uint]);disable=F('glDisable',None,[C.c_uint]);clear=F('glClearBufferfv',None,[C.c_uint,C.c_int,C.c_void_p]);instances=F('glDrawArraysInstanced',None,[C.c_uint,C.c_int,C.c_int,C.c_int]);copy=F('glCopyTexSubImage3D',None,[C.c_uint,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,C.c_int]);mask=F('glStencilMask',None,[C.c_uint]);stfunc=F('glStencilFunc',None,[C.c_uint,C.c_int,C.c_uint]);stop=F('glStencilOp',None,[C.c_uint,C.c_uint,C.c_uint])
 profile='--passes' in g['sys'].argv
 def triangles():
  enable(3089)
  for y in range(0,H,64):
   for x in range(0,W,128):
    F('glScissor',None,[C.c_int]*4)(x,y,min(128,W-x),min(64,H-y));draw(4,0,3)
  disable(3089)
 usemap='--mapped' in g['sys'].argv
 if usemap:
  mw,mh=max(4,W//8),max(4,H//8);maps=[];mapfb=C.c_uint();F('glGenFramebuffers',None,[C.c_int,C.POINTER(C.c_uint)])(1,C.byref(mapfb))
  for unit in [2,3,4,8]:
   t=C.c_uint();gen(1,C.byref(t));active(33984+unit);bind(35866,t);F('glTexStorage3D',None,[C.c_uint,C.c_int,C.c_uint,C.c_int,C.c_int,C.c_int])(35866,1,34836,mw,mh,3);param(35866,10241,9728);param(35866,10240,9728);maps.append(t)
  for p in [g['mapProgram'],g['resolveProgram']]:
   select(p);uniform('uTransferSolid','uniform1i',[8]);uniform('uTransferSize','uniform2fv',[[mw,mh]]);uniform('uTransferHops','uniform1i',[3]);uniform('uTransferTolerance','uniform1f',[.65]);uniform('uProperScreenAspect','uniform1f',[H/W]);uniform('uResolution','uniform2fv',[[mw,mh] if p==g['mapProgram'] else [W,H]])
  attachments=(C.c_uint*4)(36064,36065,36066,36067)
 def render():
  times=[];start=time.perf_counter();disable(2960);enable(2929);F('glDepthMask',None,[C.c_ubyte])(1);F('glDepthFunc',None,[C.c_uint])(513);g['p']=g['rasterProgram'];F('glUseProgram',None,[C.c_uint])(g['p']);active(33984+15);bind(3553,inst)
  for layer in range(4):
   bindfb(36160,fbos[layer%2]);clear(6144,0,np.array([1e20,0,0,0],np.float32).ctypes.data);clear(6145,0,np.array([1],np.float32).ctypes.data);active(33984+14);bind(3553,colors[(layer+1)%2]);uniform('uSolidPeel','uniform1i',[layer])
   for base in range(0,data['raster']['count'],3072):
    uniform('uSolidInstanceBase','uniform1i',[base]);instances(4,0,6,min(3072,data['raster']['count']-base))
   active(33984+14);bind(35866,hits);copy(35866,0,0,0,layer,0,0,W,H)
  if profile:finish();times.append(1000*(time.perf_counter()-start));start=time.perf_counter()
  if usemap:
   disable(2929);bindfb(36160,mapfb);g['p']=g['mapProgram'];F('glUseProgram',None,[C.c_uint])(g['p']);F('glViewport',None,[C.c_int,C.c_int,C.c_int,C.c_int])(0,0,mw,mh)
   for layer in range(3):
    for j,t in enumerate(maps):F('glFramebufferTextureLayer',None,[C.c_uint,C.c_uint,C.c_uint,C.c_int,C.c_int])(36160,36064+j,t,0,layer)
    F('glDrawBuffers',None,[C.c_int,C.POINTER(C.c_uint)])(4,attachments);uniform('uProperMapHop','uniform1i',[layer+1]);draw(4,0,3)
   F('glViewport',None,[C.c_int,C.c_int,C.c_int,C.c_int])(0,0,W,H)
   if profile:finish();times.append(1000*(time.perf_counter()-start));start=time.perf_counter()
  disable(2929);bindfb(36160,g['fb']);enable(2960);mask(255);F('glClearStencil',None,[C.c_int])(0);F('glClear',None,[C.c_uint])(1024);stfunc(519,1,255);stop(7680,7680,7681);g['p']=g['directProgram'];F('glUseProgram',None,[C.c_uint])(g['p']);triangles()
  if profile:finish();times.append(1000*(time.perf_counter()-start));start=time.perf_counter()
  if usemap:
   stfunc(514,0,255);stop(7680,7680,7682);g['p']=g['resolveProgram'];F('glUseProgram',None,[C.c_uint])(g['p']);draw(4,0,3)
   if profile:finish();times.append(1000*(time.perf_counter()-start));start=time.perf_counter()
  mask(0);stfunc(514,0,255);stop(7680,7680,7680);g['p']=g['solidProgram'];F('glUseProgram',None,[C.c_uint])(g['p']);triangles();disable(2960);finish()
  if profile:times.append(1000*(time.perf_counter()-start));print('Raster / direct / fallback ms',times,flush=True)
 return render
