from pathlib import Path
import json, numpy as np, shutil
w=Path(__file__).resolve().parent
previous=w.parent/'chapter-seven-simple-scene'
states=json.loads((previous/'states.json').read_text())
a=states[0]['mouths'][1];origin=np.array(a['center']);basis=np.array(a['basis'])
rel=(np.array(states[0]['eye'])-origin)@basis.T
forward=basis@np.array(states[0]['forward'])
aim=rel+forward*(-rel[2]/forward[2])
r0=np.hypot(rel[0],rel[2]);theta0=np.arctan2(rel[2],rel[0])
def smooth(t):
 x=np.clip(t,0,1);return x**3*(10+x*(-15+6*x))
# Integrate a smooth ramp into a long, even-speed middle, then ease out.
def ramp(t):
 return t**3-.5*t**4
def travel(k,last,wing=36):
 if k>last-wing:return 1-travel(last-k,last,wing)
 return (wing*ramp(k/wing) if k<wing else k-wing/2)/(last-wing)
angles=[]
for i,s in enumerate(states):
 m=s['mouths'][1];basis=np.array(m['basis']);origin=np.array(m['center'])
 pull=smooth(i/55);r=r0+(7.4-r0)*pull
 angle=2*np.pi*travel(i,len(states)-1);theta=theta0-angle
 offset=np.array([r*np.cos(theta),rel[1]+.53*pull,r*np.sin(theta)])
 target=(1-pull)*aim+pull*np.array([0,.78,0])
 s['eye']=(origin+offset@basis).tolist()
 vec=(target-offset)@basis;s['forward']=(vec/np.linalg.norm(vec)).tolist()
 angles.append(np.arctan2(offset[2],offset[0]))
assert abs(np.ptp(np.unwrap(angles))-2*np.pi)<1e-10
(w/'states.json').write_text(json.dumps(states,ensure_ascii=False,separators=(',',':')),'utf8')
shutil.copyfile(previous/'shot.html',w/'shot.html')
(w/'render.cjs').write_text((previous/'render.cjs').read_text().replace('18725','18726'),'utf8')

