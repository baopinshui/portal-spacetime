"""Paired GPU measurements; variants share textures, rays and GL context."""
import pathlib,sys,re,json
HERE=pathlib.Path(__file__).resolve().parent
source=(HERE/'render_movie.py').read_text(encoding='utf8');source=source[:source.index('encoder=None')]
exec(compile(source,str(HERE/'render_movie.py'),'exec'),globals())
current=(HERE/'shaders/solid.frag').read_text(encoding='utf8')
old=(ROOT/'proper-portal/before-hit-optimization/solid.frag').read_text(encoding='utf8')
oldbox=(ROOT/'proper-portal/before-hit-optimization/surface.glsl').read_text(encoding='utf8')
oldbox=oldbox[oldbox.index('bool esBox('):oldbox.index('vec4 esCross(')]
scalar=current[:current.index('bool esBox(')]+oldbox+current[current.index('vec4 esCross('):]
variants={'before':old,'current':current,'scalarBox':scalar}
if '--final' in sys.argv:variants.pop('scalarBox')
programs={'current':p};report={}
for name,shader in variants.items():
 if name not in programs:programs[name]=program(shader)[0]
 print('compiled',name,flush=True)
for i in [0,300,599]:
 frame=frames[i]
 for t in frame['textures']:update_texture(t)
 samples={name:[] for name in variants};statuses={};rgb={}
 for repeat in range(4):
  order=list(variants) if repeat%2==0 else list(reversed(variants))
  for name in order:
   p=programs[name];F('glUseProgram',None,[C.c_uint])(p)
   for key,u in data['uniforms'].items():uniform(key,u['kind'],u['args'])
   for key,u in frame['uniforms'].items():uniform(key,u['kind'],u['args'])
   def render():
    F('glEnable',None,[C.c_uint])(3089)
    for yy in range(0,H,64):
     for xx in range(0,W,128):
      F('glScissor',None,[C.c_int]*4)(xx,yy,min(128,W-xx),min(64,H-yy));draw(4,0,3)
    F('glDisable',None,[C.c_uint])(3089);finish()
   tic=time.perf_counter();render();elapsed=1000*(time.perf_counter()-tic)
   if repeat:samples[name].append(elapsed)
   if repeat==3:
    F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
    rgb[name]=pixels[:,:,:3].copy()
    Image.fromarray(rgb[name][::-1]).save(output.with_name(output.stem+f'-{name}-{i:04}.png'))
    uniform('uDebug','uniform1i',[5]);render()
    F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
    keys,counts=np.unique(pixels[:,:,0],return_counts=True);statuses[name]={str(k):int(v) for k,v in zip(keys,counts)}
 report[i]={name:{'ms':v,'medianMS':float(np.median(v)),'statuses':statuses[name]} for name,v in samples.items()}
 if 'scalarBox' in rgb:report[i]['boxPixelDifferences']=int(np.any(rgb['current']!=rgb['scalarBox'],axis=2).sum())
 print(i,report[i],flush=True)
output.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf8')
