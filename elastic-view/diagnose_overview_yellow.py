"""Read exact failure status at 6, 7 and 8 seconds; do not change the movie."""
import pathlib, sys, json
from overview_layout import reposition_shader
HERE=pathlib.Path(__file__).resolve().parent
OUT=HERE.parent/'视频输出/双门同框/黄色诊断'
OUT.mkdir(exist_ok=True)
sys.argv=[__file__,str(OUT/'status.png'),'--capture=video-rel-overview','--preview']

def diagnostic_shader(s):
    s=reposition_shader(s)
    s=s.replace('float mouthUnresolvedDistance=FAR;', 'int ovSite=0;float mouthUnresolvedDistance=FAR;',1)
    # Record the branch responsible for the nearest unresolved interval.
    old='  if(j==uProperLimits.y-1)mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);'
    assert s.count(old)==1
    s=s.replace(old,'  if(j==uProperLimits.y-1){if(lo<=mouthUnresolvedDistance)ovSite=m+1;mouthUnresolvedDistance=min(mouthUnresolvedDistance,lo);}')
    s=s.replace('outColor=vec4(status/255.,min(float(totalSteps),255.)/255.,min(float(coneSteps),255.)/255.,1.);',
      'outColor=vec4(status/255.,min(float(totalSteps),255.)/255.,float(ovSite)/255.,1.);')
    return s

source=(HERE/'render_movie.py').read_text(encoding='utf8')
source=source[:source.index('encoder=None')]
source=source.replace('(640,360)','(1920,1080)')
needle="exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())"
source=source.replace(needle,"source=source.replace('p,_,_=program(source)', 'source=diagnostic_shader(source);p,_,_=program(source)')\n"+needle)
exec(compile(source,str(HERE/'render_movie.py'),'exec'),globals())
report=[]
for factor in [1,4]:
 for i in [360,420,480]:
  frame=frames[i]
  for t in frame['textures']:update_texture(t)
  for name,u in frame['uniforms'].items():uniform(name,u['kind'],u['args'])
  limits=list(frame['uniforms']['uProperLimits']['args'][0]);limits[1]*=factor
  uniform('uProperLimits','uniform4iv',[limits]);uniform('uDebug','uniform1i',[5])
  F('glEnable',None,[C.c_uint])(3089)
  for y in range(0,H,64):
   for x in range(0,W,128):
    F('glScissor',None,[C.c_int]*4)(x,y,min(128,W-x),min(64,H-y));draw(4,0,3)
  F('glDisable',None,[C.c_uint])(3089)
  F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
  assert error()==0
  a=pixels[::-1].copy();status,counts=np.unique(a[:,:,0],return_counts=True)
  mask=a[:,:,0]==4;site,scount=np.unique(a[:,:,2][mask],return_counts=True)
  yy,xx=np.where(mask)
  item={'second':i/60,'limitFactor':factor,'limits':limits,'statuses':dict(zip(map(int,status),map(int,counts))),
        'unresolvedSites':dict(zip(map(int,site),map(int,scount))),
        'samples':list(map(list,zip(map(int,xx[:20]),map(int,yy[:20]))))}
  report.append(item);print(json.dumps(item),flush=True)
  Image.fromarray(np.uint8(mask)*255).save(OUT/f'{i}-x{factor}-mask.png')
(OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
