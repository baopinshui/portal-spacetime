import numpy as np,json
from pathlib import Path
d=Path('tmp/time-machine-screen-stability')
old=Path('tmp/time-machine-steady-window')
base=json.loads((old/'old.json').read_text());edited=json.loads((old/'final-poses.json').read_text())
poses={i+2050:x for i,x in enumerate(base)};poses.update({i+2090:x for i,x in enumerate(edited)})
center=np.array([-6.08,.94,5.4]);front=center+[0,0,-.54]
def project(p,pt):
 a=np.array(p['axes']);v=np.array(p['speed']);eye=np.array(p['eye']);f=p['fov'];n=pt-eye;n=n/np.linalg.norm(n);vv=v@v;g=1/np.sqrt(1-vv)
 ray=n+v*((g*g/(g+1))*(n@v)+g)
 ray=a@ray
 return np.array([960,540])+[1,-1]*ray[:2]/ray[2]*960/np.tan(np.deg2rad(f/2))
if __name__=='__main__':
 tracked=json.loads((d/'before.json').read_text()); 
 for k in range(2160,2253,3):
  a=project(poses[k],front);b=project(poses[k],center); c=np.mean(tracked[str(k)],axis=0) if str(k) in tracked else [0,0];print(k,a.round(1),b.round(1),np.round(c,1))
