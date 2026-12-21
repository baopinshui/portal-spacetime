"""Common-s restriction and incremental lift of actual material cells.

A label remains in its original material reference space even after its
worldline leaves the rim for the disk. The parent bins are indexed by
(signed x, theta, phi), never by the lab X,Y,Z of another clock. Each
child keeps its actual frame and its first-layer canonical pair. The
parent receives *moments*, not interpolated particle trajectories.

At fixed s the lab and disk child clocks are independent of space on
their respective patches. Write delta x = Q0 A in the cold orthonormal
material frame. The canonical perturbation is Pi = Q0^T delta P, since
P.dx = Pi.dA up to the reference momentum. This does not require either
bank to retain its original motion. Reflection in Y reverses phi.
"""
from dataclasses import dataclass
import numpy as np
from numba import njit
if __package__:
    from . import impact_bridge as bridge, impact_atlas_transfer as tr
    from . import impact_material as mat
else:
    import impact_bridge as bridge, impact_atlas_transfer as tr
    import impact_material as mat


def _peak(v):return float(np.max(abs(v),initial=0.))


def _clock(rim,c):
    a=rim.atlas
    if c.mesh.tangent:
        if (c.pair!=a.throat or np.max(abs(c.xyz[...,2]))>a.core or
                (rim.slicing is not None and np.max(abs(c.xyz[...,1]))>rim.slicing.inner)):
            raise ValueError('central packet is not on the common plateau')
        return c.t
    if c.pair!=a.pair:
        raise ValueError('wrong exterior parameters')
    # In the affine shoulder every inertial cell has the same T.
    if c.pair.a-c.pair.gamma*(c.t*c.pair.v+np.max(abs(c.xyz[...,2])))<a.shoulder:
        raise ValueError('lab packet crosses a time shoulder')
    if rim.slicing is not None and np.min(abs(c.xyz[...,1]))<rim.slicing.outer:
        raise ValueError('exterior packet crosses the transverse clock ramp')
    return float(rim.exterior_s(c.t))


def _same(s,t):
    if abs(s-t)>16.*np.finfo(float).eps*(1.+abs(s)+abs(t)):
        raise ValueError(f'different common slices {s!r} and {t!r}')


@njit
def _pairing(base,frac,coarse,fine,deposit):
    """One partition of unity and its exact transpose, both phases.

    The first two coordinates use half control volumes at the physical
    edge. Azimuth wraps on the same collar, never to the other bank.
    No physical coordinate or field is modified at the edge.
    """
    _,n,_,nz,count=coarse.shape
    for i in range(len(base)):
        x,y,z=base[i]
        a,b,c=frac[i]
        for k in range(8):
            l,m,p=k>>2,(k>>1)&1,k&1
            w=(a if l else 1.-a)*(b if m else 1.-b)*(c if p else 1.-c)
            if w==0.:continue
            jj=(z+p)%nz
            for phase in range(2):
                for r in range(count):
                    if deposit:
                        coarse[phase,x+l,y+m,jj,r]+=w*fine[phase,i,r]
                    else:
                        fine[phase,i,r]+=w*coarse[phase,x+l,y+m,jj,r]


def _stencil(grid,labels):
    """Piecewise linear material coordinates on the cell-centred parent."""
    q=labels[:len(labels)//2,2:]*np.array([1./grid.dx,grid.rim.h/grid.dx,grid.nz/(2.*np.pi)])
    q[:,:2]+=.5*(grid.n-1)
    # Constant endpoint basis between the end node and physical boundary.
    # The end node owns its entire outer half-cell. All labels were checked.
    for a in q[:,:2].T:
        a[a<0.]=0.
        a[a>grid.n-1]=grid.n-1
    base=np.floor(q).astype(np.int32)
    return base,q-base


@dataclass
class Region:
    name:str
    origin:object
    clock:float
    step:int
    ijk:tuple
    weights:np.ndarray
    basis:np.ndarray
    dual:np.ndarray
    D:np.ndarray
    P:np.ndarray
    labels:np.ndarray
    stencil:tuple|None=None

    def deposit(self,dst,value):
        if self.stencil is None:
            np.add.at(dst,self.ijk,value)
            return
        target=dst[...,None] if dst.ndim==4 else dst
        _pairing(*self.stencil,target,value.reshape(2,-1,target.shape[-1]),True)

    def sample(self,source):
        if self.stencil is None:return source[self.ijk]
        a=source[...,None] if source.ndim==4 else source
        out=np.zeros((2,len(self.weights)//2,a.shape[-1]))
        _pairing(*self.stencil,a,out,False)
        return out.reshape((len(self.weights),)+source.shape[4:])

    def restrict(self,dst):
        """Accumulate volume, displacement and canonical momentum separately."""
        self.deposit(dst[0],self.weights)
        self.deposit(dst[1],self.weights[:,None]*self.D)
        self.deposit(dst[2],self.weights[:,None]*self.P)

    def lift(self,A,Pi):
        """Constant parent changes in the reference triad, per child."""
        dx=mat._mv(self.basis,self.sample(A).reshape(2,-1,3))
        return dx.reshape(-1,3),self.momentum(Pi)

    def momentum(self,Pi):
        return mat._mv(self.dual.swapaxes(-2,-1),self.sample(Pi).reshape(2,-1,3)).reshape(-1,3)

    def canonical(self,dp):
        return mat._mv(self.basis.swapaxes(-2,-1),dp.reshape(2,-1,3)).reshape(-1,3)


class Mosaic:
    """A single material slice with disjoint child patches.

    Input fields U,V live at Eulerian sites. D and dP live on the
    parent's two material phases. field ownership is handled by Banks;
    this class operates on D and dP only. No dynamics are triggered.
    """
    def __init__(self,grid):
        self.grid=grid
        self.rim=grid.rim
        self.s=grid.s
        self._parent_s=grid.s
        self.regions={}
        m=grid.ring
        self.vol=np.broadcast_to(m.vol,grid.state[2].shape[:-1])
        self.inv=np.linalg.inv(m.Q0)
        self.parent=(mat._mv(self.inv,grid.state[2]),
                     mat._mv(m.Q0.swapaxes(-2,-1),grid.state[3]))
        self.version=grid.steps

    @classmethod
    def _split(cls,grid,child_s):
        """Second half flow holds the children at their target time."""
        q=cls(grid)
        q.s=child_s
        return q

    def _region(self,c,reflection=False):
        m=c.material
        s=_clock(self.rim,c)
        _same(s,self.s)
        name=('disk' if c.mesh.tangent else 'outer-' if reflection else 'outer+')
        if reflection and c.mesh.tangent:
            raise ValueError('central patch already contains both Y signs')
        if (not c.mesh.tangent and (np.min(c.xyz[...,1])<=0. or
                np.min(m.x[...,1]+c.state[2][...,1])<=0.)):
            raise ValueError('the two exterior images have ceased to be disjoint')
        labels=tr._labels(c)
        if reflection:labels[:,4]=(-labels[:,4])%(2.*np.pi)
        n,z,a,h=self.grid.n,self.grid.nz,self.rim.pair.a,self.grid.dx
        # Outer faces are part of their boundary control volumes.
        if np.max(abs(labels[:,2]))>a or np.max(abs(labels[:,3]))>np.pi/2.:
            raise ValueError('invalid material labels')
        if c.mesh.meridian_floor is not None:
            # A bent deep cell can cover several coarse cells. Use this
            # same basis from the first step, never switch on overfill.
            cells=()
            stencil=_stencil(self.grid,labels)
        else:
            i=np.searchsorted(np.linspace(-a,a,n+1)[1:-1],labels[:,2],side='right')
            j=np.searchsorted(np.linspace(-a,a,n+1)[1:-1],self.rim.h*labels[:,3],side='right')
            k=np.floor(labels[:,4]*(z/(2.*np.pi))+.5).astype(np.int64)%z
            cells=((labels[:,0]<0.).astype(np.int64),i,j,k)
            stencil=None
        weights=np.broadcast_to(m.vol,c.mesh.shape).reshape(-1)
        # Both phases have the same reference triad and material grid.
        # Store one matrix per site. Reflection flips the azimuthal column.
        B=m.q0.reshape(-1,3,3)
        if reflection:
            B=B.copy()
            B[:,:,2]*=-1.
        I=np.linalg.inv(B)
        D=mat._mv(I,c.state[2].reshape(2,-1,3)).reshape(-1,3)
        P=mat._mv(B.swapaxes(-2,-1),c.state[3].reshape(2,-1,3)).reshape(-1,3)
        return Region(name,c,s,c.step,cells,weights,B,I,D,P,labels,stencil)

    def attach(self,c,*,mirror=True):
        """In the specified unperturbed pair only one exterior patch is needed."""
        incoming=[self._region(c)]
        if not c.mesh.tangent and mirror:incoming.append(self._region(c,True))
        for part in incoming:
            if part.name in self.regions:
                raise ValueError('duplicate material sector')
        # The azimuthal sectors are disjoint until a true patch union is
        # required. Check both sides independently in a cut-free angle frame.
        parts=list(self.regions.values())+incoming
        for side in (-1,1):
            spans=[]
            for part in parts:
                phi=part.labels[part.labels[:,1]==side,4]
                mid=float(np.angle(np.mean(np.exp(1j*phi))))
                dif=np.angle(np.exp(1j*(phi-mid)))
                r=.5*(dif.max()-dif.min())
                center=mid+.5*(dif.max()+dif.min())
                if r>=np.pi/2.:raise ValueError('contact region needs an angular union')
                for c0,r0 in spans:
                    if abs(np.angle(np.exp(1j*(center-c0))))<=r0+r:
                        raise ValueError('material sectors overlap')
                spans.append((center,r))
        for part in incoming:self.regions[part.name]=part
        return self

    def _check(self):
        if self.grid.steps!=self.version:raise ValueError('use the current parent step')
        _same(self.grid.s,self._parent_s)
        for child in self.regions.values():
            c=child.origin
            if c.step!=child.step:raise ValueError('child was advanced after capture')
            _same(_clock(self.rim,c),self.s)

    def restrict(self):
        self._check()
        d=(np.zeros_like(self.vol),np.zeros_like(self.parent[0]),np.zeros_like(self.parent[1]))
        for piece in self.regions.values():
            piece.restrict(d)
        covered,A,P=d
        if np.any(covered>self.vol):
            raise ValueError('a child volume straddles more than its assigned parent cell')
        remainder=self.vol-covered
        a,p=self.parent
        # Accumulate increments from the corresponding parent value. Do
        # not round untouched points or suppress a small signed difference.
        self.covered,self.remaining=covered,remainder
        self.integrals=A,P
        self.change=((A-covered[...,None]*a)/self.vol[...,None],
                     (P-covered[...,None]*p)/self.vol[...,None])
        self.average=tuple(v+dv for v,dv in zip(self.parent,self.change))
        return self.average

    def write(self):
        """Replace the covered contribution, retaining each physical child.

        The coarse arrays are the composite representation, unsuitable for
        adding a second full-grid force in the covered region. Keep the
        child states when advancing the coupled system.
        """
        _same(self.grid.s,self.s)
        self.restrict()
        idx=self.covered!=0.
        D,P=self.grid.state[2:4]
        B=self.grid.ring.Q0
        A,Pi=self.average
        D[idx]=mat._mv(B,A)[idx]
        P[idx]=mat._mv(self.inv.swapaxes(-2,-1),Pi)[idx]
        self.written=D.copy(),P.copy()
        return self

    def lift(self,displacement,momentum):
        """Return *increments* for the actual child coordinates.

        This map is local on a single slice. No collision impulse is
        resampled across a time level. Both streams receive the same dP
        so the relative momentum and relative position are unchanged.
        """
        self._check()
        if displacement.shape!=self.parent[0].shape or momentum.shape!=displacement.shape:
            raise ValueError('inconsistent parent lattice')
        A=mat._mv(self.inv,displacement)
        P=mat._mv(self.grid.ring.Q0.swapaxes(-2,-1),momentum)
        return {name:region.lift(A,P) for name,region in self.regions.items()}

    def audit(self):
        self.restrict()
        a,p=self.average
        r=self.remaining
        A,P=self.integrals
        inputs=tuple(sum((q.weights[:,None]*v).sum(axis=0) for q,v in
                         ((q,getattr(q,k)) for q in self.regions.values())) for k in ('D','P'))
        err=lambda a,b:_peak(np.sum(a,axis=(0,1,2,3))-b)
        d=(self.vol[...,None]*a-r[...,None]*self.parent[0])
        m=(self.vol[...,None]*p-r[...,None]*self.parent[1])
        return dict(s=self.s,parts={k:len(v.labels) for k,v in self.regions.items()},
            labels=sum(len(v.labels) for v in self.regions.values()),
            coverage=float(self.covered.sum()/self.vol.sum()),
            max_fraction=float(np.max(self.covered/self.vol)),
            cells=int(np.count_nonzero(self.covered)),d_peak=_peak(d),p_peak=_peak(m),
            displacement_error=err(d,inputs[0]),momentum_error=err(m,inputs[1]),
            displacement_local=_peak(d-A),momentum_local=_peak(m-P))
