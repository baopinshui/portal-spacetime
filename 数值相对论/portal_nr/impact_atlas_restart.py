"""Redistribute a loaded common-s slice and resume on its original lattice.

The two lab banks each own a disjoint subset of the same tilted slice.
The oriented volume element is that of the original s-grid. Thus the
charge dSigma_mu delta T^{mu a} transforms on its free index only.
Taking a lab-time row would silently change the physical hypersurface.
"""
from copy import deepcopy
from dataclasses import dataclass
import numpy as np
if __package__:
    from . import impact_atlas_transfer as tr,impact_solver as solver,impact_io
else:
    import impact_atlas_transfer as tr,impact_solver as solver,impact_io


@dataclass
class Bank:
    config:dict
    data:tr.Packet
    charge:np.ndarray
    memory:np.ndarray
    dp:np.ndarray
    pi:np.ndarray
    predictor:np.ndarray
    clock:tuple


def split(c,atlas=None):
    """Pack a completed mixed compatible RK step. No mutable donor needed."""
    if not (c.config.get('compatible') and c.config.get('mixed') and c.mesh.tangent):
        raise ValueError('need the common throat history and mixed surface')
    a=tr.Atlas.from_throat(c.pair) if atlas is None else atlas
    cfg=c.config
    if cfg.get('thermal'):
        cfg=dict(cfg,contact_memory=getattr(c.material,'contact_memory',[[],[]]))
    pieces=tr.send(tr.capture(c,a),a)
    banks={}
    for side,p in pieces.items():
        i=p.field.index
        j=p.matter.index
        k=j[j%c.mesh.layers==0]//c.mesh.layers
        # I_i is a history of the original directional stencil, not a
        # spacetime vector. Keep dP as a canonical residual in that basis
        # so an exactly cold cell does not acquire momentum on subtraction.
        banks[side]=Bank(deepcopy(cfg),p,
            c.state[4].reshape(-1,4)[i]@a.pair.boost(side).T,
            c.state[5].reshape(-1,3)[i],c.state[3].reshape(-1,3)[j],
            c.state[7].reshape(-1,c.state[7].shape[-1])[k],c.face.reshape(-1,3)[k],(a.core,a.shoulder))
    return banks


def join(banks):
    """Reassemble a conforming slice, keeping metric jets and both streams."""
    if set(banks)!=set((-1,1)) or banks[-1].config!=banks[1].config:
        raise ValueError('need both banks on the same grid')
    cfg=banks[-1].config
    if banks[-1].clock!=banks[1].clock:raise ValueError('different physical slices')
    core,shoulder=banks[1].clock
    c=solver.Collision.from_layout(cfg)
    a=tr.Atlas.from_throat(c.pair,core=core,shoulder=shoulder)
    p=tr.readback({i:b.data for i,b in banks.items()},a)
    c.t,c.step=p.s,p.step
    u,ut,D,dp,M,I,slip,pi=c.state[:8]
    basis=np.eye(3) if c.mesh.normal_inertia else solver.impact_oblique.rotation(c.material)[:2]
    if (len(p.field.index)!=u.size//16 or len(p.matter.index)!=D.size//3 or
            not np.allclose(p.field.event[:,1:],c.xyz.reshape(-1,3),rtol=0.,atol=5.e-14) or
            not np.array_equal(p.basis,basis) or
            p.jump_factor!=solver.impact_trace.jump_scale(c.material)):
        raise ValueError('incompatible physical slice')
    labels=np.arange(len(p.matter.index))
    first=labels[::c.mesh.layers]
    expected=np.zeros_like(labels)
    expected[first]=1
    branch=np.r_[expected,np.full_like(first,2)]
    weights=np.asarray([1.,solver.impact_trace._B,1.-solver.impact_trace._B])[branch]
    if (not np.array_equal(p.matter.labels,tr._labels(c))
        or not np.array_equal(p.streams.branch,branch)
        or not np.array_equal(p.streams.label,np.r_[labels,first])
        or not np.array_equal(p.streams.weight,weights)):
        raise ValueError('unexpected labels or quadrature weights')
    if cfg.get('thermal'):
        # One bulk entry per label, plus the second stream on layer 0.
        # Recover each proper energy without averaging or inverting it.
        heat,face=c.state[8:]
        e=p.streams.heat
        face[:]=e[first].reshape(face.shape)
        heat[:]=e[:len(labels)].reshape(heat.shape)
        heat[...,0]=e[len(labels):].reshape(face.shape)
        c.material.contact_memory=deepcopy(cfg['contact_memory'])
    elif p.streams.heat.any():raise ValueError('nonzero heat on a cold mesh')
    u[:]=p.field.u.reshape(u.shape)
    ut[:]=p.field.du[:,0].reshape(ut.shape)
    D[:]=p.matter.D.reshape(D.shape)
    slip[:]=p.matter.slip[::c.mesh.layers].reshape(slip.shape)
    for side,b in banks.items():
        i=b.data.field.index
        j=b.data.matter.index
        k=j[j%c.mesh.layers==0]//c.mesh.layers
        if (b.charge.shape!=(len(i),4) or b.memory.shape!=(len(i),3) or
                b.dp.shape!=(len(j),3) or b.pi.shape!=(len(k),len(basis)) or b.predictor.shape!=(len(k),3)):
            raise ValueError('inconsistent bank fields')
        M.reshape(-1,4)[i]=b.charge@a.pair.boost(-side).T
        I.reshape(-1,3)[i]=b.memory
        dp.reshape(-1,3)[j]=b.dp
        pi.reshape(-1,len(basis))[k]=b.pi
        c.face.reshape(-1,3)[k]=b.predictor
    P,relative=p.moments()
    # A second material readback reconstructs the canonical momenta from
    # the received lab state. Neither inverse boost is used to seed noise.
    if (not np.allclose(P.reshape(dp.shape),c.material.p0+dp,rtol=2.e-11,atol=2.e-12)
            or not np.allclose(relative[::c.mesh.layers].reshape(pi.shape),pi,rtol=2.e-11,atol=2.e-12)):
        raise ValueError('bank momenta disagree with transported material')
    impact_io._validate(cfg,c.t,c.step,c.state,c.face)
    c.trace_monitor=True
    return c


def audit(path,dt):
    """Compare one genuine advance against a bank handoff at the same event."""
    c=solver.Collision.load(path)
    c.trace_monitor=True
    banks=split(c)
    a=join(banks)
    def compare():
        names=impact_io._names(c.config)
        return dict(zip(names,(float(abs(x-y).max()) for x,y in
                   zip((*c.state,c.face),(*a.state,a.face)))))
    start=c.t
    initial=compare()
    if not 0.<dt or start+dt>c.limit:raise ValueError('step exceeds original chart')
    advances=[x.advance(start+dt,cfl=.2) for x in (c,a)]
    if c.t!=a.t or c.t!=start+dt:raise ValueError('choose a common shorter diagnostic step')
    r,s=c.report(),a.report()
    return dict(source=str(path),start=start,end=c.t,step=c.step,
                source_error=[float(abs(x-y).max()) for x,y in zip(c.last_source,a.last_source)]
                             if c.config.get('bonds') else None,
                bank_counts={i:[len(b.data.field.index),len(b.data.matter.index)]
                             for i,b in banks.items()},before=initial,after=compare(),
                impulse_delta=(np.array(advances[1]['impulse'])-advances[0]['impulse']).tolist(),
                contacts=[r['contacts'],s['contacts']],gap=[r['gap'],s['gap']],
                face_speed=[r['instant_face_speed'],s['instant_face_speed']])
