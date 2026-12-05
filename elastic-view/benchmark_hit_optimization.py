"""Same full-resolution rays, GPU finish timings, and exact status counts."""
import pathlib,sys,json
HERE=pathlib.Path(__file__).resolve().parent
source=(HERE/'render_movie.py').read_text(encoding='utf8');source=source[:source.index('encoder=None')]
if '--baseline' in sys.argv:
 source=source.replace("exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())", "source=source.replace('p,_,_=program(source)',\"source=(ROOT/'proper-portal/before-hit-optimization/solid.frag').read_text(encoding='utf8');p,_,_=program(source)\");exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())")
exec(compile(source,str(HERE/'render_movie.py'),'exec'),globals())
report={}
for i in [0,300,599]:
 frame=frames[i]
 for t in frame['textures']:update_texture(t)
 for name,u in frame['uniforms'].items():uniform(name,u['kind'],u['args'])
 def render():
  F('glEnable',None,[C.c_uint])(3089)
  for yy in range(0,H,64):
   for xx in range(0,W,128):
    F('glScissor',None,[C.c_int]*4)(xx,yy,min(128,W-xx),min(64,H-yy));draw(4,0,3)
  F('glDisable',None,[C.c_uint])(3089)
  finish()
 render();timings=[]
 for j in range(3):
  tic=time.perf_counter();render();timings.append(1000*(time.perf_counter()-tic))
 F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
 Image.fromarray(pixels[::-1,:,:3]).save(output.with_name(output.stem+f'-{i:04}.png'))
 uniform('uDebug','uniform1i',[5]);render()
 F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
 keys,counts=np.unique(pixels[:,:,0],return_counts=True)
 report[i]={'ms':timings,'medianMS':float(np.median(timings)),'statuses':{str(k):int(v) for k,v in zip(keys,counts)}}
 print(i,report[i],flush=True)
output.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf8')
