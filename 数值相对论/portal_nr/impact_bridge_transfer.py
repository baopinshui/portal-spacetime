"""Nonlinear pullback of a live first-contact snapshot onto the collar.

The central incident body has reached the *disk* of its host. The outer
bodies meet at the two *rim* crossings. Distinguish these maps even if a
Cartesian coordinate happens to have the same value. Retain both streams
of the first prism and one copy of the actual conserved Eulerian source.
No interpolation or modification of an evolved state in this module.
"""
from dataclasses import dataclass
import numpy as np
if __package__:
    from . import impact_atlas_transfer as tr, impact_bridge as bridge
    from . import impact_atlas as at,impact_geometry as geo
else:
    import impact_atlas_transfer as tr, impact_bridge as bridge
    import impact_atlas as at,impact_geometry as geo


@dataclass
class Patch:
    s:float
    step:int
    host:int
    field:tr.Field
    material:tr.Material
    streams:tr.Streams
    charge:np.ndarray
    measure:np.ndarray
    joint_delta:np.ndarray
    joint_derivative:np.ndarray

    def validate(self,rim):
        """Check independently from the collar reference and phase action."""
        m=self.material
        r=self.streams
        i=np.searchsorted(m.index,r.label)
        v=tr.mat.velocity(m.g[i],r.Q,r.P,m.w[i],m.coeff[i],m.labels[i,0],heat=r.heat)
        H=tr._stress(m.g[i],r.Q,v,m,i,rim.h,r.heat)
        f=self.field
        if self.host:
            G,d,T,_=rim.reference(f.event[...,1:])
        else:
            G,d,T=geo.ETA,0.,0.
        peak=tr._peak
        return dict(labels=len(m.index),streams=len(i),cells=len(f.index),
                    velocity_error=peak(v-r.v),stress_relative=peak(H-r.T)/peak(r.T),
                    metric=peak(G+f.u-f.g),derivative=peak(d+f.du-f.dg),
                    source=peak(T+f.delta_T-f.T),
                    incoming_u=peak(self.joint_delta),incoming_du=peak(self.joint_derivative),
                    measure_min=float(self.measure.min()),measure_max=float(self.measure.max()))


def _map(rim,E,host,s):
    if host:
        t,X,I,K=rim.inverse(E,host)
        _,J,H=rim.event(t,X,host)
    else:
        # The Cartesian disk contains the rotation axis. Keep this
        # chart there, never assign an azimuth to an axial grid point.
        t,X=rim.atlas.inverse(E)
        _,J,H=rim.atlas.event(t,X)
        I,_=at.inverse_jet(J,H)
    if (not np.allclose(t,s,atol=3.e-15,rtol=0.) or
            not np.allclose(J[...,0,1:],0.,atol=1.e-14,rtol=0.)):
        raise ValueError('a tilted donor requires a spacetime history')
    return np.column_stack((np.full(len(E),s),X)),I,J,H


def deliver(c,rim=None):
    """Return disjoint node sets, in (s, x, h theta, R phi) or disk coordinates.

    For a central event the host index is 0. For outer events the sign
    of Z assigns field ownership. Material remains identified by its
    original incident label irrespective of current Eulerian ownership.
    Contact points on opposite sides may have two collar coordinates.
    They must still be paired at their original common lab event.
    """
    central=bool(c.mesh.tangent)
    if rim is None:
        rim=bridge.Rim(at.Atlas.from_throat(c.pair) if central else at.Atlas(c.pair))
    if c.pair!=(rim.atlas.throat if central else rim.pair):
        raise ValueError('wrong receiving geometry')
    if central:
        raw=tr.capture(c,rim.atlas)
        s=c.t
    else:
        raw=tr._snapshot(c)
        s=float(rim.exterior_s(c.t))
    pieces={}
    for host in ((0,) if central else (-1,1)):
        ef=np.ones(len(raw.field.index),bool) if central else (
            np.where(raw.field.event[:,3]>=0.,1,-1)==host)
        em=np.ones(len(raw.matter.index),bool) if central else raw.matter.labels[:,1]==host
        f,m=tr._select(raw.field,ef),tr._select(raw.matter,em)
        r=tr._select(raw.streams,em[raw.streams.label])
        E,I,J,H=_map(rim,f.event,host,s)
        G,d=at.pullback(f.g,f.dg,J,H)
        # delta g on the rim also contains the other incoming background.
        # Keep the much smaller joint remainder separately for exact reuse.
        u,du=at.pullback(f.u,f.du,J,H)
        dh,ddh,dT=u.copy(),du.copy(),at.tensor(f.delta_T,J)
        for side in ((-1,1) if central else (-host,)):
            g0,d0,T0=geo.cold(c.pair,c.t,f.event[:,1:],side)
            a,b=at.pullback(g0-geo.ETA,d0,J,H)
            dh+=a
            ddh+=b
            dT+=at.tensor(T0,J)
        fields=tr.Field(f.index,E,G,d,at.tensor(f.T,J),dh,ddh,dT)
        # Surface flux dSigma_mu*S^{mu a} times volume transforms only
        # in the free index. Measure is the corresponding collar volume.
        volume=c.mesh.dx**3
        measure=abs(np.linalg.det(I[:,1:,1:]))*volume
        charge=None
        if c.config.get('conservative'):
            M=c.state[4].reshape(-1,4)[ef]
            charge=np.einsum('nij,nj->ni',I,M)*volume

        F,I,J,_=_map(rim,m.event,host,s)
        # Transform the actual and the reference event separately. The
        # displacement in a nonlinear chart is not a tangent vector.
        origin=m.event.copy()
        origin[:,1:]-=m.D
        F0,I0,_,_=_map(rim,origin,host,s)
        D=F[:,1:]-F0[:,1:]
        if host:
            period=2.*np.pi*rim.pair.R
            D[:,2]-=np.rint(D[:,2]/period)*period
        else:
            D=m.D.copy()
        moving=I0[...,0]+np.einsum('nij,nj->ni',I0[:,:,1:],m.v0)
        v0=moving[:,1:]/moving[:,:1]
        matter=tr.Material(m.index,m.labels,F,at.tensor(m.g,J),D,v0,m.w,m.coeff,m.volume,m.slip)
        i=np.searchsorted(m.index,r.label)
        _,Q,v,P=at.route_material(m.g[i],r.Q,r.v,m.w[i],m.coeff[i],m.labels[i,0],J[i],heat=r.heat)
        streams=tr.Streams(r.index,r.label,r.branch,r.weight,Q,v,P,at.tensor(r.T,J[i]),r.heat.copy())
        pieces[host]=Patch(s,c.step,host,fields,matter,streams,charge,measure,u,du)
    return pieces


def audit(c):
    rim=bridge.Rim(at.Atlas.from_throat(c.pair) if c.mesh.tangent else at.Atlas(c.pair))
    pieces=deliver(c,rim)
    report={}
    for name,N in [('field',np.prod(c.xyz.shape[:3])),('material',np.prod(c.mesh.shape))]:
        idx=np.concatenate([getattr(x,name).index for x in pieces.values()])
        if not np.array_equal(np.sort(idx),np.arange(N)):
            raise ArithmeticError('duplicate or missing physical owners')
    for host,piece in pieces.items():
        errors=piece.validate(rim)
        e,J,H=(rim if host else rim.atlas).event(piece.s,piece.field.event[:,1:],host)
        I,K=at.inverse_jet(J,H)
        u,d=at.pullback(piece.joint_delta,piece.joint_derivative,I,K)
        i=piece.field.index
        errors.update(u_back=tr._peak(u-c.state[0].reshape(-1,4,4)[i]),
                      ut_back=tr._peak(d[:,0]-c.state[1].reshape(-1,4,4)[i]))
        if piece.charge is not None:
            M=np.einsum('nij,nj->ni',J,piece.charge)/c.mesh.dx**3
            errors.update(charge_back=tr._peak(M-c.state[4].reshape(-1,4)[i]))
        report[str(host)]=errors
    return dict(step=c.step,s=next(iter(pieces.values())).s,banks=report)


if __name__=='__main__':
    import sys,json
    if __package__:from .impact_solver import Collision
    else:from impact_solver import Collision
    for path in sys.argv[1:]:
        print(json.dumps(audit(Collision.load(path)),indent=2,allow_nan=False))
