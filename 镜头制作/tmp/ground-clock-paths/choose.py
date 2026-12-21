from pathlib import Path
import json,math,numpy as np
from PIL import Image,ImageDraw
p=Path('tmp/ground-clock-paths')
r=json.loads((p/'survey.json').read_text())
def score(q):
 b,c=q['groups'][1:3]
 if c[0]<40 or b[0]<100 or min(c[1],c[2],383-c[3],215-c[4])<2:return 0
 return c[0]/max(1,np.hypot((c[1]+c[3]-b[1]-b[3])/2,(c[2]+c[4]-b[2]-b[4])/2)/95)**1.5
r.sort(key=score,reverse=True)
def unit(x):return x/np.linalg.norm(x)
candidates=[]
for q in r:
 if not score(q):break
 eye=np.array(q['eye'])
 if any(np.linalg.norm(eye-np.array(z['eye']))<.97 for z in candidates):continue
 target=np.array(q['aim']);f=unit(target-eye);h=unit(np.cross(f,[0,1,0]));v=np.cross(h,f)
 scale=192/np.tan(np.deg2rad(39))
 def ray(x,y):return unit(f+h*((x-192)/scale)+v*((108-y)/scale))
 dirs=[ray((b[1]+b[3])/2,(b[2]+b[4])/2) for b in q['groups'][1:3]]
 center=unit(dirs[0]*.46+dirs[1]*.54+v*.075)
 sep=np.rad2deg(np.arccos(dirs[0]@dirs[1]));fov=min(90,max(49,sep*1.93))
 candidates.append({'eye':q['eye'],'aim':(eye+center*7).tolist(),'fov':fov})
 if len(candidates)==12:break
(p/'candidates.json').write_text(json.dumps(candidates))
