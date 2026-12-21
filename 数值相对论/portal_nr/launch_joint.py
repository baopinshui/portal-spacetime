"""Short synchronized validation of the connected equal moving pair.

Default only builds and audits the mesh. A run needs a new output
directory, an explicit finite step count and a common time target.
All input and output times are lengths (metres).
"""
import argparse
from dataclasses import replace
from pathlib import Path
import json
import time
import numpy as np

if __package__:
    from . import impact_bridge_coupled as cs, impact_bridge_exterior as ext
    from . import impact_elastic_sequence as seq, impact_expand as expand
    from . import impact_bridge_slicing as sl, impact_bridge_volume as vol, impact_spatial_review as review, impact_macro
else:
    import impact_bridge_coupled as cs,impact_bridge_exterior as ext
    import impact_elastic_sequence as seq,impact_expand as expand
    import impact_bridge_slicing as sl,impact_bridge_volume as vol,impact_spatial_review as review,impact_macro


def outer_mesh(h,first_fraction=1.,radial=.018,*,surface_h=None):
    c=seq.grid(h,first_fraction=first_fraction)
    pitch=10*(h if surface_h is None else surface_h)
    return cs.impact_solver.Mesh(pitch,c.layers,c.depth,round(radial/pitch),
        round(.012/pitch),.006,0.,0.,True,'sbp4',.25,surface_quadrature=True,
        normal_inertia=True,normal_widths=c.normal_widths)


def patches(until,start,h,graded,halo,first_fraction=None,outer_fraction=1.,*,
            surface_h=None,clock_until=None,heat_length=None,compact=False,overlap=False,
            planning_bytes=None,wide=False):
    """Reserve simultaneous plateaus, allocating only the first window.

    Later windows may enlarge both patches at fixed integer indices.
    Select the common foliation before initial data, never at a restart.
    """
    if not start<=0.<until:raise ValueError('start on the incoming solution')
    if clock_until is None:clock_until=until
    if not clock_until>=until:raise ValueError('clock reservation must cover the first window')
    if wide:compact=overlap=True
    a=sl.at.Atlas()
    outer=outer_mesh(h,outer_fraction,.024 if outer_fraction<1. else .018,surface_h=surface_h)
    center=replace(seq.grid(h,graded=graded,first_fraction=first_fraction,
                            surface_h=surface_h),wave_halo=halo)
    if wide:
        # Only the background-field lattice changes its uniform spacing.
        # The contact surface, inner quadratures and thermal scale are fixed.
        center=replace(center,dx=.0075)
        outer=replace(outer,dx=.0075)
    if halo and heat_length is not None:
        # Padding changes only the location of the computational cut.
        # The physical filter radius and all existing labels stay fixed.
        outer=replace(outer,thermal_buffer=4.*heat_length)
        center=replace(center,thermal_buffer=4.*heat_length)
    layouts=[]
    ranges=[]
    for pair,m,k in ((a.pair,outer,a.pair.gamma),(a.throat,center,1.)):
        if compact:
            # Freeze one common fine prefix. A longer first window must
            # give the very same labels as extension from a shorter one.
            seed=expand.plan(pair,m,k*.00006,t_start=k*start,max_bytes=planning_bytes)
            m=seq.impact_mesh.grade_tail(seed,.4,7.) if wide else seq.impact_mesh.grade_tail(seed,.25,4.)
            if m.wall:m=replace(m,meridian_floor=.25)
        plan=expand.plan(pair,m,k*until,t_start=k*start,max_bytes=planning_bytes)
        info=expand.estimate(pair,plan,k*until,t_start=k*start,max_bytes=planning_bytes)
        # Only the current window allocates fields. A future clock is
        # geometry, so unrelated RAM use today cannot change the slice.
        # Explicit forecast budgets still apply at both requested times.
        future=info if until==clock_until else expand.estimate(
            pair,plan,k*clock_until,t_start=k*start,
            max_bytes=planning_bytes if planning_bytes is not None else np.iinfo(np.int64).max)
        lo=np.minimum(info['origin'],future['origin'])
        hi=np.maximum(*[np.array(r['origin'])+plan.dx*(np.array(r['shape'])-1)
                        for r in (info,future)])
        ranges.append((lo,hi))
        layouts.append((pair,plan,k,info))
    # The complete child field, including stencil margins, must be on
    # the plateau. The compact clock adds a small axial roundoff margin.
    lo,hi=ranges[1]
    core=max(.042,max(-lo[2],hi[2])+center.dx*(.125 if compact else 1.))
    inner=max(.36,max(-lo[1],hi[1])+2.*center.dx)
    far=min(1.55,ranges[0][0][1]-2.*outer.dx)
    a=sl.at.Atlas(core=core,shoulder=max(.060,core+(.012 if compact else .018)))
    clock=sl.Slicing(a,inner,far,.25 if compact else 0.,overlap)
    if overlap:
        if __package__:from .impact_bridge_slicing_audit import exterior_bound
        else:from impact_bridge_slicing_audit import exterior_bound
        if exterior_bound(clock)<=0.:raise ValueError('cannot certify the joint exterior clock')
        gap=ext.mapping.W(cs.bg.bridge.Rim(slicing=clock),clock_until)
        if 2.*gap<a.shoulder+max(-lo[2],hi[2]):
            raise ValueError('central clock box crosses the opposite axial shoulder')
    return clock,layouts


def initial(*,until=.00012,start=0.,layout=(12,72,15,10),subcycles=1,
            h=.0003,graded=False,audit=False,halo=False,first_fraction=None,outer_fraction=1.,
            surface_h=None,clock_until=None,thermal=False,heat_rate=.25,heat_length=None,
            compact=False,overlap=False,wide=False):
    """Prepare physical labels before contact. Never cold-pad a live patch."""
    clock,layouts=patches(until,start,h,graded,halo,first_fraction,outer_fraction,
                          surface_h=surface_h,clock_until=clock_until,heat_length=heat_length,
                          compact=compact,overlap=overlap,wide=wide)
    available=expand._available()
    if available is not None and sum(info['host_bytes'] for _,_,_,info in layouts)>.75*available:
        raise MemoryError('combined contact grids exceed available RAM for this window')
    r=cs.bg.bridge.Rim(slicing=clock)
    n,z,b,layers=layout
    g=cs.bg.Collar(r,n=n,nz=z,guard=b,s=start)
    d=cs.central.Disk(g,layers=layers)
    e=ext.Exterior(g,d)
    contacts=[]
    for pair,plan,k,info in layouts:
        c=cs.impact_solver.Collision(pair,plan,t=k*start,compatible=True,
                                origin=info['origin'],shape=info['shape'],
                                commuting=True,analytic=True,bonds=True,mixed=True,
                                thermal=thermal,heat_rate=heat_rate,heat_length=heat_length)
        if audit:cs.impact_work.Work(c)
        contacts.append(c)
    return cs.Bundle(g,contacts,disk=d,exterior=e,feedback=True,subcycles=subcycles)


def chart_coverage(clock,layout,s,boxes,*,exterior=None,disk_radius=None):
    """Test the actual boundary stencils on an independent reference slice.

    No live fields are retimed. Only the parent and child boundary coordinates
    are needed. This tests geometric ownership, not the future solution.
    """
    from types import SimpleNamespace
    if __package__:from . import impact_bridge_feedback as feedback
    else:import impact_bridge_feedback as feedback
    n,nz,guard,layers=layout
    g=cs.bg.Collar(cs.bg.bridge.Rim(slicing=clock),n=n,nz=nz,guard=guard,s=s)
    d=cs.central.Disk(g,layers=layers,radius=disk_radius)
    e=ext.Exterior(g,d,**(exterior or {}))
    graph=e.graph(s)
    if __package__:from . import impact_topology
    else:import impact_topology
    report=dict(s=s,owners=[int(mask.sum()) for mask in graph.active],boundaries=[],
                topology=impact_topology.connected(graph))
    for p,m,_,z in boxes:
        shape=tuple(z['shape'])
        # Generate only the six faces, with shared edges and corners once.
        counts={}
        for i in range(3):
            a=[np.arange(1,v-1) if j<i else np.arange(v) for j,v in enumerate(shape)]
            a[i]=[0,shape[i]-1]
            pts=np.stack(np.meshgrid(*a,indexing='ij'),axis=-1).reshape(-1,3)
            child=SimpleNamespace(pair=p,mesh=m)
            for k in range(0,len(pts),8192):
                x=z['origin']+m.dx*pts[k:k+8192]
                u,du,src=feedback.sample(g,child,x,disk=d,exterior=e)
                if not np.isfinite(u).all() or not np.isfinite(du).all():
                    raise ArithmeticError('invalid boundary jet on reference slice')
                for key,v in src.items():counts[key]=counts.get(key,0)+v
        if sum(counts.values())!=int(np.prod(shape)-np.prod(np.array(shape)-2)):
            raise ArithmeticError('incomplete reference boundary coverage')
        report['boundaries'].append(counts)
    return report


def inspect(b,until):
    g=b.grid
    r=g.rim
    if (b.disk is None or b.exterior is None or not b.feedback or r.slicing is None
            or not b.mirror or len(b.children)!=2 or
            [bool(c.mesh.tangent) for c in b.children]!=[False,True]):
        raise ValueError('a synchronized pair with both patches and exterior is required')
    if not g.s<until:raise ValueError('target must follow this checkpoint')
    mosaic=vol.Mosaic(g)
    sectors=[]
    for c in b.children:
        mosaic.attach(c)
        k=1. if c.mesh.tangent else c.pair.gamma
        if k*until>c.limit:raise ValueError('target leaves the allocated material labels')
        if c.mesh.tangent:
            zmax=max(abs(c.xyz[0,0,0,2]),abs(c.xyz[-1,-1,-1,2]))
            if zmax>r.atlas.core:raise ValueError('central box leaves fixed clock core')
            if r.slicing.overlap and 2.*ext.mapping.W(r,until)<r.atlas.shoulder+zmax:
                raise ValueError('central clock box crosses the opposite axial shoulder')
        else:
            clearance=c.pair.a-c.pair.gamma*(k*until*c.pair.v+vol._peak(c.xyz[...,2]))
            if clearance<r.atlas.shoulder:raise ValueError('target crosses the axial clock ramp')
        sectors.append(dict(t=c.t,step=c.step,field=c.xyz.shape[:3],material=c.mesh.shape,
                            depth=c.mesh.depth,widths=c.mesh.widths.tolist(),pitch=c.mesh.pitch,
                            tangent=c.mesh.tangent,interval_end=c.limit/k))
        sectors[-1].update(thermal=c.config.get('thermal',False),heat_rate=c.config.get('heat_rate'),heat_length=c.config.get('heat_length'))
    if len({(s['thermal'],s['heat_rate'],s['heat_length']) for s in sectors})!=1:
        raise ValueError('both contact patches must use the same constitutive law')
    graph=b.exterior.graph(g.s)
    boxes=[(c.pair,c.mesh,None,dict(shape=c.xyz.shape[:3],origin=c.origin)) for c in b.children]
    settings={name:getattr(b.exterior,name) for name in ('cut','outer','half','dx')}
    endpoint=chart_coverage(r.slicing,(g.n,g.nz,g.guard,b.disk.layers),until,boxes,
                            exterior=settings,disk_radius=b.disk.radius)
    if __package__:from . import impact_topology
    else:import impact_topology
    topology=impact_topology.current(b)
    chart_end=(min(ext.mapping.W(r,0.,y) for y in (0.,r.pair.R))-ext.mapping.limit(r))/(r.pair.gamma**2*r.pair.v)
    box_end=chart_end
    if r.slicing.overlap:
        box_end=min(chart_end,(ext.mapping.W(r,0.)-.5*(r.atlas.shoulder+zmax))/(r.pair.gamma**2*r.pair.v))
    return dict(s=g.s,until=until,grid=[g.n,g.nz,g.guard,b.disk.layers],
                axial_chart_end=chart_end,central_box_clock_end=box_end,
                endpoint_geometry=endpoint,topology=topology,
                slicing=[r.atlas.core,r.atlas.shoulder,*r.slicing.parameters()],
                owners=[int(x.sum()) for x in graph.active],sectors=sectors,
                subcycles=b.subcycles,allocation=mosaic.audit())


def diagnostics(b,ds=0.):
    graph=b.exterior.graph(b.grid.s)
    fields=[]
    for tile,owned in zip(graph.sites,graph.active):
        U,V=tile.state[:2]
        fields.append(dict(g=vol._peak(U[owned]),gt=vol._peak(V[owned]),
                           unused_g=vol._peak(U[~owned]),unused_gt=vol._peak(V[~owned])))
    children=[]
    for c in b.children:
        info=c.evaluate()[2]
        row=dict(t=c.t,step=c.step,**{k:v for k,v in info.items() if k in
            ('max_speed','instant_face_speed','min_det','matter_guard','guard',
             'inner_speed','min_clock','relative_energy','density_mismatch','stress_change')})
        if c.mesh.normal_inertia:
            difference=c.endpoint_stress[...,0,:]-c.state[4]
            index=np.unravel_index(abs(difference).argmax(),difference.shape)
            row.update(row_error_components=abs(difference).max(axis=(0,1,2)).tolist(),
                       row_error_point=c.xyz[index[:3]].tolist())
            if c.work_audit is not None:
                work=c.work_audit.relocated
                row.update(relocated_peak=vol._peak(work),
                           energy_error_with_relocated_work=vol._peak(difference[...,0]+work))
        if c.config.get('thermal'):
            row.update(stored_heat=(cs.elastic.stored(c.material,c.state[2:4]+c.state[6:])/c.pair.h**2).tolist(),
                       peak_heat=[float(max(f.max(),e.max())) for f,e in zip(*c.state[8:])])
        row['motion']=impact_macro.motion(c.material,*c.state[2:4])
        row['donors']=expand.enclosure.live_clearance(c,ds*(1. if c.mesh.tangent else c.pair.gamma))
        children.append(row)
    return dict(fields=fields,children=children)


def reserve_motion(b,ds,cfl=.2):
    """Move a computational cut before a predicted stencil departure."""
    if not any(c.mesh.tail_growth for c in b.children):return b,None
    ds=min(ds,b.grid.dx/8.,*(cs.planned_ds(c,cfl,b.subcycles) for c in b.children))
    for c in b.children:
        k=1. if c.mesh.tangent else c.pair.gamma
        if expand.enclosure.live_clearance(c,k*ds)['warning']:
            if __package__:from . import impact_run_check
            else:import impact_run_check
            b,report=impact_run_check.prepare(b,b.grid.s+ds,ds=ds,cfl=cfl,lookahead=ds)
            return b,report['extension']
    return b,None


def window_end(s,until,window,ds):
    """Size only the first box. Neither the physical clock nor the CFL is reset."""
    if window is None:return until
    if not np.isfinite(window) or window<=0. or not s<until:
        raise ValueError('need a finite positive growth interval and a future endpoint')
    return min(until,max(0.,s)+max(window,ds))


def advance_window(b,cap,until,ds,cfl):
    """Extend ahead of a step that could cross the fully covered interval.

    Doubling the span from contact gives logarithmic reallocations. At
    no point is a step clipped just to hit a memory allocation boundary.
    """
    if cap>=until or b.grid.s+ds<=cap:return b,cap,None
    if __package__:from . import impact_run_check
    else:import impact_run_check
    target=min(until,max(2.*cap,b.grid.s+ds))
    b,report=impact_run_check.prepare(b,target,ds=ds,cfl=cfl)
    return b,target,dict(s=b.grid.s,until=target,extension=report['extension'],
                        contact_host_bytes=report['contact_host_bytes'],
                        topology=report['topology'])


def run(b,out,steps,until,ds,cfl=.2,checkpoint=0,*,extension=None,macro=False,window=None):
    cap=window_end(b.grid.s,until,window,ds)
    plan=inspect(b,cap)
    if window is not None:
        plan.update(first_window_end=cap,requested_until=until,growth_interval=window)
        if cap<until:
            if __package__:from . import impact_run_check
            else:import impact_run_check
            plan['future']=impact_run_check.window_plan(b,until)
    plan.update(event_output="moments" if macro else "full",cfl=cfl,max_ds=ds,step_limit=steps,checkpoint_interval=checkpoint)
    if extension is not None:plan.update(extension=extension)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    with (out/'plan.json').open('x') as f:json.dump(plan,f,indent=2,allow_nan=False)
    with (out/'steps.jsonl').open('x') as f:
        for i in range(1,steps+1):
            if b.grid.s>=until:break
            start=time.perf_counter()
            dt=min(ds,until-b.grid.s)
            b,cap,growth=advance_window(b,cap,until,dt,cfl)
            b,motion=reserve_motion(b,dt,cfl)
            events=[impact_macro.Observer() if macro else review.Events() for c in b.children]
            row=b.advance(dt,cfl,observers=events)
            if growth is not None:row['window_extension']=growth
            if motion is not None:row['motion_extension']=motion
            if macro:row['event_moments']=[obs.records() for obs in events]
            else:row['events']=[[a.tolist() for a in obs.arrays()] for obs in events]
            row.update(diagnostics(b,ds))
            row['seconds']=time.perf_counter()-start
            row['cycle']=i
            f.write(json.dumps(row,allow_nan=False)+'\n')
            f.flush()
            print(i,row['s'],row['seconds'],[sum(sum(step.get('impact_events',()))
                  for step in part) for part in row['native']],flush=True)
            if checkpoint and (i%checkpoint==0 or i==steps or b.grid.s>=until):
                b.save(out/f'joint_{b.grid.steps:08d}')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--short',type=Path)
    p.add_argument('--resume',type=Path)
    p.add_argument('--steps',type=int)
    p.add_argument('--until',type=float,default=.00012)
    p.add_argument('--clock-until',type=float,help='reserve the initial slice for later windows, without evolution')
    p.add_argument('--window',type=float,help='grow synchronized boxes from this initial span, keeping the final common clock')
    p.add_argument('--start',type=float,default=0.)
    p.add_argument('--ds',type=float,default=2.e-5)
    p.add_argument('--cfl',type=float,default=.1)
    p.add_argument('--layout',type=int,nargs=4,default=(12,72,15,10))
    p.add_argument('--subcycles',type=int,help='target fine-step count, defaults to 1 or the saved setting')
    p.add_argument('--checkpoint',type=int,default=0)
    sizes=(.0003,.0002,.00015,.0001)
    p.add_argument('--depth',type=float,choices=sizes,default=.0003)
    p.add_argument('--surface-h',type=float,choices=sizes,help='independent surface scale in metres')
    p.add_argument('--graded',action='store_true')
    p.add_argument('--first-fraction',type=float,help='central first layer as a fraction of mean depth')
    p.add_argument('--outer-fraction',type=float,default=.5,help='exterior first layer as a fraction of mean depth')
    p.add_argument('--wave-halo',action=argparse.BooleanOptionalAction,default=True)
    p.add_argument('--wide-grid',action='store_true',help='compact grid with a curved deep mesh, 7.5 mm field and overlapping shoulders')
    p.add_argument('--compact-grid',action='store_true',help='freeze fine contact labels, stretch only the new interior and use the low-tilt clock')
    p.add_argument('--overlap',action='store_true',help='use both axial clock shoulders in the common exterior')
    p.add_argument('--estimate',action='store_true',help='plan causal boxes without allocating the coupled fields')
    p.add_argument('--map-check',type=int,help='with --estimate, check this many intervals of parent geometry and all fine edges')
    p.add_argument('--work-audit',action='store_true')
    p.add_argument('--macro',action='store_true',help='keep per-phase contact moments instead of the complete event history')
    p.add_argument('--elastic',action='store_true',help='cold elastic control for new initial data')
    p.add_argument('--heat-rate',type=float,help='short-wave damping per local grid light crossing (default .25)')
    p.add_argument('--heat-length',type=float,help='fixed physical half-width in metres for both sectors and the ring')
    a=p.parse_args()
    if a.heat_length is not None and (a.elastic or not np.isfinite(a.heat_length) or a.heat_length<=0.):
        p.error('--heat-length requires thermal evolution and a positive finite value')
    if a.resume and (a.elastic or a.heat_rate is not None or a.heat_length is not None):p.error('restart uses the saved material law')
    if a.heat_rate is not None and (a.elastic or not np.isfinite(a.heat_rate) or a.heat_rate<0.):
        p.error('--heat-rate needs a nonnegative finite rate and a thermal run')
    if a.first_fraction is None and not a.graded:a.first_fraction=.5
    if a.subcycles is not None and a.subcycles<1:p.error('--subcycles must be positive')
    if a.resume and (a.compact_grid or a.overlap or a.wide_grid):p.error('restart uses saved mesh and clock')
    if a.clock_until is not None and a.resume:
        p.error('the clock is fixed by the saved physical slice')
    if a.map_check is not None and (not a.estimate or a.map_check<1):p.error('--map-check needs --estimate and a positive interval count')
    if a.estimate and (a.resume or a.short):
        p.error('--estimate plans a new mesh only. For live preflight use --resume without --short')
    if a.short is not None and (not a.steps or a.steps<1 or a.short.exists()):
        p.error('specify positive --steps and an unused --short directory')
    if a.checkpoint<0 or not 0.<a.cfl<.35 or not 0.<a.ds<np.inf:p.error('invalid integration parameters')
    if a.window is not None:
        if not a.short or not 0.<a.window<np.inf:p.error('--window needs --short and a positive initial span')
        if not a.resume:
            if a.clock_until is None:a.clock_until=a.until
            if a.clock_until<a.until:p.error('the reserved clock must cover the target')
    if a.estimate:
        clock,boxes=patches(a.until,a.start,a.depth,a.graded,a.wave_halo,
                            a.first_fraction,a.outer_fraction,surface_h=a.surface_h,
                            clock_until=a.clock_until,heat_length=a.heat_length,compact=a.compact_grid,overlap=a.overlap,wide=a.wide_grid)
        maps=None
        if a.map_check:
            maps=[chart_coverage(clock,a.layout,t,boxes)
                  for t in np.linspace(a.start,a.until,a.map_check+1)]
        print(json.dumps(dict(geometry_samples=maps,slicing=[clock.atlas.core,clock.atlas.shoulder,*clock.parameters()],
             patches=[b[-1] for b in boxes],thermal=not a.elastic,heat_length=a.heat_length,
             heat_rate=None if a.elastic else (.25 if a.heat_rate is None else a.heat_rate)),indent=2,allow_nan=False))
        return
    b=cs.Bundle.load(a.resume) if a.resume else initial(until=window_end(a.start,a.until,a.window,a.ds),start=a.start,
           compact=a.compact_grid,overlap=a.overlap,wide=a.wide_grid,layout=a.layout,subcycles=a.subcycles or 1,h=a.depth,graded=a.graded,audit=a.work_audit,
           halo=a.wave_halo,first_fraction=a.first_fraction,outer_fraction=a.outer_fraction,
           surface_h=a.surface_h,clock_until=a.clock_until,thermal=not a.elastic,heat_length=a.heat_length,
           heat_rate=.25 if a.heat_rate is None else a.heat_rate)
    extension=None
    if a.resume and a.until>b.grid.s:
        if a.subcycles is not None:b.subcycles=a.subcycles
        if __package__:from . import impact_run_check
        else:import impact_run_check
        cap=window_end(b.grid.s,a.until,a.window,a.ds)
        b,report=impact_run_check.prepare(b,cap,ds=a.ds,cfl=a.cfl)
        extension=report['extension']
    if a.short is None:
        print(json.dumps(dict(inspect(b,a.until),extension=extension),indent=2,allow_nan=False))
    else:run(b,a.short,a.steps,a.until,a.ds,a.cfl,a.checkpoint,extension=extension,macro=a.macro,window=a.window)


if __name__=='__main__':main()
