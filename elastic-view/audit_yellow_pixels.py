"""Inspect only the existing yellow pixels, without changing production rendering."""
import pathlib,sys,json
HERE=pathlib.Path(__file__).resolve().parent
s=(HERE/'render_movie.py').read_text(encoding='utf8');s=s[:s.index('encoder=None')]
exec(compile(s,str(HERE/'render_movie.py'),'exec'),globals())
i=300;frame=frames[i]
for t in frame['textures']:update_texture(t)
for name,u in frame['uniforms'].items():uniform(name,u['kind'],u['args'])
img=np.asarray(Image.open(output.with_name(output.stem+'-0300.png')))[:,:,:3]
mask=(img[:,:,0]==255)&(abs(img[:,:,1].astype(int)-224)<=1)&(abs(img[:,:,2].astype(int)-59)<=1)
y,x=np.where(mask);coords=list(zip(x.tolist(),(H-1-y).tolist()))
uniform('uDebug','uniform1i',[5]);results={}
for budget in [24,48,96,512]:
 limits=list(frame['uniforms']['uProperLimits']['args'][0]);limits[1]=budget;uniform('uProperLimits','uniform4iv',[limits])
 F('glEnable',None,[C.c_uint])(3089)
 for xx,yy in coords:
  F('glScissor',None,[C.c_int]*4)(xx,yy,1,1);draw(4,0,3)
 F('glDisable',None,[C.c_uint])(3089)
 F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(0,0,W,H,6408,5121,pixels.ctypes.data)
 status=pixels[H-1-y,x,0];keys,counts=np.unique(status,return_counts=True)
 results[str(budget)]={str(k):int(v) for k,v in zip(keys,counts)}
 print(budget,results[str(budget)],flush=True)
print('TOTAL',len(coords),flush=True)
output.with_name(output.stem+'-yellow-audit.json').write_text(json.dumps(results,indent=2),encoding='utf8')
