from path import *
from scipy.optimize import root
from scipy.spatial import ConvexHull
D=json.loads((d/'geometry.json').read_text())
verts=np.unique(np.round(np.array(D['vertices']),6),axis=0)
verts=.17*verts[ConvexHull(verts).vertices]
half=.17*D['half']
f0=199.7*deg
R0=7.12
az=192
release=57
still=337
pose0=start-pi/2
E=.97
g=9.81
h=2.56
up=1.1
def smooth(x,a=0,b=1):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u**3*(10+u*(-15+6*u))
def mix(x,y,a):return x*(1-a)+y*a
def basis(yaw,pitch,roll=0):
    r=np.array([sin(yaw),-cos(yaw),0])
    f=np.r_[dir2(yaw)*cos(pitch),sin(pitch)]
    u=np.cross(r,f)
    return np.array([r*cos(roll)+u*sin(roll),u*cos(roll)-r*sin(roll),f])
def axes(y,x,z):
    co,si=cos(y),sin(y)
    return np.array([[co,-si,0],[si,co,0],[0,0,1]])@np.array([[1,0,0],[0,cos(x),-sin(x)],[0,sin(x),cos(x)]])@np.array([[cos(z),0,sin(z)],[0,1,0],[-sin(z),0,cos(z)]])
def compute_legs(radii):
    a=brentq(lambda aa:orbit(aa,4.45,az,E,E,radii)[0],124,143)
    err,legs=orbit(a,4.45,az,E,E,radii)
    assert abs(err)<1e-9
    return legs
# Camera angle has a steady middle section in observer time. Clock and
# scale are integrated on the same samples used to place the camera.
watch=np.linspace(0,(still-release)/60,2801)
frameoffset=watch*60
ramp=17
brake=30
rate=smooth(frameoffset,0,ramp)*(1-smooth(frameoffset,still-release-brake,still-release))
rate*=1.0-.080*(2*frameoffset/(still-release)-1)
def cumulative(x,w):
    return np.r_[0,np.cumsum(np.diff(w)*(x[1:]+x[:-1])*.5)]
angleRun=cumulative(rate,watch)
ca=f0-2*pi*angleRun/angleRun[-1]
# Match the HTML static observer: dt_room / d_tau = S.
observer_scale=np.exp(-K*(ca-f0))
room_elapsed=cumulative(observer_scale,watch)
# Preserve the existing shot timing for the choreographed chair poses.
# This parameter is private to the animation and never drives a clock.
pose_parameter=cumulative(np.exp(K*(ca-f0)),watch)
total=pose_parameter[-1]
# The legs skim on the first bounces; after the second wall strike the
# feet engage the floor. No azimuthal Weyl force is applied.
def solve(friction):
    acc=[.07*g,.07*g,friction*g]
    begin=0
    for _ in range(7):
        speeds=[0.]
        for j in range(2,-1,-1):
            dist=L[j]-np.clip(begin-sum(L[:j]),0,L[j])
            speeds.insert(0,sqrt((speeds[0]/E)**2+2*acc[j]*dist))
        times=[0.];dl=[]
        for i,length in enumerate(L):
            free=np.clip(begin-sum(L[:i]),0,length)
            dt=free/speeds[i]
            times.append(times[-1]+dt+(speeds[i]-speeds[i+1]/E)/acc[i])
            dl.append(dt)
        def path(t):
            i=min(np.searchsorted(times[1:],t,side='right'),2)
            p,v,l,a,b,r=legs[i];dt=min(t,times[-1])-times[i]
            s=speeds[i]*dt-acc[i]*.5*max(0,dt-dl[i])**2
            return p+s*v,a+turn(p,p+s*v)
        hit=brentq(lambda t:h+up*t-g*.5*t*t-half*scale(path(t)[1]),.20,1.4)
        begin=sum(min(L[j],max(0,hit-times[j])*speeds[j]) for j in range(3))
    return times,speeds,path,hit
def attitude(t):
    # Damped tilt about both horizontal axes and free yaw between contacts.
    spin=pose0-.93-.76*min(t,hit)-.39*(1-exp(-1.95*max(t-hit,0)))
    tip=.18*sin(4.6*t)*exp(-1.3*t)
    lean=.14*sin(6*t)*exp(-1.35*t)
    for j,event in enumerate([hit,*wall]):
        dt=t-event
        if dt>=0:
            amp=[.20,.29,.25][j]
            sign=(-1)**j
            tip+=sign*amp*sin(15*dt)*exp(-3.4*dt)
            lean+=amp*.94*sin(13*dt)*exp(-3.7*dt)
            spin+=sign*[.44,1.32,1.19][j]*(1-exp(-2.4*dt))
    rest=1-smooth(t,total-.33,total)
    return axes(spin,tip*rest,lean*rest)
def location(t):
    p,a=path(t)
    S=scale(a)
    A=attitude(t)
    support=-np.min(verts@A[2])*S
    if t<hit:
        z=h+up*t-g*.5*t*t
        z+=smooth(t,hit-.19,hit)*(support-half*S)
        gap=z-support
    else:
        gap=0.
        for b,dt,vz in bounces:
            if b<t<b+dt:gap+=vz*(t-b)-g*.5*(t-b)**2
        for j,b in enumerate(wall):
            dt=t-b
            duration=[.27,.33][j]
            if 0<dt<duration:gap+=.5*g*dt*(duration-dt)
        z=support+gap
    return np.r_[p,z],A,S,gap
# Fit the launch and the two wall contact radii to the actual feet and rim,
# with room time chosen by integrating the observer clock to the stop frame.
def fit(radii,report=False):
    global legs,L,p0,incoming,mu,path,times,speeds,hit,wall
    legs=compute_legs(radii)
    L=np.array([x[2] for x in legs])
    p0=legs[0][0];incoming=legs[0][1]
    mu=brentq(lambda f:solve(f)[0][-1]-total,.16,2.3)
    times,speeds,path,hit=solve(mu)
    if report:print("duration",total, "hits",times,"v",speeds,"mu",mu)
    wall=times[1:3]
    gaps=[]
    for t in wall:
        p,a=path(t);v=(verts@attitude(t).T*scale(a))[:,:2]
        gaps.append(9-np.linalg.norm(v+p,axis=1).max())
    return gaps
fit_result=root(fit,[.851,.732])
gaps=fit(fit_result.x,True)
print('wall clearance',gaps)
assert max(abs(v) for v in gaps)<1.e-6
bounces=[]
t=hit
for j in range(5):
    vz=(g*hit-up)*.40*.48**j
    duration=2*vz/g
    bounces.append((t,duration,vz))
    t+=duration
if __name__=='__main__':
 print('release',p0,incoming,'walls',[(round(t,2),round(release+60*np.interp(t,pose_parameter,watch),1)) for t in wall+[hit]])
 print('end',location(total))

