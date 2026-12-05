import numpy as np,json
from pathlib import Path
d=Path('tmp/desk-descend-close');centers=np.array([[-2.55,.55,1.98],[2.55,1.65,1.98]]);angles=np.radians([30,-27])
def motion(n):
    v=min(1,n/180);s=v**3*(10-15*v+6*v*v)
    ang=np.radians(-4+2.15*n/60)
    # Opening matches the previous shot's reference composition;
    # settle just inside the original low demonstration orbit.
    alt=np.radians(49)*(1-s)+np.arctan2(5.9,14.2)*s
    dist=24.5*(1-s)+np.hypot(5.9,14.2)*.94*s
    target=np.array([-.2,1.45,.52])*(1-s)+np.array([0,1.2,1.5])*s
    eye=target+dist*np.array([np.cos(alt)*np.sin(ang),-np.cos(alt)*np.cos(ang),np.sin(alt)])
    return eye,target
def makecams(n):
    eye,target=motion(n)
    def cam(e,t):return dict(eye=e.tolist(),target=t.tolist())
    cams={'desk':cam(eye,target)}
    if n>=470:
        for i in [0,1]:
            a=np.pi+angles[1-i]-angles[i];R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
            warp=lambda p: centers[1-i]+R@(p-centers[i]);cams['through'+str(i)]=cam(warp(eye),warp(target))
    return cams
if __name__=='__main__':(d/'cams.json').write_text(json.dumps([makecams(n) for n in range(716)]))

