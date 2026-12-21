"""Normal resolution probe with the actual paired material operator.

Symmetric collision, flat spacetime, frozen s-normal surface coefficients,
unit positive phase weight. This is a diagnostic of the startup transient,
not a boundary condition or a replacement for the 3D solution. Set the
label spacing to one. Time is then the number of incident label spacings.
"""
import math
import numpy as np
if __package__:
    from .impact_mesh import Mesh,normal_grid
    from . import impact_material as mat
else:
    from impact_mesh import Mesh,normal_grid
    import impact_material as mat


def normal(v=.8,scheme='sbp',targets=(.4,.8,1.2,2.,4.,6.,8.,12.,16.,24.,32.),cfl=.16):
    if not (0.<v<1. and 0.<cfl<1. and len(targets) and np.all(np.diff((0.,*targets))>0.)):
        raise ValueError('invalid incidence or sampling clocks')
    gamma=1./math.sqrt((1.-v)*(1.+v))
    n=24+math.ceil(2.*gamma*(1.+v)*targets[-1])
    _,D=normal_grid(Mesh(depth=1.,layers=n,normal_scheme=scheme))
    g=np.diag([-1.,1.,1.,1.])
    w=np.full(n,6.)
    z=np.zeros((n,3))
    p=z.copy()
    A=np.zeros((n,3,3))
    A[:,0,0]=A[:,1,1]=6.
    initial=-12.*gamma*v
    def rhs(Y):
        q,P=Y
        if np.min(q)<=0.:raise ArithmeticError('label inversion')
        A[:,2,2]=6./q
        p[:,2]=P
        u=mat.invert(g,p,A,z,w)[:,2]
        pressure=3.*((1.-u)*(1.+u)/(q*q)-1.)
        if pressure[0]<-1.e-11:raise ArithmeticError('point unloaded, symmetry wall no longer applies')
        return np.stack((D@u,D.T@pressure)),pressure[0],min(q/(1.+abs(u)))
    Y=np.array([np.full(n,1./gamma),np.full(n,initial)])
    t=J=0.
    data=[]
    for end in targets:
        while t<end:
            k1,f1,lim=rhs(Y)
            h=min(end-t,cfl*lim)
            k2,f2,_=rhs(Y+.5*h*k1)
            k3,f3,_=rhs(Y+.75*h*k2)
            Y+=h/9.*(2.*k1+3.*k2+4.*k3)
            J+=h/9.*(2.*f1+3.*f2+4.*f3)
            t=end if h==end-t else t+h
        data.append(dict(duration_over_depth=end,mean_pressure=float(J/end),
                         impulse_error=float((Y[1]-initial).sum()-J),
                         far_momentum_change=float(Y[1,-1]-initial)))
    return data


if __name__=='__main__':
    import json
    print(json.dumps({str(v):{s:normal(v,s) for s in ('endpoint','sbp')} for v in (.5,.8)},
                     allow_nan=False,indent=1))
