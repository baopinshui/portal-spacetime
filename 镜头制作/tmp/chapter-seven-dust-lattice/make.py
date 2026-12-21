from pathlib import Path
import json,sys,os,math,re
from copy import deepcopy
import numpy as np
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-seven-half-orbit'
sys.path.insert(0,str(Path(os.environ['TEMP'])/'np-grmhd-h5py'))
import h5py
with h5py.File('E:/传送门计算结果/rebuild-11/highres/production/dust_rel_flip/simulation.h5') as h:
 q=h['trajectory/state'][0];t=float(h['trajectory/tau'][0]);g=1/np.sqrt(1-.4**2);th=g*t*.4/3
 z=q[:,1];u=3+q[:,0];xz=np.array([u*np.cos(th)-g*z*np.sin(th),-u*np.sin(th)-g*z*np.cos(th)])
lo=xz.min(1);hi=xz.max(1);center=np.array([(lo[0]+hi[0])/2,0,(lo[1]+hi[1])/2]);half=(hi[0]-lo[0])/2
assert q.shape[0]==129**2 and np.allclose(hi-lo,[.88,.88]) and np.allclose(center,[3,0,0])
def ease(t):
 t=np.clip(t,0,1);return t**3*(10+t*(-15+6*t))
def unit(v): return v/np.linalg.norm(v)
def mix(a,b,t):return a+(b-a)*t
base=json.loads((prev/'states.json').read_text('utf8'))[-1]
orig=np.array(base['eye']);offset=orig-center;startTh=np.arctan2(offset[2],offset[0]);startR=np.hypot(offset[2],offset[0])
initialAim=orig+np.array(base['forward'])*np.linalg.norm(offset)
points=[(0,2,.037),(80,4,.026),(129,8,.0175),(181,16,.0104),(237,32,.0062),(292,64,.0033),(338,128,.00175)]
def density(i):
 # Retain the previous level's nodes exactly; only the newly inserted nodes grow from zero.
 if i<80:
  r=points[0][2]*ease((i-8)/34)
  return [2,r,r,0.]
 for j in range(1,len(points)):
  k,n,r=points[j]
  if j==len(points)-1 or i<points[j+1][0]:
   u=ease((i-k)/(38 if j<5 else 33));return [n,mix(points[j-1][2],r,u),u*r,ease((i-368)/52)]
frames=[]
for i in range(477):
 v=deepcopy(base);pan=ease(i/110);push=ease(i/249);yaw=ease((i-15)/292)
 r=mix(startR,1.83,push);a=mix(startTh,.67,yaw)
 eye=center+np.array([r*np.cos(a),mix(offset[1],.85,push),r*np.sin(a)])
 aim=mix(initialAim,center+np.array([0,-.008,0]),pan)
 v['eye']=eye.tolist();v['forward']=unit(aim-eye).tolist();v['dust']=list(map(float,density(i)))
 if i>8:v['objects'].append(dict(id='dust',name='初始尘埃',type='box',chart=0,position=center.tolist(),velocity=[0,0,0],angles=[0,0,0],size=[.49,.49,.49],time=0,proper=0,color=[0,0,.5],style=0))
 frames.append(v)
(w/'states.json').write_text(json.dumps(frames,separators=(',',':'),ensure_ascii=False),'utf8')
shader=(w/'lattice.glsl').read_text('utf8')
template=(prev/'shot.html').read_text('utf8')
def instrument(m):
 s=m.group(0)
 if 'float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT)' not in s or 'void shadeObjectHit(' not in s:return s
 anchor='void shadeObjectHit(vec4 K,float rayScale,float pathLength,float hit,out vec3 color,out float sourceEnergy){'
 assert s.count(anchor)==1
 s=s.replace(anchor,shader+'\n'+anchor)
 s=s.replace('vec3 pos=nearestPosition,base=info.xyz;', '''if(shape==2 && uDust.x>0.){
    // Identical to v3.3's esPalette(0,range) and esShade for the zero-strain channel.
    float light=.32+.68*abs(dot(localN,normalize(vec3(-.4,.85,.3))));
    color=vec3(0.,0.,.5)*light;sourceEnergy=1.;dustPainted=true;return;
  }
  vec3 pos=nearestPosition,base=info.xyz;''')
 # Restrict the special shape to the only box in this shot. All other scene intersections stay native.
 anchor='if(shape==1){\n      vec2 roots=quadraticRoots'
 assert anchor in s
 s=s.replace(anchor,'''if(shape==2 && uDust.x>0.) {
      vec3 n;float t=dustIntersect(p,d,best,n);
      if(t<best)acceptObjectHit(row,t,n,p,d,X,K,tau0,tauD,best);
    }else '''+anchor)
 s=s.replace('if(uRadiometry>0.)','if(!dustPainted&&uRadiometry>0.)').replace('if(uRadiometry>0.&&!esDataColor())','if(!dustPainted&&uRadiometry>0.&&!esDataColor())')
 return s
s=re.sub(r'<script id="[^"]+" type="x-shader/x-fragment">.*?</script>', instrument,template,flags=re.S)
s=s.replace("uniform('uTanHalfFov','uniform1f'","uniform('uDust','uniform4fv',window.dustShape||[0,0,0,0]);uniform('uTanHalfFov','uniform1f'")
s=s.replace('const p=states[k];window.staticVisual','const p=states[k];window.dustShape=p.dust;window.staticVisual')
s=s.replace("resize();draw(view,true);ctx.drawImage(canvas,0,0);return film.toDataURL", """resize();
   const spread=Math.min(1,k/40);
   const offsets=k===0?[[0,0]]:[[-.375,-.125],[.125,-.375],[.375,.125],[-.125,.375]];
   for(let i=0;i<offsets.length;i++){
      view.origin=offsets[i].map(x=>spread*x);draw(view,true);
      ctx.globalAlpha=1/(i+1);ctx.drawImage(canvas,0,0);
   }
   ctx.globalAlpha=1;return film.toDataURL""")
(w/'shot.html').write_text(s,'utf8')
(w/'render.cjs').write_text((prev/'render.cjs').read_text().replace('18729','18730').replace('range(0,356)','range(0,477)'),'utf8')

