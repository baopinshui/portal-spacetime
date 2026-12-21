"""Two completed coupled steps and independent null rays on every chart."""
from pathlib import Path
import json
import numpy as np
if __package__:
    from . import impact_bridge_coupled as cs, impact_bridge_rays as rays
else:
    import impact_bridge_coupled as cs, impact_bridge_rays as rays


def run(source):
    b=cs.Bundle.load(source)
    starts={'outer':[.00001,np.sqrt(3.)+.000093,-.00001],
            'central':[.00001,.0001,-.00001],
            'collar':[.01234,.00321,.93],
            'disk':[.003,.003,-.00001],
            'outward':[.003,.93,.056],
            'exterior':[-2.,.93,.74]}
    arc={name:rays.History(b,name) for name in starts}
    steps=[]
    for ds in (5.e-6,6.e-6):
        r=b.advance(ds)
        for a in arc.values():a.capture(b)
        steps.append(dict(s=b.grid.s,steps=b.grid.steps,dt=r['ds'],
                          events=sum(sum(x['impact_events']) for n in r['native'] for x in n)))
        print(steps[-1],flush=True)
    result=dict(source=str(source),steps=steps,charts={})
    for name,h in arc.items():
        x=np.asarray(starts[name])
        ray=rays.audit.Ray(h,7,x)
        info=rays.audit._seams(h,ray)
        t=h.t[1]
        u,d=h.sample(t,x,full=False)
        info.update(x=x.tolist(),peak_null=float(np.max(abs(ray.null))),
                    peak_increment=float(np.max(abs(u))),peak_jet=float(np.max(abs(d))),
                    frequency_change=float(ray.omega[-1]-ray.omega[0]))
        print(name,info,flush=True)
        assert all(info[k]==0. for k in ('metric_jump','derivative_jump','rhs_jump','frequency_jump'))
        result['charts'][name]=info
    return result


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    report=run(args.source)
    if args.out:
        with args.out.open('x',encoding='utf8') as f:json.dump(report,f,allow_nan=False,indent=2)
