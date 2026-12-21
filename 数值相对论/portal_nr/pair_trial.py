"""Short diagnostic only. Reproduce a zero-seed common exterior and first contact.

No production, output series, restart or archive handoff. Writes JSON to stdout.
"""
import json
import time
from dataclasses import asdict
if __package__:
    from .common_solver import Common,space,require_zero
    from . import constraints,normal_patch
else:
    from common_solver import Common,space,require_zero
    import constraints,normal_patch


def approach(pair=space.Pair(),n=640,resolved=None,sx=16,nz=24,pitch=.5):
    if resolved is None:resolved=n
    if not (pair.v and 0<resolved<=n):raise ValueError('need an approaching pair and a resolved interval')
    t0=time.perf_counter()
    r=Common(pair,sx=sx,nz=nz,pitch=pitch,dt=pair.contact_tau/n)
    info=dict(pair=asdict(pair),contact=pair.contact,center_time=pair.center_time,
       expected_tau=pair.contact_tau,events=pair.rim_events(pair.contact).tolist(),
       resolved=resolved,history=[])
    if abs(n*r.s.dt-pair.contact_tau)>1.e-12:raise RuntimeError('choose more steps for this mesh')
    # Plan the handoff from the analytic light cone before taking any
    # steps. The evolving field is independently checked at every handoff.
    for j in range(resolved):
        if r.ext.background_courant((j+1)*r.s.dt,r.s.dt)>=r.s.c.cfl:
            resolved=j
            break
    if resolved==0:raise ValueError('initial CFL requires more steps')
    info['resolved']=resolved
    for j in range(n+1):
        if j in (0,1,resolved,resolved+1,n-1,n) or j%100==0:
            m=r.report()
            m['wall']=time.perf_counter()-t0
            info['history'].append(m)
        if j<n:r.step(exact_vacuum=j>=resolved)
    if abs(m['gap_m'])>1.e-12:raise ArithmeticError('terminal slice misses inward face event')
    require_zero(r.ext.u,r.ext.acc,r.s.U,r.s.M,*r.history)
    q=constraints.check(r.s.U.get(),r.s.T.get(),r.s.mesh.info,stride=4)
    info['collar_constraint_max']=q['constraint_max']
    if not q['constraint_max']<1.e-12:raise ArithmeticError('failed reference constraint check')
    return info


def trial(pair=space.Pair()):
    result=approach(pair)
    # The inner initial state is fixed by the verified *zero* rest fields
    # and the two boosts. Never convert a disturbed state to these cold rays.
    result['normal_only']=normal_patch.patch(pair)
    return result


if __name__=='__main__':
    print(json.dumps(trial(),indent=1,allow_nan=False))
