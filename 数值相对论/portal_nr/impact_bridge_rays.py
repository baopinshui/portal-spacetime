"""Continuous local metrics across *completed* Bundle steps, in common s.

The caller selects a chart. xyz is the native spatial coordinate, except
that the collar uses physical (x,h theta,R phi), as in Collar.sample.
The exterior uses (X,Y,w), not laboratory (X,Y,Z). A domain transfer or
an excision is never bridged by interpolating an inactive field.
"""
import numpy as np
if __package__:
    from . import impact_bridge_feedback as fb, impact_bridge_disk as disk
    from . import impact_bridge_exterior_map as mapping, impact_atlas as at
    from . import impact_geometry as inc, impact_audit as audit
else:
    import impact_bridge_feedback as fb, impact_bridge_disk as disk
    import impact_bridge_exterior_map as mapping, impact_atlas as at
    import impact_geometry as inc, impact_audit as audit


class _Frame:
    """Two C1 space polynomials with shared node derivatives, in lattice units."""
    def __init__(self,g,active,offset):
        self.offset=offset.copy()
        self.U,self.V=(np.array(a,order='C',copy=True) for a in g.state[:2])
        self.active=active.copy()
        self.cache={}

    def spatial(self,key,vertices,weights,ring):
        if key not in self.cache:
            if not self.active.ravel()[vertices].all():
                raise ValueError('inactive ray cell at a time endpoint; choose an overlapping chart')
            z=fb._coefficients(self.U,self.V,self.active,vertices,0,ring)
            # Vertex side bits and derivative bits -> one Hermite index per axis.
            z=z.reshape(2,2,2,2,2,2,2,4,4).transpose(0,3,1,4,2,5,6,7,8)
            if len(self.cache)>=32:self.cache.pop(next(iter(self.cache)))
            self.cache[key]=z.reshape(64,32)
        return (weights@self.cache[key]).reshape(4,2,4,4)


def _select(bundle,chart):
    g,e=bundle.grid,bundle.exterior
    if g.ring.transfer is not None:raise ValueError('unfinished collar step')
    for c in bundle.children:
        if c.feedback is not None:raise ValueError('unfinished fine step')
        fb.volume._same(g.s,fb.volume._clock(g.rim,c))
    if chart in ('central','outer'):
        children=[c for c in bundle.children if bool(c.mesh.tangent)==(chart=='central')]
        if len(children)!=1:raise ValueError('need exactly one matching fine chart')
        c=children[0]
        return c,np.ones(c.state[0].shape[:3],bool),c.mesh.dx
    i=('collar','disk','outward','exterior').index(chart)
    if e is not None:
        graph=e.graph(g.s)
        site,active=graph.sites[i],graph.active[i]
    elif i==0:site,active=g,~g.halo
    elif i==1 and bundle.disk is not None:site,active=bundle.disk,bundle.disk.active
    else:raise ValueError('missing ray chart')
    if site.s!=g.s or site.steps!=g.steps:raise ValueError('inconsistent chart endpoint')
    return site,active,site.dx


class History:
    """A bounded in-memory archive compatible with impact_audit.Ray.

    Record consecutive full joint steps, including the initial endpoint.
    A chart change needs an explicit overlap map, not a componentwise
    blend. Nested expansion retains integer sample coordinates and
    stores each frame in its own box, without padding either endpoint.
    """
    def __init__(self,bundle,chart,*,max_frames=3):
        if type(max_frames) is not int or max_frames<2:raise ValueError('need two or more frames')
        self.chart,self.max_frames=chart,max_frames
        self.t=np.empty(0)
        self._frames=[]
        self.capture(bundle)

    def capture(self,bundle):
        g=bundle.grid
        r=g.rim
        site,active,h=_select(bundle,self.chart)
        a=r.atlas
        tilt=None if r.slicing is None else r.slicing.parameters()
        fine=self.chart in ('central','outer')
        anchor=np.asarray(site.config.get('grid_anchor',site.origin) if fine else site.origin)
        offset=np.asarray(site.config.get('grid_offset',(0,0,0)) if fine else (0,0,0))
        if (offset.shape!=(3,) or offset.dtype.kind not in 'iu' or
                not np.array_equal(anchor-h*offset,site.origin)):
            raise ValueError('nonconforming ray lattice')
        signature=(r.pair,a.core,a.shoulder,tilt,None if fine else active.shape,tuple(anchor),h)
        if self._frames:
            if not self.t[-1]<g.s or g.steps!=self._step+2:
                raise ValueError('need the next complete joint step')
            if signature!=self._signature:raise ValueError('ray grid or clock changed')
            last=self._frames[-1]
            shift=offset-last.offset
            if np.any(shift<0) or np.any(shift+last.active.shape>active.shape):
                raise ValueError('ray history requires a nested domain')
        else:
            self._signature=signature
            self.rim,self.origin,self.dx=r,anchor.copy(),h
            self.inv=g.inv.copy() if self.chart=='collar' else np.eye(4)
            self.rate=r.pair.gamma if self.chart=='outer' else 1.
            self.J=np.diag([self.rate,1.,1.,1.])
        self._frames.append(_Frame(site,active,offset))
        if len(self._frames)>self.max_frames:del self._frames[0]
        self.t=np.append(self.t,g.s)[-self.max_frames:]
        self._step=g.steps

    def advance(self,bundle,ds,cfl=.2):
        if bundle.grid.s!=self.t[-1] or bundle.grid.steps!=self._step:
            raise ValueError('archive and bundle are out of sync')
        report=bundle.advance(ds,cfl=cfl)
        self.capture(bundle)
        return report

    def _points(self,j,x):
        """Value and three spatial derivatives of U0,V0,U1,V1 in lattice basis."""
        ring=self.chart=='collar'
        q=(x@self.inv[1:,1:]-self.origin)/self.dx
        shape=self._frames[j].active.shape
        if ring:q[2]%=shape[2]
        cell=np.floor(q).astype(np.int64)
        W,D=(np.stack(t,axis=-1) for t in at._basis(q-cell))
        D/=self.dx
        a,b,c=W
        i,k,l=D
        weights=np.stack([np.einsum('i,j,k->ijk',*p).ravel()
                          for p in ((a,b,c),(i,b,c),(a,k,c),(a,b,l))])
        data=[]
        for f in self._frames[j:j+2]:
            vertices,_=fb._corners((cell+f.offset)[None,:],f.active.shape,ring)
            data.append(f.spatial(int(vertices[0,0]),vertices[0],weights,ring))
        out=np.concatenate(data,axis=1).swapaxes(0,1)
        out[1::2]*=self.rate
        return out

    def _endpoints(self,j,x):
        # impact_audit._seams measures the endpoint increment defect of
        # the evolved field. The analytic reference is never time fitted.
        data=self._points(j,x)
        return at.tensor(data,self.inv if self.chart=='collar' else self.J)

    def _reference(self,s,x):
        r=self.rim
        if self.chart=='collar':
            return r.reference(x)[:2]
        if self.chart in ('outer','central'):
            t,p=((s-r.exterior_zero())*self.rate,r.pair) if self.chart=='outer' else (s,r.atlas.throat)
            (a,b,_),(c,d,_)=(inc.cold(p,t,x,side) for side in (-1,1))
            return at.pullback(a+(c-inc.ETA),b+d,self.J)
        if self.chart=='exterior':
            if r.slicing is not None:
                _,J,K=r.slicing.lab_event(s,x)
            else:
                _,A,B,_=mapping.jets(r,s,x[2])
                J=A[0]
                K=B[0,:,:,None]*np.array([1.,0.,0.,np.sign(x[2])/(r.pair.gamma**2*r.pair.v)])
        else:
            _,J,K=disk._face_event(r,x[None,:],self.chart=='outward')
            J,K=J[0],K[0]
        return at.pullback(inc.ETA,np.zeros((4,4,4)),J,K)

    def sample(self,s,xyz,interval=None,*,full=True):
        """Return g_ab, partial_mu g_ab. No time extrapolation or cold fallback."""
        x=np.asarray(xyz,dtype=float)
        if x.shape!=(3,) or not np.isfinite(x).all():raise ValueError('expected one finite xyz')
        if len(self.t)<2:raise ValueError('no complete recorded step')
        j=audit._index(s,self.t) if interval is None else interval
        if not 0<=j<len(self.t)-1 or not self.t[j]<=s<=self.t[j+1]:
            raise ValueError('outside requested ray interval')
        a,b,c,d=self._points(j,x)
        t0,t1=self.t[j:j+2]
        if s==t0:u,dg=a[0].copy(),a;dg[0]=b[0]
        elif s==t1:u,dg=c[0].copy(),c;dg[0]=d[0]
        else:
            dt=t1-t0
            W,D=at._basis((s-t0)/dt)
            delta=c-a
            dg=a+W[2]*delta+dt*(W[1]*b+W[3]*d)
            u=dg[0].copy()
            dg[0]=D[2]*delta[0]/dt+D[1]*b[0]+D[3]*d[0]
        if self.chart=='collar':u,dg=at.pullback(u,dg,self.inv)
        elif self.chart=='outer':u,dg=at.tensor(u,self.J),at.tensor(dg,self.J)
        if full:
            v,e=self._reference(s,x)
            u,dg=u+v,dg+e
            audit._inverse(u)
        if not (np.isfinite(u).all() and np.isfinite(dg).all()):raise ValueError('nonfinite live ray jet')
        return u,dg
