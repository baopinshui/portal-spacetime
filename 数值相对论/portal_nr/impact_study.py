"""Small validation suite around first contact. No production evolution.

Default: compare existing snapshots in logs/common. Pass --trials with a
NEW directory to repeat the local refinement cases. launch_pair.py runs
the approach and chart handoff separately. All lengths including ct in m.
"""
import argparse
import json
from pathlib import Path
import numpy as np

if __package__:
    from . import launch_pair as launch
else:
    import launch_pair as launch

ROOT=Path(__file__).resolve().parent/'logs'/'common'
# H, first normal width, field spacing, minimum M,N,K, slope, target, CFL
CASES={
    'matched':(.003,.00030,.005,10,5,10,0.,.0006,.28),
    'matched_pitch':(.002,.00030,.005,9,5,10,0.,.0006,.28),
    'matched_half':(.002,.00030,.005,9,5,10,0.,.0006,.14),
    'matched_fine':(.003,.00015,.005,7,4,8,0.,.0006,.28),
    'graded':(.003,.00015,.005,7,4,6,.35,.0006,.28),
    'matched_deeper':(.009,.002,.012,7,4,8,0.,.005,.28),
    'integral':(.003,.00030,.005,9,4,10,0.,.0006,.28),
    'integral_fine':(.003,.00015,.005,9,4,10,0.,.0006,.28),
    'central':(.003,.0003,.006,4,8,7,0.,.00012,.2),
    'central_half':(.003,.0003,.006,4,8,7,0.,.00012,.1),
    'central_dense':(.003,.0003,.006,4,8,7,0.,.00012,.2)
}

def run(root,cases):
    root.mkdir(parents=True,exist_ok=False)
    for name in cases:
        H,k,h,P,N,K,slope,end,cfl=CASES[name]
        central=name.startswith('central')
        pair=launch.solver.Pair()
        if central:
            if __package__:from .impact_throat import Throat
            else:from impact_throat import Throat
            pair=Throat.from_pair(pair)
        tangent=(.006 if name=='central_dense' else .014) if central else 0.
        mesh=launch.solver.Mesh(H,K,k,P,N,h,slope,tangent,central or name.startswith('integral'))
        c=launch.make(pair,mesh,-.00003 if central else 0.,end,max_device_bytes=launch._device_budget())
        launch.integrate(c,end,root/name,cfl=cfl,every=50)
        print(name,c.step,c.t,flush=True)


def measure(folder):
    record=json.loads((folder/'result.json').read_text(encoding='utf8'))
    a=record['constraint']
    terminal=record['terminal']
    # Some early trial records predate split momentum/energy reporting.
    # Read only their final snapshot. Never alter the stored results.
    if 'energy_mismatch' not in a or ('acceleration_sensitivity' not in a and
                                     folder.name in ('outer_final','central','central_half','integral_fine')):
        c=launch.solver.Collision.load(folder/f"checkpoint_{terminal['step']:08d}.npz")
        if c.t!=terminal['t']:raise ValueError('checkpoint and report clocks differ')
        if 'energy_mismatch' not in a:a=launch.compare(c)
        else:a['acceleration_sensitivity']=launch.impact_constraint.acceleration_sensitivity(c)
    ray=record['ray']
    return dict(mesh=record['config']['mesh'],t=terminal['t'],steps=terminal['step'],
                elapsed=record['elapsed'],peaks=record['peaks'],metric=terminal['g'],
                clock=record.get('clock','exterior c*t'),
                impulse=record['impulse_both_crossings'] or record['impulse_this_domain'],
                change_error=a['mismatch_over_direct'],energy_error=a['energy_mismatch'],
                momentum_error=a['momentum_mismatch'],moment_error=a['relative_moment_error'],
                acceleration_sensitivity=a.get('acceleration_sensitivity'),
                constraint=a['evolved']['contact']['analytic']['over_change'],
                matter_constraint=a['variational']['contact']['analytic']['over_change'],
                frequency=ray['frequency_final'],null=ray['max_null_defect'][-1],
                jump=ray['time_continuity']['frequency_jump'])


def summary(root):
    data={name:measure(root/name) for name in ('three_d','verified','outer_final',*CASES)
          if (root/name/'result.json').is_file()}
    if not data:raise ValueError('no completed cases')
    comparisons={}
    for a,b in [('three_d','verified'),('matched','matched_pitch'),('matched_pitch','matched_half'),
                ('matched','matched_fine'),('matched_fine','graded'),
                ('integral','integral_fine'),('central','central_half'),('central','central_dense')]:
        if not (a in data and b in data):continue
        A,B=data[a],data[b]
        if A['t']!=B['t'] or A['clock']!=B['clock']:raise ValueError('different observation times')
        comparisons[a+' to '+b]=dict(
            relative_impulse_change=(np.asarray(B['impulse'])/np.asarray(A['impulse'])-1.).tolist(),
            relative_metric_peak_change=B['metric']/A['metric']-1.,
            frequency_change=B['frequency']-A['frequency'])
    return dict(cases=data,comparisons=comparisons)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trials',type=Path)
    p.add_argument('--cases',nargs='+',choices=CASES,
                   help='central_dense is the explicit negative test for a branch change')
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.cases and a.trials is None:p.error('use --trials with --cases')
    if a.output and a.output.exists():p.error('choose a new report file')
    if a.trials:run(a.trials,a.cases or [name for name in CASES if name!='central_dense'])
    data=summary(a.trials or ROOT)
    if a.output:launch.write(a.output,data)
    print(json.dumps(data['comparisons'],indent=1,allow_nan=False))
