import numpy as np,json
from pathlib import Path
d=Path('tmp/desk-fixboost');centers=np.array([[-2.55,.55,1.98],[2.55,1.65,1.98]]);angles=np.radians([30,-27])
def motion(n):
    t=n/60
    ang=np.radians(-4+2.15*716/60+.64*t+(2.15-.64)*1.8*(1-np.exp(-t/1.8)))
    alt=np.arctan2(5.546,13.348);dist=np.hypot(5.546,13.348)
    target=np.array([0,1.2,1.5])
    eye=target+dist*np.array([np.cos(alt)*np.sin(ang),-np.cos(alt)*np.cos(ang),np.sin(alt)])
    return eye,target
def makecams(n):
    eye,target=motion(n)
    def cam(e,t):return dict(eye=e.tolist(),target=t.tolist())
    cams={'desk':cam(eye,target)}
    if True:
        for i in [0,1]:
            a=np.pi+angles[1-i]-angles[i];R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
            warp=lambda p: centers[1-i]+R@(p-centers[i]);cams['through'+str(i)]=cam(warp(eye),warp(target))
    return cams
if __name__=='__main__':(d/'cams.json').write_text(json.dumps([makecams(n) for n in range(23)]))

