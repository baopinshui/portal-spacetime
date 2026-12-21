"""C_a = g_ab g^cd (Gamma^b_cd - GammaBar^b_cd) + F_a.

F_a = mu [delta_a0 (alpha^2 - alpha^-2)/4 - (g_0a + delta_a0 alpha^2)/(2 alpha)].
The second term is purely spatial in the normal frame. The first gives
(partial_tau - beta^i partial_i) log alpha = -alpha K - mu sinh(2 log alpha)/2
on C=0. This algebraic driver leaves the wave principal symbol intact.
"""
import math
import numpy as np


def configure(q, old, driver):
    inherited=(old or {}).get('slicing')
    if inherited is None and driver is None:return
    if not q.info.get('smart_time') or (old or {}).get('restart_phase')=='dense midpoint':
        raise ValueError('lapse damping requires a synchronized adaptive clock')
    if inherited is not None:
        if inherited['law']!='symmetric-lapse-shift-v1':raise ValueError('unknown slicing law')
        if driver is not None and tuple(driver)!=(inherited['rate'],inherited['rise']):
            raise ValueError('cannot change active lapse driver across a restart')
        q.info['slicing']=dict(inherited)
    else:
        rate,rise=driver
        if not (0.<rate<math.inf and 0.<rise<math.inf):
            raise ValueError('expected positive finite lapse rate and rise time')
        q.info['slicing']=dict(law='symmetric-lapse-shift-v1',rate=rate,rise=rise,
                               start=q.info['clock']['tau'])
    if q.info.get('atlas',{}).get('cut',4.)<3.5:
        raise ValueError('gauge source must vanish before the Cartesian interface')


def strengths(info,tau=None):
    """Return the temporal factor and its exact tau derivative."""
    spec=info.get('slicing')
    if not spec:return 0.,0.
    if tau is None:tau=info['times'][-1]
    r=spec['rate']
    u=(tau-spec['start'])/spec['rise']
    if u<=0.:return 0.,0.
    if u>=1.:return r,0.
    return r*u**3*(10.+u*(-15.+6.*u)),30.*r*(u*(1.-u))**2/spec['rise']


def profile(x,y):
    """Separable C2 cutoff, identically zero outside the collar core."""
    def taper(a):
        u=(np.abs(a)-1.8)/.7
        v=np.where((u>0.)&(u<1.),u,0.)
        return (np.where(u>=1.,0.,1.-v**3*(10.+v*(-15.+6.*v))),
                -np.sign(a)*30.*(v*(1.-v))**2/.7)
    a,da=taper(np.asarray(x))
    b,db=taper(np.asarray(y))
    return a*b,da*b,a*db


def table(x,y):
    return dict(zip(('gwin','gwinx','gwiny'),profile(x[:,None],y[None,:])))


def weights(info,x,y):
    return strengths(info)[0]*profile(x,y)[0]


def material_clocks(s):
    """Proper-time rates of both phases at fixed Lagrangian labels.

    Use the original central label and a free-face label near the old
    slicing event. After ALE, interpolate rates in label space at fixed
    azimuth. This diagnostic does not enter the RHS or step selection.
    """
    q=s.mesh
    axes=tuple(map(np.asarray,q.info.get('ale_axes',(q.rx,q.ry))))
    k=round(21*q.c.nz/32)%q.c.nz
    def linear(a,x):
        i=min(len(a)-2,max(0,int(np.searchsorted(a,x))-1))
        t=(x-a[i])/(a[i+1]-a[i])
        return [(j,w) for j,w in ((i,1.-t),(i+1,t)) if w]
    rates={}
    for name,x,y in (('center',0.,0.),('face',np.pi/64,-np.pi/2)):
        stencil=[(i,j,r*t) for i,r in linear(axes[0],x) for j,t in linear(axes[1],y)]
        rates[name]=[sum(float(w)*math.sqrt(float(s.buf[42,phase,i,j,k].get()))
                         for i,j,w in stencil) for phase in (0,1)]
    return rates
