from pathlib import Path
import sys,json,os,shutil
import numpy as np
from scipy.interpolate import PchipInterpolator,CubicHermiteSpline
w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-rim-close';sys.path.insert(0,str(old));import prepare as gel
scene=gel.scene;O=gel.O;axis=gel.axis;local=gel.local
def loc(p):return (np.array(p)-O)@axis.T
def ease(x):return gel.ease(x)
def curve(keys,pts,initial=None,last=None):
 vals=np.array(pts,float);der=PchipInterpolator(keys,vals,axis=0).derivative()(keys)
 if initial is not None:der[0]=initial
 if last is not None:der[-1]=last
 return CubicHermiteSpline(keys,vals,der,axis=0)
def plan():
 orbit=scene['poses'];k0=-75;first=426+k0
 keys=[k0,-43,-12,26,62,92,128,197,274,365,450,520]
 def route(kind,rest):
    val=loc(orbit[first][kind]);dv=(loc(orbit[first+1][kind])-loc(orbit[first-1][kind]))*.5
    return curve(keys,[val,*rest],dv,np.zeros(3))
 eye=route('q',[[-9.55,6.16,9.43],[-7.35,4.85,8.05],[-3.4,2.6,5.95],[-.4,1.08,3.83],[.47,.57,3.04],[.57,.42,2.72],[.69,.32,2.27],[.88,.22,1.88],[1.04,.13,1.35],[1.13,.07,1.03],[1.20,.04,.84]])
 target=route('aim',[[4.9,1.17,1.94],[2.3,.73,.89],[1.18,.23,.22],[1.46,.11,.13],[1.65,.065,.16],[1.74,.04,.21],[1.84,.02,.36],[1.92,.014,.47],[1.975,.006,.575],[2.00,.002,.635],[2.02,0,.675]])
 sim=PchipInterpolator([-426,-75,-40,-5,25,62,92,128,197,274,365,450,520,724],[.006,.006,.016,.042,.086,.15,.202,.264,.344,.405,.456,.480,.493,.493])
 fov=PchipInterpolator([-426,-75,-14,92,185,365,520,724],[89,89,86,73,69,58.5,53,53])
 exitq=curve([0,50,112,173,245,320,355],[[1.2,.04,.84],[.66,.25,1.1],[.42,.48,1.63],[.32,.66,2.28],[.45,.74,3.75],[.53,.64,4.7],[.55,.61,4.86]],np.zeros(3),np.zeros(3))
 exitt=curve([0,18,50,107,160,220,280,355],[.493,.511,.72,1.4,2.12,3.00,3.99,4.98],0,None)
 res=[]
 for i in range(1507):
    f=i-426
    if f<=724:
      if f<k0:q=np.array(orbit[i]['q']);aim=np.array(orbit[i]['aim'])
      else:q=local(eye(min(f,520)));aim=local(target(min(f,520)))
      t=float(sim(f));zoom=float(fov(f));amount=float(ease((f-294)/106))
    else:
      j=f-725;v=exitq(j);q=local(v);t=float(exitt(j))
      center=np.array([2.02-.19*(t-.493),0,.675+2.96*(t-.493)])
      toward=center-v;theta=np.arctan2(toward[0],toward[2]);pitch=np.arctan2(toward[1],np.hypot(toward[0],toward[2]))
      back=np.array([0,.03,0])-v
      end=np.arctan2(back[0],back[2])+2*np.pi
      u=ease((j-159)/149);angle=(1-u)*theta+u*end
      tilt=(1-u)*pitch+u*np.arctan2(back[1],np.hypot(back[0],back[2]))
      look=np.array([np.sin(angle)*np.cos(tilt),np.sin(tilt),np.cos(angle)*np.cos(tilt)])
      aim=q+look@axis;zoom=float(53+20*ease(j/126)+3*ease((j-166)/131));amount=float(1-ease((j-16)/100))
    res.append(dict(q=q.tolist(),aim=aim.tolist(),up=[0,1,0],t=t,fov=zoom,ink=amount))
 (w/'poses.json').write_text(json.dumps(res,separators=(',',':')),'utf8')
 return res
def build():
 frames=plan();shutil.copyfile(old/'ink.png',w/'ink.png');shutil.copyfile(old/'layout.json',w/'layout.json')
 shutil.copyfile(old/'manifest.json',w/'first.json')
 mesh=w/'mesh-title';mesh.mkdir(exist_ok=True)
 for f in (old/'mesh-title').glob('interval-*.gz'):
    if not (mesh/f.name).exists():os.link(f,mesh/f.name)
 s=(old/'shot.html').read_text('utf8')
 # All coordinates in the glyph field refer to fixed material labels, including its depth falloff.
 before='vec3 reference=mix(attr.xyz,point.xyz,smoothstep(.475,.493,uRimTime.x));';assert s.count(before)>0
 s=s.replace(before,'vec3 reference=attr.xyz;')
 s=s.replace("fetch('manifest.json')","fetch(window.longFilm?'manifest.json':'first.json')")
 a=s.index(' let active=false,lastPose=-1;');b=s.index('   const delta=ProperPortal.sub',a)
 s=s[:a]+""" let active=false;
 window.staticVisual=shotCfg.mouths.map((m,j)=>({...m,basis:meta.physics.mouths[1-j].basis}));
 window.compoundFrame=async k=>{
   const p=poses[k];
   if(!active){
     const d=await rimLoadManifest(new Blob([JSON.stringify(meta)]));
     const cfg={...shotCfg,params:meta.physics.params,mouths:meta.physics.mouths,settings:{...shotCfg.settings,lightSpeed:meta.c,timeScale:0},elasticResult:{asset:'result.material.json',color:1}};
     camera.coordinateTime=p.t*meta.c;window.gelMounted=true;await rimLoadScene(cfg,d);
     active=true;cancelAnimationFrame(raf);paused=true;resize();
   }
"""+s[b:]
 (w/'shot.html').write_text(s,'utf8')
 r=(old/'render.cjs').read_text('utf8').replace('18715','18716').replace("if(mode==='clear')await ev('window.cleanPlate=true');","if(['depart','exit-scout'].includes(mode))await ev('window.longFilm=true');")
 (w/'render.cjs').write_text(r,'utf8')
 # Extend the same FEM sequence, using the same material labels and rigid
 # placements as the opening. All vertex positions and physical fields are retained.
 txt=(old/'prepare.py').read_text('utf-8-sig');a=txt.index('def packets(frames):');b=txt.index('def ink(',a)
 fn=txt[a:b].replace('last=26','last=len(M["packets"])-1').replace('uv=material_uv(frames[-1])','uv=material_uv(frames[946])')
 exec(fn,globals())
if __name__=='__main__':
 from prepare import manifest,unpack,bases,centers,node_id,material_uv,newbase
 import hashlib,gzip,struct
 build()
 packets(json.loads((w/'poses.json').read_text('utf8')))
