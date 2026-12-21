"""Connected equal portals. Plan by default. Offsets are lab ct in m,
or c*tau in the middle of the throat for the independent --throat test.

--short exercises the cold approach and the two-way three-dimensional
interaction, including geometric and constraint audits. No production data
are read or overwritten. A numbered checkpoint stores completed RK steps.
"""
import json
import argparse
import math
from dataclasses import asdict,replace
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from zipfile import ZipFile,BadZipFile
import numpy as np

if __package__:
    from . import impact_solver as solver,impact_enclosure,impact_audit,impact_constraint,pair_trial
    from . import impact_expand
else:
    import impact_solver as solver,impact_enclosure,impact_audit,impact_constraint,pair_trial
    import impact_expand

def write(path,data):
    path.write_text(json.dumps(data,indent=1,allow_nan=False,ensure_ascii=False),encoding='utf-8')

def compare(c):
    live=impact_constraint.report(c)
    independent=impact_constraint.report(c,direct=True)
    direct=impact_constraint.momentum_balance(c,direct=True)[0]
    evolved=impact_constraint.momentum_balance(c,direct=False)[0]
    rms=lambda v:float(np.sqrt(np.mean(np.sum(v*v,axis=-1))))
    diff=rms(evolved-direct)
    xyz=c.xyz[1:-1,1:-1,1:-1].copy()
    xyz[...,1]-=math.sqrt(c.pair.R**2-.25*c.pair.b**2)
    def first(v):
        return c.mesh.dx**3*np.einsum('ijkl,ijkm->lm',v,xyz)
    moment=first(direct)[1:]
    err=first(evolved-direct)[1:]
    power=(evolved-direct)**2
    plane=power[:,:,np.argmin(abs(xyz[0,0,:,2]))]
    def relative(axes):
        v=direct[...,axes]
        size=np.linalg.norm(v)
        return float(np.linalg.norm(evolved[...,axes]-v)/size) if size else None
    return dict(evolved=live,variational=independent,
                acceleration_sensitivity=impact_constraint.acceleration_sensitivity(c)
                if c.config.get("conservative") else None,
                rms_mismatch=diff,mismatch_over_direct=diff/rms(direct) if rms(direct) else None,
                energy_mismatch=relative(0),momentum_mismatch=relative(slice(1,4)),
                plane_fraction=float(plane.sum()/power.sum()) if power.sum() else None,
                component_rms=np.sqrt(power.mean(axis=(0,1,2))).tolist(),
                momentum_moment=moment.tolist(),moment_error=err.tolist(),
                relative_moment_error=float(np.linalg.norm(err)/np.linalg.norm(moment)) if moment.any() else None,
                direct_increment=rms(direct),evolved_increment=rms(evolved))

def trace_clock(c,old,previous,face,dt,left=0.,right=1.):
    """Timelike test on the chord in the midpoint physical metric.

    This is a resolved-time diagnostic. It cannot bound the velocity
    between sample points. The coordinate norm is kept separately.
    """
    q=.5*(left+right)
    t=c.t-(1.-q)*dt
    r=1.-q
    u=r*r*((1.+2.*q)*old[0]+q*dt*old[1])+q*q*((1.+2.*r)*c.state[0]-r*dt*c.state[1])
    return c.trace_interval(t,(right-left)*dt,previous,face,u)

def view(c,half=5):
    # Keep the ray volume independently of the duration and outer grid size.
    X=np.array([0.,np.sqrt(c.pair.R**2-c.pair.b**2/4.)+.005,0.])
    ijk=np.rint((X-c.origin)/c.mesh.dx).astype(int)
    region=tuple(slice(max(0,i-half),min(n,i+half+1)) for i,n in zip(ijk,c.xyz.shape))
    g,gt=c.metric()
    return c.xyz[region][0,0,0].copy(),g[region].copy(),gt[region].copy()

def integrate(c,end,folder,*,cfl=.28,dt_max=None,every=10,archive=True,step_limit=None):
    check=impact_enclosure.certificate(c,end)
    if not check['valid']:raise ValueError(check['reasons'])
    if not (0.<cfl<1. and end>c.t and every>0):raise ValueError('invalid clock')
    if step_limit is not None and step_limit<1:raise ValueError('need at least one step')
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    write(folder/'domain.json',check)
    start=perf_counter()
    if c.config.get('mixed'):
        c.trace_monitor=True
        if c.work_audit is not None:c.work_audit.stages.clear()
        c.flow=None
    init=c.report()
    start_grid=solver.impact_blocks.manifest(c)
    write(folder/'initial.json',init)
    def checkpoint():
        file=folder/f'checkpoint_{c.step:08d}.npz'
        if c.work_audit is not None:c.work_audit.save(file)
        c.save(file)
    checkpoint()
    times,values,rates=[],[],[]
    impulse=np.zeros(2)
    peaks=dict(cfl=0.,penetration_m=0.,face_speed=0.,face_physical_speed=0.,
               min_face_clock=math.inf,stage_residual=0.,bulk_speed=0.,
               contact_iterations=0,relative_contact_force=0.,stage_chord_speed=0.,
               boundary_velocity=0.,boundary_metric=0.,relative_energy=0.)
    if c.trace_monitor:peaks['instant_face_speed']=init['instant_face_speed']
    def record():
        x,g,gt=view(c)
        times.append(c.t)
        values.append(g)
        rates.append(gt)
        return x
    if archive:x=record()
    with (folder/'steps.jsonl').open('x',encoding='utf-8') as log:
        while c.t<end:
            old=c.state[:2]
            previous=c.evaluate()[1]
            info=c.advance(end,cfl,dt_max)
            report=c.report()
            face=c.evaluate()[1]
            chord,physical,clock=trace_clock(c,old,previous,face,info['dt'])
            # RK stages are approximate predictors, not accepted data.
            # Report their shorter chords separately to expose events
            # hidden by an average over the completed step.
            cuts=(0.,.5,1.) if len(c.stage_faces)==1 else (0.,.5,.75,1.)
            faces=(previous,*c.stage_faces,face)
            sub=max(trace_clock(c,old,faces[j],faces[j+1],info['dt'],cuts[j],cuts[j+1])[1]
                    for j in range(len(cuts)-1))
            if 'impact_events' in info:
                peaks['self_impacts']=(np.asarray(peaks.get('self_impacts',[0,0]))+
                                        info['self_impacts']).tolist()
                peaks['inner_speed']=max(peaks.get('inner_speed',0.),info['inner_speed'],report['inner_speed'])
                peaks['impact_events']=(np.asarray(peaks.get('impact_events',[0,0]))+
                                        info['impact_events']).tolist()
                peaks['impact_energy_defect']=max(peaks.get('impact_energy_defect',0.),info['impact_energy_defect'])
                # Keep true clocks of the impulsive events. A derivative
                # reconstructed from endpoint forces would miss all of them.
                events=[]
                for b,half in enumerate(c.last_impacts):
                    for j,e in enumerate(half):
                        # For edge-edge and reflected vertex-triangle pairs
                        # either set of vertices can be on the lower bank.
                        # An impact within a bank transfers zero to the other.
                        edge=c.material.xface[0].size//3
                        for row in e['events']:
                            et=c.t-(1.-.5*b)*info['dt']+row[12]
                            lower=row[:4]<edge
                            mom=row[4:8][lower].sum() if 0<lower.sum()<4 else 0.
                            J=(1.-2.*j)*mom*row[10]*row[11]/c.pair.h**2
                            events.append([float(et),j,float(J)])
                info['event_log']=sorted(events)
                for j,target in enumerate(info['impulse']):
                    total=math.fsum(z[2] for z in events if z[1]==j)
                    if not math.isclose(total,target,rel_tol=1.e-12,abs_tol=1.e-23):
                        raise ArithmeticError('event archive changed branch impulse')
            if c.trace_monitor:
                peaks['instant_face_speed']=max(peaks['instant_face_speed'],info['instant_face_speed'],
                                                report['instant_face_speed'])
            peaks['stage_chord_speed']=max(peaks['stage_chord_speed'],sub)
            impulse+=info['impulse']
            peaks['cfl']=max(peaks['cfl'],info['cfl'])
            peaks['penetration_m']=max(peaks['penetration_m'],-info['gap'],-report['gap'])
            peaks['face_speed']=max(peaks['face_speed'],chord)
            peaks['face_physical_speed']=max(peaks['face_physical_speed'],physical)
            peaks['min_face_clock']=min(peaks['min_face_clock'],clock)
            peaks['bulk_speed']=max(peaks['bulk_speed'],report['max_speed'])
            peaks['stage_residual']=max(peaks['stage_residual'],report['iteration'],info['iteration'])
            for field in ('contact_iterations','relative_contact_force'):
                peaks[field]=max(peaks[field],report[field],info[field])
            peaks['boundary_velocity']=max(peaks['boundary_velocity'],report['matter_guard'])
            peaks['boundary_metric']=max(peaks['boundary_metric'],report['guard'])
            peaks['relative_energy']=max(peaks['relative_energy'],max(map(abs,report['relative_energy'])))
            entry=dict(state=report,advance=info,face_chord_speed=chord,
                       face_physical_speed=physical,min_face_clock=clock,stage_chord_speed=sub)
            log.write(json.dumps(entry,allow_nan=False)+'\n')
            log.flush()
            if not (clock>0. and sub<1.) or peaks['penetration_m']>1.e-8*c.mesh.depth:
                raise ArithmeticError('contact trace failed independent speed or gap check')
            if archive:record()
            limit=step_limit is not None and c.step-init['step']>=step_limit
            if c.step%every==0 or c.t==end or limit:
                checkpoint()
            if limit:break
    out=dict(grid_start=start_grid,grid_end=solver.impact_blocks.manifest(c),
             config=c.config,initial=init,terminal=report,peaks=peaks,elapsed=perf_counter()-start,
             clock='throat c*tau' if c.mesh.tangent else 'exterior c*t',
             stage_chords_timelike=bool(peaks['stage_chord_speed']<1.),
             impulse_both_crossings=(None if c.mesh.tangent else (2.*impulse).tolist()),
             impulse_this_domain=impulse.tolist(),constraint=compare(c))
    if archive:
        f=folder/'ray_volume.npz'
        np.savez_compressed(f,xyz0=x,dx=c.mesh.dx,t=times,g=values,gt=rates)
        out['ray']=impact_audit.audit(f,steps=73,start=np.array([0.,
            math.sqrt(c.pair.R**2-.25*c.pair.b**2)+.005,-.5*(times[-1]-times[0])]))
    if c.work_audit is not None:out['work']=c.work_audit.report()
    write(folder/'result.json',out)
    return out

def _host_budget():
    avail=impact_expand._available()
    return int(.75*avail) if avail is not None else 4*1024**3


def _device_budget():
    # Only the CLI, which will evaluate the CUDA RHS, needs a live device.
    return int(solver.gh.cp.cuda.runtime.memGetInfo()[0])


def _layout(pair,mesh,t0,end,*,max_bytes=None,max_device_bytes=None):
    """Preflight both axes and memory using the two-dimensional footprint."""
    if not (math.isfinite(t0) and math.isfinite(end) and t0<=0. and end>=t0):
        raise ValueError('need finite initial <= 0 and until >= initial')
    budget=_host_budget() if max_bytes is None else int(max_bytes)
    info=impact_expand.estimate(pair,mesh,end,t_start=t0,max_bytes=budget,
                                max_device_bytes=max_device_bytes)
    m=replace(mesh,**{k:info[k] for k in ('positive','negative','layers','wall')})
    # local_grid uses only min and max of the reference volume. Reproduce
    # its exact origin and padding for comparability with existing trials.
    low,high,sag=impact_expand._footprint(pair,m,0.,0.)
    proxy=SimpleNamespace(pair=pair,mesh=m,x=np.stack((low,high)))
    origin,shape=solver.local_grid(proxy,max(solver.bound(pair,m),abs(t0)))
    hi=origin+m.dx*(np.array(shape)-1)
    required=np.asarray(info['origin'])
    top=required+m.dx*(np.array(info['shape'])-1)
    if np.all(origin<=required+1.e-14) and np.all(hi>=top-1.e-14):
        try:
            mem=impact_expand._memory(m,shape,budget,max_device_bytes)
            needed,_=impact_expand._geometry(pair,m,origin,hi,sag,end)
        except (MemoryError,ValueError):
            # A large optional pad may leave the chart. The minimal grid
            # was already checked with the same safety and memory bounds.
            pass
        else:
            if needed==m:
                return m,origin,shape,mem
    return m,required,tuple(info['shape']),info


def make(pair,mesh,t0,end,*,max_bytes=None,max_device_bytes=None,mixed=False,analytic=False):
    m,origin,shape,_=_layout(pair,mesh,t0,end,max_bytes=max_bytes,max_device_bytes=max_device_bytes)
    return solver.Collision(pair,m,t=t0,origin=origin,shape=shape,compatible=True,bonds=True,commuting=True,mixed=mixed,analytic=analytic)


def _checkpoint_layout(path,end,*,advance=False,max_bytes=None,max_device_bytes=None):
    """Check the manifest and array headers before loading any tensor."""
    io=solver.impact_io
    budget=_host_budget() if max_bytes is None else int(max_bytes)
    def header(f,ab):
        version=np.lib.format.read_magic(f)
        if version not in ((1,0),(2,0),(3,0)):
            raise ValueError('unknown checkpoint member format')
        read=(np.lib.format.read_array_header_1_0 if version==(1,0)
              else np.lib.format.read_array_header_2_0)
        shape,_,dtype=read(f)
        if (dtype.hasobject or any(k<0 for k in shape) or
                f.tell()+math.prod(shape)*dtype.itemsize!=ab.file_size):
            raise ValueError('checkpoint array header and size disagree')
        return shape,dtype
    try:
        with ZipFile(path) as archive:
            meta=archive.getinfo('manifest.npy')
            if meta.file_size>budget:raise MemoryError('manifest exceeds memory budget')
            with archive.open(meta) as f:
                shape,dtype=header(f,meta)
                if len(shape)!=1 or dtype!=np.uint8:raise ValueError('invalid checkpoint manifest')
                data=json.loads(f.read().decode('utf8'))
            if not isinstance(data,dict) or data.get('format')!=io._FORMAT:
                raise ValueError('unknown impact checkpoint format')
            cfg=data['config']
            names,fields=io._names(cfg),io._layout(cfg)
            if not isinstance(cfg.get('bonds',False),bool) or (cfg.get('bonds') and not cfg.get('conservative')):
                raise ValueError('invalid checkpoint bond settings')
            io._json(cfg)
            if sorted(archive.namelist())!=sorted([k+'.npy' for k in ('manifest',*names)]):
                raise ValueError('checkpoint members differ from manifest')
            t=data['t']
            if (type(t) not in (int,float) or not math.isfinite(t) or not math.isfinite(end)
                    or t>end or (advance and t==end)):
                raise ValueError('until must follow the saved clock for an advance')
            if type(data['step']) is not int or data['step']<0:
                raise ValueError('invalid checkpoint step')
            pair=io.pair_from(cfg)
            mesh=solver.Mesh(**cfg['mesh'])
            actual=impact_expand._memory(mesh,cfg['shape'],budget,max_device_bytes)
            impact_expand.estimate(pair,mesh,end,t_start=t,max_bytes=budget,
                                   max_device_bytes=max_device_bytes)
            for name,target in zip(names,fields):
                member=archive.getinfo(name+'.npy')
                with archive.open(member) as f:
                    shape,dtype=header(f,member)
                if (shape!=target or dtype!=np.float64 or
                        data['arrays'][name]!=dict(shape=list(target),dtype=dtype.str)):
                    raise ValueError('inconsistent checkpoint field '+name)
            return actual
    except (BadZipFile,KeyError,TypeError,EOFError) as exc:
        raise ValueError('invalid impact checkpoint') from exc


def _restart(path,end,*,advance=False,max_bytes=None,max_device_bytes=None):
    _checkpoint_layout(path,end,advance=advance,max_bytes=max_bytes,max_device_bytes=max_device_bytes)
    # The saved grid can need additional guards even within its original
    # nominal time cap. grow returns the same object when already covered.
    return impact_expand.grow(solver.Collision.load(path),end,max_bytes=max_bytes,
                              max_device_bytes=max_device_bytes)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--throat',action='store_true',help='independent central incident patch on the throat clock')
    p.add_argument('--tangent',type=float,help='central y spacing in m')
    p.add_argument('--integrate-weight',action=argparse.BooleanOptionalAction,default=True,
                   help='integrate the sharply varying radial inertia coefficient')
    p.add_argument('--short',type=Path,metavar='NEW_DIRECTORY',help='execute a short trial and write diagnostics')
    p.add_argument('--restart',type=Path,help='completed local checkpoint; plan only without --short')
    p.add_argument('--until',type=float,help='chart time in metres from its own first contact')
    p.add_argument('--initial',type=float)
    p.add_argument('--pitch',type=float,default=.003)
    p.add_argument('--depth',type=float)
    p.add_argument('--normal-scheme',choices=('endpoint','midpoint','sbp','sbp4','biased'))
    p.add_argument('--mixed',action=argparse.BooleanOptionalAction,default=None,
                   help='subcell tangential inertia on each branch')
    p.add_argument('--normal-inertia',action=argparse.BooleanOptionalAction,default=None,
                   help='evolve three face momenta with elastic impacts (default in the throat and in windows)')
    p.add_argument('--wall',type=int,default=None,help='central fitted side-wall rows, experimental')
    p.add_argument('--surface-quadrature',action=argparse.BooleanOptionalAction,default=None,
                   help='use a surface endpoint and an inner velocity point for the first-layer inertia')
    p.add_argument('--wall-spacing',type=float,help='axial spacing along the cylindrical wall in m')
    p.add_argument('--wave-halo',action=argparse.BooleanOptionalAction,default=None,
                   help='reserve material layers beyond the incident causal front on a dynamic wall')
    p.add_argument('--radial-scale',type=float,help='first cap row pitch in nominal pitch units')
    p.add_argument('--radial-power',type=float,help='exponent of the folded-grid radius map')
    p.add_argument('--inclination',type=float,help='angle of inward grid lines in degrees, defaults to the trace angle')
    p.add_argument('--angle',type=float,help='fixed normal angle in degrees for a fitted wall')
    p.add_argument('--analytic',action=argparse.BooleanOptionalAction,default=None,
                   help='differentiate the incident fields analytically in the connection')
    p.add_argument('--work-audit',action='store_true',help='integrate contact work from the incoming state')
    p.add_argument('--stagger',type=float,help='fraction of transverse pitch, in [0, .5]')
    p.add_argument('--grading',type=float,default=0.,help='fractional growth per layer relative to the surface cell')
    p.add_argument('--dx',type=float)
    p.add_argument('--layers',type=int)
    p.add_argument('--cfl',type=float)
    p.add_argument('--dt-max',type=float)
    p.add_argument('--every',type=int,default=10)
    p.add_argument('--window',type=float,help='advance in recorded windows of this light travel length (m)')
    p.add_argument('--window-steps',type=int,default=64,help='bound memory for ray records in each window')
    args=p.parse_args()
    cfl_specified=args.cfl is not None
    if not args.restart:
        if args.normal_inertia is None:
            args.normal_inertia=((args.throat or args.window is not None)
                                 and args.mixed is not False and args.surface_quadrature is not False)
        if args.normal_inertia:
            if args.cfl is None:args.cfl=.14
            if args.normal_scheme is None:args.normal_scheme='sbp'
            if args.throat:
                if args.wall is None:args.wall=4
                if args.wall and args.wall_spacing is None:args.wall_spacing=.00030
                if args.wall and args.radial_scale is None:args.radial_scale=1.30
                if args.wall and args.radial_power is None:args.radial_power=.85
                if args.wave_halo is None:args.wave_halo=bool(args.wall)
    if args.tangent is not None and not args.throat:p.error('tangent is specific to --throat')
    if (args.angle is not None or args.inclination is not None) and not args.wall:p.error('angle needs --wall')
    if args.wall and (not args.throat or args.wall<2):p.error('use --throat --wall with at least 2 rows')
    if args.mixed is False and args.surface_quadrature:p.error('surface quadrature requires mixed contact')
    if args.normal_inertia and (args.mixed is False or args.surface_quadrature is False):
        p.error('normal inertia requires mixed surface quadrature')
    if args.throat and not args.integrate_weight:p.error('vertex inertia failed the central causal check')
    if args.restart and args.until is None:p.error('specify the end on the saved clock with --until')
    for key,a,b in [('until',.0006,.00012),('initial',-.00015,-.00003),('depth',.00015,.0003),
                    ('dx',.005,.006),('layers',10,7),('cfl',.28,.2),('tangent',0.,.010)]:
        if getattr(args,key) is None:setattr(args,key,b if args.throat else a)
    if args.short is not None and args.short.exists():p.error('choose a new trial directory')
    if not math.isfinite(args.until):p.error('until must be finite')
    if not 0.<args.cfl<1.:p.error('need 0 < cfl < 1')
    if args.dt_max is not None and not (math.isfinite(args.dt_max) and args.dt_max>0.):
        p.error('dt-max must be finite and positive')
    if args.every<1:p.error('checkpoint interval must be positive')
    if args.window is not None:
        if not (0.<args.window<math.inf and args.window_steps>=1):p.error('invalid window')
        if not args.restart and not args.normal_inertia:p.error('windows require --normal-inertia')
        target=args.until
        if not args.restart:args.until=min(target,args.initial+args.window)
    if args.restart and not args.restart.is_file():p.error('checkpoint file not found')
    if not args.restart:
        if not 0.<=args.grading<=1.:p.error('need a layer growth coefficient in [0,1]')
        if args.throat and not (math.isfinite(args.tangent) and args.tangent>0.):
            p.error('need positive finite tangent spacing')
        if not (math.isfinite(args.initial) and args.initial<=0. and args.until>=args.initial):
            p.error('need finite initial <= 0 and until >= initial')
        if args.short and args.until==args.initial:p.error('a trial needs a positive interval')
        if args.layers<4 or not all(math.isfinite(x) and x>0. for x in (args.pitch,args.depth,args.dx)):
            p.error('need at least four layers and finite positive spacings')
    try:
        gpu=_device_budget()
        if args.restart:
            if args.window is not None:
                _checkpoint_layout(args.restart,target,advance=bool(args.short),max_device_bytes=gpu)
                with np.load(args.restart,allow_pickle=False) as data:
                    args.until=min(target,json.loads(data['manifest'].tobytes())['t']+args.window)
            c=_restart(args.restart,args.until,advance=bool(args.short),max_device_bytes=gpu)
            if c.mesh.normal_inertia and not cfl_specified:args.cfl=.14
            if args.throat and not c.mesh.tangent:p.error('checkpoint is in the exterior')
            if args.mixed:c.activate_trace()
            if args.analytic is not None and args.analytic!=bool(c.config.get('analytic')):
                p.error('restart must retain the saved connection scheme')
            if args.mixed is False and c.config.get('mixed'):p.error('cannot discard the active trace')
            if args.inclination is not None and c.mesh.inclination!=math.radians(args.inclination):
                p.error('fixed grid inclination on restart')
            if args.angle is not None and c.mesh.angle!=math.radians(args.angle):p.error('fixed grid angle on restart')
            for field in ('normal_scheme','stagger','wall','radial_scale','radial_power','wall_spacing','surface_quadrature','normal_inertia','wave_halo'):
                value=getattr(args,field)
                if value is not None and value!=getattr(c.mesh,field):p.error('cannot change saved '+field)
        else:
            pair=solver.Pair()
            if args.throat:
                if __package__:from .impact_throat import Throat
                else:from impact_throat import Throat
                pair=Throat.from_pair(pair)
            m=solver.Mesh(pitch=args.pitch,layers=args.layers,positive=4 if args.throat else 10,
                          negative=8 if args.throat else 5,tangent=args.tangent,
                          depth=args.depth,dx=args.dx,grading=args.grading,
                          integrate_weight=args.throat or args.integrate_weight,
                          stagger=(.025 if args.throat else .25) if args.stagger is None else args.stagger,
                          normal_scheme=args.normal_scheme or ('endpoint' if args.throat else 'sbp'),
                          wall=(4 if args.throat and args.mixed is not False else 0) if args.wall is None else args.wall,
                          angle=math.radians(args.angle if args.angle is not None else 8.),
                          wall_spacing=args.wall_spacing,
                          surface_quadrature=(args.mixed is not False and args.surface_quadrature is not False),
                          normal_inertia=bool(args.normal_inertia),
                          wave_halo=bool(args.wave_halo),
                          radial_scale=1. if args.radial_scale is None else args.radial_scale,
                          radial_power=1. if args.radial_power is None else args.radial_power,
                          inclination=None if args.inclination is None else math.radians(args.inclination))
            c=make(pair,m,args.initial,args.until,max_device_bytes=gpu,
                   mixed=args.mixed is not False,analytic=args.analytic is not False)
    except (ValueError,MemoryError,ArithmeticError,OSError,RuntimeError) as exc:
        p.error(str(exc))
    if args.window is not None:
        if not c.mesh.normal_inertia:p.error('windowed restart needs saved normal inertia')
        try:
            final_grid=impact_expand.estimate(c.pair,c.mesh,target,t_start=c.t,max_device_bytes=gpu)
        except (ValueError,MemoryError) as exc:p.error(str(exc))
    if args.short:
        # A sub-ulp cap can otherwise leave the RK loop at the same timestamp.
        bound=args.cfl*c.mesh.dx
        if args.dt_max is not None:bound=min(bound,args.dt_max)
        if c.t+bound<=c.t or args.until-bound>=args.until:
            p.error('step cap cannot advance this interval in double precision')
    if args.work_audit:
        if __package__:from .impact_work import Work
        else:from impact_work import Work
        try:Work(c,history=args.restart if c.t>0. else None)
        except ValueError as e:p.error(str(e))
    plan=impact_enclosure.certificate(c,args.until)
    if not plan['valid']:p.error(str(plan['reasons']))
    if not args.short:
        print(json.dumps(dict(scope='local incident chart only',config=c.config,coverage=plan,
                     blocks=solver.impact_blocks.manifest(c),
                     window_plan=final_grid if args.window is not None else None,
                     initial=c.report(),whole_collision_supported=False),indent=1,allow_nan=False))
        return
    approach=None
    if not args.restart and not c.mesh.tangent:
        # The chart overlap is the exact incident solution. No nonzero
        # perturbation may be reset by this analytic transfer.
        approach=pair_trial.approach(c.pair)
        if not c.report()['g']==c.report()['velocity']==0.:raise ArithmeticError('bad incident state')
    if args.window is not None:
        if __package__:from .impact_continue import segments
        else:from impact_continue import segments
        row=segments(c,target,args.short,span=args.window,steps=args.window_steps,cfl=args.cfl,
                     dt_max=args.dt_max,every=args.every,device=gpu)
        if approach:write(args.short/'approach.json',approach)
        print(json.dumps(row,indent=1,allow_nan=False))
        return
    result=integrate(c,args.until,args.short,cfl=args.cfl,dt_max=args.dt_max,every=args.every)
    if approach:write(args.short/'approach.json',approach)
    label='throat c*tau' if c.mesh.tangent else 'exterior c*t'
    print(json.dumps(dict(clock=label,**{k:result[k] for k in ('terminal','peaks','elapsed',
                     'impulse_this_domain','impulse_both_crossings')},
                     errors={k:result['constraint'][k] for k in
                             ('mismatch_over_direct','energy_mismatch','momentum_mismatch')}),indent=1))

if __name__=='__main__':main()
