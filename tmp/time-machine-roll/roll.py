import numpy as np,cv2,json
from pathlib import Path
d=Path('tmp/time-machine-roll');z=np.load(d/'flow-new.npz');ks=z['k'];v=z['v'];vel=np.interp(np.arange(386),ks-1,v/2)
vel=cv2.GaussianBlur(vel.reshape(-1,1),(1,0),1.7).ravel();x=np.arange(386.)
cum=np.r_[0.,np.cumsum((vel[:-1]+vel[1:])/2)]
initial=np.median(v[(ks<=0)&(ks>=-22)])/2;net=cum[-1]
# Smoothly decay the incoming optical roll to rest, with the same final level as the parked camera.
u=x/385
target=385*initial*(u-2*u*u+u**3)+net*(3*u*u-2*u**3)
rot=target-cum
rot[-1]=0
angles=np.round(np.deg2rad(rot),8).tolist()
p=d/'shot.js';s=p.read_text('utf8');s=s.replace(' window.returnFrame=k=>{',' const screenRoll='+json.dumps(angles,separators=(',',':'))+';\n window.returnFrame=k=>{')
s=s.replace('   view(p,mix(85,','''   const roll=screenRoll[k],cs=Math.cos(roll),sn=Math.sin(roll),[rAxis,uAxis]=p.E;
   p.E[0]=rAxis.map((q,i)=>q*cs+uAxis[i]*sn);
   p.E[1]=uAxis.map((q,i)=>q*cs-rAxis[i]*sn);
   view(p,mix(85,''')
p.write_text(s,'utf8')
print('incoming',initial,'total',net,'correction',min(rot),max(rot))
