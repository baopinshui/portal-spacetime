"""Small transfer diagnostics. No production trajectory. Units use c=1."""
import json
import argparse
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_bridge_grid as b,impact_bridge_transfer as packets,impact_solver
else:
    import impact_bridge_grid as b,impact_bridge_transfer as packets,impact_solver


def pulse(n,sign=1,nz=1,elapsed=.58):
    """Probe dynamics across the curved region. This is not collision data."""
    if sign not in (-1,1):raise ValueError('incident sign')
    q=b.Collar(n=n,nz=nz,guard=int(1.6*n),s=-1.)
    m=q.ring
    x,y,z=np.moveaxis(m.xyz,-1,0)
    r=((sign*x-.231)/.067)**2+((y+.211)/.074)**2
    v=np.zeros_like(m.p0)
    # Synthetic signed torsional velocity in one phase to expose a bad
    # transfer, on an otherwise cold isolated collar. Initial constraints
    # are not solved for this artificial pulse. No light ray is prescribed.
    v[0,...,2]=1.e-6*np.where(r<1.,(1.-r)**4,0.)/q.basis[3,3]
    q.state[-1][:]=b.mat.evaluate(m.g0,m.Q0,v,m.w,m.coeff,m.sign).p-m.p0
    a=b.Banks(q)
    end=a.s+elapsed
    if np.any(v[:,x*sign<=0.]):raise ValueError('pulse on receiving bank')
    count={str(k):int((a.owner==k).sum()) for k in (-1,0,1)}
    peak={}
    while a.s<end:
        row=a.advance(end,cfl=.54)
        for key,value in row.items():
            if key!='s':peak[key]=max(value,peak.get(key,0.))
    q=a.commit()
    u,ut,D,P=q.state
    metric=b.at.tensor(u,q.inv)
    disp=D@q.basis[1:,1:]
    return dict(n=n,nz=nz,sign=sign,dx=q.dx,s=q.s,steps=q.steps,owners=count,
               reference_error=m.source_error,
               seed=b._peak(v@q.basis[1:,1:]),peak=peak,
               received_lab_metric=b._peak(a.state[1-sign][0]),
               received_metric=b._peak(metric[a.owner==-sign]),
               opposite_displacement=b._peak(disp[:,sign*x<-.06]))


def receive(c):
    """Same-event transfer from exterior shared clock on the two overlaps."""
    h=b.at.History(c)
    a=b.at.Atlas(c.pair)
    q=b.Collar(b.bridge.Rim(a),n=24,nz=6,guard=5,s=float(a.from_external(c.t)))
    grid=b.Banks(q)
    received={}
    for host in (-1,1):
        owned=(grid.owner==host)&(q.xyz[...,1]<0.)
        E,J,_=q.rim.event(grid.s,q.xyz[owned]@q.basis[1:,1:],host)
        z=(E[:,1:]-h.origin)/h.dx
        inside=np.all((z>=2.)&(z<=np.array(h.shape[:3])-3.),axis=1)
        if not inside.any():raise ValueError('empty bank overlap')
        mask=owned.copy()
        mask[owned]=inside
        grid.receive(h,host,mask)
        event=E[inside]
        u,du=h.sample(event,residual=True)
        other,od,_=b.inc.cold(c.pair,c.t,event[:,1:],-host)
        got=grid.state[host+1][:,mask[grid.owner==host]]
        expected=u+(other-b.inc.ETA)
        transport=lambda v:np.einsum('ni,niab->nab',J[inside,:,0],v)
        direct=transport(du+od)
        # Only same-bank nodes are owned here. Opposite-side overlap
        # images are useful for comparison of ghost stencils only.
        local=host*event[:,3]>=0.
        received[str(host)]=dict(count=int(mask.sum()),owned=int(local.sum()),
           u=b._peak(u),ut=b._peak(transport(du)),other=b._peak(other-b.inc.ETA),
           other_t=b._peak(transport(od)),error=b._peak(got[0]-expected),
           derivative=b._peak(got[1]-direct),owned_error=b._peak((got[0]-expected)[local]),
           owned_derivative=b._peak((got[1]-direct)[local]))
    return received


def run(root):
    cases=('face_out/checkpoint_00000090','face_fitted15/checkpoint_00000097',
           'v12/post97/checkpoint_00000100')
    report={}
    for path in cases:
        c=impact_solver.Collision.load(root/(path+'.npz'))
        d=packets.audit(c)
        if not c.mesh.tangent:d['grid']=receive(c)
        report[path]=d
    return dict(transfers=report,pulse=[pulse(12),pulse(16,-1)])


def probe(root,kind):
    """Each input is a separate synchronization test on its own event."""
    if __package__:
        from . import impact_bridge_volume as volumes, impact_bridge_coupled as cs
    else:
        import impact_bridge_volume as volumes,impact_bridge_coupled as cs
    cases=('face_out/checkpoint_00000090','face_fitted15/checkpoint_00000097',
           'v12/post97/checkpoint_00000100') if kind=='volumes' else (
           'v12/exterior15/checkpoint_00000080','v12/inertia15/checkpoint_00000100')
    outputs={}
    for key in cases:
        path=root/(key+'.npz')
        c=impact_solver.Collision.load(path)
        a=b.at.Atlas.from_throat(c.pair) if c.mesh.tangent else b.at.Atlas(c.pair)
        r=b.bridge.Rim(a)
        s=volumes._clock(r,c)
        if kind=='volumes':
            g=b.Collar(r,n=16,nz=48,guard=5,s=s)
            outputs[key]=volumes.Mosaic(g).attach(c).audit()
        elif kind=='dynamic':
            g=b.Collar(r,n=12,nz=16,guard=6,s=s)
            outputs[key]=[cs.step(g,[c],1.e-5) for _ in range(2)]
        elif kind=='disk' and c.mesh.tangent:
            cs.impact_work.Work(c,path)
            g=b.Collar(r,n=8,nz=16,guard=12,s=s)
            run=cs.Bundle(g,[c],disk=cs.central.Disk(g,layers=7))
            return [run.advance(1.e-5) for _ in range(2)]
    return outputs


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--kind',choices=('overlap','volumes','dynamic','disk'),default='overlap')
    p=parser.parse_args()
    root=Path(__file__).resolve().parent/'logs'/'common'
    report=run(root) if p.kind=='overlap' else probe(root,p.kind)
    data=json.dumps(report,indent=2,allow_nan=False)
    if p.output:
        with p.output.open('x',encoding='utf-8') as f:f.write(data)
    print(data)
