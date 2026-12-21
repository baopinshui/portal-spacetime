import build as b
import userbuild as u
import json, math, numpy as np
from scipy.interpolate import PchipInterpolator
w=b.w;start=1225;K=b.endk
a=.268
rate=float(b.clock.derivative()(start))*(K-start)-a
def phys(k):
    if k<=start:return float(b.clock(k))
    h=(k-start)/(K-start)
    return b.physical0(start)-a*np.log1p(-h)+rate*(h-h*h/2)
b.physical0=b.physical;b.physical=phys
rows=[]
for k in range(-1,b.N):
    r=b.frame(k)
    if not r['terminal']:
        r['fov']=360*math.atan(960/1054)/math.pi+(110-360*math.atan(960/1054)/math.pi)*b.ease(max(0,k)/240)
        r['logRate']=math.log10(r['U'][0]);r['yawFrac']=float(np.clip((k-130)/255,0,1))
    rows.append(r)
data=u.write_scene(rows,'master',dict(tauEntry=b.tauEntry));data.update(tauStar=float(b.tauStar),entry=float(b.entry))
(w/'route.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False),'utf8')
# Keep the renderer manifest in agreement with the track data.
p=w/'master.html';s=p.read_text('utf8');s=s.replace('return {entry:data.entry,tauStar:data.tauStar,renderer:getState().render.renderer}','return {entry:'+str(float(b.entry))+',tauStar:'+str(float(b.tauStar))+',renderer:getState().render.renderer}');p.write_text(s,'utf8')
print('tail',[(k,rows[k+1]['dt'],rows[k+1]['logRem']) for k in [1200,1255,1290,1305,1310,1314,1316]])
