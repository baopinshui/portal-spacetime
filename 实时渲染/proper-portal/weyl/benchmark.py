"""Export the same sampled smooth six-component proper controls to v3.3 and Weyl.
The key integrator is v3.3's, including periodic-frame closure checking.
"""
import json, numpy as np
from scipy.integrate import cumulative_simpson
from scipy.optimize import root,brentq
from pathlib import Path
OUT=Path(__file__).resolve().parents[2]/'examples'/'weyl-v33'
OUT.mkdir(exist_ok=True)
R=2.
N=480
a=.09
ax=.18
az=.14
def frame(x,w):
    v=np.stack([-2*w*ax*np.sin(2*x),0*x,-3*w*az*np.sin(3*x)],axis=1)
    u=np.sqrt(1-(v*v).sum(axis=1))
    F=np.zeros((len(x),4,4),dtype=x.dtype)
    F[:,0,0]=1/u
    F[:,1:,0]=F[:,0,1:]=v/u[:,None]
    F[:,1:,1:]=np.eye(3)+(v[:,:,None]*v[:,None,:])/(u*(1+u))[:,None,None]
    c,s,d,f=np.cos(2*x),np.sin(2*x),np.cos(x),np.sin(x)
    Q=np.stack([c*d,-c*f,s,f,d,0*x,-s*d,s*f,c],axis=-1).reshape(-1,3,3)
    F[:,:,1:]=F[:,:,1:]@Q
    return F
def extract(G):
    return np.stack([G[:,1,0],G[:,2,0],G[:,3,0],G[:,3,2],G[:,1,3],G[:,2,1]],axis=1)
def generators(q):
    G=np.zeros((len(q),4,4))
    G[:,1:,0]=G[:,0,1:]=q[:,:3]
    for k,(i,j) in enumerate([(3,2),(1,3),(2,1)]):
        G[:,i,j]=q[:,3+k]
        G[:,j,i]=-q[:,3+k]
    return G
xs=np.arange(N+1)*2*np.pi/N
def data(w):
    F=frame(xs,w)
    U=F[:,0,0]
    G=np.linalg.inv(F)@(frame(xs+1e-18j,w).imag*1e18)*(U*w)[:,None,None]
    return F,extract(G),cumulative_simpson(1/(w*U),x=xs,initial=0.)
w=brentq(lambda w:np.linalg.norm(data(w)[1][:,3:],axis=1).max()*R-1.2,.18,.34)
F,q,t=data(w)
q[-1]=q[0]
Mi=np.linalg.inv(F)
def pert(x):
    r=np.repeat(x[None,:6],N+1,axis=0)
    r[:,:3]+=np.sin(xs)[:,None]*x[6:]
    return q+extract(Mi@generators(r)@F)
# Solve the smooth-key closure constraint at the level of control parameters.
def residual(x):
    g=np.zeros((N+1,5,5));g[:,0,4]=1;g[:,:4,:4]=generators(pert(x))
    h=np.diff(t)[:,None,None]/12
    A=np.broadcast_to(np.eye(5),(N,5,5))
    def H(j):
        z=j/12;return (g[:-1]+(g[1:]-g[:-1])*(z**3*(10-15*z+6*z*z)))*h
    for j in range(12):
        d,e,f=H(j),H(j+.5),H(j+1)
        u=A@d;v=(A+.5*u)@e;y=(A+.5*v)@e;z=(A+y)@f
        A=A+(u+2*v+2*y+z)/6
    B=np.eye(5)
    for M in A:B=B@M
    return np.r_[extract(B[None])[0],B[1:4,4]]
sol=root(residual,np.zeros(9),tol=1e-10)
assert max(abs(residual(sol.x)))<1e-8
q=pert(sol.x);q[-1]=q[0]
# A uniform rescaling of proper-key time and inverse rescaling of the
# generators preserves frame closure and sets exactly max(R |omega|)=1.2.
ratio=np.linalg.norm(q[:,3:],axis=1).max()*R/1.2
t*=ratio;q/=ratio
T=2*np.pi/w*ratio
keys=[dict(tau=float(t[i]),a=q[i,:3].tolist(),omega=q[i,3:].tolist()) for i in range(len(t))]
print('keys',len(keys),'P',T,'proper',t[-1],'max Rw',R*np.linalg.norm(q[:,3:],axis=1).max(),'scale',ratio,'correction',sol.x)
I=np.eye(3).tolist()
def scene(A,pulse):
    P=R*(1.1 if pulse else 1)
    # The centres share the horizontal line at T=0. Fixed camera for all phases.
    L=A*(R+a)
    dz=9.45
    gap=1.25
    centers=[-L-gap*.5, R+a+gap*.5]
    mouths=[dict(center=[centers[0],0,0],velocity=[0,0,0],basis=I,clock=0),dict(center=[centers[1],0,0],velocity=[0,0,0],basis=I,clock=0,motion=dict(keys=keys,reference=0,mode='loop'))]
    # Offset the residual transverse drift of the 15431-sample v3.3 table.
    # Even tiny nonzero transverse drift matters for its infinite-time test.
    mouths[1]['velocity']=[1.586247675e-10,1.57445e-13,0.]
    if A!=1:mouths[0]['weylScale']=A
    if pulse:mouths[1]['pulse']=dict(amplitude=.1,period=float(t[-1]/3),phase=-90)
    ground=dict(id='floor',name='地板',type='plane',chart=0,position=[0,-2.68,0],angles=[0,0,0],velocity=[0,0,0],time=0,proper=0,size=[1,1,1],color=[1,1,1])
    # Bound all four projected edges over the *entire* motion. A retarded
    # image samples different proper times, all of which belong to this union.
    center=(1-A)*(R+a)
    def violation(u):
        ns=np.array([[1,0,u],[-1,0,u],[0,1,u*9/16],[0,-1,u*9/16]])
        D=F[:,1:,1:].transpose(0,2,1)@ns.T
        scale=(1+.1*np.sin(t*6*np.pi/t[-1]))[:,None] if pulse else 1
        val=scale*(R*np.linalg.norm(D[:,:2],axis=1)+a*np.linalg.norm(D,axis=1))
        z=np.stack([centers[1]+ax*(np.cos(2*xs)-1)-center,xs*0,az*(np.cos(3*xs)-1)-dz],axis=1)
        fixed=ns@np.array([centers[0]-center,0,-dz])+A*(R*np.linalg.norm(ns[:,:2],axis=1)+a*np.linalg.norm(ns,axis=1))
        return max(fixed.max(),(z@ns.T+val).max())
    fov=max(45.,float(np.ceil(np.arctan(1.017*brentq(violation,.1,2.))*360/np.pi*10)/10))
    print('FOV',fov)
    return dict(params=dict(R=R,a=a,h=2*a/np.pi),settings=dict(fov=fov,timeScale=1,scale=1,lightSpeed=1,rayMode=0,rayMix=0,exposure=1.5,step=.1,budget=512,colorShift=False,doppler=False,debug=0),
                mouths=mouths,objects=[ground],camera=dict(mode='static',state=dict(chart=0,q=[(A-1)*(-R-a),0,dz]),forward=[0,0,-1],up=[0,1,0],coordinateTime=0,properTime=0))
for k,m in [('equal',scene(1,False)),('fixed',scene(.5,False)),('wave',scene(.5,True))]:
    (OUT/(k+'.json')).write_text(json.dumps(m,ensure_ascii=False,separators=(',',':')),'utf-8')
