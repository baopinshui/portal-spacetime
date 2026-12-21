"""Read-only joint-run forecast and bounded synchronized window control.

All clocks are common s offsets in metres from first contact. The CLI
never evolves or writes data. A geometry estimate cannot certify future
live interpolation, contacts, constraints or a long-term solution.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
from zipfile import ZipFile

import numpy as np

if __package__:
    from . import launch_joint as joint,impact_joint_expand as grow
else:
    import launch_joint as joint,impact_joint_expand as grow


GiB=1024**3
SAMPLE=Path(__file__).parent/'logs/common/v14/complete30'
expand=joint.expand


def _budget(host_bytes):
    if host_bytes is None:
        free=expand._available()
        return int(.75*free) if free is not None else 4*GiB
    if not isinstance(host_bytes,int) or host_bytes<=0:raise ValueError('positive host budget required')
    return host_bytes


def _free(path):
    path=Path(path).resolve()
    while not path.exists():
        if path==path.parent:raise ValueError('output volume is unavailable')
        path=path.parent
    return shutil.disk_usage(path).free


def _clock_info(clock):
    a=clock.atlas
    r=joint.cs.bg.bridge.Rim(slicing=clock)
    p=a.pair
    # W is affine in s. Both transverse plateaus must retain a throat.
    W=min(joint.ext.mapping.W(r,0.,y) for y in (0.,p.R))
    return dict(core=a.core,shoulder=a.shoulder,inner=clock.inner,outer=clock.outer,
                overlap=clock.overlap,ramp_fraction=clock.ramp_fraction,
                axial_end=float((W-joint.ext.mapping.limit(r))/(p.gamma**2*p.v)),
                inward_end=min(p.a/(p.gamma**2*(1.+p.v)),
                               a.throat.a/(a.throat.gamma*(1.+a.throat.v))),
                lab_contact=p.contact,lab_nominal_coplanarity=p.center_time,
                external_s_to_nominal_coplanarity=(p.center_time-p.contact)/p.gamma)


def _parent_bytes(clock,layout,start):
    """Uncompressed array sizes for the default exterior and both disks."""
    n,nz,b,layers=layout
    p=clock.atlas.pair
    h=2.*p.a/n
    if n<4 or nz<1 or b<3 or layers<5 or p.R<=10.*h:raise ValueError('invalid parent layout')
    collar=(n+2*b)**2*nz
    disk=(2*math.ceil((p.R-5.*h)/h)+5)**2*(2*layers+1)
    r=joint.cs.bg.bridge.Rim(slicing=clock)
    gap=joint.ext.mapping.W(r,start,p.R)
    exterior=math.prod(2*math.ceil((x+3.*p.a)/(.33*p.a))+1
                       for x in (p.R+.5*p.b,p.R,gap))
    return 8*(32*(collar+2*disk+exterior)+14*n*n*nz)


def _child_bytes(mesh,shape,audit):
    # u,ut,M,I; D,dP,e; slip,pi,face,e_A; four work ledgers.
    return 8*((39+4*int(audit))*math.prod(shape)+7*math.prod(mesh.shape)+
              10*math.prod(mesh.surface)+4*int(audit))


def _restart(path):
    """Read metadata only. Live inspection uses Bundle.load for full validation."""
    base=Path(path)
    meta=json.loads((base/'manifest.json').read_text(encoding='utf8'))
    if (meta['version']!=3 or not all(meta.get(k) for k in
            ('exterior','disk','feedback','thermal','mirror')) or len(meta['children'])!=2):
        raise ValueError('need a full synchronized thermal pair checkpoint')
    s=float(meta['s'])
    parent=0
    for name in ('collar','disk','exterior'):
        file=base/(name+'.npz')
        with ZipFile(file) as archive:parent+=sum(k.file_size for k in archive.infolist())
        with np.load(file,allow_pickle=False) as z:
            if float(z['s'])!=s or int(z['steps'])!=meta['steps']:
                raise ValueError('unsynchronized '+name)
            if name=='collar':
                if 'heat' not in z:raise ValueError('missing ring heat')
                a=joint.sl.at.Atlas(joint.sl.at.Pair(*map(float,z['pair'])),
                                   core=float(z['atlas'][0]),shoulder=float(z['atlas'][1]))
                clock=joint.sl.Slicing(a,*map(float,z['slicing']))
                layout=[int(z[k]) for k in ('n','nz','guard')]
            if name=='disk':layout.append(int(z['layers']))
    parts=[]
    for i,(part,pair) in enumerate(zip(meta['children'],(a.pair,a.throat))):
        with np.load(base/f'child_{i}.npz',allow_pickle=False) as z:
            manifest=json.loads(z['manifest'].tobytes())
            cfg=manifest['config']
            mesh=joint.cs.impact_solver.Mesh(**cfg['mesh'])
            io=joint.cs.impact_solver.impact_io
            if (not cfg.get('thermal') or cfg['heat_rate']!=meta['heat_rate']
                    or cfg.get('heat_length')!=meta.get('heat_length')
                    or sorted(z.files)!=sorted(['manifest',*io._names(cfg)])
                    or pair!=io.pair_from(cfg) or bool(i)!=bool(mesh.tangent)
                    or part['t']!=manifest['t'] or part['step']!=manifest['step']):
                raise ValueError('inconsistent child metadata')
            if part['work'] and not (base/f'work_child_{i}.npz').is_file():
                raise ValueError('missing child work ledger')
            scale=1. if i else pair.gamma
            joint.vol._same(s,part['t']/scale)
            parts.append((pair,mesh,scale,cfg,part['work']))
    return clock,parts,s,parent,layout,meta['subcycles']


def _profile(clock,pair,mesh,k,info,until):
    lo=np.asarray(info['origin'],float)
    hi=lo+mesh.dx*(np.asarray(info['shape'])-1)
    radius=np.maximum(abs(lo),abs(hi))
    if mesh.tangent:
        y=clock.inner-radius[1]
        z=clock.atlas.core-radius[2]
        if clock.overlap:
            r=joint.cs.bg.bridge.Rim(slicing=clock)
            z=min(z,2.*joint.ext.mapping.W(r,until)-clock.atlas.shoulder-radius[2])
    else:
        y=lo[1]-clock.outer
        z=pair.a-pair.gamma*(k*until*pair.v+radius[2])-clock.atlas.shoulder
    return dict(chart='central' if mesh.tangent else 'exterior',field=info['shape'],
                material=list(mesh.shape),transverse_margin=float(y),axial_margin=float(z),
                field_cells=math.prod(info['shape']),phase_cells=math.prod(mesh.shape),
                host_bytes=info['host_bytes'],device_bytes=info['device_bytes'],
                allocated_until=info['solver_limit']/k)


def history(directory=SAMPLE):
    """Measured costs for comparison only. Never extrapolate a short CFL as a guarantee."""
    root=Path(directory)
    plan=json.loads((root/'plan.json').read_text(encoding='utf8'))
    count=0
    seconds=span=0.
    fine=[0,0]
    peaks={}
    native_dt=[None,None]
    with (root/'steps.jsonl').open(encoding='utf8') as f:
        for line in f:
            row=json.loads(line)
            span+=row['ds']
            seconds+=row['seconds']
            count+=1
            for j,steps in enumerate(row['native']):
                fine[j]+=len(steps)
                for step in steps:
                    if native_dt[j] is None or step['dt']<native_dt[j]:native_dt[j]=step['dt']
            for side in ('left','right'):
                parent=row[side]['parent']
                for key in ('constraint_max','inward_constraint','outward_constraint','exterior_constraint'):
                    if key in parent:peaks[key]=max(peaks.get(key,0.),abs(parent[key]))
            for child in row['children']:
                if 'density_mismatch' in child:
                    peaks['child_density_mismatch']=max(peaks.get('child_density_mismatch',0.),
                                                      abs(child['density_mismatch']))
    if not count or span<=0.:raise ValueError('no measured interval')
    return dict(source=str(root),layout=plan['grid'],subcycles=plan['subcycles'],cfl=plan['cfl'],
                max_ds=plan['max_ds'],span=span,cycles=count,fine_steps=fine,seconds=seconds,
                peak_indicators=peaks,minimum_native_dt=native_dt,
                log_bytes=(root/'steps.jsonl').stat().st_size)


def forecast(until,*,resume=None,output='.',layout=(10,48,14,9),depth=.0003,
             first=.00012,reserve=None,ds=3.e-5,subcycles=None,checkpoint=8,
             host_bytes=None,measured=None,heat_rate=None,heat_length=None,cfl=.1,
             compact=False,overlap=False,wide=False):
    """Plan from first contact or a fixed-clock bundle without allocating 3-D grids."""
    if (not all(math.isfinite(t) and t>0. for t in (until,ds,first,depth))
            or any(type(n) is not int or n<1 for n in (checkpoint,subcycles) if n is not None)
            or checkpoint is None or not 0.<cfl<.35):
        raise ValueError('positive horizon, resolution, step and checkpoint interval required')
    budget=_budget(host_bytes)
    free=_free(output)
    reasons=[]
    report=dict(until=until,live_verified=False,host_budget=budget,disk_free=free,
                blockers=reasons,geometry_only=True)
    if resume is None:
        if subcycles is None:subcycles=8
        if heat_rate is None:heat_rate=.25
        end=until if reserve is None else reserve
        if not math.isfinite(end) or end<until:raise ValueError('clock reservation too short')
        try:
            clock,boxes=joint.patches(min(first,until),0.,depth,False,True,.5,.5,clock_until=end,heat_length=heat_length,compact=compact,overlap=overlap,wide=wide,
                                     planning_bytes=budget)
        except (ValueError,MemoryError) as exc:
            reasons.append('cannot reserve requested slice: '+str(exc))
            # Report the actual opening window limits even when no valid
            # reservation exists for the requested final time.
            report['clock_for_opening_only']=True
            clock,boxes=joint.patches(min(first,until),0.,depth,False,True,.5,.5,heat_length=heat_length,compact=compact,overlap=overlap,wide=wide)
        start=0.
        parts=[(p,m,k,x,True) for p,m,k,x in boxes]
        parent=_parent_bytes(clock,layout,start)
    else:
        if compact or overlap or wide:raise ValueError('checkpoint fixes the mesh and clock')
        if reserve is not None:raise ValueError('the clock is fixed by the saved slice')
        if heat_rate is not None or heat_length is not None:raise ValueError('checkpoint fixes the thermal law')
        clock,parts,start,parent,layout,saved_cycles=_restart(resume)
        if subcycles is None:subcycles=saved_cycles
        heat_rate=parts[0][3]['heat_rate']
        heat_length=parts[0][3].get('heat_length')
    if (type(heat_rate) not in (int,float) or not 0.<=heat_rate<math.inf or
            (heat_length is not None and (type(heat_length) not in (int,float) or
                                          not 0.<heat_length<math.inf))):
        raise ValueError('invalid thermal parameters')
    if not until>start:raise ValueError('target must follow the synchronized state')
    timing=_clock_info(clock)
    report.update(start=start,layout=list(layout),subcycles=subcycles,clock=timing,cfl=cfl,
                  thermal=True,heat_rate=heat_rate,heat_length=heat_length,
                  parent_raw_bytes=parent,children=[],max_ds=ds,checkpoint_interval=checkpoint,
                  minimum_cycles=math.ceil((until-start)/ds))
    if until>=timing['axial_end']:reasons.append('exterior clock ramps meet')
    if until>=timing['inward_end']:reasons.append('inward contact chart ends')
    if measured:
        ratio=(until-start)/measured['span']
        report['constant_cost_reference']=dict(
            same_time_settings=(subcycles==measured['subcycles'] and ds==measured['max_ds']
                                and cfl==measured['cfl']),
            seconds=ratio*measured['seconds'],cycles=math.ceil(ratio*measured['cycles']),
            fine_steps=[math.ceil(ratio*n) for n in measured['fine_steps']],
            event_log_bytes=math.ceil(ratio*measured['log_bytes']),sample=measured)
    for pair,mesh,k,old,audit in parts:
        try:
            new,info=expand._layout(pair,mesh,k*until,k*start,None,budget,None)
            # The cold forecast must also cover the original donor box.
            h=mesh.dx
            lo=np.minimum(info['origin'],old['origin'])
            hi=np.maximum(*[np.asarray(a['origin'])+h*(np.asarray(a['shape'])-1)
                            for a in (info,old)])
            shape=np.rint((hi-lo)/h).astype(int)+1
            info.update(origin=lo.tolist(),shape=shape.tolist())
            info.update(expand._memory(new,shape,budget,None))
        except (ValueError,MemoryError) as exc:
            reasons.append(('central' if mesh.tangent else 'exterior')+' grid: '+str(exc))
            continue
        summary=_profile(clock,pair,new,k,info,until)
        for key in ('transverse_margin','axial_margin'):
            if summary[key]<0.:reasons.append(summary['chart']+' leaves fixed '+key)
        summary['raw_bytes']=_child_bytes(new,shape.tolist(),audit)
        report['children'].append(summary)
    if len(report['children'])==2:
        raw=parent+sum(c['raw_bytes'] for c in report['children'])
        # Existing RK estimates concern child patches only. The full static
        # parent, exchange queues and allocator high-water mark cost more.
        planned=parent+sum(c['host_bytes'] for c in report['children'])
        slots=1+math.ceil(report['minimum_cycles']/checkpoint)
        report.update(host_estimate_excluding_parent_scratch=planned,checkpoint_raw_bytes=raw,
                      minimum_snapshot_count=slots,raw_history_at_minimum_cycles=raw*slots,
                      raw_snapshot_capacity=free//raw)
        if planned>budget:reasons.append('combined grid estimate exceeds host budget')
        if raw*slots>free:reasons.append('raw checkpoint planning budget exceeds disk space')
    return report


def window_plan(bundle,until):
    """Check the last planned box now without evolving or allocating it.

    Current displacement and the saved lattice are included. A later
    change of the solution can still require a different allocation.
    """
    g=bundle.grid
    clock=g.rim.slicing
    timing=_clock_info(clock)
    if not g.s<until<min(timing['inward_end'],timing['axial_end']):
        raise ValueError('target leaves the current spacetime chart')
    boxes=[]
    report=[]
    for c in bundle.children:
        k=1. if c.mesh.tangent else c.pair.gamma
        m,z=expand._layout(c.pair,c.mesh,k*until,c.t,c,np.iinfo(np.int64).max,None)
        q=_profile(clock,c.pair,m,k,z,until)
        if min(q['axial_margin'],q['transverse_margin'])<0.:
            raise ValueError('fixed clock cannot contain final '+q['chart']+' grid')
        report.append(q)
        boxes.append((c.pair,m,k,z))
    settings={name:getattr(bundle.exterior,name) for name in ('cut','outer','half','dx')}
    endpoint=joint.chart_coverage(clock,(g.n,g.nz,g.guard,bundle.disk.layers),until,boxes,
                                  exterior=settings,disk_radius=bundle.disk.radius)
    return dict(children=report,contact_host_bytes=sum(q['host_bytes'] for q in report),
                endpoint_geometry=endpoint,planned_at=g.s,geometry_only=True)


def prepare(bundle,until,*,host_bytes=None,ds=3.e-5,cfl=.1,constraints=False,lookahead=0.):
    """Check and grow at a completed step only. Return the new bundle with no advance.

    The exterior graph is checked at both ends. Current live boundary
    stencils must have real, active owners. Intermediate masks, changed
    light cones and material deformation are still checked in evolution.
    """
    s=bundle.grid.s
    if not (s<until and math.isfinite(until) and 0.<cfl<.35 and 0.<ds<math.inf
            and 0.<=lookahead<=ds):
        raise ValueError('invalid live horizon or step')
    clock=bundle.grid.rim.slicing
    timing=_clock_info(clock)
    if until>=min(timing['inward_end'],timing['axial_end']):
        raise ValueError('window leaves the current spacetime chart')
    cost=0
    budget=_budget(host_bytes)
    for c in bundle.children:
        k=1. if c.mesh.tangent else c.pair.gamma
        if lookahead:c.evaluate()
        if ((not lookahead or not expand.enclosure.live_clearance(c,k*lookahead)['warning'])
                and k*until<=c.limit and c.mesh==expand.wave_buffer(c.pair,c.mesh,k*until)
                and expand.enclosure.certificate(c,k*until)['valid']):
            cost+=expand._memory(c.mesh,c.xyz.shape[:3],budget,None)['host_bytes']
            continue
        m,z=expand._layout(c.pair,c.mesh,k*until,c.t,c,budget,None,k*lookahead)
        shape=_profile(clock,c.pair,m,k,z,until)
        cost+=shape['host_bytes']
        if min(shape['axial_margin'],shape['transverse_margin'])<0.:
            raise ValueError('fixed clock cannot contain '+shape['chart']+' grid')
    if cost>budget:raise MemoryError('combined contact grids exceed host budget')
    b,extension=grow.extend(bundle,until,lookahead=lookahead)
    row=joint.inspect(b,until)
    row.update(extension=extension,clock=timing,contact_host_bytes=cost)
    limit=min(ds,until-s)
    if b.exterior is not None:limit=min(limit,b.grid.dx/8.)
    for c,section in zip(b.children,row['sectors']):
        k=1. if c.mesh.tangent else c.pair.gamma
        cert=expand.enclosure.certificate(c,k*until)
        if not cert['valid']:raise ValueError(', '.join(cert['reasons']))
        edge=np.ones(c.xyz.shape[:3],bool)
        edge[1:-1,1:-1,1:-1]=False
        _,_,counts=grow.feedback.sample(b.grid,c,c.xyz[edge],disk=b.disk,exterior=b.exterior)
        if sum(counts.values())!=int(edge.sum()):raise ArithmeticError('incomplete boundary coverage')
        cap=joint.cs.planned_ds(c,cfl,b.subcycles)
        limit=min(limit,cap)
        section.update(boundary_owners=counts,child_cfl_ds=cap,
                       clearance={k:cert[k] for k in ('min_donor_margin_cells',
                                  'min_material_margin_cells','min_front_margin_cells')})
        if constraints:
            if __package__:from . import impact_constraint
            else:import impact_constraint
            section['einstein']={name:impact_constraint.report(c,direct=direct)['all']
                                  for name,direct in (('direct',True),('conserved',False))}
    if not s<s+.5*limit<s+limit:raise ArithmeticError('unresolved synchronization step')
    row['next_ds_before_parent_cfl']=limit
    row['live_verified_at']=s
    return b,row


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--until',type=float,default=.00024)
    p.add_argument('--first',type=float,default=.00012)
    p.add_argument('--clock-until',type=float)
    p.add_argument('--resume',type=Path)
    p.add_argument('--layout',type=int,nargs=4,default=(10,48,14,9))
    p.add_argument('--depth',type=float,choices=(.0003,.0002,.00015,.0001),default=.0003)
    p.add_argument('--ds',type=float,default=3.e-5)
    p.add_argument('--cfl',type=float,default=.1)
    p.add_argument('--heat-rate',type=float)
    p.add_argument('--heat-length',type=float)
    p.add_argument('--subcycles',type=int,help='defaults to 8 for new data, saved count on restart')
    p.add_argument('--checkpoint',type=int,default=8,help='sync cycles per archive')
    p.add_argument('--disk',type=Path,default=Path.cwd(),help='query only, no files created')
    p.add_argument('--host-gib',type=float)
    p.add_argument('--sample',type=Path,help='existing launch_joint log for measured costs')
    p.add_argument('--wide-grid',action='store_true')
    p.add_argument('--compact-grid',action='store_true')
    p.add_argument('--overlap',action='store_true')
    p.add_argument('--live',action='store_true',help='allocate and inspect, no steps')
    p.add_argument('--constraints',action='store_true',help='also audit both child constraint sources')
    a=p.parse_args(argv)
    if not 0.<a.cfl<.35:p.error('invalid CFL')
    if a.constraints and not a.live:p.error('--constraints requires --live')
    if a.host_gib is not None and not 0.<a.host_gib<math.inf:p.error('invalid capacity')
    budget=None if a.host_gib is None else int(a.host_gib*GiB)
    result=forecast(a.until,resume=a.resume,output=a.disk,layout=a.layout,depth=a.depth,
                    first=a.first,reserve=a.clock_until,ds=a.ds,subcycles=a.subcycles,
                    compact=a.compact_grid,overlap=a.overlap,wide=a.wide_grid,
                    checkpoint=a.checkpoint,host_bytes=budget,cfl=a.cfl,
                    heat_rate=a.heat_rate,heat_length=a.heat_length,
                    measured=history(a.sample) if a.sample else None)
    if a.live and not result['blockers']:
        try:
            b=joint.cs.Bundle.load(a.resume) if a.resume else joint.initial(
                until=min(a.first,a.until),layout=a.layout,h=a.depth,first_fraction=.5,
                compact=a.compact_grid,overlap=a.overlap,wide=a.wide_grid,outer_fraction=.5,halo=True,subcycles=result['subcycles'],thermal=True,audit=True,
                heat_rate=result['heat_rate'],heat_length=result['heat_length'],
                clock_until=a.clock_until if a.clock_until is not None else a.until)
            b.subcycles=result['subcycles']
            _,result['live']=prepare(b,a.until,host_bytes=budget,ds=a.ds,cfl=a.cfl,
                                      constraints=a.constraints)
            result.update(geometry_only=False,live_verified=True)
        except (ValueError,MemoryError,ArithmeticError,np.linalg.LinAlgError) as exc:
            result['blockers'].append('live inspection: '+str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return int(bool(result['blockers']))


if __name__=='__main__':raise SystemExit(main())
