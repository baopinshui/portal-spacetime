"""Time-independent contact charts on the synchronized portal slice.

All input points are *current* numerical coordinates of material on the
collar, not prescribed trajectories of the mouths. The atlas is evaluated
at the one common handoff s0. Spatial Jacobians therefore map coordinate
velocities without adding an incident speed or a change of time units.
"""
import numpy as np
if __package__:
    from . import impact_bridge as bridge,impact_bridge_exterior_inset as inset
else:
    import impact_bridge as bridge,impact_bridge_exterior_inset as inset


def material(v,p,J,*,inverse=False):
    """Absolute velocities and covariant momenta per material label."""
    if inverse:J=np.linalg.inv(J)
    return (J@v[...,None])[...,0],np.linalg.solve(J.swapaxes(-1,-2),p[...,None])[...,0]


def _periodic(z,period):
    # Reduce before taking sines, preserving the exact axial and 60-degree
    # intersections of a periodic lattice with the two equal circles.
    n=np.rint(z*(12./period))
    j=n.astype(np.int64)%12
    a=np.sqrt(.75)
    table=np.array([0.,.5,a,1.,a,.5,0.,-.5,-a,-1.,-a,-.5])
    b=(z-n*(period/12.))*(2.*np.pi/period)
    u,v=np.cos(b),np.sin(b)
    c,s=table[(j+3)%12],table[j]
    return c*u-s*v,s*u+c*v


def _meridian(r,X):
    """Return rho and signed height, with spatial derivatives in metres.

    The lab chart deliberately omits the curved material core. At the
    outer face x=+/-a the omitted sector has regular polar coordinates
    with xi=x sin(theta). Continue this chart a short distance inward
    and join to the certified height inside its clock plateau. Both
    descriptions and their Jacobians agree on all four cold faces.
    The extension is only a contact coordinate, never a vacuum metric.
    """
    _,rho,xi,valid=r.meridian(X)
    rho=rho[:,:3]
    xi=xi[:,:3].copy()
    j=np.flatnonzero(~valid)
    if not len(j):return rho,xi
    h=r.h
    q=X[j]/h
    theta=q[:,1]
    z=np.column_stack((X[j,0]*np.sin(theta),np.sin(theta),q[:,0]*np.cos(theta)))
    ok=np.zeros(len(j),bool)
    u=np.zeros((len(j),6))
    c=.5*r.atlas.core
    bridge._heights(q,c/h,ok,u)
    if ok.any():
        height=u[ok,:3]*np.sign(q[ok,0]*q[ok,1])[:,None]
        height[:,0]*=h
        w,dw,_=bridge._outer_blend(abs(height[:,0]),c,c)
        d=height-z[ok]
        z[ok]+=w[:,None]*d
        z[ok,1:]+=(dw*np.sign(height[:,0])*d[:,0])[:,None]*height[:,1:]
    xi[j]=z
    return rho,xi


class Surface:
    """Contact atlas for the four sides and periodic edges of the solid.

    images returns a dictionary of (xyz,J,valid), J=d(image)/d(collar).
    Use only primitives whose vertices are valid in the same image.
    The two local cut charts are separate. 'outer' is the common
    exterior. 'central' continues the opposite inner mouth through its
    cut. On crossing it the old exterior point is no longer admissible.
    """
    def __init__(self,frame):
        self.grid=g=frame.grid
        self.rim=g.rim
        self.s0=frame.s0
        self.period=g.dx*g.nz

    def images(self,x):
        x=np.asarray(x,dtype=float)
        if x.ndim!=2 or x.shape[1]!=3 or not np.isfinite(x).all():
            raise ValueError('need numerical collar points (N,3)')
        r=self.rim
        p=r.pair
        X=x@self.grid.basis[1:,1:]
        rho,xi=_meridian(r,X)
        c,s=_periodic(x[:,2],self.period)
        P=np.column_stack((rho[:,0]*c,rho[:,0]*s,xi[:,0]))
        J=np.zeros((len(x),3,3))
        J[:,0,:2]=c[:,None]*rho[:,1:]
        J[:,1,:2]=s[:,None]*rho[:,1:]
        J[:,2,:2]=xi[:,1:]
        J[:,0,2]=-P[:,1]*(2.*np.pi/self.period)
        J[:,1,2]=P[:,0]*(2.*np.pi/self.period)
        orient=rho[:,1]*xi[:,2]-rho[:,2]*xi[:,1]
        good=(orient>0.)&(rho[:,0]>0.)

        side=np.where(x[:,0]<0.,-1.,1.)
        k=p.gamma**2*p.v
        b=2.*k*p.v
        y=P[:,1]
        if r.slicing is None:
            offset=np.zeros(len(y))
            wy=np.zeros(len(y))
        else:
            offset,slope,_=r.slicing.profile(y)
            wy=-k*slope
        t=self.s0+offset
        # These identities avoid subtracting absolute lab times of order
        # d/v to recover the tiny gap at simultaneous first contact.
        W=.5*(p.a-b*r.atlas.F0)-k*t
        if r.slicing is not None:
            W=np.where(abs(y)>=r.slicing.outer,p.a-k*self.s0,W)
        dW=wy[:,None]*J[:,1]
        U=side*P[:,2]
        A=-2.*W-U
        V,_,slope,_=inset.solve(r,A)
        plateau=abs(V)<=r.atlas.core
        V[plateau]=(2.*k*t[plateau]-(U[plateau]+p.a))/(1.+b)
        dV=-(2.*dW+side[:,None]*J[:,2])/(1.+b*slope)[:,None]
        C=P.copy()
        C[:,0]+=side*p.b
        C[:,2]=-side*V
        B=J.copy()
        B[:,2]=-side[:,None]*dV
        # Keep a true overlap into the affine part of the opposite
        # chart. A face straddling the end of a clock shoulder must have
        # one valid representation of *all* its vertices.
        radial=(rho[:,0]-p.R)*(rho[:,0]+p.R)+p.b*(p.b+2.*side*P[:,0])
        lifted=(U<0.)&(abs(x[:,0])>.5*self.grid.dx)&(radial<0.)
        if not inset.mp.overlap(r):lifted&=U<=-r.atlas.shoulder
        opposite=lifted&(A>-r.atlas.shoulder)

        E=P.copy()
        E[:,0]+=side*.5*p.b
        E[:,2]+=side*W
        K=J.copy()
        K[:,2]+=side[:,None]*dW
        E[opposite,2]=-side[opposite]*(W[opposite]+V[opposite])
        K[opposite,2]=-side[opposite,None]*(dW[opposite]+dV[opposite])
        # Do not join across the mouth by a straight chord between its
        # two remote lab images. Use the corresponding cut chart there.
        exterior=good&(abs(x[:,0])>.5*self.grid.dx)&~(opposite&(V>=0.))
        inner=good&(x[:,1]<-.5*p.a)&(U>=-2.*W)
        outward=good&(x[:,1]>.5*p.a)
        return {'outer':(E,K,exterior),'central':(C,B,good&lifted),
                'inner':(P,J,inner),'outward':(P,J,outward)}

    def inverse(self,chart,x,y):
        """Local inverse near predicted x, preserving its azimuthal lift.

        Three fixed analytic-Jacobian corrections invert a small contact
        displacement. This changes no time step or trajectory integration.
        """
        a=np.array(x,dtype=float,copy=True)
        y=np.asarray(y,dtype=float)
        if y.shape!=a.shape or not np.isfinite(y).all():raise ValueError('invalid surface target')
        for _ in range(3):
            p,J,valid=self.images(a)[chart]
            if not valid.all():raise ValueError('surface inverse outside selected contact chart')
            a+=np.linalg.solve(J,(y-p)[...,None])[...,0]
        p,_,valid=self.images(a)[chart]
        if not valid.all() or np.max(abs(p-y),initial=0.)>2.e-12*self.rim.pair.R:
            raise ValueError('contact target left the local surface chart')
        return a
