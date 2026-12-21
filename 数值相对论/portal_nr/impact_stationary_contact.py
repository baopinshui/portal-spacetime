"""Ballistic contact and wave heating in an instantaneous material chart.

State is (X,P,A,pi,heat,face_heat).  X and P are absolute centroids and
canonical momentum densities, A is the absolute position of the exposed
quadrature, and pi is its relative momentum.  Geometry (g,Q) and centroid
velocity come from the caller on the current slice.  Neither operation
uses a background trajectory, a time origin or a field interpolation box.
"""
import numpy as np
if __package__:
    from . import impact_material as mat,impact_oblique as ob
    from . import impact_elastic_trace as trace,impact_heat_wave as waves
else:
    import impact_material as mat,impact_oblique as ob
    import impact_elastic_trace as trace,impact_heat_wave as waves


def _geometry(m,state,g,Q):
    X,P,A,pi,heat,face_heat=state
    shape=m.mesh.shape
    if (X.shape!=shape+(3,) or P.shape!=X.shape or A.shape!=shape[:-1]+(3,)
            or pi.shape!=A.shape or heat.shape!=shape or face_heat.shape!=shape[:-1]):
        raise ValueError('incompatible absolute trace state')
    return np.broadcast_to(g,shape+(4,4)),np.broadcast_to(Q,shape+(3,3))


def _gap(m,front):
    # The two fronts can rotate past vertical and exchange sides of any
    # fixed coordinate plane. Test actual 3-D cuts, including self-contact.
    x=np.ascontiguousarray(front.reshape(-1,3))
    if not np.isfinite(x).all():raise ArithmeticError('invalid material surface')
    n=len(x)//2
    gap=-max(trace._cross_depth(x,*m.top,i,j) for i in (0,n) for j in (0,n))
    if gap < -1.e-8*m.mesh.depth:raise ArithmeticError(f'penetration {gap}')
    return gap


def drift(m,dt,state,g,Q,velocity,*,axis=None,memory=None):
    """One fixed-geometry drift. Return (state, per-phase reports, memory).

    velocity contains the actual coordinate velocity of every centroid,
    including the 1/4 A + 3/4 B average in layer zero. Carry memory into
    the next drift and across restarts. It resolves orientation at exact
    contact only. Event times are offsets from the start of this drift.
    Reports use the conventions of impact_elastic_trace.impulse_flux.
    """
    if not np.isfinite(dt) or dt<=0.:raise ValueError('expected a positive drift interval')
    if not m.mesh.normal_inertia:raise ValueError('need the three-coordinate elastic trace')
    g,Q=_geometry(m,state,g,Q)
    X,P,A,pi,heat,face_heat=state
    if velocity.shape!=X.shape:raise ValueError('need all centroid velocities')
    if axis is None:axis=ob.rotation(m)[2]
    axis=np.asarray(axis,dtype=float)
    if axis.shape!=(3,) or not 0.<np.linalg.norm(axis)<np.inf:
        raise ValueError('invalid initial contact orientation')
    if memory is None:memory=([],[])
    beta=trace.BETA
    pa=P[...,0,:]+3.*pi
    g0=g[...,0,:,:]
    mass=mat.mass_terms(g0,Q[...,0,:,:],m.w[...,0],m.c[...,0,:],m.sgn[...,0],heat=face_heat)
    va=mat.invert(g0,pa,*mass)
    vol=np.ascontiguousarray((beta*m.vol[...,0]).ravel())
    change=np.zeros_like(pi)
    # _flight writes to a flattened view, even when state was restored
    # from a strided face array.
    earned=np.zeros(face_heat.shape)
    X1=X+dt*velocity
    A1=A+dt*va
    checks=[]
    following=[[],[]]
    for j,sign in enumerate((1.,-1.)):
        G=np.ascontiguousarray(g0[j].reshape(-1,4,4))
        _,gi,shift,a2,_=mat._metric(G)
        cone=np.max(abs(shift)+np.sqrt(a2[:,None]*np.diagonal(gi,axis1=1,axis2=2)))
        initial=A[j].reshape(-1,3)
        pairs=trace._candidates(initial,*m.top,2.*dt*cone+1.e-14)
        v=va[j].reshape(-1,3)
        counts=np.zeros(4,np.int64)
        records=np.empty((0,53))
        err=peak=0.
        if len(pairs):
            keys,history=trace._memory(m.mesh,pairs,memory[j])
            D,B,R=(np.ascontiguousarray(sign*x[j].reshape((-1,)+tail))
                   for x,tail in zip(mass,((3,3),(3,),())))
            p=np.ascontiguousarray(sign*pa[j].reshape(-1,3))
            dx,impulse,records,err,peak=trace._flight(
                initial.copy(),v.copy(),dt,pairs,axis,p,G,D,B,R,vol,
                earned[j].reshape(-1),history,counts)
            # A momentum jump changes P and pi equally. B retains both
            # its momentum P-pi and its unimpeded free displacement.
            correction=(dx-dt*v).reshape(A[j].shape)
            X1[j,...,0,:]+=beta*correction
            A1[j]=(initial+dx).reshape(A[j].shape)
            change[j]=(sign*beta*impulse/vol[:,None]).reshape(pi[j].shape)
            following[j]=trace._carry(keys,history,pairs,A1[j].reshape(-1,3))
        ev=records[:,:25]
        ids=ev[:,:4].astype(np.int64)
        same=(ids.min(1)>=len(v)//2)|(ids.max(1)<len(v)//2)
        raw=sign*ev[:,4:8,None]*(ev[:,8:11]*ev[:,11,None])[:,None,:]
        lower=(raw*(ids<len(v)//2)[...,None]).sum(axis=1)
        lower[same]=0.
        # Recover centroids at the event, including any earlier impacts.
        tau=ev[:,12,None,None]
        front=ev[:,13:25].reshape(-1,4,3)
        centers=X[j,...,0,:].reshape(-1,3)[ids]
        centers+=tau*(velocity[j,...,0,:].reshape(-1,3)[ids]-beta*v[ids])
        centers+=beta*(front-initial[ids])
        checks.append(dict(events=ev,error=err,same_side=same,
            impulse=float(lower[:,2].sum()/m.pair.h**2),transfer=change[j],
            event_in=records[:,25:37].reshape(-1,4,3),
            event_out=records[:,37:49].reshape(-1,4,3),
            event_work=sign*records[:,49:]/m.pair.h**2,event_centers=centers,
            event_momentum=raw,event_forces=mat._mv(gi[ids],raw),
            max_speed=max(peak,float(np.linalg.norm(v,axis=-1).max())),
            heat_gain=earned[j],contact_counts=counts,gap=_gap(m,A1[j])))
    P1=P.copy()
    P1[...,0,:]+=change
    return (X1,P1,A1,pi+change,heat,face_heat+earned),checks,following


def wave(m,dt,state,g,Q,rate=.25,*,length=None,transfer=None,flux=None,work=None,bias=None):
    """Damp high-frequency material modes, returning (state, report).

    The signed impulse, raised flux and signed work callbacks are those
    of impact_heat_wave.wave. Both first-layer streams deposit at X.
    Both subtract the same optional reference velocity at X in the
    filter. Work and thermal budgets still use absolute velocities.
    """
    g,Q=_geometry(m,state,g,Q)
    X,P,A,pi,heat,face_heat=state
    report=waves._report(rate,dt,heat,face_heat,length=length)
    if rate*dt==0.:return state,report
    G=waves._expand(g).reshape(-1,4,4)
    e=waves._expand(heat)
    e[...,0]=face_heat
    shape=e.shape
    signs=np.broadcast_to(m.sgn,shape).ravel()
    material=waves._material(G,Q,m.w,m.c,signs,e.ravel(),shape[-1])
    p=waves._expand(P)
    p[...,0,:]+=3.*pi
    p[...,1,:]-=pi
    p=p.reshape(-1,3)
    p*=signs[:,None]
    vol=waves._expand(np.broadcast_to(m.vol,m.mesh.shape))
    vol[...,0]*=trace.BETA
    vol[...,1]*=1.-trace.BETA
    points=waves._expand(X)
    points[...,0,:]=A
    points[...,1,:]+=(X[...,0,:]-A)/3.
    bonds=transfer is not None or flux is not None
    reference=0.
    if bias is not None:
        reference=waves._expand(np.broadcast_to(bias,X.shape)).reshape(-1,3)
        if not np.isfinite(reference).all():raise ValueError('invalid velocity reference')
    result=waves._step(G,p,None,None,None,reference,vol.ravel(),points.reshape(-1,3),
                       shape[-3:],rate*dt,bonds,report,length=length,material=material,
                       absolute_work=bias is not None)
    if result is None:return state,report
    dp,added,energy,edges=result
    del material,p,vol,e,points
    dp*=signs[:,None]
    dp=dp.reshape(shape+(3,))
    dpi=trace.BETA*(dp[...,0,:]-dp[...,1,:])
    dp[...,1,:]+=dpi
    added=added.reshape(shape)
    hot=heat+added[...,1:]
    hot_face=face_heat+added[...,0]
    report['peak_heat']=float(max(hot.max(),hot_face.max()))
    if bonds:report['active_edges']=waves._transfer(X,G,signs,edges,transfer,flux)
    if work is not None:
        change=(energy*signs).reshape(shape)
        change[...,1]+=change[...,0]
        change=change[...,1:]
        active=change!=0.
        if active.any():work(X[active],change[active])
    return (X,P+dp[...,1:,:],A,pi+dpi,hot,hot_face),report
