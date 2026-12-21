"""Continuation of the incident label chart into the opposite inner disk.

For a point of the *moving coordinate grid*, not a prescribed particle
trajectory, U is the incident axial coordinate times its bank sign. The
host disk coordinate is xi=-sign*V. On the actual common slice it solves

    V + 2 gamma^2 v^2 [V+F(V)] = -2 W(s,Y) - U.

F is even on the inner disk. Do not change to the outer sheet when V
passes through zero. The two constant-clock regions are analytic; the
short C3 shoulder is inverted using a fixed workload. The transformation
also changes the cold momentum subtracted by the material equations.
"""
from copy import copy
import numpy as np
if __package__:
    from . import impact_bridge_exterior_map as mp, impact_material as mat
else:
    import impact_bridge_exterior_map as mp, impact_material as mat


def solve(r,A):
    a=r.atlas
    p=r.pair
    b=2.*(p.gamma*p.v)**2
    z=(A-b*a.F0)/(1.+b)
    j=(abs(z)>a.core)&(A>-a.shoulder)&(A<(1.+2.*b)*a.shoulder)
    if j.any():
        x=z[j]
        for _ in range(6):
            f,d,_=a.profile(x)
            x-=((1.+b)*x+b*(a.F0+f)-A[j])/(1.+b*(1.+d))
        z[j]=x
    z=np.where(A<=-a.shoulder,A,np.where(A>=(1.+2.*b)*a.shoulder,A/(1.+2.*b),z))
    f,d,h=a.profile(z)
    f=np.where(z<=-a.shoulder,0.,z+a.F0+f)
    if np.max(abs(z+b*f-A),initial=0.)>1.e-14:raise ArithmeticError('disk clock mismatch')
    return z,f,1.+d,h


def jets(grid,s,x,*,meridian=None):
    """P on the inner disk, dP, d²P, native clock shift and its two jets."""
    r=grid.rim
    p=r.pair
    X=x@grid.basis[1:,1:]
    side=np.where(X[:,0]>0.,1,-1)
    size=len(x)
    J=np.empty((size,4,4))
    H=np.empty((size,4,4,4))
    E=np.empty((size,4))
    # The two banks and axial clock need the same reference jets.
    if meridian is None:meridian=r.meridian(X)
    for m in (-1,1):
        sel=side==m
        if not sel.any():continue
        event,B,K=r.event(s,X[sel],m,meridian=tuple(a[sel] for a in meridian))
        E[sel]=event
        B,K=mp._boosted(r,(B,K),m)
        J[sel]=B@grid.basis
        H[sel]=np.einsum('nijk,ja,kb->niab',K,grid.basis,grid.basis,optimize=True)
    U=side*meridian[2][:,0]
    if np.any(U>-r.atlas.shoulder) and not mp.overlap(r):
        raise ValueError('incoming material not on its affine bank')
    W=mp.W(r,s,E[:,2])
    V,f,slope,second=solve(r,-2.*W-U)
    P=np.column_stack((E[:,1]+side*.5*p.b,E[:,2],-side*V))
    if np.any(np.hypot(P[:,0],P[:,1])>=p.R):
        raise ValueError('inactive point outside opposite disk')
    k=2.*p.gamma**2*p.v
    b=k*p.v
    # The first column in mp._boosted contains grid motion. Recover
    # the derivatives of U, which itself is independent of the clock.
    A=-side[:,None]*J[:,3]
    A[:,0]=k
    AA=-side[:,None,None]*H[:,3]
    if r.slicing is not None:
        _,dy,ddy=r.slicing.profile(E[:,2])
        A+=k*dy[:,None]*J[:,2]
        AA+=k*(ddy[:,None,None]*J[:,2,:,None]*J[:,2,None,:]+dy[:,None,None]*H[:,2])
    a=1./(1.+b*slope)
    vv=A[:,:,None]*A[:,None,:]
    if mp.overlap(r):
        dU=side[:,None]*J[:,3]
        dU[:,0]=0.
        ddU=side[:,None,None]*H[:,3]
    B=J
    B[:,3]=(-side*a)[:,None]*A
    H[:,3]=(-side*a)[:,None,None]*(AA-(b*second*a*a)[:,None,None]*vv)
    C=np.broadcast_to(np.eye(4),B.shape).copy()
    D=np.zeros_like(H)
    C[:,0]-=(p.v*slope*a)[:,None]*A
    D[:,0]=-p.v*((slope*a)[:,None,None]*AA+(second*a**3)[:,None,None]*vv)
    shift=-p.v*f
    # The unboosted coordinate U of the receiver stays fixed. Writing
    # V=-2W-U' for the opposite bank gives U'=U+b f(V) exactly, even
    # when both shoulders are active. Its native clock also picks up
    # -v [f(U')-f(U)]. On a double shoulder, V is a common-grid label,
    # not the proper coordinate of an unretimed disk node.
    both=U+b*f>-r.atlas.shoulder
    if mp.overlap(r) and both.any():
        i=both
        if np.any(V[i]>=0.):raise ValueError('axial shoulder crosses the opposite cut')
        f0,d0,h0,_=mp.profile(r,U[i]).T
        f1,d1,h1,_=mp.profile(r,U[i]+b*f[i]).T
        d1U=dU[i]-b/p.v*(C[i,0]-np.eye(4)[0])
        dd1U=ddU[i]-b/p.v*D[i,0]
        # At the distant side of the aperture the common exterior
        # suppresses the incident shoulder transversely. The native
        # incident clock f0 is untapered. Differentiate only (1-cut)*f1.
        lo,hi=mp.lateral(r)
        cut,dc,ddc=mp.bridge._outer_blend(-side[i]*E[i,1],lo,hi-lo)
        dx=J[i,1]
        taper=1.-cut
        grad=(side[i]*dc)[:,None]*dx
        hess=(side[i]*dc)[:,None,None]*H[i,1]-ddc[:,None,None]*mat._outer(dx,dx)
        cross=mat._outer(grad,d1[:,None]*d1U)
        shift[i]-=p.v*(taper*f1-f0)
        C[i,0]-=p.v*((taper*d1)[:,None]*d1U-d0[:,None]*dU[i]+f1[:,None]*grad)
        D[i,0]-=p.v*((taper*d1)[:,None,None]*dd1U-d0[:,None,None]*ddU[i]
                        +(taper*h1)[:,None,None]*d1U[:,:,None]*d1U[:,None,:]
                        -h0[:,None,None]*dU[i,:,None]*dU[i,None,:]
                        +f1[:,None,None]*hess+cross+cross.swapaxes(1,2))
    if not np.all(C[:,0,0]>0.):raise ValueError('time reversal in incident material frame')
    # Independent spacetime event check. The old laboratory extension
    # remains a valid way to evaluate a material trajectory across the cut.
    for sign in (-1,1):
        idx=side==sign
        if not idx.any():continue
        L=r.pair.boost(-sign)
        Y=np.column_stack((r.atlas.throat.contact+s+r.offset(P[idx,1])
                   -p.v*r.atlas.profile(P[idx,2])[0],P[idx]))
        host=Y@L.T-np.array([0.,sign*p.b/2.,0.,sign*p.d/2.])
        if mp.overlap(r) and both[idx].any():
            choose=idx&both
            w=-sign*(W[choose]+V[choose])
            T,Z=mp.jets(r,s,w,E[choose,2],E[choose,1])[0]
            host[both[idx],0]=T
            host[both[idx],3]=Z
        expected=E[idx].copy()
        expected[:,0]+=p.gamma*shift[idx]
        expected[:,3]-=sign*p.gamma*p.v*shift[idx]
        if np.max(abs(host-expected))>2.e-13:
            raise ArithmeticError('wrong spacetime event on the opposite disk')
    return P,B,H,shift,C,D


def extension(graph,mask):
    """Borrow the material gather stencil on the current disk face."""
    if __package__:from . import impact_bridge_exterior_exchange as exch
    else:import impact_bridge_exterior_exchange as exch
    g,d=graph.sites[:2]
    x=g.xyz[mask]
    r=g.rim
    raw=x@g.basis[1:,1:]
    physical=mp.collar(g,graph.s,raw,geometry=False)
    sign=np.where(x[:,0]>0.,1,-1)
    Y=physical[:,1]
    axial=sign*physical[:,2]-mp.W(r,graph.s,Y)
    eligible=(axial<=-r.atlas.shoulder)
    if mp.overlap(r):
        eligible|=axial+2.*mp.W(r,graph.s,Y)<r.atlas.shoulder
    on_disk=eligible&(np.hypot(physical[:,0]+sign*r.pair.b/2.,Y)<r.pair.R)
    ops=[]
    if not on_disk.all():
        P,C,_=mp.collar(g,graph.s,raw[~on_disk])
        for edge in graph.plan(P,C,0):
            edge.dst=np.flatnonzero(~on_disk)[edge.dst]
            ops.append(edge)
    if not on_disk.any():return ops
    dest=np.flatnonzero(on_disk)
    P,B,H,shift,C,D=jets(g,graph.s,x[on_disk])
    q=(P-d.origin)/d.dx
    valid,idx,w,grad=exch._nodes(q,graph.active[1],False)
    if mp.overlap(r):
        valid&=abs(P[:,2])+r.atlas.shoulder<=2.*mp.W(r,graph.s,P[:,1])
    if valid.any():
        ops.append(exch.Transfer(1,dest[valid],idx[valid],w[valid],grad[valid],
                                 B[valid],H[valid,:,:,0],d.dx))
    if not np.all(valid):
        # At an axial end the regular disk stencil may meet a trimmed
        # column. Transform the *actual* disk event (including the
        # correct sheet after crossing), then solve the overlap there.
        m=~valid
        Y,J,K=mp.disk(d,graph.s,P[m])
        # Y is stationary at a fixed receiver. The only nonzero
        # disk Hessian is K^w_YY, so d_s J vanishes identically.
        for edge in graph.plan(Y,J@B[m],1,dC=J@H[m,:,:,0]):
            edge.dst=dest[m][edge.dst]
            ops.append(edge)
    return ops


def _retime(g,s,x,G,dG,mask):
    if not mask.any():return G,dG
    P,B,H,shift,C,D=jets(g,s,x[mask])
    if not shift.any():return G,dG
    a=np.zeros((len(P),4,4,4))
    a[:,1:]=dG[mask]
    m,n=mp.at.pullback(G[mask],a,C,D)
    if not (np.linalg.inv(m)[:,0,0]<0.).all():raise ValueError('nonspacelike material coordinates')
    g0,grad=G.copy(),dG.copy()
    g0[mask],grad[mask]=m,n[:,1:]
    return g0,grad


class Material:
    """Stage-specific balanced stationary-label reference on the new clock."""
    def __init__(self,graph):
        self.grid=graph.sites[0]
        self.s=graph.s
        g=self.grid
        i=slice(g.guard,-g.guard)
        self.mask=graph.deep[i,i]|graph.retimed[i,i]
        self.halo=graph.retimed

    def stage(self,g,v):
        """Pull back g, g_s and stress on the retimed GH fringe only.

        Active sites retain their original background. A mixed
        derivative reads g_s from the halo, so its time derivative of
        the clock transformation must accompany that of the residual.
        The second s derivative is only used on the active centres.
        """
        mask=self.halo
        if not mask.any():return g,v
        _,_,_,_,C,D=jets(g,self.s,g.xyz[mask])
        F=C.swapaxes(-2,-1)@g.G[mask]
        d=F@D[:,:,:,0]
        gt=d+d.swapaxes(-2,-1)
        m=copy(g)
        m.G=g.G.copy()
        m.G[mask]=F@C
        m.T=g.T.copy()
        m.T[mask]=mp.at.tensor(g.T[mask],C)
        v=v.copy()
        v[mask]+=gt
        ref=[a.copy() for a in g.ref[:3]]
        for a,z in zip(ref,(m.G[mask],gt,m.T[mask])):
            a[:,:,1:-1][mask]=z
            a[:,:,0]=a[:,:,-2]
            a[:,:,-1]=a[:,:,1]
        m.ref=(*ref,0.)
        return m,v

    def current(self,x,G,dG):
        # A moving phase may leave the original label's interpolation
        # stencil. Test the physical coordinate, not the original bin.
        g=self.grid
        r=g.rim
        X=x@g.basis[1:,1:]
        _,rho,xi,valid=r.meridian(X)
        side=np.sign(X[...,0])
        u=side*xi[...,0]
        phi=X[...,2]/r.pair.R
        Y=rho[...,0]*np.sin(phi)
        radius=np.hypot(rho[...,0]*np.cos(phi)+side*r.pair.b,Y)
        V0=-2.*mp.W(r,self.s,Y)-u
        mask=valid&(V0>-r.atlas.shoulder)&(radius<r.pair.R)
        if not mp.overlap(r):mask&=u<=-r.atlas.shoulder
        return _retime(g,self.s,x,G,dG,mask)

    def reference(self,base):
        if not self.mask.any():return base
        m=copy(base)
        m.g0,m.dg0=_retime(self.grid,self.s,m.xyz,m.g0,m.dg0,self.mask)
        if m.g0 is base.g0:return base
        z=np.zeros_like(m.p0)
        m.ref=mat.evaluate(m.g0,m.Q0,z,m.w,m.coeff,m.sign)
        m.p0=m.ref.p
        m.bias=mat.velocity(m.g0,m.Q0,m.p0,m.w,m.coeff,m.sign)
        if m.transfer is None:
            m.force0=m.force(m.ref,m.dg0)
            m.ref_scatter=m.scatter(np.broadcast_to(m.xyz,m.p0.shape),m.ref.dg)
        return m
