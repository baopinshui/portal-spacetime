import pathlib,sys,json
HERE=pathlib.Path(__file__).resolve().parent
s=(HERE/'render_movie.py').read_text(encoding='utf8');s=s[:s.index('encoder=None')]
inject="""
source=source.replace('float mouthHitLocal(vec3 p,vec3 v,float cutoff){','vec4 edgeP=vec4(0.),edgeV=vec4(0.);float mouthHitLocal(vec3 p,vec3 v,float cutoff){')
source=source.replace('if(grazingCandidate)\\n    mouthUnresolvedDistance=min(mouthUnresolvedDistance,(lo+minimumOffset)/speed);','if(grazingCandidate){edgeP=vec4(p,cutoff);edgeV=vec4(v,minimumF);mouthUnresolvedDistance=min(mouthUnresolvedDistance,(lo+minimumOffset)/speed);}')
source=source.replace('  if(uDebug==6){','  if(uDebug==11){outColor=edgeP;return;}if(uDebug==12){outColor=edgeV;return;}  if(uDebug==6){')
"""
s=s.replace("exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())",'source=source.replace("p,_,_=program(source)",'+repr(inject+'\np,_,_=program(source)')+');exec(compile(source,str(HERE/"render_native.py"),"exec"),globals())')
exec(compile(s,str(HERE/'render_movie.py'),'exec'),globals())
f=frames[599]
for t in f['textures']:update_texture(t)
for name,u in f['uniforms'].items():uniform(name,u['kind'],u['args'])
F('glEnable',None,[C.c_uint])(3089);F('glScissor',None,[C.c_int]*4)(1897,H-1-1053,1,1)
report={}
for debug in [5,11,12]:
 uniform('uDebug','uniform1i',[debug]);draw(4,0,3);result=np.zeros(4,np.float32)
 F('glReadPixels',None,[C.c_int,C.c_int,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_void_p])(1897,H-1-1053,1,1,6408,5126,result.ctypes.data);report[debug]=result.tolist()
print(report,flush=True);(HERE/'hit-edge-probe.json').write_text(json.dumps(report))
