from pathlib import Path
import numpy as np, cv2,json,re
d=Path('tmp/time-machine-roll');p=d/'shot.js';s=p.read_text('utf8')
m=re.search(r'const screenRoll=(\[.*?\]);',s)
old=np.array(json.loads(m[1]))
z=np.load(d/'flow-new.npz');k=z['k'];v=z['v'];x=np.arange(386.)
rate=np.interp(x,k-1,v/2);rate=cv2.GaussianBlur(rate[:,None],(1,0),2.3).ravel();cum=np.r_[0.,np.cumsum((rate[1:]+rate[:-1])/2)]
initial=np.median(v[(k<=0)&(k>=-22)])/2
u=x/385
target=385*initial*(u-2*u*u+u**3)+cum[-1]*(3*u*u-2*u**3)
new=old+np.deg2rad((target-cum)*.91);new[-1]=0
p.write_text(s[:m.start(1)]+json.dumps(np.round(new,8).tolist(),separators=(',',':'))+s[m.end(1):],'utf8')
