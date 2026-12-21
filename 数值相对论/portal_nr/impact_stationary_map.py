"""One-slice change of spatial coordinates for a fixed portal atlas.

The original event, every spatial label and the reading s are kept at
the handoff. Extend a label off this slice along the reference normal
N = k (partial_t - beta^i partial_i), where t is the native chart time
and k=dt/ds. N is a common vector field wherever the reference charts
describe the same metric and slicing. Thus the resulting chart changes
are spatial through second order, including on moving overlaps.

Only the reference fixes this choice of coordinates. The actual metric,
its remainder, particles and photons are transported as tensors or
curves. Their shift, momenta and relative motions need not vanish.
"""
from types import SimpleNamespace
import numpy as np

if __package__:
    from . import impact_atlas as at, impact_material as mat, impact_geometry as inc
    from . import impact_bridge as bridge, impact_bridge_disk as disk
    from . import impact_bridge_slicing as slicing, impact_bridge_exterior_map as mp
    from . import impact_bridge_exterior_inset as inset
else:
    import impact_atlas as at, impact_material as mat, impact_geometry as inc
    import impact_bridge as bridge, impact_bridge_disk as disk
    import impact_bridge_slicing as slicing, impact_bridge_exterior_map as mp
    import impact_bridge_exterior_inset as inset


def normal_jet(g,dg,scale=1.):
    """Return (J,H) of old coordinates as functions of the new ones.

    dg is derivative-first, in native units. H[...,i,0,j] is the spatial
    gradient of J[...,i,0] and H[...,i,0,0] its convective derivative.
    The positive constant scale is dt/ds.
    """
    if not scale>0.:raise ValueError('time scale must be positive')
    _,inv,beta,_,_=mat._metric(g)
    J=np.broadcast_to(np.eye(4),g.shape).copy()
    J[...,0,0]=scale
    J[...,1:,0]=-scale*beta
    # d(shift) = gamma^{-1}(dg_i0 - dgamma_ij beta^j).
    grad=-inv@np.einsum('...aij,...j->...ia',dg[...,1:,:],J[...,0])
    H=np.zeros_like(dg)
    H[...,1:,0,0]=mat._mv(grad,J[...,0])
    H[...,1:,0,1:]=H[...,1:,1:,0]=grad[...,1:]
    return J,H


def transform(g,dg,J,H):
    """Pull back an absolute metric or a tensor remainder with full first jet."""
    return at.pullback(g,dg,J,H)


def time_pair(g,gt,grad,J,H):
    """Pull back only the value and time derivative of a symmetric tensor.

    grad[...,i,:,:] differentiates along native spatial coordinate i.
    Both advection and the time dependence of the tensor basis are needed.
    """
    d=J[...,0,0,None,None]*gt+np.einsum('...i,...iab->...ab',J[...,1:,0],grad)
    v=H[...,0].swapaxes(-1,-2)@g@J
    return at.tensor(g,J),at.tensor(d,J)+v+v.swapaxes(-1,-2)


def material(v,p,J,*,inverse=False):
    """Transform absolute coordinate velocity and canonical momentum per label.

    At this slice spatial labels coincide and dt/dx^i is zero. The
    covariant spatial momentum is therefore unchanged. The Hamiltonian
    per label becomes J[0,0]*H_old - p_i J[i,0].
    """
    k,w=J[...,0,0,None],J[...,1:,0]
    return ((v+w)/k if inverse else k*v-w),p


def transition(J,H,donor,receiver):
    """Convert an old donor-from-receiver transition and its full Hessian."""
    if H is None:H=np.zeros(J.shape+(4,))
    return slicing.compose(*at.inverse_jet(*donor),*slicing.compose(J,H,*receiver))


def _flat(J,H):
    """Metric, full first jet and vacuum stress in a flat rest or lab chart."""
    a=inc.ETA@J
    d=np.einsum('...ika,...ib->...kab',H,a)
    return J.swapaxes(-1,-2)@a,d+d.swapaxes(-1,-2),np.zeros_like(J)


def _spatial(g,dg,k):
    _,_,beta,a2,_=mat._metric(g)
    G=np.zeros_like(g)
    G[...,0,0]=-k*k*a2
    G[...,1:,1:]=g[...,1:,1:]
    d=np.zeros_like(dg[...,1:,:,:])
    d[...,1:,1:]=dg[...,1:,1:,1:]
    col=np.empty(g.shape[:-1])
    col[...,0],col[...,1:]=k,-k*beta
    d[...,0,0]=np.einsum('...i,...aij,...j->...a',col,dg[...,1:,:,:],col)
    return G,d


class Frame:
    """Normal flow anchored at s0 on a Collar and its four-chart atlas.

    Chart 0 takes numerical collar coordinates (including scaled azimuth),
    1 and 2 the inner and outer disk, and 3 the laboratory grid (X,Y,w).
    'central' and 'outer' take native Cartesian collision coordinates with
    native times s and gamma*(s-rim.exterior_zero()) respectively.

    Use the exact graph.retimed and graph.disk_halo masks for the collar
    and inward disk stencil points, or False to keep the native reference.
    None selects the continuation from the current point, as for matter.
    """
    def __init__(self,grid,s0,*,block=4096):
        self.grid=grid
        self.rim=r=grid.rim
        self.s0=float(s0)
        self.block=int(block)
        if self.block<1 or not np.isfinite(self.s0):raise ValueError('invalid handoff')
        self._base=bridge.Rim(r.atlas)
        self._inner=SimpleNamespace(grid=grid,outward=False)

    def _mask(self,chart,s,x,prepared=None):
        r=self.rim
        if chart==0 and r.slicing is not None:
            X=x@self.grid.basis[1:,1:] if prepared is None else prepared.physical
            _,rho,xi,valid=r.meridian(X) if prepared is None else prepared.meridian
            side=np.sign(X[:,0])
            u=side*xi[:,0]
            phi=X[:,2]/r.pair.R
            Y=rho[:,0]*np.sin(phi)
            # Use the same two shifts as rim.event followed by inset.jets
            # so a point exactly on the aperture cannot switch banks by
            # one rounding bit between selection and evaluation.
            half=side*.5*r.pair.b
            radius=np.hypot((rho[:,0]*np.cos(phi)+half)+half,Y)
            mask=valid&(-2.*mp.W(r,s,Y)-u>-r.atlas.shoulder)&(radius<r.pair.R)
            if not mp.overlap(r):mask&=u<=-r.atlas.shoulder
            return mask
        if chart==1 and mp.overlap(r):
            z=abs(x[:,2])
            gap=2.*mp.W(r,s,x[:,1])
            return (z+r.atlas.shoulder>gap)&(z<gap)
        return np.zeros(len(x),bool)

    def _reference(self,chart,s,x,opposite,mask,*,prepared=None,value_only=False):
        r=self.rim
        p=r.pair
        if chart in ('central','outer'):
            pair,t=(r.atlas.throat,s) if chart=='central' else (p,p.gamma*(s-r.exterior_zero()))
            g,dg,T=inc.cold(pair,t,x,-1)
            a,b,c=inc.cold(pair,t,x,1)
            return g+(a-inc.ETA),dg+b,T+c
        if chart==0:
            g,dg,T=self.grid.reference(x,prepared=prepared,source=prepared is None,value_only=value_only)
            if mask.any():
                transfer=inset.jets(self.grid,s,x[mask])
                if prepared is not None:prepared.transfer=transfer
                C,D=transfer[-2:]
                if value_only:g[mask]=at.tensor(g[mask],C)
                else:g[mask],dg[mask]=at.pullback(g[mask],dg[mask],C,D)
                if T is not None:T[mask]=at.tensor(T[mask],C)
            return g,dg,T
        if chart in (1,2):
            # Rest-frame derivatives depend only on xi. The square disk
            # arrays also have unused padding outside the physical circle.
            axial=np.zeros_like(x)
            axial[:,2]=x[:,2]
            _,J,H=disk._face_event(self._base,axial,chart==2)
            if r.slicing is not None:
                _,L,K=r.slicing.disk(s,x)
                J,H=J@L,H+K
            if mask.any():
                if chart!=1 or not mp.overlap(r):raise ValueError('no inner clock continuation')
                P,B,D=mp.disk(self._inner,s,x[mask],opposite_trace=opposite[mask])
                _,L,K=r.slicing.lab_event(s,P)
                J[mask],H[mask]=slicing.compose(L,K,B,D)
            return _flat(J,H)
        if chart==3:
            if r.slicing is not None:
                _,J,H=r.slicing.lab_event(s,x)
            else:
                w=x[:,2]
                _,J,_,_=mp.jets(r,s,w)
                sig=np.where(w<0.,-1.,1.)
                b=mp.profile(r,abs(w)-mp.W(r,s))[:,2]
                row=np.zeros((len(x),4))
                col=np.zeros_like(row)
                row[:,0],row[:,3]=p.gamma**2*p.v,sig
                col[:,0],col[:,3]=-p.gamma*p.v,sig*p.gamma*p.v**2
                H=np.einsum('n,ni,nj,nk->nijk',b,col,row,row)
            return _flat(J,H)
        raise ValueError('unknown handoff chart')

    def _jet(self,chart,s,x,opposite,mask,k,g,dg):
        return normal_jet(g,dg,k)

    def _spatial(self,chart,x,opposite,mask,k,g,dg):
        return _spatial(g,dg,k)

    def _anchor(self,chart,x,opposite,mask,k,g,dg,T):
        J,H=self._jet(chart,self.s0,x,opposite,mask,k,g,dg)
        G,V=time_pair(g,dg[:,0],dg[:,1:],J,H)
        # Evaluate V in a fresh identity basis along the flow. The old
        # basis changes by grad(v), which also acts on the mixed terms.
        # Only the analytic background is sampled.
        h=2.e-6*self.rim.pair.a
        base=x+(.5*h*h)*H[:,1:,0,0]
        step=h*J[:,1:,0]
        def rate(sign):
            a,b,_=self._reference(chart,self.s0+sign*h,base+sign*step,opposite,mask)
            U,W=self._jet(chart,self.s0+sign*h,base+sign*step,opposite,mask,k,a,b)
            return time_pair(a,b[:,0],b[:,1:],U,W)[1]
        Q=(rate(1)-rate(-1))/(2.*h)
        extra=V[:,:,1:]@H[:,1:,0,1:]
        Q[:,:,1:]+=extra
        Q[:,1:,:]+=extra.swapaxes(-1,-2)
        if self._normal:
            # g_0i vanishes identically along the reference normal flow.
            for a in (G,V,Q):a[:,1:,0]=a[:,0,1:]=0.
        return G,V,Q,at.tensor(T,J)

    _normal=True

    def _evaluate(self,chart,x,opposite_trace,retimed,kind):
        x=np.asarray(x,dtype=float)
        if x.shape[-1:]!=(3,) or not np.isfinite(x).all():raise ValueError('expected finite xyz')
        if chart not in (0,1,2,3,'central','outer'):raise ValueError('unknown handoff chart')
        shape=x.shape[:-1]
        x=x.reshape(-1,3)
        opposite=np.broadcast_to(np.asarray(opposite_trace,bool),shape).reshape(-1)
        if opposite.any() and (chart not in (1,2) or np.any(x[opposite,2]!=0.)):
            raise ValueError('only the disk cut has two traces')
        if retimed is not None:retimed=np.broadcast_to(np.asarray(retimed,bool),shape).reshape(-1)
        k=self.rim.pair.gamma if chart=='outer' else 1.
        sizes={'reference':((),(4,)),'jet':((),(4,)),'anchor':((),)*4,'spatial':((),(3,)),'value':((),)}
        out=tuple(np.empty((len(x),)+a+(4,4)) for a in sizes[kind])
        for start in range(0,len(x),self.block):
            i=slice(start,start+self.block)
            # The mask, metric, clock tilt and flow need the same meridian
            # and disk transition jets. Share them only within this block.
            prepared=None
            if chart==0 and not self._normal and kind in ('spatial','value'):
                X=x[i]@self.grid.basis[1:,1:]
                prepared=SimpleNamespace(physical=X,meridian=self.rim.meridian(X))
            mask=self._mask(chart,self.s0,x[i],prepared) if retimed is None else retimed[i]
            if kind=='jet' and not self._normal:g=dg=None
            else:g,dg,T=self._reference(chart,self.s0,x[i],opposite[i],mask,
                                       prepared=prepared,value_only=kind=='value')
            if kind=='jet':z=self._jet(chart,self.s0,x[i],opposite[i],mask,k,g,dg)
            elif kind=='anchor':z=self._anchor(chart,x[i],opposite[i],mask,k,g,dg,T)
            elif prepared is not None:z=self._spatial(chart,x[i],opposite[i],mask,k,g,dg,prepared)
            elif kind=='spatial':z=self._spatial(chart,x[i],opposite[i],mask,k,g,dg)
            else:z=g,dg
            for a,b in zip(out,z):a[i]=b
        return tuple(a.reshape(shape+a.shape[1:]) for a in out)

    def reference(self,chart,x,*,opposite_trace=False,retimed=None):
        """Return the native cold reference g and dg in derivative-first order."""
        return self._evaluate(chart,x,opposite_trace,retimed,'reference')

    def jet(self,chart,x,*,opposite_trace=False,retimed=None):
        """Return d(old)/d(new) and its second derivative at the handoff."""
        return self._evaluate(chart,x,opposite_trace,retimed,'jet')

    def spatial(self,chart,x,*,opposite_trace=False,retimed=None):
        """Return the new reference value and spatial gradient at a label."""
        return self._evaluate(chart,x,opposite_trace,retimed,'spatial')

    def anchor(self,chart,x,*,opposite_trace=False,retimed=None):
        """New reference g, g_s, g_ss and covariant stress on the handoff."""
        return self._evaluate(chart,x,opposite_trace,retimed,'anchor')
