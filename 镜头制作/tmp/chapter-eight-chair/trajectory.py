from path import *
from scipy.optimize import root
from scipy.spatial import ConvexHull
D=json.loads((d/'geometry.json').read_text())
verts=np.unique(np.round(np.array(D['vertices']),6),axis=0)
verts=.17*verts[ConvexHull(verts).vertices]
half=.17*D['half']
f0=199.7*deg
R0=7.62
az=206
release=70
still=316
pose0=start-pi/2
E=.84
g=9.81
h=2.78
up=1.86
def smooth(x,a=0,b=1):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u**3*(10+u*(-15+6*u))
def mix(x,y,a):return x*(1-a)+y*a
def normal(x):return x/np.linalg.norm(x)
def angle(p):return atan2(p[1],p[0])
def diff(x,y):return atan2(sin(x-y),cos(x-y))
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
# Piecewise analytic energy balance. No additional azimuthal force.
def solve(friction,report=False):
    acc=friction*g
    begin=0
    for _ in range(7):
        speeds=[0.]
        for j in range(2,-1,-1):
            dist=L[j]-np.clip(begin-sum(L[:j]),0,L[j])
            speeds.insert(0,sqrt((speeds[0]/E)**2+2*acc*dist))
        times=[0.];dl=[]
        for i,length in enumerate(L):
            free=np.clip(begin-sum(L[:i]),0,length)
            dt=free/speeds[i]
            times.append(times[-1]+dt+(speeds[i]-speeds[i+1]/E)/acc)
            dl.append(dt)
        def path(t):
            i=min(np.searchsorted(times[1:],t,side='right'),2)
            p,v,l,a,b,r=legs[i];dt=min(t,times[-1])-times[i]
            s=speeds[i]*dt-acc*.5*max(0,dt-dl[i])**2
            return p+s*v,a+turn(p,p+s*v)
        hit=brentq(lambda t:h+up*t-g*.5*t*t-half*scale(path(t)[1]),.25,1.2)
        begin=sum(min(L[j],max(0,hit-times[j])*speeds[j]) for j in range(3))
    total=times[-1]
    T=np.linspace(0,total,1801)


    # Follow the chair clockwise. Near the end, overtake it on the outside
    # above the table, continuing to the observer's initial azimuth.
    u=T/total
    u1,u2=times[1]/total,times[2]/total
    from scipy.interpolate import CubicSpline
    ca=CubicSpline([0,u1,u2,.85,1],np.array([199.7,139,9,-128,-160.3])*deg,bc_type='clamped')(u)
    S=np.exp(-K*(ca-f0))
    watch=np.r_[0,np.cumsum((S[1:]+S[:-1])*.5*np.diff(T))]
    if report:print('duration',total,watch[-1], 'events',np.round(times,4),'v',np.round(speeds,3),'hit',hit,'friction',friction,'angles',ca[[0,-1]]/deg,'monotone',np.min(np.diff(ca)))
    return watch,T,path,times,speeds,ca,hit
def attitude(t):
    # Damped tilt about both horizontal axes and free yaw between contacts.
    u=t/total
    spin=pose0-.93+1.26*min(t,hit)+.51*(1-exp(-2*max(t-hit,0)))
    tip=.18*sin(4.6*t)*exp(-1.3*t)
    lean=.14*sin(6*t)*exp(-1.35*t)
    for j,event in enumerate([hit,*wall]):
        dt=t-event
        if dt>=0:
            amp=[.22,.34,.28,.19][j]
            sign=(-1)**j
            tip+=sign*amp*sin(15*dt)*exp(-3.4*dt)
            lean+=amp*.94*sin(13*dt)*exp(-3.7*dt)
            spin+=sign*[.55,1.19,1.36,.91][j]*(1-exp(-2.4*dt))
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
            duration=[.27,.33,.25][j]
            if 0<dt<duration:gap+=.5*g*dt*(duration-dt)
        z=support+gap
    return np.r_[p,z],A,S,gap
# Fit the launch and the two wall contact radii to the actual feet and rim,
# with room time chosen by integrating the observer clock to the stop frame.
def fit(radii,report=False):
    global legs,L,p0,incoming,mu,watch,T,path,times,speeds,ca,hit,total,wall
    legs=compute_legs(radii)
    L=np.array([x[2] for x in legs])
    p0=legs[0][0];incoming=legs[0][1]
    mu=brentq(lambda f:solve(f)[0][-1]-(still-release)/60,.20,1.2)
    watch,T,path,times,speeds,ca,hit=solve(mu,report)
    total=times[-1]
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
 print('release',p0,incoming,'walls',[(round(t,2),round(release+60*np.interp(t,T,watch),1)) for t in wall+[hit]])
 print('end',location(total))
