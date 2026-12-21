"""Recompute and project a saved v6 slice in RAM. No production time step."""
import argparse,json
from pathlib import Path
import numpy as np
if __package__:
    from . import production as pr,exterior,projection
else:
    import production as pr,exterior,projection


def check(path,amount=1.,passes=1,stride=3,reset_gauge=False,momentum=0):
    if passes<1 or stride<1 or momentum<0:raise ValueError('invalid refinement budget')
    j,old,state=pr.load_checkpoint(path)
    if old['restart_phase']!='synchronized' or j>=old['epoch_stop']:
        raise ValueError('choose a synchronized checkpoint inside an epoch')
    c,p=pr.Config(**old['config']),pr.Policy(**old['policy'])
    q=pr.build(c,p,j,old,state['metric'],smart=True,rim_planes=old['rim']['cap'],
               material=state['material'])
    pr.control.plan(q,old,state,j,j,q.info['epoch_stop'])
    assert q.info['axes_xy']==old['axes_xy']
    s=pr.Solver(c,state,j,mesh=q,cut=True,causal=True,warn_surface=True)
    ext=exterior.Exterior(s,old['atlas'],state['exterior']) if 'atlas' in old else None
    local=pr.subcycle.Subcycle(s,ext)
    local.stage(check=True)
    s._check('saved slice')
    pj=projection.Projector(q,reset_gauge=reset_gauge)
    f=state['metric']
    material=state['material']
    del state
    intervals=old['times']
    dt=intervals[-1]-intervals[-2] if len(intervals)>1 else s.dt
    print('grid',q.shape,'t',q.h*intervals[-1],'available GB',pr.available_ram()/1.e9,flush=True)
    def independent():
        d=pr.diagnostics(s,f,j,True,stride)
        if ext:
            _,outer=ext.snapshot(s,False)
            d.update(outer)
        values=('constraint_over_source','constraint_rms','constraint_max','gauge_rms',
                'min_clock_sq','min_det_map','face_impedance_min','max_g00','max_sound',
                'max_delta_g','max_dt_g','guard_peak','strain_frob')
        return {k:d[k] for k in values}
    before=independent()
    print('independent',before,flush=True)
    reports=[]
    for _ in range(passes):
        r=pj.project(local,f,dt,amount=amount)
        print(json.dumps(r,allow_nan=False),flush=True)
        reports.append(r)
        if r['status']!='applied':break
    extra={}
    if momentum and reports[-1]['status']=='applied':
        if __package__:from .projection_cadence import refine_momentum
        else:from projection_cadence import refine_momentum
        report,volumes=refine_momentum(pj,local,f,reports[-1]['after'],momentum)
        del volumes
        extra['momentum_refinement']=report
        print('momentum refinement',json.dumps(report,allow_nan=False),flush=True)
    s.U.get(out=f)
    assert np.array_equal(s.M.get(),material) and s.step==j
    after=independent()
    print('independent',after,flush=True)
    return dict(checkpoint=str(path),step=j,t=q.h*intervals[-1],shape=q.shape,
                material_bitwise_unchanged=True,stride=stride,before=before,after=after,reports=reports,**extra)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('checkpoint',type=Path)
    ap.add_argument('--amount',type=float,default=1.)
    ap.add_argument('--passes',type=int,default=1)
    ap.add_argument('--momentum',type=int,default=0,help='Extra fixed-metric CGLS iterations in the collar')
    ap.add_argument('--stride',type=int,default=3)
    ap.add_argument('--reset-gauge',action='store_true',help='Compare with also setting C_mu to zero')
    ap.add_argument('--json',type=Path)
    args=ap.parse_args()
    result=check(args.checkpoint,args.amount,args.passes,args.stride,args.reset_gauge,args.momentum)
    if args.json:args.json.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
