"""Past null cones of two facing zero-thickness apertures in a Born-rigid exterior.
The acceleration step at T=0 preserves each emitter's four-velocity.
T is the proper time of the bottom mouth. Units: m and s.
"""
import math
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
C,G,H,R,Z=5.,1.,8.,2.,4.
rho0=C*C/G
a0=C/G
B=1+H/rho0
rhoCam=rho0+Z
Tstar=a0*math.log(B)/(B-1.)
T_h=Tstar+a0*math.log((rho0+H)/rhoCam)
FPS=60
frames=math.ceil((min(15.,T_h)+5)*FPS)
def axis(T,up=True):
    if T<=0:return 0,1.
    if up and T>=T_h:return math.inf,math.inf
    logB=math.log(B)
    scale=B if up else 1/B
    u=T/a0
    span=abs(math.log(((rho0+H) if up else rho0)/rhoCam))
    logd=0.;count=0
    while u>=span:
        u=(u-span)*scale
        count+=1
        logd+=span if up else -span
        span=logB
    logd+=u if up else -u
    return count,math.exp(logd)

def trace(t,tan,up):
    """The azimuth is conserved up to pi flips. All transverse steps are outward
    in the developed chart. For t<0 the remaining inertial crossings are summed
    as one exact arithmetic progression, with no recursion limit.
    """
    if up and t>=T_h:raise ValueError('axial past null ray has no pre-switch origin')
    assert np.all(tan>0)
    out=np.zeros((len(tan),8),np.float64)
    order=np.arange(len(tan))
    sin=tan/np.hypot(1,tan)
    sign=1 if up else -1
    r=np.zeros_like(sin)
    D=np.ones_like(sin)
    t=np.full_like(sin,t)
    rho=rhoCam
    target=rho0+(H if up else 0.)
    other=rho0+(0. if up else H)
    factor=target/other
    n=0
    while order.size:
        mu=sign*np.sqrt((1-sin)*(1+sin))
        # Hyperbola intersection in the instantaneous local Minkowski frame.
        # sin' follows from tangential momentum and the conserved lapse energy.
        ratio=target/rho
        h1=sin*ratio
        assert h1.max()<1, 'ray outside aperture cone'
        v1=sign*np.sqrt((1-h1)*(1+h1))
        length=(target-rho)*(target+rho)/(rho*(mu+v1))
        lookback=np.arcsinh(length/target)
        u=t/a0
        past=u-lookback<0.
        # Continue on the resting worldtube for events before the transition.
        if np.any(past):
            pu=np.maximum(0.,u[past])
            ch=np.cosh(pu);sh=np.sinh(pu)
            pz=mu[past]*ch-sh
            inv=ch-mu[past]*sh
            L=(target-rho*ch)/pz
            assert np.all(L>0)
            r[past]+=L*sin[past]
            D[past]/=inv
            t[past]=np.minimum(t[past],0.)+(rho*sh-L*inv)/C
            h1[past]=sin[past]/inv
            v1[past]=pz/inv
        acc=~past
        r[acc]+=length[acc]*sin[acc]
        D[acc]*=ratio
        t[acc]=a0*(u[acc]-lookback[acc])
        hit=(r<R)&acc
        done=~hit
        if np.any(done):
            rf=r[done];tf=t[done];sf=h1[done];mf=v1[done];df=D[done]
            # Count the additional traversals in the unaccelerated region.
            k=np.ceil(np.maximum(R-rf,0)*np.abs(mf)/(sf*H)).astype(np.int64)
            rf+=k*sf*H/np.abs(mf)
            tf-=k*H/(C*np.abs(mf))
            turns=k+n
            proper=tf*(np.where(tf>0,target/rho0,1.))
            # Transform the escaping light into the inertial sky frame.
            eta=np.maximum(tf,0)/a0
            ch=np.cosh(eta);sh=np.sinh(eta)
            inv=ch-mf*sh
            skyz=(mf*ch-sh)/inv
            skyh=sf/inv
            skyD=df/inv
            # If it looks below the inertial horizon it meets the initial plane instead.
            far=np.zeros_like(eta)
            if up:
                below=skyz<0
                far[below]=rf[below]-(target*ch[below]-rho0)*skyh[below]/skyz[below]
                assert np.all((target/inv[below])>=target-1e-9)
            out[order[done]]=np.stack([rf,proper,df,1.-2.*(turns%2),skyz,skyD,far,turns],axis=1)
        if not hit.any():break
        order=order[hit]
        r=r[hit];t=t[hit]*factor;D=D[hit];sin=h1[hit];rho=other;n+=1
    assert np.isfinite(out).all() and (out[:,0]>=R-1.e-10).all()
    return out

if __name__=='__main__':
    print('threshold',Tstar,T_h,'n',frames,'last',(frames-1)/FPS-5)
    for t in [-5,0,.6,1,1.5,2.5,3.5,4,4.5,4.9,4.95,4.9833333,T_h]:
        print(t,axis(t,True),axis(t,False))
    slopes=np.arange(.0625,804,.125)/676
    for j in range(frames):
        for up in (True,False):
            q=trace(j/FPS-5,slopes,up)
            if j in (0,355,510,599):print(j,up, q[:,2].min(),q[:,2].max(),q[:,5].min(),q[:,5].max(),q[:,7].max())

