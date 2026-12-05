"""Full-resolution status, radiometry and matched old/new GPU timings."""
import pathlib,sys,json,time
from overview_layout import reposition_shader
HERE=pathlib.Path(__file__).resolve().parent;OUT=HERE.parent/'视频输出/双门同框/修复验证';OUT.mkdir(exist_ok=True)
sys.argv=[__file__,str(OUT/'frame.png'),'--capture=video-rel-overview','--preview']
def patched(s):
 s=reposition_shader(s)
 s=s.replace('  if(uDebug==5){','  if(uDebug==13){outColor=vec4(done&&solidNearest&&solidOpacity>=.9999?1.:0.,0.,0.,1.);return;}\n  if(uDebug==5){')
 return s
s=(HERE/'render_movie.py').read_text(encoding='utf8');s=s[:s.index('encoder=None')].replace('(640,360)','(1920,1080)')
needle="exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())"
s=s.replace(needle,"source=source.replace('p,_,_=program(source)', 'source=patched(source);p,_,_=program(source)')\n"+needle)
exec(compile(s,str(HERE/'render_movie.py'),'exec'),globals())
new=p;old,_,_=program(reposition_shader((HERE/'before-orbit-root/solid.frag').read_text(encoding='utf8')))
def select(prog,i):
 global p
 p=prog;F('glUseProgram',None,[C.c_uint])(p)
 for t in frames[i]['textures']:update_texture(t)
 for name,u in frames[i]['uniforms'].items():uniform(name,u['kind'],u['args'])
 uniform('uResolution','uniform2fv',[[W,H]])
def render():
 tick=time.perf_counter();F('glEnable',None,[C.c_uint])(3089)
 for y in range(0,H,64):
  for x in range(0,W,128):
   F('glScissor',None,[C.c_int]*4)(x,y,min(128,W-x),min(64,H-y));draw(4,0,3)
 F('glDisable',None,[C.c_uint])(3089)
 F('glReadPixels',None,[C.c_int]*4+[C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
 assert error()==0
 return pixels[::-1,:,:3].copy(),time.perf_counter()-tick
report={'frames':[],'dataColor':{}}
for i in [360,420,480]:
 item={'second':i/60}
 for name,prog in [('old',old),('new',new)]:
  select(prog,i);render();samples=[]
  for _ in range(3):im,dt=render();samples.append(dt*1000)
  item[name+'MedianMS']=float(np.median(samples))
  if name=='new':Image.fromarray(im).save(OUT/f'frame-{i}.png')
  uniform('uDebug','uniform1i',[5]);status,_=render();vals,counts=np.unique(status[:,:,0],return_counts=True)
  item[name+'Statuses']=dict(zip(map(int,vals),map(int,counts)))
 item['speedup']=item['oldMedianMS']/item['newMedianMS'];report['frames'].append(item);print(json.dumps(item),flush=True)
select(new,420);uniform('uDebug','uniform1i',[13]);mask,_=render();mask=mask[:,:,0]==255
assert mask.sum()>100
uniform('uDebug','uniform1i',[0])
for color in [0,1,2]:
 uniform('uSolidColor','uniform1i',[color]);images=[]
 for enabled in [0,1]:
  uniform('uDoppler','uniform1i',[enabled]);uniform('uColorShift','uniform1i',[enabled]);im,_=render();images.append(im)
 delta=np.abs(images[0].astype('i2')-images[1].astype('i2'))[mask]
 result={'opaqueBodyPixels':int(mask.sum()),'maxChannelDifference':int(delta.max()),'meanChannelDifference':float(delta.mean())}
 report['dataColor'][str(color)]=result;print('COLOR',color,result,flush=True)
 if color:assert delta.max()==0
 else:assert delta.max()>10
for item in report['frames']:assert item['newStatuses']=={0:W*H}
(OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('PASS statuses, physical color invariance and ordinary texture radiometry',flush=True)
