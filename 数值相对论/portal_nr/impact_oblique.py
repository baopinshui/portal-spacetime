"""Fixed orthonormal projection for the joined throat face and side wall.

The variational trace uses (x',y') as its two internal coordinates and
z' as the stationary one. Spatial tensors, physical velocities and impulse
paths outside that solve remain in the original Cartesian chart. No
rotation is applied to material indices or the Lagrangian label measure.
"""
from copy import copy
from weakref import WeakKeyDictionary
import numpy as np
if __package__:
    from . import impact_trace as trace
else:
    import impact_trace as trace


def _tilted(m):
    return getattr(m.mesh,'wall',0)>0


def rotation(m):
    """Component map x'=R x, with x'=cos(angle) x+sin(angle) z."""
    if not _tilted(m):
        return np.eye(3)
    angle=m.mesh.angle
    a,b=np.cos(angle),np.sin(angle)
    return np.array([[a,0.,b],[0.,1.,0.],[-b,0.,a]])


def vector(m,dpi):
    """Lift an internal covector into physical Cartesian components."""
    if m.mesh.normal_inertia:return dpi
    return dpi@rotation(m)[:2]


def split(m,P,pi):
    """Two physical momenta per reference volume on the first layer."""
    if m.mesh.normal_inertia:return P+3.*pi,P-pi
    if not _tilted(m):
        return trace._split(P,pi,trace.jump_scale(m))
    part=vector(m,pi)
    if trace.jump_scale(m)==1.-trace._B:
        return P+((1.-trace._B)/trace._B)*part,P-part
    return P+part/trace._B,P-part/(1.-trace._B)


def seed(m,face,D):
    if m.mesh.normal_inertia:
        return face-D[...,0,:],np.zeros_like(face)
    if not _tilted(m):
        return trace.seed(face,D)
    R=rotation(m)
    return trace.seed(face@R.T,D[...,:1,:]@R.T)


def _layer(m,g,Q,P,R):
    """Only the first prism needs the oblique coordinate transformation."""
    aux=copy(m)
    aux.w=m.w[...,:1]
    aux.c=m.c[...,:1,:]
    aux.vround=m.vround[...,:1,:]@R.T
    L=np.eye(4)
    L[1:,1:]=R
    return (aux,L@g[...,:1,:,:]@L.T,R@Q[...,:1,:,:],P[...,:1,:]@R.T),L


_references=WeakKeyDictionary()


def _force0(m,R):
    """Use exactly the live stationary arithmetic for the rotated rest force."""
    # The material's reference arrays are immutable over one Volume's life.
    # Domain enlargement constructs a new Volume with its own quadrature.
    try:
        previous=_references.get(m)
    except TypeError:
        previous=None
    if previous is not None and previous[0]==m.mesh.angle:
        return previous[1]
    (_,G,Q,P),_=_layer(m,m.g0,m.q0,m.p0,R)
    n=m.w[...,0].size
    force=np.empty_like(m.f0)
    for j,sign in enumerate((1.,-1.)):
        f,_=trace._normal(G.reshape(-1,4,4),Q.reshape(-1,3,3),P[j].reshape(-1,3),
            np.zeros((n,2)),m.w[...,0].ravel(),m.c[...,0,:].reshape(-1,3),
            np.full(n,sign),m.face_r.reshape(-1,3))
        force[j]=f.reshape(force[j].shape)
    try:
        _references[m]=(m.mesh.angle,force)
    except TypeError:
        pass
    return force


def surface(m,t,g,Q,P,guess,D,slip,pi):
    if m.mesh.normal_inertia:
        # A dynamical face has no stationary traction equation. Impulses
        # are inserted at swept intersections by the time integrator.
        face=D[...,0,:]+slip
        rows=(np.empty((0,4),int),np.empty((0,4)),np.empty((0,3)),np.empty(0))
        return face,[dict(active=0,gap=0.,reaction=rows,update=0.,dual_error=0.,
                          zforce=0.,iterations=0,relative_force=0.) for _ in range(2)]
    if not _tilted(m):
        return trace.surface(m,t,g,Q,P,guess,D,slip,pi)
    R=rotation(m)
    args,_=_layer(m,g,Q,P,R)
    aux=args[0]
    aux.xface=m.xface@R.T
    aux.v0=m.v0[...,:1,:]@R.T
    aux.f0=_force0(m,R)
    # face_r is a label-space covector. Only the first index of Q
    # rotates, so R(Q + y r^T) = R Q + (R y) r^T.
    y,checks=trace.surface(aux,t,*args[1:],guess@R.T,D[...,:1,:]@R.T,slip,pi)
    for check in checks:
        ids,arms,normal,pressure=check['reaction']
        n=normal@R
        check['reaction']=ids,arms,n,pressure
        check['zforce']=float(n[:,2]@pressure)
    return y@R,checks


def tail(state):
    """Mixed trace coordinates, momentum, then optional thermal fields."""
    return state[6:] if len(state)==10 else state[-2:]


def _constitutive(m,g,Q,P,pi,checks,heat=None,face_heat=None):
    if m.mesh.normal_inertia:
        if __package__:from . import impact_elastic_trace as elastic
        else:import impact_elastic_trace as elastic
        v,a,H,jump=elastic.constitutive(m,g,Q,P,pi,heat,face_heat)
        if checks is None:return v,a,H,.75*jump
        # Partial derivative of the Hamiltonian with respect to slip
        # at fixed centroid. Use the identical reference contraction
        # for a strictly stationary incoming state.
        def pull(state):
            return -((state.dQ[...,0,:,:]@m.hat[...,0,:,:].swapaxes(-1,-2))*
                     m.vol[...,0,None,None])[...,2]/m.widths[0]
        dpi=(pull(a)-pull(m.ref))/m.vol[...,0,None]
        for j,d in enumerate(checks):d.update(jump=jump[j],dpi=dpi[j])
        return v,a,H,.75*jump,dpi
    fun=trace.constitutive if checks is None else trace.matter
    tail=() if checks is None else (checks,)
    if not _tilted(m) or not pi.any():
        # At pi=0 the two branches agree exactly and the slip rate vanishes.
        return fun(m,g,Q,P,pi,*tail)
    # Outside the first layer the original material action is unchanged.
    # Cold nodes with zero relative momentum retain the exact original
    # arithmetic even in a partially loaded prism.
    v,a,H,_=trace.constitutive(m,g,Q,P,np.zeros_like(pi))
    R=rotation(m)
    args,L=_layer(m,g,Q,P,R)
    vr,ar,Hr,ds,*dpi=fun(*args,pi,*tail)
    active=(pi!=0.).any(axis=-1)
    v[...,0,:][active]=vr[...,0,:][active]@R
    a.L[...,0][active]=ar.L[...,0][active]
    a.p[...,0,:][active]=ar.p[...,0,:][active]@R
    a.dQ[...,0,:,:][active]=R.T@ar.dQ[...,0,:,:][active]
    a.dg[...,0,:,:][active]=L.T@ar.dg[...,0,:,:][active]@L
    H[...,0][active]=Hr[...,0][active]
    for check in tail[0] if tail else ():
        check['jump']=check['jump']@R
    return (v,a,H,ds,*dpi)


def matter(m,g,Q,P,pi,checks,*thermal):
    """Return physical centroid data, then the two internal canonical rates."""
    return _constitutive(m,g,Q,P,pi,checks,*thermal)


def constitutive(m,g,Q,P,pi,*thermal):
    return _constitutive(m,g,Q,P,pi,None,*thermal)


def return_flux(collision,t,face,xyz,g,pi,checks,stats=None):
    m=collision.material
    if getattr(m.mesh,'normal_inertia',False):
        basis=np.eye(3)
    else:
        basis=rotation(m)[:2].T if _tilted(m) else None
    return trace.return_flux(collision,t,face,xyz,g,pi,checks,stats,basis=basis)
