"""Independent spacelike-margin survey for the default simultaneous clock."""
from argparse import ArgumentParser
from pathlib import Path
import json
import numpy as np
if __package__:
    from . import impact_bridge_slicing as clock
else:
    import impact_bridge_slicing as clock


def _section(r,x,y):
    """Fold both sign symmetries. Azimuth is optimized separately."""
    z=np.stack((x,y,np.zeros_like(x)),axis=-1)
    q,p,u,valid=r.meridian(z)
    g=np.stack((np.ones_like(x),(np.pi/2.-np.cos(x/r.h))**-2),axis=-1)
    du,dp=q[...,1:3],p[...,1:3]
    def dot(a,b):return np.sum(a*g*b,axis=-1)
    return p[...,0],u[...,0],dot(du,du),dot(dp,dp),dot(du,dp)


def exterior_bound(t):
    """Affine lab metric with the two axial and lateral interpolants.

    Write L(X) for the lateral weight and Y for physical lab Y. In the
    inverse map u=gamma*(sign(w)*Z + v*T - d/2), so
    s=(T-T0)/gamma + v*f(u)*L(X) - H(Y). Hence
    -g^ss=1-H'²-v²*((1-f'L)²+(f L')²). The axial f rises from zero to
    2F0 with slope in [0,1] and falls on the outer septic. Bound the
    height and derivative of each septic on the *same* subinterval.
    Their separate global maxima are not attained at the same point.

    In the common support of the two inner ramps, let a,b in [0,1]
    denote their laterally weighted axial slopes and k=(gamma v)^2.
    Then D=1-4 k²ab is the determinant and
        D²(s_T²-s_Z²)=gamma^-2+v²(a+b)(2-a-b)+4kab.
    Only one lateral taper can vary here. Its height is at most F0,
    and |D s_X| <= v F0 max|L'| (1+2k). Finally s_Y=-H'.
    """
    if __package__:from . import impact_bridge_exterior_map as mapping
    else:import impact_bridge_exterior_map as mapping
    r=clock.bridge.Rim(slicing=t)
    lo,hi=mapping.lateral(r)
    p=r.pair
    if not mapping.overlap(r):
        return t.outer_margin-(p.v*2.*t.atlas.F0*35./(16.*(hi-lo)))**2
    # For z>=1/2 both 1-step(z) and step'(z) decrease. On [0,1/2]
    # their maxima on each closed interval are at left and right
    # endpoints respectively. These are bounds, not point samples.
    z=np.linspace(0.,.5,9)
    left,right=z[:-1],z[1:]
    L=1.-left**4*(35.-left*(84.-left*(70.-20.*left)))
    A=2.*t.atlas.F0*140.*(right*(1.-right))**3
    penalty=(1.+np.outer(A,L)/r.span)**2+(np.outer(L,A)/(hi-lo))**2
    single=1.-t.slope**2-p.v**2*float(penalty.max())
    k=(p.gamma*p.v)**2
    if not 2.*k<1.:raise ValueError('no orientation guarantee on the double shoulder')
    dual=p.gamma**-2-(p.v*t.atlas.F0*35./(16.*(hi-lo))*(1.+2.*k))**2
    if dual<0.:dual/=(1.-4.*k*k)**2
    return min(single,dual-t.slope**2)


def survey(slicing=None,n=401):
    t=clock.Slicing() if slicing is None else slicing
    r=clock.bridge.Rim(slicing=t)
    a=t.atlas
    v=r.pair.v
    X=np.linspace(0.,r.pair.a,n)
    x,y=np.meshgrid(X,X)
    rho,u,Q,R,D=_section(r,x,y)
    # In the curved material Y=rho sin(phi). There |grad Y|² is
    # 1-(1-|grad rho|²) sin²(phi). The opposite meridian flips only
    # the mixed term. Take the worse orientation point by point.
    def worst(Q,R,D,rho,Y):
        z=Y/rho
        p=abs(t.profile(Y)[1])
        return v**2*Q+p**2*(1.-(1.-R)*z*z)+2.*v*p*z*abs(D)
    if R.max()>1.+2.e-13:raise ArithmeticError('radial gradient bound')
    # Analytical lower bound over all azimuths per sampled meridian.
    bound=1.-v**2*Q-t.slope**2-2.*v*t.slope*abs(D)*(t.outer/rho)
    zones={}
    for label,mask in [('core',u<=a.core),('transition',(u>a.core)&(u<a.shoulder)),
                        ('shoulder',u>=a.shoulder)]:
        zones[label]=dict(points=int(mask.sum()),q_norm=float(Q[mask].max()**.5),
                          lower_at_sampled_sections=float(bound[mask].min()))
    peak=-np.inf
    for Y in np.linspace(t.inner,t.outer,65):
        val=worst(Q,R,D,rho,Y)
        k=np.unravel_index(val.argmax(),val.shape)
        if val[k]>peak:peak=val[k];point=np.array([x[k],y[k],Y])
    delta=np.array([X[1],X[1],(t.outer-t.inner)/64.])
    for _ in range(4):
        axes=[z+d*np.linspace(-1.,1.,21) for z,d in zip(point,delta)]
        x,y,Y=np.meshgrid(*axes,indexing='ij')
        rho,u,Q,R,D=_section(r,x,y)
        val=worst(Q,R,D,rho,Y)
        k=np.unravel_index(val.argmax(),val.shape)
        peak=val[k]
        point=np.array([x[k],y[k],Y[k]])
        delta*=.1
    xyz=np.array([x[k],y[k]*np.sign(D[k]),r.pair.R*np.arcsin(Y[k]/rho[k])])
    direct=float(r.reference(xyz)[3])
    if abs(direct-(1.-peak))>1.e-13:raise ArithmeticError('inverse-metric verification')
    outer=np.array([r.pair.a+.5*r.span,r.pair.a,.0])
    outer[2]=r.pair.R*np.arcsin(.5*(t.inner+t.outer)/r.pair.R)
    flat=float(r.reference(outer)[3])
    if abs(flat-t.outer_margin)>2.e-13:raise ArithmeticError('flat-region margin')
    return dict(old_exterior_contact=t.s_ext,inner=t.inner,outer=t.outer,
                peak_transverse_slope=t.slope,meridian_shape=[n,n],zones=zones,
                curved_min_sampled=direct,worst_xyz=xyz.tolist(),worst_abs_Y=float(Y[k]),
                worst_abs_xi=float(abs(u[k])),inner_flat_min=t.inner_margin,outer_flat_min=flat,
                exterior_margin_bound=exterior_bound(t))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    s=json.dumps(survey(),indent=2,allow_nan=False)
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(s+'\n')
    print(s)
