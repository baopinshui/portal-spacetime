"""A partial simultaneous laboratory slice from two tilted material packets.

Match physical labels, use T as the Hermite variable of each centroid
worldline and differentiate at fixed T with respect to material labels.
Mixed quadratures share a central centroid and deformation, but have
different velocities. Do not average lab velocities with rest weights.
The returned stresses are nodal physical phase stresses. The grid's
conserved energy and bond fluxes are separate dynamical quantities.
"""
from dataclasses import dataclass
import numpy as np
if __package__:
    from . import impact_atlas_transfer as transfer, impact_material as mat
    from .impact_atlas import Atlas,_basis
else:
    import impact_atlas_transfer as transfer, impact_material as mat
    from impact_atlas import Atlas,_basis


def _outer(x,y):
    return x[...,None]*y[...,None,:]


def _mv(A,x):
    return (A@x[...,None])[...,0]


def _velocity(L,v):
    scale=L[:,0,0]+np.einsum('ni,ni->n',L[:,0,1:],v)
    if not np.all(scale>0.):
        raise ArithmeticError('nonmonotone material time transformation')
    return (L[:,1:,0]+_mv(L[:,1:,1:],v))/scale[:,None],scale


def _keys(labels):
    rows=np.ascontiguousarray(labels,dtype=np.float64)
    if not np.isfinite(rows).all():
        raise ValueError('invalid physical labels')
    return rows.view(np.dtype([(str(i),'f8') for i in range(5)])).ravel()


def _cut(x,y,v,w,h):
    """Check both stationary points of signed inward distance on 0<u<1."""
    # d/du of the cubic equals a*u²+b*u+c. The stable quadratic formula
    # also gives the linear root when a=0, for b nonzero.
    a=3.*(2.*(x-y)+h*(v+w))
    b=2.*(3.*(y-x)-h*(2.*v+w))
    c=h*v
    disc=b*b-4.*a*c
    q=-.5*(b+np.copysign(np.sqrt(disc,where=disc>=0.,out=np.zeros_like(disc)),b))
    cut=np.zeros(len(x),bool)
    for r,d in ((q,a),(c,q)):
        u=np.divide(r,d,where=(d!=0.)&(disc>=0.),out=np.zeros_like(x))
        live=(u>0.)&(u<1.)
        t=u[live]
        minimum=x[live]+t*(c[live]+t*(.5*b[live]+t*a[live]/3.))
        cut[live]|=minimum<=0.
    return cut


@dataclass
class Slice:
    host:np.ndarray
    source:np.ndarray     # material indices of the left packet
    matter:transfer.Material
    streams:transfer.Streams
    velocity:np.ndarray   # centroid dX/dT
    coverage:dict


class _End:
    def __init__(self,banks,a):
        central=transfer.readback(banks,a)
        self.s=central.s
        self.basis=central.basis
        self.jump_factor=central.jump_factor
        self.lab=m=transfer._join(banks[-1].matter,banks[1].matter)
        self.host=host=np.empty(len(m.index),dtype=np.int8)
        for bank in (-1,1):
            host[banks[bank].matter.index]=bank
        self.xi=central.matter.event[:,3]
        self.Q=np.empty((len(host),3,3))
        self.jump=np.zeros((len(host),3))
        self.nu=np.zeros_like(self.jump)
        self.beta=np.ones(len(host))
        b=central.streams
        main=b.branch!=2
        self.heat=np.zeros((len(host),2))
        self.heat[b.label,(b.branch==2).astype(int)]=b.heat
        if not np.array_equal(np.sort(b.label[main]),m.index):
            raise ValueError('missing or duplicate primary streams')
        self.Q[b.label[main]]=b.Q[main]
        self.beta[b.label[main]]=b.weight[main]
        np.add.at(self.nu,b.label,b.weight[:,None]*b.v)
        np.add.at(self.jump,b.label,(np.where(b.branch==1,1.,np.where(main,0.,-1.)))[:,None]*b.v)
        if not np.allclose(self.Q[b.label],b.Q,atol=4.e-13,rtol=4.e-13):
            raise ValueError('mixed streams disagree on the central deformation')
        self.U,self.rate=_velocity(a.pair.boost(host),self.nu)


class Slab:
    """Index a pair of transfer.send results once for repeated lab queries.

    Without the optional endpoint Q rates only the two packet deformations
    are known. Their secant supplies the material derivatives of velocity.
    Rates, when supplied, are dQ/dtau for each central label at each end.
    For inertial faces provide accepted step reports in advances. A jump
    inside a time slab cannot be reconstructed from the two outer traces.
    """
    def __init__(self,left,right,atlas=None,*,rates=None,advances=None):
        self.atlas=a=Atlas() if atlas is None else atlas
        self.l=l=_End(left,a)
        self.r=r=_End(right,a)
        self.dt=r.s-l.s
        if not self.dt>0.:
            raise ValueError('material snapshots must increase in central time')
        if len(l.basis)==3 or len(r.basis)==3:
            n=right[1].step-left[1].step
            if advances is None or len(advances)!=n or n<1:
                raise ValueError('inertial surface interpolation needs the intervening step reports')
            if not np.isclose(sum(q['dt'] for q in advances),self.dt,rtol=2.e-13,atol=1.e-17):
                raise ValueError('event history and packet times disagree')
            for q in advances:
                if not q.get('analytic_incoming') and q.get('impact_events')!=[0,0]:
                    raise ValueError('cannot interpolate material across discrete impact events')
        _,i,j=np.intersect1d(_keys(l.lab.labels),_keys(r.lab.labels),
                             assume_unique=True,return_indices=True)
        k=np.argsort(i)
        i,j=i[k],j[k]
        different=l.host[i]!=r.host[j]
        self.crossings=l.lab.labels[i[different]].copy()
        self.counts=dict(left=len(l.host),right=len(r.host),common=len(i),
            only_left=len(l.host)-len(i),only_right=len(r.host)-len(i),
            changed_bank=len(self.crossings))
        i,j=i[~different],j[~different]
        same=(l.beta[i]==r.beta[j])&(l.lab.w[i]==r.lab.w[j])
        same&=np.all(l.lab.coeff[i]==r.lab.coeff[j],axis=1)
        same&=l.lab.volume[i]==r.lab.volume[j]
        if l.jump_factor!=r.jump_factor:
            # A bulk-only label has no relative coordinate.
            same&=l.beta[i]==1.
        if not np.array_equal(l.basis,r.basis):
            same[:]=False
        self.counts['changed_quadrature']=int((~same).sum())
        i,j=i[same],j[same]
        h=r.lab.event[j,0]-l.lab.event[i,0]
        if not np.all(h>0.):
            raise ValueError('nonmonotone laboratory times for a material label')
        m=l.host[i]
        cut=_cut(-m*l.xi[i],-m*r.xi[j],-m*l.nu[i,2]/l.rate[i],-m*r.nu[j,2]/r.rate[j],h)
        self.turning=l.lab.labels[i[cut]].copy()
        self.counts['interior_cut']=int(cut.sum())
        self.i,self.j=i[~cut],j[~cut]
        self.rates=rates
        if rates is not None and (len(rates)!=2 or rates[0].shape!=l.Q.shape or rates[1].shape!=r.Q.shape):
            raise ValueError('expected a central Q rate per material label at both ends')

    def sample(self,T):
        """One lab T for both banks. Uncovered labels are counted and omitted."""
        if np.ndim(T)!=0 or not np.isfinite(T):
            raise ValueError('need one finite laboratory time')
        return self.sample_events(np.full(len(self.l.host),float(T)))

    def sample_events(self,times):
        """Individual lab event times indexed in the left packet, for audit."""
        l,r=self.l,self.r
        if np.shape(times)!=l.host.shape or not np.isfinite(times).all():
            raise ValueError('expected one finite lab time per left label')
        t=np.asarray(times)[self.i]
        t0,t1=l.lab.event[self.i,0],r.lab.event[self.j,0]
        live=(t>=t0)&(t<=t1)
        i,j=self.i[live],self.j[live]
        host=l.host[i]
        coverage=dict(self.counts,too_early=int((t<t0).sum()),too_late=int((t>t1).sum()),
                      covered=len(i),uncovered=len(l.host)-len(i),
                      minus=int((host==-1).sum()),plus=int((host==1).sum()))
        if not len(i):
            empty=transfer._select(l.lab,i)
            streams=transfer.Streams(*(np.empty((0,)+shape,dtype=int if k<3 else float)
                        for k,shape in enumerate(((),(),(),(),(3,3),(3,),(3,),(4,4)))))
            return Slice(host,i,empty,streams,np.empty((0,3)),coverage)
        t,t0,t1=t[live],t0[live],t1[live]
        h=(t1-t0)[:,None]
        u=(t-t0)[:,None]/h
        (w0,w1,w2,w3),(d0,d1,d2,d3)=_basis(u)
        # Evaluate the small displacement instead of differencing O(1)
        # lab positions over an O(1e-5) interval.
        v0=l.lab.v0[i]
        A,B=l.lab.D[i],r.lab.D[j]
        f,g=l.U[i]-v0,r.U[j]-v0
        D=A+w2*(B-A)+h*(w1*f+w3*g)
        U=v0+d2*(B-A)/h+d1*f+d3*g
        X=l.lab.event[i,1:]+(t-t0)[:,None]*v0+(D-A)
        p=self.atlas.pair
        L=p.boost(host)
        nu,_=_velocity(p.boost(-host),U)
        # tau(T)-tau0 from the same worldline, with differences kept small.
        dX=(t-t0)[:,None]*v0+(D-A)
        frac=p.gamma*((t-t0)+host*p.v*dX[:,2])/self.dt
        frac=np.where(t==t0,0.,np.where(t==t1,1.,frac))
        if np.any((frac<0.)|(frac>1.)):
            raise ArithmeticError('sample leaves its central time interval')
        # At fixed T, du/dX= -((1-u) A0 + u A1)/h. Omitting this term
        # would differentiate a tilted packet instead of a lab slice.
        q0,q1=l.Q[i],r.Q[j]
        secant=(q1-q0)/self.dt
        dq0,dq1=(secant,secant) if self.rates is None else (self.rates[0][i],self.rates[1][j])
        Z=L[:,1:,1:]
        c=L[:,0,1:]
        def projected(v):
            return Z-_outer(v,c)
        a0,a1=_mv(q0.transpose(0,2,1),c),_mv(q1.transpose(0,2,1),c)
        du0=projected(l.U[i])@dq0/l.rate[i,None,None]
        du1=projected(r.U[j])@dq1/r.rate[j,None,None]
        q=Z@(w0[...,None]*q0+w2[...,None]*q1)
        q+=h[...,None]*(w1[...,None]*du0+w3[...,None]*du1)
        q+=_outer(w1*l.U[i]+w3*r.U[j],a1-a0)-_outer(U,(1.-u)*a0+u*a1)
        rest=np.linalg.solve(projected(U),q)
        if not np.all(np.linalg.det(rest)*np.linalg.det(q0)>0.):
            raise ArithmeticError('folded interpolated material')
        # One packet provides no metric time jet at a material label.
        # Use its live endpoint values on this label, never a cold reset.
        metric=l.lab.g[i]+u[...,None]*(r.lab.g[j]-l.lab.g[i])
        jump=l.jump[i]+frac[:,None]*(r.jump[j]-l.jump[i])
        (c0,c1,c2,c3),_=_basis(frac[:,None])
        slip=(c0*l.lab.slip[i]+c2*r.lab.slip[j]+
              (self.dt*l.jump_factor)*(c1*l.jump[i]+c3*r.jump[j])@l.basis.T)
        matter=transfer.Material(np.arange(len(i)),l.lab.labels[i],np.column_stack((t,X)),
                  metric,D,v0,l.lab.w[i],l.lab.coeff[i],l.lab.volume[i],slip)
        # Lab simultaneity acts separately on each stream prior to taking
        # stress moments. Averaging branch Q or v here would lose the mode.
        beta=l.beta[i]
        split=np.nonzero(beta!=1.)[0]
        ids=np.r_[matter.index,split]
        kind=np.r_[np.where(beta==1.,0,1),np.full(len(split),2,dtype=int)]
        weights=np.r_[beta,1.-beta[split]]
        factors=np.r_[1.-beta,-beta[split]]
        vb=nu[ids]+factors[:,None]*jump[ids]
        velocity,_=_velocity(L[ids],vb)
        Q=(Z[ids]-_outer(velocity,c[ids]))@rest[ids]
        G=metric[ids]
        # Slabs with impacts are rejected at construction. Interpolate
        # only between accepted endpoint quadratures of the same label.
        e=(1.-frac[:,None])*l.heat[i]+frac[:,None]*r.heat[j]
        heat=e[ids,(kind==2).astype(int)]
        action=mat.evaluate(G,Q,velocity,matter.w[ids],matter.coeff[ids],matter.labels[ids,0],heat=heat)
        vol=abs(np.linalg.det(Q))*np.sqrt(-np.linalg.det(G))*p.h**2
        stress=(2./vol)[:,None,None]*(G@action.dg@G)
        streams=transfer.Streams(np.arange(len(ids)),ids,kind,weights,Q,velocity,action.p,stress,heat)
        return Slice(host,i,matter,streams,U,coverage)
