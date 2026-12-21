"""Bounded v16 checks. Print JSON, never write a checkpoint or start a run."""
import argparse
import json
from pathlib import Path
import sys
from time import monotonic

import numpy as np
if __package__:
    from . import impact_run_check as check, impact_topology as topology
    from . import impact_bridge_slicing_audit as slicing, impact_topology_deformation as twist
    from . import impact_bridge_rays as rays, impact_bridge_transfer as transfer
    from . import impact_atlas_restart as atlas, impact_heat_review as heat
else:
    import impact_run_check as check, impact_topology as topology
    import impact_bridge_slicing_audit as slicing, impact_topology_deformation as twist
    import impact_bridge_rays as rays, impact_bridge_transfer as transfer
    import impact_atlas_restart as atlas, impact_heat_review as heat


joint=check.joint
ROOT=Path(__file__).parent/'logs/common/v16'
LAYOUT=(10,48,14,9)
END=.013


def geometry():
    clock,boxes=joint.patches(END,0.,.0003,False,True,.5,.5,compact=True,overlap=True,
                              planning_bytes=13*check.GiB,heat_length=.0004)
    return dict(clock=check._clock_info(clock),survey=slicing.survey(clock,n=201),
                maps=[joint.chart_coverage(clock,LAYOUT,s,boxes)
                      for s in (0.,.003,.006,.009,.012,.013)])


def deformation():
    clock,_=joint.patches(.00006,0.,.0003,False,True,.5,.5,compact=True,overlap=True,
                          clock_until=END,planning_bytes=13*check.GiB,heat_length=.0004)
    n,z,h,layers=LAYOUT
    out=[]
    for s in (0.,.004,.009,END):
        g=joint.cs.bg.Collar(joint.cs.bg.bridge.Rim(slicing=clock),n=n,nz=z,guard=h,s=s)
        disk=joint.cs.central.Disk(g,layers=layers)
        e=joint.ext.Exterior(g,disk)
        graph=e.graph(s)
        out.append(dict(s=s,topology=topology.connected(graph),
                        closed=twist.audit(g,disk,e.outward,s),donors=twist.audit_graph(graph)))
        del graph,e,disk,g
    return out


def _process_memory():
    if sys.platform!='win32':return None
    import ctypes as ct
    class Counters(ct.Structure):
        _fields_=[('size',ct.c_ulong),('faults',ct.c_ulong)]+[
            (name,ct.c_size_t) for name in ('peak','working','q1','q2','q3','q4','page','page_peak')]
    q=Counters()
    q.size=ct.sizeof(q)
    if not ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(q),q.size):
        raise ct.WinError()
    return [x/check.GiB for x in (q.working,q.peak)]


def full_step():
    start=monotonic()
    b=joint.initial(until=END,layout=LAYOUT,subcycles=8,compact=True,overlap=True,
                    first_fraction=.5,outer_fraction=.5,halo=True,audit=True,
                    thermal=True,heat_length=.0004,heat_rate=12.)
    q=joint.inspect(b,END)
    for c in b.children:
        scale=1. if c.mesh.tangent else c.pair.gamma
        cert=joint.expand.enclosure.certificate(c,scale*END)
        if not cert['valid']:raise ValueError(cert['reasons'])
    q['now_peak_gib']=_process_memory()
    row=b.advance(1.e-6,cfl=.1)
    mem=_process_memory()
    q.update(s_start=0.,s_end=b.grid.s,peak_gib_step=None if mem is None else mem[1],
             elapsed=monotonic()-start,topology_final=row['topology'],
             native=[dict(steps=len(sec),last=sec[-1]) for sec in row['native']])
    return q


def restart(root):
    b=joint.cs.Bundle.load(root/'accepted13/joint_00000004')
    out=dict(incoming=dict(s=b.grid.s,shapes=[list(c.xyz.shape[:3]) for c in b.children]))
    histories={key:rays.History(b,key) for key in ('outer','central')}
    b,motion=joint.reserve_motion(b,1.e-6,.1)
    if motion is not None:raise ValueError('unexpected early expansion')
    step=b.advance(1.e-6,cfl=.1)
    for h in histories.values():h.capture(b)
    out['before']=dict(s=b.grid.s,dt=step['ds'])
    b,out['growth']=check.prepare(b,.0008,ds=1.e-6,cfl=.1,constraints=True)
    step=b.advance(1.e-6,cfl=.1)
    out['after']=dict(s=b.grid.s,dt=step['ds'],heating=[x[-1]['stored_heat'] for x in step['native']])
    for key,h in histories.items():
        h.capture(b)
        start=np.zeros(3) if key=='central' else np.array([0.,np.sqrt(3.),0.])
        ray=rays.audit.Ray(h,11,start=start)
        out[key]=dict(rays.audit._seams(h,ray),times=h.t.tolist(),peak_null=float(np.max(abs(ray.null))))
    r=b.grid.rim
    for key,c in zip(('outer','central'),b.children):
        patches=transfer.deliver(c,r)
        out['transfer_'+key]={i:p.validate(r) for i,p in patches.items()}
        del patches
    c=b.children[1]
    new=atlas.join(atlas.split(c,r.atlas))
    out['roundtrip']=dict(max_error=[float(np.max(abs(u-v))) for u,v in zip(c.state,new.state)],
                          contact_history=getattr(c.material,'contact_memory',[])==new.material.contact_memory)
    return out


def _relative(a,b):
    x,y=np.asarray(a),np.asarray(b)
    if x.shape!=y.shape or not np.all(x):raise ValueError('need comparable nonzero reference values')
    return (abs(x-y)/abs(x)).tolist()


def compare(root):
    old=heat.summarize(root.parent/'v15/buffered')
    new=heat.summarize(root/'accepted13')
    if (old['s0'],old['s1'])!=(new['s0'],new['s1']):raise ValueError('unequal clock intervals')
    result={k:{f:_relative(old[k][f],new[k][f]) for f in ('impulse','stored')}
            for k in ('outer','central')}
    ref=json.loads((root/'continuity13.json').read_text(encoding='utf8'))['after']
    with (root/'window/steps.jsonl').open(encoding='utf8') as f:
        rows=[json.loads(line) for line in f]
    last=rows[-1]
    if last['s']!=ref['s']:raise ValueError('unequal growth endpoints')
    result['growth_stored']=_relative(ref['heating'],[r[-1]['stored_heat'] for r in last['native']])
    return dict(start=old['s0'],end=old['s1'],restart_end=last['s'],relative_errors=result,
                extension=last['window_extension'],topology=last['topology'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('geometry','deform','step','restart','compare'))
    p.add_argument('--root',type=Path,default=ROOT)
    a=p.parse_args()
    if a.mode=='restart':r=restart(a.root)
    elif a.mode=='compare':r=compare(a.root)
    else:r={'geometry':geometry,'deform':deformation,'step':full_step}[a.mode]()
    print(json.dumps(r,indent=2,allow_nan=False))


if __name__=='__main__':main()
