"""h in metres and u=ct in metres. The t scale is 5 times the u scale."""
import numpy as np
from math import sqrt
C=5.
u0,end=.51,10.
bMax=.8
ramp=3.12
start=1.19
offset=1.00
spacing=2.00
def smooth(x):
    x=np.clip(x,0,1)
    return x**3*(10-15*x+6*x*x)

def blend(a,b,t):
    return smooth((t-a)/(b-a))

def integral(x):
    y=np.clip(x,0,1)
    return y**4*(2.5-3*y+y*y)+np.maximum(0,x-1)

def motion(u):
    a=(u-start)/ramp
    b=(u-(end-start-ramp))/ramp
    return (offset+ramp*bMax*(integral(a)-integral(b)),bMax*(smooth(a)-smooth(b)))

# Longitudinally translated copies have equal proper acceleration as a function of their own elapsed proper time.
U=np.linspace(u0,end,49153)
H,V=motion(U)
G=1/np.sqrt(1-V*V)
X=G*(H-V*U)
Y=G*(U-V*H)
assert np.all(np.diff(Y)>0)
# The playback clock only parametrizes the highlighted event. Reserve more frames when the axes swing.
s=np.hypot(np.diff(X),np.diff(Y))
ds=np.diff(U)*.72+s*.49+np.abs(np.diff(V))*2.75
S=np.r_[0,np.cumsum(ds)]/sum(ds)

def progress(t0,t1,t,fade):
    t=min(max(t-t0,0.),t1-t0)
    z=t1-t0
    if t<fade:d=fade*integral(t/fade)
    elif t>z-fade:d=z-fade-fade*integral((z-t)/fade)
    else:d=t-.5*fade
    return d/(z-fade)

def events(f):
    frac=progress(563,816,f,21)
    u=np.interp(frac,S,U);h,b=motion(u)
    g=1/sqrt(1-b*b)
    x,y=g*(h-b*u),g*(u-b*h)
    # The right-hand endpoint lies on t'=const. u_B-beta*h_B(u_B) is strictly increasing.
    ub=np.interp(y/g,U-b*(H+spacing),U)
    hb=motion(ub)[0]+spacing
    xb,yb=g*(hb-b*ub),g*(ub-b*hb)
    assert abs(y-yb)<2e-8 and ub<=end and ub>=u-1e-10
    return u,b,g,x,y,xb,ub,yb

def paths(f):
    if f<556:
        # Start the pair together and settle into the complete pair before the change of frame.
        tau=progress(244,508,f,32)
        uEnd=u0+tau*(end-u0)
        b,g=0.,1.
    else:
        uEnd=end
        u,b,g,*_=events(f)
    us=np.r_[U[::128][U[::128]<uEnd],uEnd]
    h=motion(us)[0]
    return [np.array([g*(h+d-b*us),g*(us-b*(h+d))]).T for d in (0,spacing)]
if __name__=='__main__':
    e=np.array([events(f) for f in range(556,833)])
    dx=e[:,5]-e[:,3]
    print('maximum same-t-prime residual in m',np.max(np.abs(e[:,4]-e[:,7])))
    print('Delta h, start / maximum / end in metres',dx[0],dx.max(),dx[-1], 'at frame',556+np.argmax(dx))
    print('beta peak',max(e[:,1]),'min upward step',min(np.diff(e[:,4])))
    for f in [556,580,610,640,660,690,710,730,750,770,790,815]:
        u,b,g,x,y,xb,ub,yb=events(f)
        print(f, 'u,beta,x,y,Delta h',np.round([u,b,x,y,xb-x],3))
