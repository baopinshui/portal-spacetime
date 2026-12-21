from trajectory import *
from scipy.interpolate import CubicSpline
def before(k):
    eye=np.r_[dir2(f0)*mix(7.03,R0,smooth(k,0,release)),2.52-.28*smooth(k,0,29)+.20*smooth(k,29,release)]
    # Pull the feet clear under the front lip, then make a single sweep.
    home=dir2(start)*(5.86-8.35*.17)
    pull=home-dir2(start)*1.22*smooth(k,12,31)
    u=np.clip((k-26)/(release-26),0,1)
    # Smooth swing with an end tangent matching the first free chord.
    v=incoming*speeds[0]*(release-26)/60
    to=pull+(p0-pull)*(u**3*(10+u*(-15+6*u)))-v*u**6*(1-u)*(7-6*u)
    b=np.clip((k-22)/(release-22),0,1)
    z=mix(half,h,smooth(b))-(up*(release-22)/60)*b**3*(1-b)*(4-3*b)
    a=start+turn(home,to)
    S=scale(a)
    A=axes(pose0-.93*smooth(u)+.76*(release-26)/60*u**3*(1-u)*(4-3*u),0.,0.)
    gap=z+S*np.min(verts@A[2])
    if k<32:z=max(z,z-gap);gap=max(0,gap)
    return eye, (np.r_[to,z],A,S,gap)
def get(k):
    if k<=release:
        eye,load=before(k);return eye,load,1.,77.06+k/60
    tau=(k-release)/60
    t=np.interp(tau,watch,pose_parameter)
    elapsed=np.interp(tau,watch,room_elapsed)+max(0,tau-watch[-1])*observer_scale[-1]
    phi=np.interp(tau,watch,ca)
    r=R0+1.00*smooth(k,57,105)-.65*smooth(k,105,153)+.66*smooth(k,153,198)-.76*smooth(k,215,322)
    z=2.44+2.60*smooth(k,57,234)
    eye=np.r_[dir2(phi)*r,z]
    return eye,location(t),exp(-K*(phi-f0)),77.06+release/60+elapsed
frame=np.arange(356)
def curve(k,v):
    C=CubicSpline(k,v,bc_type="clamped")
    return C(np.clip(frame,k[0],k[-1]))
yaw=deg*curve([0,21,32,43,56,68,87,110,140,170,195,227,270,305,337],
             [.24392280301657746/deg,-10,-4,10,29.8,37,26,1,-51,-94,-132,-191,-272,-336,-365])
pitch=deg*curve([0,24,32,46,60,75,101,135,168,191,224,266,337],
               [.14358984364119254/deg,-10,-9,-2.6,4.4,2.4,-10.,-23,-24,-28,-39,-36,-28.63])
roll=-.024268206730219486*(1-smooth(frame,0,36))+deg*(-3.8*smooth(frame,36,67)+4.7*smooth(frame,67,122)-.9*smooth(frame,218,320))
fov=123-11*smooth(frame,0,55)+7*smooth(frame,90,260)
chart=CubicSpline(frame,np.array([yaw,pitch,roll,fov]).T)
def snapshot(k):
    eye,(p,A,S,gap),sc,t=get(k)
    y,b,r,f=chart(k)
    B=basis(y,b,r)
    remain=1-smooth(k,release+5,release+36)
    load=smooth(k,12,24)*(1-smooth(k,release,release+10))
    w=.68*(smooth(k,35,release+3)-smooth(k,release+3,release+29))
    tool={'lift':smooth(k,0,21)*remain,'load':load,'kick':.52*smooth(k,release-3,release+2)*(1-smooth(k,release+2,release+18)),'swing':w,'dip':.24*w}
    phase='home' if k<12 else 'pull' if k<36 else 'held' if k<release else 'air' if gap>1e-5 else 'slide' if k<still else 'rest'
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
        n=5 if 36<=k<=84 else 3 if 6<k<335 else 1
        frames.append([snapshot(k+((i+.5)/n-.5)*.30) for i in range(n)])
    (d/'flight.json').write_text(json.dumps(frames,separators=(',',':')))
if __name__=='__main__':check();export()
