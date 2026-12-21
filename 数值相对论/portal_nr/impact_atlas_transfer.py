"""Transfer a live central Collision on a tilted cut to its two lab banks.

Each material label has exactly one owner. Different phases or mixed-trace
quadrature streams are never merged by matching a spatial position. Events
are simultaneous on the central plateau, generally *not* simultaneous in T.
The packets are for pointwise transfer, not a new constant-T restart.
"""
from dataclasses import dataclass, fields
import numpy as np
if __package__:
    from .impact_atlas import Atlas,pullback,tensor,route_material
    from . import impact_material as mat, impact_geometry as geo
    from . import impact_trace, impact_oblique, impact_blocks, impact_bond, impact_contact
else:
    from impact_atlas import Atlas,pullback,tensor,route_material
    import impact_material as mat, impact_geometry as geo
    import impact_trace, impact_oblique, impact_blocks, impact_bond, impact_contact


@dataclass
class Field:
    index:np.ndarray
    event:np.ndarray
    g:np.ndarray
    dg:np.ndarray
    T:np.ndarray
    u:np.ndarray
    du:np.ndarray
    delta_T:np.ndarray


@dataclass
class Material:
    index:np.ndarray
    labels:np.ndarray     # (phase, incident side, signed s, theta, periodic phi)
    event:np.ndarray
    g:np.ndarray
    D:np.ndarray          # displacement on this frame's simultaneity plane
    v0:np.ndarray
    w:np.ndarray
    coeff:np.ndarray
    volume:np.ndarray
    slip:np.ndarray       # mixed internal xy coordinate on the original slice


@dataclass
class Streams:
    index:np.ndarray
    label:np.ndarray      # index of parent Material, invariant under routing
    branch:np.ndarray     # 0 bulk, 1 and 2 for the two first-layer quadratures
    weight:np.ndarray
    Q:np.ndarray
    v:np.ndarray
    P:np.ndarray
    T:np.ndarray
    heat:np.ndarray|None=None   # proper internal energy per stream, unchanged by boost

    def __post_init__(self):
        if self.heat is None:self.heat=np.zeros(len(self.index))
        if (self.heat.shape!=self.weight.shape or not np.isfinite(self.heat).all()
                or (self.heat<0.).any()):raise ValueError('invalid quadrature heat')


@dataclass
class Packet:
    host:int
    step:int
    s:float
    field:Field
    matter:Material
    streams:Streams
    basis:np.ndarray     # rows project physical momenta onto the original contact plane
    jump_factor:float=1. # sdot / projected velocity difference in the central chart

    def moments(self):
        """Regroup only after restoring the original central simultaneity."""
        if self.host:
            raise ValueError('different time slices for the two mixed streams')
        n=len(self.matter.index)
        if not np.array_equal(self.matter.index,np.arange(n)):
            raise ValueError('need a complete central label set')
        f=self.streams
        P=np.zeros((n,3))
        pi=np.zeros((n,len(self.basis)))
        np.add.at(P,f.label,f.weight[:,None]*f.P)
        a=f.branch==1
        jump=f.P[a]-P[f.label[a]]
        pi[f.label[a]]=f.weight[a,None]*(jump@self.basis.T)/self.jump_factor
        return P,pi


def _events(time,xyz):
    return np.column_stack((np.full(xyz.size//3,time),xyz.reshape(-1,3)))


def _check(m):
    if np.unique(m.index).size!=len(m.index) or len(np.unique(m.labels,axis=0))!=len(m.index):
        raise ValueError('duplicate physical material label')


def _stress(g,Q,v,m,j,h,heat=None):
    a=mat.evaluate(g,Q,v,m.w[j],m.coeff[j],m.labels[j,0],heat=heat)
    vol=abs(np.linalg.det(Q))*np.sqrt(-np.linalg.det(g))*h**2
    return (2./vol)[:,None,None]*(g@a.dg@g)


def _streams(c,matter,Q,v,P):
    m=c.material
    n=len(matter.index)
    index=np.arange(n)
    owner=index
    kind=np.zeros(n,dtype=np.int8)
    weight=np.ones(n)
    velocity=v.reshape(-1,3).copy()
    momentum=P.reshape(-1,3).copy()
    heat=np.zeros(n)
    if c.config.get('mixed'):
        first=index[::c.mesh.layers]
        owner=np.r_[index,first]
        kind[first]=1
        kind=np.r_[kind,np.full_like(first,2,dtype=np.int8)]
        weight[first]=impact_trace._B
        weight=np.r_[weight,np.full(len(first),1.-impact_trace._B)]
        tail=impact_oblique.tail(c.state)
        A,B=impact_oblique.split(m,P[...,0,:],tail[1])
        if c.config.get('thermal'):
            # The primary stream is the actual face. The additional
            # stream is the inner quadrature of the very same label.
            heat=tail[2].ravel().copy()
            inner=heat[first]
            heat[first]=tail[3].ravel()
        else:inner=heat[first]
        def solve(p,e):
            return mat.velocity(matter.g[first],Q.reshape(n,3,3)[first],p.reshape(-1,3),
                matter.w[first],matter.coeff[first],matter.labels[first,0],heat=e)-(
                np.broadcast_to(m.vround,v.shape).reshape(-1,3)[first])
        velocity[first]=solve(A,heat[first])
        velocity=np.concatenate((velocity,solve(B,inner)))
        heat=np.r_[heat,inner]
        momentum[first]=A.reshape(-1,3)
        momentum=np.concatenate((momentum,B.reshape(-1,3)))
    q=Q.reshape(-1,3,3)[owner]
    T=_stress(matter.g[owner],q,velocity,matter,owner,c.pair.h,heat)
    return Streams(np.arange(len(owner)),owner,kind,weight,q,velocity,momentum,T,heat)


def _labels(c):
    """Original geometric identifiers, independent of packet ordering."""
    m=c.material
    tag=np.empty(c.mesh.shape+(5,))
    tag[...,0]=m.sgn
    for i,side in enumerate((-1,1)):
        lab,_,valid=geo.frame(c.pair,0.,m.x[i],side)
        if not valid.all():
            raise ValueError('material identifier outside initial support')
        tag[:,i,...,1]=side
        tag[:,i,...,2:]=lab
    tag[...,4]%=2.*np.pi
    return tag.reshape(-1,5)


def capture(c,atlas):
    """Materialize live fields without modifying c, its stages or its caches."""
    if c.pair!=atlas.throat:
        raise ValueError('input must be a matching central collision')
    if np.max(abs(c.xyz[...,2]))>atlas.core:
        raise ValueError('central donor extends off the simultaneous plateau')
    return _snapshot(c,atlas.core)


def _snapshot(c,core=None):
    """Collect a local Collision, with all components in its native chart.

    A non-central donor is not a disk packet. Its data are remapped by
    impact_bridge_transfer before being sent to a curved collar.
    """
    m,t=c.material,c.t
    u,ut,D,dP=c.state[:4]
    g,xx,xyz=m.metric(t,D,u,c.origin,value_only=True,positions=True)
    if core is not None and np.max(abs(xyz[...,2]))>core:
        raise ValueError('material extends off the simultaneous plateau')
    P=m.p0+dP
    Q=m.q0+m.gradient(D,np.zeros_like(c.face))
    mixed=c.config.get('mixed',False)
    if mixed:
        tail=impact_oblique.tail(c.state)
        face,checks=impact_oblique.surface(m,t,g,Q,P,c.face.copy(),D,*tail[:2])
    else:
        face,checks=m.surface(t,g,Q,P,c.face.copy())
    Q[...,0,:,:]+=mat._outer(face,m.face_r)
    if not np.all(np.linalg.det(Q)*m.orientation>0.):
        raise ArithmeticError('inverted material in donor')
    if mixed:
        v,a,_,_,_=impact_oblique.matter(m,g,Q,P,tail[1],checks,*tail[2:])
    else:
        v=mat.velocity(g,Q,P,m.w,m.c,m.sgn)-m.vround
        a=mat.evaluate(g,Q,v,m.w,m.c,m.sgn)

    # Keep the incident part and every tiny perturbation separate under
    # the boost. Use the actual deposited conserved stress,
    # including bond and surface fluxes, rather than just the nodal stress.
    ra,rb=[geo.cold(c.pair,t,c.xyz,side) for side in (-1,1)]
    du=np.stack((ut,*np.gradient(u,c.mesh.dx,axis=(0,1,2),edge_order=2)),axis=-3)
    G=ra[0]+(rb[0]-geo.ETA)+u
    dG=ra[1]+rb[1]+du
    if c.config.get('conservative'):
        dense=c.density(xyz,xx,a.dg)
        if c.config.get('bonds'):
            paths=impact_contact.surface_flux(c,t,face,checks)
            if mixed:
                paths+=impact_oblique.return_flux(c,t,face,xyz,g,tail[1],checks)
            dense+=impact_bond.correction(c,t,D,face,a,xyz,metric=g,
                                          raw_add=paths)
        A,B=[(r[0],r[1][...,0,:,:],r[2],vel) for r,vel in
             ((ra,c.pair.v),(rb,-c.pair.v))]
        T,change,_=impact_blocks.flux(c,G,dG[...,0,:,:],dense,c.state[4],A,B)
    else:
        T,change=c.source(xyz,xx,a.dg,G,ra,rb)
    time=c.pair.contact+t
    events=_events(time,c.xyz)
    field=Field(np.arange(len(events)),events,G.reshape(-1,4,4),
                dG.reshape(-1,4,4,4),T.reshape(-1,4,4),u.reshape(-1,4,4).copy(),
                du.reshape(-1,4,4,4),change.reshape(-1,4,4))

    shape=D.shape[:-1]
    tag=_labels(c)
    n=tag.size//5
    basis=np.eye(3) if c.mesh.normal_inertia else impact_oblique.rotation(m)[:2]
    slip=np.zeros(shape+(len(basis),))
    if mixed:
        slip[...,0,:]=tail[0]
    def own(x,k=()):
        return np.broadcast_to(x,shape+k).reshape((n,)+k).copy()
    matter=Material(np.arange(n),tag.reshape(n,5),_events(time,xyz),g.reshape(n,4,4),
        D.reshape(n,3).copy(),own(m.v0,(3,)),own(m.w),own(m.c,(3,)),own(m.vol),slip.reshape(n,len(basis)))
    _check(matter)
    return Packet(0 if core is not None else 2,int(c.step),float(t),field,matter,_streams(c,matter,Q,v,P),
                  basis,impact_trace.jump_scale(m))


def _select(record,mask):
    return type(record)(*(getattr(record,f.name)[mask] for f in fields(record)))


def _convert(packet,atlas,host):
    """Lorentz transform data at fixed physical events, in either direction."""
    p=atlas.pair
    to_lab=packet.host==0
    if to_lab:
        L=p.boost(host)
        J=p.boost(-host)
        def convert(event):
            return atlas.event(packet.s,event[:,1:],host)[0]
    else:
        L=p.boost(-host)
        J=p.boost(host)
        def convert(event):
            s,xyz=atlas.inverse(event,host)
            if not np.allclose(s,packet.s,atol=4.e-15,rtol=2.e-15):
                raise ValueError('transferred events do not lie on the common slice')
            return np.column_stack((s+atlas.throat.contact,xyz))
    f,m,b=packet.field,packet.matter,packet.streams
    g,dg=pullback(f.g,f.dg,J)
    u,du=pullback(f.u,f.du,J)
    field=Field(f.index,convert(f.event),g,dg,tensor(f.T,J),u,du,tensor(f.delta_T,J))

    # Transform displacement relative to the *same* reference worldline at
    # the receiver event time. Its time component is not generally zero.
    V0=L[1:,0]+m.v0@L[1:,1:].T
    V0/=(L[0,0]+m.v0@L[0,1:])[:,None]
    D=m.D@L[1:,1:].T-(m.D@L[0,1:])[:,None]*V0
    labels=Material(m.index,m.labels,convert(m.event),tensor(m.g,J),D,V0,
                    m.w,m.coeff,m.volume,m.slip)
    j=np.searchsorted(m.index,b.label)
    if not np.array_equal(m.index[j],b.label):
        raise ValueError('missing parent label')
    # On readback derive velocities from the delivered momenta. An inert
    # copy of the original velocity would leave wrong momenta undetected.
    g=m.g[j]
    args=m.w[j],m.coeff[j],m.labels[j,0]
    v=b.v if to_lab else mat.velocity(g,b.Q,b.P,*args,heat=b.heat)
    _,Q,V,P=route_material(g,b.Q,v,*args,J,heat=b.heat)
    flow=Streams(b.index,b.label,b.branch,b.weight,Q,V,P,tensor(b.T,J),b.heat.copy())
    return Packet(host if to_lab else 0,packet.step,packet.s,field,labels,flow,
                  packet.basis.copy(),packet.jump_factor)


def send(snapshot,atlas):
    """Partition each material label once by its *current* signed xi."""
    if snapshot.host!=0:
        raise ValueError('expected central input')
    m=snapshot.matter
    _check(m)
    z=m.event[:,3]
    who=np.where(z==0.,-m.labels[:,1],-np.sign(z))
    # The cut has one field owner. Its other one-sided limit can be
    # obtained by changing the basis of the same event as needed.
    owner=np.where(snapshot.field.event[:,3]>=0.,-1,1)
    banks={}
    for host in (-1,1):
        part=Packet(0,snapshot.step,snapshot.s,_select(snapshot.field,owner==host),
              _select(m,who==host),_select(snapshot.streams,who[snapshot.streams.label]==host),
              snapshot.basis,snapshot.jump_factor)
        banks[host]=_convert(part,atlas,host)
    return banks


def _join(a,b):
    ids=np.concatenate((a.index,b.index))
    order=np.argsort(ids)
    if not np.array_equal(ids[order],np.arange(len(ids))):
        raise ValueError('duplicate or missing packet indices')
    return type(a)(*(np.concatenate((getattr(a,k.name),getattr(b,k.name)))[order]
                     for k in fields(a)))


def readback(banks,atlas):
    parts=[]
    for host in (-1,1):
        if banks[host].host!=host:
            raise ValueError('wrong bank in packet')
        parts.append(_convert(banks[host],atlas,host))
    a,b=parts
    if a.jump_factor!=b.jump_factor:
        raise ValueError('different surface quadratures in the two banks')
    if a.step!=b.step or a.s!=b.s or not np.array_equal(a.basis,b.basis):
        raise ValueError('asynchronous banks')
    m=_join(a.matter,b.matter)
    _check(m)
    return Packet(0,a.step,a.s,_join(a.field,b.field),m,_join(a.streams,b.streams),
                  a.basis,a.jump_factor)


def _peak(x):
    return float(np.max(abs(x),initial=0.))


def audit(c,atlas=None):
    """JSON-ready nonzero transfer and independent constitutive checks."""
    a=Atlas.from_throat(c.pair) if atlas is None else atlas
    original=capture(c,a)
    banks=send(original,a)
    back=readback(banks,a)
    def compare(old,new,names):
        return {key:_peak(getattr(new,key)-getattr(old,key)) for key in names.split()}
    field=compare(original.field,back.field,'event g dg T u du delta_T')
    matter=compare(original.matter,back.matter,'labels event g D v0 slip')
    flow=compare(original.streams,back.streams,'Q v P T heat')
    P,pi=back.moments()
    matter['P']=_peak(P.reshape(c.material.p0.shape)-(c.material.p0+c.state[3]))
    if c.config.get('mixed'):
        matter['pi']=_peak(pi.reshape(c.mesh.shape+(len(back.basis),))[...,0,:]-impact_oblique.tail(c.state)[1])
    def summary(part):
        m,b=part.matter,part.streams
        j=np.searchsorted(m.index,b.label)
        T=_stress(m.g[j],b.Q,b.v,m,j,a.pair.h,b.heat)
        V=mat.velocity(m.g[j],b.Q,b.P,m.w[j],m.coeff[j],m.labels[j,0],heat=b.heat)
        return dict(labels=len(m.index),streams=len(b.index),cells=len(part.field.index),
                    u=_peak(part.field.u),du=_peak(part.field.du),delta_T=_peak(part.field.delta_T),
                    D=_peak(m.D),time_span=float(np.ptp(m.event[:,0])),
                    stress_relative=_peak(T-b.T)/_peak(b.T),velocity_error=_peak(V-b.v))
    return dict(step=original.step,s=original.s,labels=len(back.matter.index),
                streams=len(back.streams.index),mixed=bool(c.config.get('mixed')),
                banks={str(h):summary(part) for h,part in banks.items()},
                field_error=field,material_error=matter,stream_error=flow)


if __name__=='__main__':
    import json,sys
    if __package__:
        from .impact_solver import Collision
    else:
        from impact_solver import Collision
    for name in sys.argv[1:]:
        print(json.dumps(dict(checkpoint=name,**audit(Collision.load(name))),
                         ensure_ascii=False,allow_nan=False,indent=2))
