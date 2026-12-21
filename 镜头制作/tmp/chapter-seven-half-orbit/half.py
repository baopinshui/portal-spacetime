from pathlib import Path
import json, math, numpy as np, shutil
from copy import deepcopy

w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-dust-arrival'
original=json.loads((old/'states.json').read_text('utf8'))
poses=json.loads((w.parent/'chapter-seven-pyramid-debris/poses.json').read_text('utf8'))
A0,B0=[np.array(original[0]['mouths'][k]['center']) for k in (1,0)]
A1,B1=[np.array(original[-1]['mouths'][k]['center']) for k in (1,0)]
cube=np.array([3.,0.,0.])
def smooth(x):
    t=np.clip(x,0,1)
    return t**3*(10+t*(-15+6*t))
def travel(i,last=353,wing=63):
    if i<0:return 0.
    if i>last:return 1.
    if i>last-wing:return 1-travel(last-i,last,wing)
    return (wing*((i/wing)**3-.5*(i/wing)**4) if i<wing else i-wing/2)/(last-wing)
def mix(a,b,f):return a+(b-a)*f
def unit(x):return x/np.linalg.norm(x)
def angle(x):return np.arctan2(x[2],x[0])
def vector(th):return np.array([np.cos(th),0.,np.sin(th)])
def basis(t):return np.array([[np.cos(t),0,np.sin(t)],[0,1,0],[-np.sin(t),0,np.cos(t)]])
def yaw(i,k):return angle(original[i]['mouths'][k]['basis'][0])
aYaw0=yaw(0,1);aYaw1=yaw(-1,1)+2*np.pi;bYaw0=yaw(0,0)
firstAz=angle(np.array(poses[1151]['q'])-A0)
endAz=firstAz+(aYaw1-aYaw0)-np.pi
endvec=vector(endAz)
ac=A1-cube
radiusEnd=-(ac@endvec)+np.sqrt((ac@endvec)**2-(ac@ac)+3.6**2)
endEye=A1+radiusEnd*endvec+[0,1.4,0]
def make(bstart,blength,lift,astart=16,alength=240):
    frames=deepcopy(original)
    for i,s in enumerate(frames):
        u=smooth((i-astart)/alength);Bphase=smooth((i-bstart)/blength)
        A=mix(A0,A1,u);ay=mix(aYaw0,aYaw1,u)
        # B passes around the outside of the set while moving to its calculation pose.
        d0=B0-A0;d1=B1-A1
        B=mix(A0,A1,Bphase)+mix(np.linalg.norm(d0[[0,2]]),np.linalg.norm(d1[[0,2]]),Bphase)*vector(mix(angle(d0),angle(d1),Bphase))
        B[1]+=mix(d0[1],d1[1],Bphase)
        s['mouths'][0].update(center=B.tolist(),basis=basis(mix(bYaw0,0.,Bphase)).tolist())
        s['mouths'][1].update(center=A.tolist(),basis=basis(ay).tolist())
        # Continue the native preceding take, including its change in gaze.
        p=poses[min(1151+i,len(poses)-1)]
        q=np.array(p['q']);rel=q-A0
        phase=travel(i-2);open_up=smooth((i-2)/113);land=smooth((i-215)/140)
        theta=mix(angle(rel),endAz,phase)
        r=mix(mix(np.hypot(rel[0],rel[2]),7.4,open_up),radiusEnd,land)
        eye=A+r*vector(theta)
        eye[1]+=mix(rel[1],1.4,open_up)+lift*smooth((i-24)/100)*(1-smooth((i-216)/100))
        gazeOffset=rel+unit(np.array(p['aim'])-q)*np.linalg.norm(rel)
        aim=A+mix(gazeOffset,np.array([0,.76,0]),open_up)
        aim=mix(aim,.21*cube+.79*A+np.array([0,.72,0]),land)
        aim-=.25*land*unit(np.cross(aim-eye,[0,1,0]))
        # The two frames following the boundary continue the incoming lens too.
        s['settings']['fov']=mix(76.,88.,land)
        s['eye']=eye.tolist();s['forward']=unit(aim-eye).tolist()
    return frames
if __name__=='__main__':
    import sys
    for f in ['render.cjs','batch.cjs','shot.html','batchcheck.html','grid.py','relink.jsx','proof.jsx','verify.py']:
        s=(old/f).read_text('utf8').replace('18728','18729').replace('chapter-seven-dust-arrival','chapter-seven-half-orbit').replace('B门就位与尘埃初态机位_PR实帧','半圈环绕与衔接_PR实帧')
        (w/f).write_text(s,'utf8')
    options={'s'+str(j)+'h'+str(lift):(j,40,lift) for j in (75,105,125,145,165,185) for lift in (0,1.7,3.4)}
    if len(sys.argv)>1:options={'states':tuple(map(float,sys.argv[1:]))}
    else:options['states']=(125,40,1.7)
    for k,opt in options.items():(w/(k+'.json')).write_text(json.dumps(make(*opt),separators=(',',':'),ensure_ascii=False),'utf8')
    print('end eye',endEye,'cube distance',np.linalg.norm(endEye-cube),'start/end world azimuth',np.rad2deg([firstAz,endAz]),'camera to A (height excluded)',radiusEnd)
