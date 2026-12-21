from scipy.ndimage import gaussian_filter1d
from trajectory import *
from scipy.interpolate import CubicSpline
def camxy(t):
    phi=np.interp(t,T,ca)
    r=R0-1.05*smooth(t,.0,.55)+.80*smooth(t,1.12,2.37)
    return dir2(phi)*r,phi
def lift(k):
    return mix(2.52,2.18,smooth(k,0,51))+.19*smooth(k,53,68)
def before(k):
    pos=dir2(f0)*mix(7.03,R0,smooth(k,-1,65))
    eye=np.r_[pos,lift(k)]
    # Slide the feet clear before lifting. At release the final derivative
    # of the backswing equals the computed velocity in the room frame.
    t=smooth(k,20,51)
    home=dir2(start)*(5.86-8.35*.17)
    pull=home-dir2(start)*1.22*smooth(k,13,31)
    to=mix(pull,p0,smooth(k,29,51))
    z=mix(half,h,smooth(k,23,50))
    u=(k-63)/7
    q=smooth(k,53,63) if k<63 else 1-u*u*u*(2-u)
    back=q*7/120
    to=to-incoming*speeds[0]*back-dir2(az*deg)*.26*q*q
    z+=.25*q*q-up*back
    a=start+turn(home,to)
    S=scale(a)
    A=axes(pose0-.93*t-.235*q,.088*q,-.054*q)
    gap=z+S*np.min(verts@A[2])
    if k<30:z=max(z,z-gap);gap=max(0,gap)
    return eye, (np.r_[to,z],A,S,gap)
def get(k):
    if k<=release:
        eye,load=before(k);return eye,load,1.,77.06+k/60
    tau=(k-release)/60
    t=np.interp(tau,watch,T)
    xy,phi=camxy(t)
    z=2.37+2.55*smooth(t,0,1.35)+.12*smooth(t,1.6,2.69)
    eye=np.r_[xy,z]
    return eye,location(t),exp(-K*(phi-f0)),77.06+release/60+t+max(0,(k-still)/30)
def direction(k):
    eye,(p,A,S,gap),sc,t=get(k)
    delta=p-eye
    x,y,z=delta
    dist=hypot(x,y)
    yaw=atan2(y,x)
    pitch=atan2(z+.135*S+.05*smooth(k,105,160)-.17*smooth(k,240,293),dist)
    return yaw,pitch
frame=np.arange(356)
angles=np.array([direction(k) for k in frame])
yaw=np.unwrap(angles[:,0])
pitch=angles[:,1]
soft=lambda arr,sig:gaussian_filter1d(arr,sig,mode='nearest')
yaw=soft(yaw,4.4)
pitch=soft(pitch,6.7)
yaw0=.24392280301657746
yaw=mix(yaw0,yaw,smooth(frame,0,28))
pitch=mix(.14358984364119254,pitch,smooth(frame,0,31))
# Look into the throw, then follow the leading side of the chair.
yaw+=deg*(-15*smooth(frame,51,61)+26*smooth(frame,60,71)-24*smooth(frame,67,83)+13*smooth(frame,87,108))
pitch+=deg*(-2.4*smooth(frame,52,62)+4*smooth(frame,62,72)-1.6*smooth(frame,73,96))
roll=-.024268206730219486*(1-smooth(frame,0,47))+deg*(2*smooth(frame,51,62)-6.3*smooth(frame,62,74)+5.9*smooth(frame,74,108)-1.6*smooth(frame,222,280))
fov=123-14*smooth(frame,0,50)-3*smooth(frame,64,93)+6*smooth(frame,112,165)+7*smooth(frame,187,307)
chart=CubicSpline(frame,np.array([yaw,pitch,roll,fov]).T)
def snapshot(k):
    eye,(p,A,S,gap),sc,t=get(k)
    y,b,r,f=chart(k)
    B=basis(y,b,r)
    remain=1-smooth(k,83,104)
    load=smooth(k,13,26)*(1-smooth(k,69.99,84))
    w=-.31*smooth(k,53,62)+.95*smooth(k,62,71)-.64*smooth(k,71,86)
    tool={'lift':min(max(0,(k-1)/20),remain),'load':load,'kick':1-(k-release)/18 if release<=k<release+18 else 0,'swing':w,'dip':.27*w}
    phase='home' if k<13 else 'pull' if k<49 else 'held' if k<release else 'air' if gap>1e-5 else 'slide' if k<still else 'rest'
    chair={'pos':p.tolist(),'yaw':atan2(A[1,0],A[0,0]),'axes':A.ravel().tolist(),'scale':S,'gap':gap,'phase':phase}
    return {'eye':eye.tolist(),'basis':B.ravel().tolist(),'hfov':float(f),'chair':chair,'scale':sc,'time':float(t),'tool':tool}
def check():
    ext=[];occ=[];desk=[]
    for k in np.arange(0,355.01,.25):
        o=snapshot(k);chair=o['chair']
        A=np.array(chair['axes']).reshape(3,3);p=np.array(chair['pos'])
        points=verts@A.T*chair['scale']+p
        eye=np.array(o['eye']);dp=points-eye
        x,y,z=(dp@np.array(o['basis']).reshape(3,3).T).T
        f=960/tan(o['hfov']*deg/2)
        pix=x*f/z+960;py=540-y*f/z
        dist=np.linalg.norm(points[:,:2],axis=1)
        ext.append([k,pix.min(),pix.max(),py.min(),py.max(),py.max()-py.min(),points[:,2].min(),9-dist.max(),dist.min()-1])
        l=np.clip(-(dp[:,:2]@eye[:2])/(dp[:,:2]**2).sum(1),0,1)
        occ.append(np.min(np.linalg.norm(eye[:2]+l[:,None]*dp[:,:2],axis=1)))
        loc=points[:,:2]@np.array([dir2(pose0),dir2(start)]).T
        box=(np.abs(loc[:,0])<17.5*.17)&(np.abs(loc[:,1]-(5.86+2.05*.17))<8.1*.17)&(points[:,2]<1.51)&(points[:,2]>1.44)
        if box.any():desk.append(k)
    a=np.array(ext);print('minmax',a.min(0).round(3),a.max(0).round(3),'pillar LOS',min(occ),'desk',len(desk),desk[:2],desk[-2:])
    print('visible',a[::80,:6].round().astype(int))
    print('end scales',snapshot(355)['scale'],snapshot(355)['chair']['scale'])
def export():
    frames=[]
    for k in range(356):
        n=5 if 48<=k<=115 else 3 if 6<k<280 else 1
        frames.append([snapshot(k+((i+.5)/n-.5)*.30) for i in range(n)])
    (d/'flight.json').write_text(json.dumps(frames,separators=(',',':')))
if __name__=='__main__':check();export()