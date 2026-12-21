"""Adaptive, fully coupled 3-D portal evolution. Use --plan for a read-only estimate."""
import argparse,json,math,os,shutil,signal,sys
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
import numpy as np
if __package__:
    from . import control,subcycle,slicing
    from .solver import Config,Solver,cp,CAUSAL_MODEL
    from .adaptive import Policy,build,remap,guard_peak
    from .adaptive_io import AdaptiveArchive,load_checkpoint,time_at,ArchiveFull,packed_frame_bound
else:
    import control,subcycle,slicing
    from solver import Config,Solver,cp,CAUSAL_MODEL
    from adaptive import Policy,build,remap,guard_peak
    from adaptive_io import AdaptiveArchive,load_checkpoint,time_at,ArchiveFull,packed_frame_bound


def profile():
    return Config(sx=64,sy=64,nz=128,amp=.008,radius=1.17,cx=.18,cy=-.09,dt=.0056),Policy(epoch=128)


def restart_path(path,v9=False):
    """A hard failure inside a pair can leave a display-only final midpoint."""
    path=Path(path)
    directory=path.is_dir()
    files=sorted(path.glob('checkpoint_*.npz'),reverse=True) if directory else [path]
    if not files:raise FileNotFoundError(f'no complete checkpoint in {path}')
    for f in files:
        with np.load(f,allow_pickle=False) as src:
            info=json.loads(src['__portal_checkpoint__'].tobytes())['info']
        v9=v9 or info.get('continuous',{}).get('version')==2
        if not v9 or info.get('restart_phase')=='synchronized':
            if f!=files[0]:print(f'Resuming synchronized checkpoint {f}',flush=True)
            return f
        if info.get('restart_phase')!='dense midpoint' or not directory:
            raise ValueError(f'v9 needs a synchronized checkpoint, got {f}. Select a synchronized file or its run directory.')
        print(f'Skipping display-only midpoint {f}',flush=True)
    raise ValueError(f'no synchronized v9 checkpoint in {path}')


def available_ram():
    if os.name=='nt':
        import ctypes
        status=(ctypes.c_uint64*8)()
        status[0]=64
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            raise ctypes.WinError()
        return int(status[2])
    return os.sysconf('SC_AVPHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')


def footprint(q,window,raw,ceiling=False,*,pipeline=False):
    # nx,ny grow monotonically. Splitting a 2h..4h interval can add at most
    # floor(d/h)-1 nodes. A tighter bound follows from midpoint-only splitting.
    def count(a,h):
        if not ceiling:return len(a)
        gap=np.diff(a)/h
        return len(a)+int((gap>=2-1.e-10).sum())+2*int((gap>=4-1.e-10).sum())
    nx,ny=count(q.x,q.dx),count(q.y,q.dy)
    n=nx*ny*q.c.nz
    f=n*160
    mat=q.mn*96
    carry=0 if raw else max(1,2*(window.bit_length()-1))
    extra,device,ext=control.cost(q)
    if q.info.get('smart_time'):device+=subcycle.device_bytes(q)+32*q.mn+128*2**20
    if q.info.get('rim'):device+=64*q.mn+16
    if q.info.get('adm_transfer'):device+=208*q.mn+32*nx*ny
    if q.info.get('slicing'):device+=24*n+24*nx*ny
    if q.info.get('continuous'):
        if __package__:from . import continuum
        else:import continuum
        device+=continuum.device_bytes(q)+16*nx*ny+8*q.mn
        if q.info['continuous'].get('adaptive_v10'):
            if __package__:from . import adaptive_v10
            else:import adaptive_v10
            device+=adaptive_v10.device_bytes(q)
        if q.info['continuous'].get('filter'):
            if __package__:from . import adm_filter
            else:import adm_filter
            device+=adm_filter.device_bytes(q)
    # During the post-check the candidate, source and two constraint
    # vectors coexist. The preconditioner reuses the residual storage.
    projection_host=0
    if q.info.get('projection',{}).get('every'):
        spec=q.info.get('atlas')
        padded=sum(len(spec[key])*(m+4)**3 for key,m in
                   (('base',spec['n']),('fine',2*spec['n']))) if spec else 0
        projection_host=320*n+416*padded+256*2**20
        if q.info.get('adm_transfer'):projection_host+=mat//2
    # The synchronous budget includes two extra full metric arrays for
    # recovery/remap. The pipeline instead keeps one encoder input and
    # at most one immutable checkpoint. It drains both before recovery
    # or regridding. Only payloads above the staging cap use a temp tail.
    stage=0
    if pipeline:
        target=(window+1)*(f+ext)//8
        stage=max(32<<20,min(2048<<20,((target+(8<<20)-1)//(8<<20))*(8<<20)))
    overhead=2*(mat+ext+stage)+(64<<20) if pipeline else 0
    return dict(shape=[nx,ny,q.c.nz],sites=n,checkpoint=f+mat+ext,frame=f,external=extra,stage_bytes=stage,
        device=device+(420 if 'clock' in q.info else 412)*n+984*q.mn+nx*ny*1024+q.mx*q.my*104+768*(q.mx+q.my)*q.c.nz,
        host=(carry+3)*f+3*mat+nx*ny*8192+768*2**20+4*ext+projection_host+overhead)


def plan(c,p,first,steps,output,window,raw,every,budget,reserve):
    root=Path(output).resolve()
    while not root.exists():root=root.parent
    free=shutil.disk_usage(root).free
    mem=available_ram()
    vram=int(cp.cuda.runtime.memGetInfo()[0])
    last=first+steps
    q=build(c,p,through=p.horizon(last-1))
    hi=footprint(q,window,raw,True)
    nominal=footprint(q,window,raw)
    j=first
    spans=0
    frames=base_frames=0
    while j<last:
        end=p.horizon(j)
        qa=build(c,p,through=end)
        frames+=footprint(qa,window,raw,True)['frame']*(1+min(end,last)-j)
        base_frames+=footprint(qa,window,raw)['frame']*(1+min(end,last)-j)
        spans+=1
        j=end
    ck=2+((steps-1)//every if every else 0)
    # FP64 comparison size, not a promise about the data-dependent codec.
    size=frames+ck*hi['checkpoint']
    return dict(model=CAUSAL_MODEL,first=first,last=last,delta_tau=q.dt,tau=q.dt*last,
                physical_time_s=q.dt*last*q.h/299792458.,epochs=spans,
                last_base=nominal,last_max_refinement=hi,
                available=dict(device=vram,host=mem,disk=free,budget=budget,reserve=reserve),
                fp64_base_frames=base_frames,fp64_comparison_bytes=size,estimated_fit=dict(
                   device=hi['device']+512*2**20<=vram,host=hi['host']<=mem,
                   fp64=size<min(free-reserve,budget)))


def diagnostics(s,f,step,check,stride):
    q=s.mesh
    center=f[4,q.nx//2,q.ny//2]
    d=dict(guard_peak=guard_peak(f),center_gxx_modes=(abs(np.fft.rfft(center))/len(center)).tolist())
    if 'atlas' in q.info:
        d['overlap_peak']=d.pop('guard_peak')
    elif d['guard_peak']>q.info['policy']['edge_tol']:
        raise FloatingPointError(f'edge guard too large at step {step}: {d["guard_peak"]:.5g}')
    if check:
        d.update(s.diagnostics(f,stride,prepared=True))
        if q.info.get('continuous',{}).get('version')==2:
            if __package__:from . import material_charge
            else:import material_charge
            d['label_charge']=material_charge.observe(s)
        # The collar reference g00 is exactly -1, also at inserted knots.
        # Fixed-coordinate observers may leave the light cone while the
        # time slices remain spacelike. Track the crossing independently.
        d['max_g00']=float(f[0].max()-1.)
        d['non_timelike_coordinate_sites']=int(np.count_nonzero(f[0]>=1.))
        a=s.M[:3].get()
        d.update(face_split_x=float(abs(a[0,0,[0,-1]]-a[0,1,[0,-1]]).max()),
                 face_split_y=float(abs(a[1,0,:,[0,-1]]-a[1,1,:,[0,-1]]).max()))
    return d


def _refine_time(s,d):
    # Both kernels still enforce the hard 0.65 bound at each RK stage.
    d['gravity_courant']=float(s.monitor[1].max().get())
    if 'material_courant' not in d:d['material_courant']=float(s.buf[48].max().get())
    return max(d['gravity_courant'],d['material_courant'])>.50


def initialize_rim(s,state,old,donor=None):
    q=s.mesh
    if not q.info.get('rim') or not any(q.info['rim']['added']):return
    if __package__:from . import rim_prolong
    else:import rim_prolong
    if s.adm:
        if donor is None:raise ValueError('missing donor for v7 gravity refinement')
        ref=(q.rx,q.ry)
        if any(not np.array_equal(a,b) for a,b in
               zip(q.info.get('ale_axes',ref),old.get('ale_axes',ref),strict=True)):
            raise ValueError('material labels changed before gravity refinement')
        if __package__:from . import rim_momentum
        else:import rim_momentum
        # The new Hermite interpolant changes the metric at the material
        # samples even when all inherited gravity nodes remain unchanged.
        first=rim_momentum.transfer(s,donor)
    # Collect the signed source on the destination mesh, including static
    # subtraction and lowering at the receiving node. No RK step is taken.
    s.stage(check=True,measure_cfl=True,stress_only=True)
    s._check('rim interpolation')
    correction=rim_prolong.correct(state['metric'],s.T.get(),q.info,old['axes_xy'])
    q.info['rim']['correction']=correction
    s.U.set(state['metric'])
    if s.adm:
        # Solve against the ORIGINAL donor again. The intermediate stress
        # estimated the constraint correction, not a new momentum target.
        import zlib
        final=rim_momentum.transfer(s,donor)
        original=zlib.crc32(state['material'][3:])
        state['material']=s.M.get()
        correction['momentum']=dict(hermite=first,corrected=final,
            velocity_crc32=[original,zlib.crc32(state['material'][3:])])
    print('rim initialization',json.dumps({k:v for k,v in correction.items() if k!='crc32'}),flush=True)


def _rezone(q,state):
    if __package__:from . import ale
    else:import ale
    state,q.info['ale_report']=ale.rezone_state(q,state,face_motion=.08)
    print('ALE',json.dumps(q.info['ale_report']),flush=True)
    return state


def _advance_clock(local,target_tau):
    """Return the exact next knot and whether a second small step fits.

    An in-flight outer RK step cannot change its duration. Keep the last
    (possibly short) interval synchronized, rescaling the prepared RHS.
    """
    s=local.s
    tau=s.mesh.info['times'][-1]
    nxt=tau+s.dt
    if target_tau is None:return nxt,True
    if nxt>=target_tau:
        if local.pending:raise RuntimeError('terminal knot inside pending subcycle')
        local.change_dt(target_tau-tau)
        return target_tau,False
    return nxt,nxt+s.dt<target_tau


def evolve(c,p,output,steps,*,restart=None,wall=None,request=None,check_every=32,
           stride=3,window=8,raw=False,warn_surface=False,adaptive_time=False,v5=False,v7=False,face_batch=None,
           rim_planes=None,stop_t=None,project_every=None,project_amount=None,pipeline=False,
           max_dt=None,gravity_cfl=None,lapse_driver=None,volume_jump=None,v8=False,
           constraint_gain=None,gh_damping=None,ko_strength=None,v9=False,
           h_restore=None,adm_filter=None,quality_limit=None,adaptive_v10=False,**kwargs):
    first,old,state=restart or (0,None,None)
    continuous=(old or {}).get('continuous')
    v9=v9 or adaptive_v10 or (continuous or {}).get('version')==2
    v8=v8 or v9 or bool(continuous) or any(v is not None for v in (constraint_gain,gh_damping,ko_strength))
    if not v9 and any(v is not None for v in (h_restore,adm_filter,quality_limit)):
        raise ValueError('new control and quality options require --v9')
    if v9 and old and old.get('restart_phase')!='synchronized':
        raise ValueError('v9 requires a synchronized restart')
    if v9 and old and old.get('adm_transfer') and not continuous and adm_filter:
        raise ValueError('filtered v9 transfer needs a v6 or matching v9 checkpoint')
    prior_limit=(old or {}).get('quality_limit') if v9 else None
    if quality_limit is None:quality_limit=prior_limit
    elif quality_limit==0.:quality_limit=None  # explicit opt-out also clears inherited streaks
    if quality_limit is not None and not 0.<quality_limit<math.inf:
        raise ValueError('positive finite constraint limit required')
    # Preserve a partial streak over a synchronized restart, including a
    # scheduled checkpoint. An explicitly restarted stopped run starts anew.
    quality_count=(old or {}).get('quality_count',0) if quality_limit and quality_limit==prior_limit else 0
    if quality_count>=3:quality_count=0
    quality_stop=False
    if v8:
        if __package__:from . import continuum
        else:import continuum
        continuous=continuum.settings(continuous,constraint_gain,gh_damping,ko_strength,
                                     v9=v9,restore=h_restore,filter_strength=adm_filter)
        if adaptive_v10 and not continuous.get('adaptive_v10'):
            if __package__:from .adaptive_v10 import settings
            else:from adaptive_v10 import settings
            continuous['adaptive_v10']=settings()
        if continuous.get('adaptive_v10') and continuous.get('filter'):
            raise ValueError('v10 requires unfiltered ADM transfer')
        if old and not old.get('adm_transfer'):continuous['component_join_step']=first
        if project_every:raise ValueError('discrete state projection is incompatible with v8')
        v7=True
        project_every=0
        if not (old or {}).get('slicing') and lapse_driver is None:lapse_driver=(2. if v9 else 36.,1.6)
        if rim_planes is None:rim_planes=(old or {}).get('rim',{}).get('cap',60) if (old or {}).get('continuous') else (48 if v9 else 60)
        if volume_jump is None:volume_jump=(old or {}).get('rim',{}).get('volume_jump',.2)
    inherited=bool(old and old.get('adm_transfer'))
    v7=v7 or inherited or face_batch is not None or volume_jump is not None
    prior=(old or {}).get('rim',{})
    if v7:
        if face_batch is None:face_batch=prior.get('face_batch',16 if v9 else 8)
        if face_batch<1:raise ValueError('positive free-face batch size required')
        if rim_planes is None:rim_planes=prior.get('cap',24)+(0 if inherited else face_batch)
    elif rim_planes is None and prior:rim_planes=prior['cap']
    v5=v5 or rim_planes is not None or bool(old and old.get('smart_time'))
    if max_dt is not None or gravity_cfl is not None:
        if not v5 or (old or {}).get('restart_phase')=='dense midpoint':
            raise ValueError('step limits require a synchronized adaptive clock')
        if max_dt is not None and not 0.<max_dt<math.inf:
            raise ValueError('max_dt must be finite and positive')
        if gravity_cfl is not None and not 0.<gravity_cfl<=.44:
            raise ValueError('gravity_cfl must be in (0, 0.44]')
    if pipeline and (not v5 or raw):raise ValueError('pipeline requires compressed v5/v6')
    adaptive_time=adaptive_time or v5 or bool(old and old.get('clock'))
    prev_projection=(old or {}).get('projection',{})
    if project_every is None:project_every=4 if v7 and not inherited else prev_projection.get('every',0)
    if project_amount is None:project_amount=.5 if v7 and not inherited else prev_projection.get('amount',1.)
    if not isinstance(project_every,int) or project_every<0 or not 0.<project_amount<=1.:
        raise ValueError('invalid projection cadence or relaxation')
    if project_every:
        if not v5:raise ValueError('projection requires the v5/v6 synchronized clock')
        if __package__:from .projection import Projector
        else:from projection import Projector
    target_tau=None
    if stop_t is not None:
        if not v5:raise ValueError('stop_t requires the v5 or v6 variable clock')
        target_tau=stop_t/(2*c.a_m/math.pi)
        if not (time_at(old,first) if old else 0.)<target_tau<math.inf:
            raise ValueError('target time must be finite and after the initial state')
    until_limit=steps is None
    stepwise=raw or adaptive_time or until_limit
    if until_limit:
        # Use the file format's step range. A bound based on FP64 frame
        # size could end a compressed run long before reaching its limits.
        volume=Path(output).resolve()
        while not volume.exists():volume=volume.parent
        kwargs['budget']=shutil.disk_usage(volume).total
        steps=10**12-1-first
    if steps<1 or min(stride,check_every)<1:raise ValueError('invalid cadence')
    if old is not None and (old.get('model')!=CAUSAL_MODEL or old.get('config')!=asdict(c)
                            or old.get('policy')!=asdict(p)):
        raise ValueError('v4 resume requires the original causal law, grid policy and physics')
    device=cp.cuda.runtime.getDeviceProperties(0)['name'].decode()
    first_time=perf_counter()
    cursor=first
    donor=None
    nsites=0
    max_guard=0.
    reason='step limit'
    event=None
    surface_first=None
    timings=dict(grid=0.,evolution=0.,copy=0.,diagnostics=0.,archive=0.,projection=0.)
    with AdaptiveArchive(output,first,steps,window=window,raw=raw,pipeline=pipeline,**kwargs) as store:
        while cursor<store.last:
            t=perf_counter()
            if cursor>first and stepwise:
                stopped=bool(request and request())
                if stopped or quality_stop or (wall is not None and t-first_time>=wall):
                    reason='constraint limit' if quality_stop else 'interrupt' if stopped else 'wall limit'
                    store.stop_before_grid(part,state)
                    timings['archive']+=perf_counter()-t
                    break
            q=build(c,p,cursor,old,None if state is None else state['metric'],adaptive_time=adaptive_time,
                    smart=v5,rim_planes=rim_planes,material=None if state is None else state['material'],
                    face_batch=face_batch,volume_jump=volume_jump,v8=v8,v9=v9)
            if v8:q.info['continuous']=continuous
            if v9:q.info.update(quality_limit=quality_limit,quality_count=quality_count)
            if max_dt is not None:
                q.info['clock']['max_dtau']=max_dt/(2*c.a_m/math.pi)
            if gravity_cfl is not None:
                q.info['clock']['gravity_cfl']=gravity_cfl
            if v7:
                q.info.update(adm_transfer=True,clock_control='total material clock derivative + quadratic acceleration and characteristic CFL')
                if cursor==first and old and not inherited and not hasattr(q,'rim_proposal'):
                    q.rim_proposal=q.dt
                    q.dt*=.5
                    q.info['spacing'][0]=q.info['next_dt']=q.dt
            if 'rim' in q.info:print('rim',json.dumps(q.info['rim']),flush=True)
            end=min(q.info['epoch_stop'],store.last)
            if v5:end=control.plan(q,old,state,first,cursor,end)
            slicing.configure(q,old,lapse_driver)
            if 'slicing' in q.info:
                q.info['cone_control']='normal-frame metric rate v1, actual CFL cap 0.65'
            if project_every or prev_projection or v7:
                q.info['projection']=dict(every=project_every,amount=project_amount,
                    method='ADM scalar + vector, composite elliptic defect correction v1',
                    gauge_policy='relax_covariant' if v7 else 'preserve_covariant')
                if v7:
                    q.info['projection']['material_policy']='fixed canonical momentum per label v1'
                    # Keep the relaxation rate finite as the clock contracts.
                    # Reference the first physical proposal, before the probe
                    # at half dt on a newly initialized mesh.
                    initial=getattr(q,'rim_proposal',q.dt)
                    q.info['projection']['reference_dt']=prev_projection.get('reference_dt',initial)
                    prev_projection=q.info['projection']
            if target_tau is not None:q.info.update(target_t=stop_t,target_tau=target_tau)
            if until_limit:q.info.update(until_limit=True,wall_seconds=wall)
            q.info.update(device=device,cupy=cp.__version__,numpy=np.__version__,
                python=sys.version.split()[0],driver=cp.cuda.runtime.driverGetVersion(),
                runtime=cp.cuda.runtime.runtimeGetVersion(),constraint_stride=stride,check_every=check_every)
            cp.get_default_memory_pool().free_all_blocks()
            # Shorten only the storage window on a larger mesh or when a
            # background reader occupies memory. Keep nominal quanta, every
            # physical interval and the Courant controller unchanged.
            window_cap=window
            need=footprint(q,window_cap,raw,pipeline=pipeline)
            host=available_ram()
            if not raw and stepwise:
                while window_cap>1 and need['host']>host:
                    window_cap//=2
                    need=footprint(q,window_cap,raw,pipeline=pipeline)
                q.info['archive_window_cap']=window_cap
                if pipeline:
                    if __package__:from .pipeline import fit_stage
                    else:from pipeline import fit_stage
                    fit_stage(need,window_cap,host)
                    q.info.update(archive_pipeline=1,stage_bytes=need['stage_bytes'])
                    print(f"pipeline: one snapshot, one disk job, {need['stage_bytes']/2**20:.0f} MiB per payload",flush=True)
                print(f'archive window {window_cap}/{window}, host available {host/1e9:.2f} GB',flush=True)
            # Account for the entire next write and a recoverable checkpoint
            # before advancing or opening another mesh. Include header overhead.
            required=(need['frame'] if raw else packed_frame_bound((20,*q.shape),window))+need['checkpoint']+need['external']+2**20
            if pipeline:
                required+=max(0,required-need['checkpoint']-need['stage_bytes']+(16<<20))
            if stepwise:
                available=min(store.budget-store.bytes,shutil.disk_usage(store.root).free-store.reserve)
                if available<required+(need['checkpoint'] if cursor==first else 0):
                    if cursor==first:raise ArchiveFull('no space for initial metric and checkpoint')
                    reason='disk reserve'
                    store.stop_before_grid(part,state)
                    break
            if need['device']>cp.cuda.runtime.memGetInfo()[0] or need['host']>host:
                if cursor>first and stepwise:
                    store.stop_before_grid(part,state)
                    reason='insufficient memory for next mesh'
                    event=dict(reason=reason,required=need,available_host=host,
                               available_device=int(cp.cuda.runtime.memGetInfo()[0]))
                    break
                raise MemoryError(f'insufficient memory for next mesh: {need}')
            refine_material=v7 and any(q.info['rim']['added'])
            migrate_material=bool(v8 and old and not old.get('adm_transfer') and not refine_material)
            if (refine_material or migrate_material) and donor is None:
                if __package__:from . import rim_momentum
                else:import rim_momentum
                donor=rim_momentum.checkpoint(q,old,state)
            state=remap(state,old,q)
            rezone=v5 and cursor>first
            if v8 and rezone:
                # A different set of material labels changes quadrature.
                # Retain the material lines unless compression or the actual
                # Courant rates warrant paying this interpolation error.
                load=max(d['material_courant']/.56,d['material_acoustic_courant']/.44)
                if load<.8 and d.get('min_det_map',0.)>.5:
                    rezone=False
                    q.info['ale_report']=dict(accepted=False,reason='material CFL slack',load=load)
            if rezone and not refine_material:state=_rezone(q,state)
            s=Solver(c,state,cursor,mesh=q,cut=True,causal=True,warn_surface=warn_surface)
            if migrate_material:
                import zlib
                before=zlib.crc32(state['material'][3:])
                report=rim_momentum.transfer(s,donor)
                state['material']=s.M.get()
                report['velocity_crc32']=[before,zlib.crc32(state['material'][3:])]
                q.info['adm_migration']=report
                print('ADM migration',json.dumps(report),flush=True)
            initialize_rim(s,state,old,donor)
            donor=None
            if rezone and refine_material:
                # Label redistribution changes the quadrature and the meaning
                # of a particle index. Balance its integrated moments only
                # after both fixed-label momentum transfers are complete.
                state=_rezone(q,state)
                if q.info['ale_report']['accepted']:
                    del s
                    cp.get_default_memory_pool().free_all_blocks()
                    s=Solver(c,state,cursor,mesh=q,cut=True,causal=True,warn_surface=warn_surface)
            ext=outer=new_outer=None
            initial_exterior=state.get('exterior') if state and cursor==first else None
            if 'atlas' in q.info:
                if __package__:from .exterior import Exterior
                else:from exterior import Exterior
                ext=Exterior(s,old.get('atlas') if old else None,state.get('exterior') if state else None)
                spec=q.info['atlas']
                print(f"Cartesian blocks {len(spec['base'])} + {len(spec['fine'])} refined",flush=True)
            local=subcycle.Subcycle(s,ext,adaptive_cfl=True) if v5 else None
            projector=None
            state=restart=None
            frame=np.empty(s.U.shape)
            material=np.empty(s.M.shape)
            print(f'grid {q.shape}, step {cursor}..{end}, dt {q.dt:.10g}, clearance {q.info["clearance"]:.4g}, '
                  f'splits {q.info["splits"]}, CUDA arrays {s.bytes_device/1e6:.1f} MB',flush=True)
            timings['grid']+=perf_counter()-t
            with store.segment(q.info,cursor,end-cursor) as part:
                part.window_cap=window_cap
                for j in range(cursor,end+1):
                    t=perf_counter()
                    due=wall is not None and t-first_time>=wall
                    stopped=bool(request and request())
                    # A dense midpoint contains display data in the exterior.
                    # Complete the already committed inner half before sealing.
                    stop=(due or stopped or quality_stop) and not (v9 and local.pending)
                    if stepwise and j!=cursor and not raw and not pipeline:
                        required=part.next_write_bound()+need['external']
                    if stepwise and j!=cursor and (stop or (
                        not part.room(need) if pipeline else part._limit()<required)):
                        reason=('constraint limit' if quality_stop else 'interrupt' if stopped else 'wall limit') if stop else 'disk reserve'
                        part.abort(lambda:control.accepted(material,outer),reason=reason)
                        timings['archive']+=perf_counter()-t
                        j-=1
                        break
                    project=bool(project_every and j>cursor and j%project_every==0)
                    check=j%check_every==0 or j in (cursor,end) or stop
                    projection_report=None
                    projection_time=0.
                    reached=False
                    s.surface_warning=None
                    try:
                        if v5 and j>cursor:
                            next_tau,can_pair=_advance_clock(local,target_tau)
                            q.info['times'].append(next_tau)
                            reached=next_tau==target_tau
                            check=check or reached
                        if j>cursor and time_at(q.info,j)<=time_at(q.info,j-1):
                            raise FloatingPointError('no representable time increment')
                        if j!=cursor:
                            if v5:
                                # Scheduled checkpoints, mesh changes and requested
                                # terminal states are always synchronized endpoints.
                                paired=(can_pair and not project and j<end and (ext is None or ext.pair_safe)
                                        and not (v9 and (stop or quality_stop or getattr(part,'_near_limit',False)))
                                        and getattr(local,'clock_pair_safe',True)
                                        and not (store.every and (j-first)%store.every==0))
                                local.evolve(prepared=True,pair=paired)
                            else:s.evolve(prepared=True)
                        # Check the whole completed state BEFORE publication.
                        # RK stage zero for the next step is now ready.
                        # Depositing the full covariant source is mandatory
                        # at a projection, even on a non-reporting step. The
                        # independent NumPy check retains its own cadence.
                        (local if v5 else s).stage(check=check or project)
                        s._check('completed state')
                        if project:
                            stamp=perf_counter()
                            if projector is None:projector=Projector(q)
                            interval=q.info['times'][-1]-q.info['times'][-2]
                            projection_report=projector.project(local,frame,interval,amount=project_amount)
                            projection_time=perf_counter()-stamp
                            timings['projection']+=projection_time
                        t1=perf_counter()
                        s.U.get(out=frame)
                        t2=perf_counter()
                        d=diagnostics(s,frame,j,check,stride)
                        if projection_report:
                            d['projection']=projection_report
                            r=projection_report
                            print(f"projection {j} {r['status']} |H,M| {r['before']['norm']:.6g} -> "
                                  f"{r['after']['norm']:.6g} max|delta g|={r['max_delta_g']:.4g} "
                                  f"{projection_time:.2f}s",flush=True)
                        if ext:
                            new_outer,diag=ext.snapshot(s,local.pending)
                            if projection_report and 'exterior_gauge' in diag:
                                # These two buffers describe the completed RK
                                # stage, not the projected slice.
                                for key in ('exterior_gauge','edge_metric_defect'):
                                    diag['rk_'+key]=diag.pop(key)
                            if initial_exterior is not None:
                                # The predecessor checkpoint retains exact donor
                                # samples even if the collar was refined on entry.
                                new_outer=initial_exterior
                                initial_exterior=None
                            d.update(diag)
                        if v5:control.prepare(local,d,j==first and old and old.get('smart_time'))
                    except FloatingPointError as exc:
                        if j==cursor:raise
                        event=dict(s.event or dict(reason=str(exc)),attempted_step=j)
                        reason=event['reason']
                        part.abort(lambda:control.accepted(material,outer),reason=event)
                        j-=1
                        break
                    if stepwise and j!=cursor and (not part.room(need) if pipeline else part._limit()<required):
                        reason='disk reserve'
                        part.abort(lambda:control.accepted(material,outer),reason=reason)
                        j-=1
                        break
                    if s.surface_warning is not None:
                        d['surface_warning']=dict(s.surface_warning,attempted_step=j)
                        if surface_first is None:
                            surface_first=d['surface_warning']
                            print('surface warning',json.dumps(surface_first),flush=True)
                    if v8 and check and d.get('constraint_over_source') is not None:
                        weak=d.get('rim_common',{}).get('weak_constraint_over_source')
                        if weak is not None:
                            print(f"constraints {j} Q={d['constraint_over_source']:.8g} weak={weak:.8g}",flush=True)
                        if v9:
                            print(f"normal {j} ratio={d['force_ratio']} H={d['force_H']:.8g} M={d['force_M']:.8g}",flush=True)
                            if 'v10_weight' in d:
                                print(f"v10 {j} weight={d['v10_weight']:.8g} knots={d['v10_knots']} "
                                      f"midpoint={d['subcycle_midpoint']}",flush=True)
                            charge=d['label_charge']
                            print(f"charge {j} plus={charge['plus']['drift_over_initial_l1']} "
                                  f"minus={charge['minus']['drift_over_initial_l1']}",flush=True)
                            # Do not count both copies of a regrid knot. A
                            # single sampling-phase spike cannot end a run.
                            if quality_limit and j!=cursor and j%check_every==0:
                                observed=max(d['force_ratio'] or 0.,weak or 0.)
                                quality_count=quality_count+1 if observed>=quality_limit else 0
                                quality_stop=quality_stop or quality_count>=3
                                d['quality_count']=q.info['quality_count']=quality_count
                    if quality_stop and not local.pending:
                        reason='constraint limit'
                        reached=True
                    halve=adaptive_time and not v5 and _refine_time(s,d) and j>cursor
                    if halve:q.info['halve_at']=j
                    t3=perf_counter()
                    s.M.get(out=material)
                    t4=perf_counter()
                    max_guard=max(max_guard,d['guard_peak'])
                    outer=new_outer
                    if pipeline:
                        part.submit(j,frame,material,outer,d,q.info,finish=reached)
                        print(f"accepted {j} t={q.h*time_at(q.info,j):.12g} dt={q.h*d['step_dt']:.9g}",flush=True)
                    else:
                        if v5:control.write(part,q.info,j,outer,d)
                        part.push(j,frame,lambda:dict(control.accepted(material,outer),metric=frame),d,
                                  finish=reached or (stop and (raw or j!=cursor)),halve=halve)
                    if stop and stepwise and not raw and j==cursor:
                        part.abort(lambda:control.accepted(material,outer),reason='interrupt' if stopped else 'wall limit')
                    timings['evolution']+=t1-t-projection_time
                    timings['copy']+=t2-t1+t4-t3
                    timings['diagnostics']+=t3-t2
                    timings['archive']+=perf_counter()-t4
                    if j!=cursor:nsites+=q.gn
                    if check:
                        print(f"step {j} tau={time_at(q.info,j):.10g} t={q.h*time_at(q.info,j):.10g} |dg|={d['max_delta_g']:.5g} "
                              f"G-T rms={d['constraint_rms']:.4g} C rms={d['gauge_rms']:.4g} "
                              f"|B-I|={d['strain_frob']:.4g} guard={d['guard_peak']:.4g} "
                              f"vmax={d['max_sound']:.4g} Zmin={d['face_impedance_min']:.4g} "
                              f"nu={d['material_courant']:.4g} "
                              f"store={store.bytes/1e6:.2f} MB g00max={d['max_g00']:.5g}"
                              +(f" lapse={d['lapse_min']:.6g}..{d['lapse_max']:.6g} Cmax={d['gauge_all']:.6g}"
                                if 'lapse_min' in d else ''),flush=True)
                    if j==store.last:
                        if reached:reason='constraint limit' if quality_stop else 'target time'
                        elif stop:reason='interrupt' if stopped else 'wall limit'
                        break
                    if halve:
                        print(f'step {j} next dt={q.dt*.5:.10g} (Courant)',flush=True)
                        break
            cursor=j
            state=dict(control.accepted(material,outer),metric=frame)
            old=q.info
            if (v7 and cursor<store.last and s.adm and
                    sum(old['rim']['total'])<old['rim']['cap']):
                if __package__:from . import rim_momentum
                else:import rim_momentum
                donor=rim_momentum.capture(s)
            del s,frame,material,local,ext,new_outer,outer,projector
    elapsed=perf_counter()-first_time
    out=dict(model=CAUSAL_MODEL,first=first,last=cursor,tau=time_at(q.info,cursor),elapsed_s=elapsed,seconds=timings,
             first_surface_warning=surface_first,
             site_steps=nsites,archive_bytes=store.bytes,max_guard=max_guard,stop=reason,event=event)
    out['t']=q.h*out['tau']
    if pipeline:
        out['pipeline']=store.pipeline_stats
        timings['archive']+=store.pipeline_stats['drain_s']
    print(json.dumps(out),flush=True)
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--plan',action='store_true',help='Estimate capacity without launching any evolution')
    span=parser.add_mutually_exclusive_group()
    span.add_argument('--steps',type=int,default=1024)
    span.add_argument('--stop-t',type=float,help='Stop at absolute coordinate time t=h*tau (c=1), with --v5 or --v6')
    parser.add_argument('--max-dt',type=float,help='Upper bound on the coordinate time step (c=1) for this run')
    parser.add_argument('--gravity-cfl',type=float,help='Lower the adaptive gravity Courant target (default 0.44)')
    parser.add_argument('--lapse-driver',type=float,nargs=2,metavar=('RATE','RISE'),
                        help='Symmetric lapse and shift driver rate and C2 rise time in tau units')
    span.add_argument('--until-limit',action='store_true',
                      help='Continue until wall, reserve or solver failure. No requested step or archive budget cap.')
    parser.add_argument('--warn-surface',action='store_true',help='Report finite nonpositive surface impedance without stopping')
    parser.add_argument('--adaptive-time',action='store_true',help='Halve the next time step as the Courant numbers rise')
    parser.add_argument('--v5',action='store_true',help='Acoustic CFL, local RK steps, ALE and Cartesian block AMR')
    parser.add_argument('--v6',action='store_true',help='v5 plus inner gravity refinement and adjoint stress transfer')
    parser.add_argument('--v7',action='store_true',help='ADM transfer, moving face refinement, clock control and relaxed projection')
    parser.add_argument('--v8',action='store_true',help='stage-wise continuous constraints, adaptive rim and acceleration control')
    parser.add_argument('--adaptive-v10',action='store_true',help='adapt split constraint accelerations to the normal residual')
    parser.add_argument('--v9',action='store_true',help='trace-free continuous constraints, joint prolongation, multirate control')
    parser.add_argument('--h-restore',type=float,help='Hamiltonian restoring coefficient [0,0.5]')
    parser.add_argument('--adm-filter',type=float,help='strength of adjoint material transfer filter [0,1]')
    quality=parser.add_mutually_exclusive_group()
    quality.add_argument('--quality-limit',type=float,help='seal after three consecutive normal or weak constraint excesses')
    quality.add_argument('--no-quality-limit',dest='quality_limit',action='store_const',const=0.,
                         help='only report residuals, overriding any checkpoint quality limit')
    parser.add_argument('--stop-file',type=Path,help='seal at the next synchronization point when this file exists')
    parser.add_argument('--constraint-gain',type=float,help='inner ADM residual feedback coefficient')
    parser.add_argument('--gh-damping',type=float,help='inner GH damping, in inverse tau units')
    parser.add_argument('--ko-strength',type=float,help='velocity dissipation at the grid scale')
    parser.add_argument('--face-batch',type=int,help='v7 extra planes per free-face refinement, default 8')
    parser.add_argument('--volume-jump',type=float,
                        help='v7 prioritize unresolved log proper volume jumps at a synchronized regrid')
    parser.add_argument('--rim-planes',type=int,help='v6 cumulative extra x+y planes, default 24. Zero isolates stress transfer.')
    duration=parser.add_mutually_exclusive_group()
    duration.add_argument('--wall-seconds',type=float,default=86400.,
                          help='Wall time budget in seconds, checked at step boundaries, default 86400')
    duration.add_argument('--no-wall-limit',dest='wall_seconds',action='store_const',const=None,
                          help='Disable the wall clock deadline. Use with --until-limit for no time target.')
    parser.add_argument('--check-every',type=int,default=32)
    parser.add_argument('--project-every',type=int,help='Project on absolute step multiples (v5/v6). 0 disables. Inherit on resume.')
    parser.add_argument('--project-amount',type=float,help='Fixed relaxation in (0,1] for the elliptic update')
    parser.add_argument('--stride',type=int,default=3)
    parser.add_argument('--checkpoint-every',type=int,default=128)
    parser.add_argument('--budget-gb',type=float,default=2200.)
    parser.add_argument('--reserve-gb',type=float,default=50.)
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--pipeline',action='store_true',
                        help='Overlap v5/v6 evolution, compression and sequential window writes')
    parser.add_argument('--window',type=int)
    parser.add_argument('--tol',type=float)
    parser.add_argument('--raw',action=argparse.BooleanOptionalAction,
                        help='Lossless FP64 per step by default. Use --no-raw for bounded-error windows')
    c,p=profile()
    for obj in (c,p):
        for k,v in asdict(obj).items():
            parser.add_argument('--'+k.replace('_','-'),type=type(v),help=f'default {v}')
    a=parser.parse_args()
    if (a.project_every is not None and a.project_every<0 or
        a.project_amount is not None and not 0.<a.project_amount<=1.):
        parser.error('invalid projection cadence or relaxation')
    if a.rim_planes is not None and a.rim_planes<0:parser.error('negative rim plane budget')
    if a.volume_jump is not None:
        if not 0.<a.volume_jump<math.inf:parser.error('positive finite log volume jump required')
        a.v7=True
    if a.face_batch is not None:
        if a.face_batch<1:parser.error('positive free-face batch size required')
        a.v7=True
    if a.adaptive_v10:a.v9=True
    if a.v8 or a.v9 or any(v is not None for v in (a.constraint_gain,a.gh_damping,a.ko_strength)):a.v7=True
    if a.v6 or a.v7 or a.rim_planes is not None:a.v5=True
    def fields(obj):
        return {k:getattr(a,k) for k in asdict(obj) if getattr(a,k) is not None}
    if (a.steps<1 or a.checkpoint_every<0 or a.reserve_gb<0 or a.budget_gb<=0 or
            (a.wall_seconds is not None and not 0<a.wall_seconds<math.inf)):
        parser.error('invalid step, archive or time limit')
    restart=None
    prev={}
    first=0
    if a.resume:
        if fields(c) or fields(p):parser.error('resume uses the saved grid, policy and physics')
        first,info,state=load_checkpoint(restart_path(a.resume,a.v9))
        restart=(first,info,state)
        del state
        if info['model']!=CAUSAL_MODEL or 'policy' not in info:
            parser.error('requires a v4 causal checkpoint; v3 uses a different action')
        c,p=Config(**info['config']),Policy(**info['policy'])
        a.v5=a.v5 or bool(info.get('smart_time'))
        folder=a.resume if a.resume.is_dir() else a.resume.parent
        if (folder/'run.json').exists():prev=json.loads((folder/'run.json').read_text(encoding='utf8'))
    else:
        c=Config(**(asdict(c)|fields(c)))
        p=Policy(**(asdict(p)|fields(p)))
    if a.v6 and not a.v7 and a.rim_planes is None:
        a.rim_planes=info['rim']['cap'] if restart and info.get('rim') else 24
    window=prev.get('window',8) if a.window is None else a.window
    raw=prev.get('raw',not a.v5) if a.raw is None else a.raw
    if a.pipeline and (raw or not a.v5):parser.error('--pipeline requires --v5/--v6 --no-raw')
    tol=a.tol if a.tol is not None else (prev.get('tol') or [1.e-8])[0]
    budget,reserve=int(a.budget_gb*1e9),int(a.reserve_gb*1e9)
    if window<1 or window&(window-1):parser.error('window must be a power of two')
    if a.plan:
        if a.until_limit or a.stop_t is not None or a.adaptive_time or a.v5 or a.project_every or (restart and info.get('clock')):
            parser.error('capacity plans require a fixed interval and a finite step count')
        print(json.dumps(plan(c,p,first,a.steps,a.output,window,raw,a.checkpoint_every,budget,reserve),indent=2))
        return
    stop=[]
    def interrupt(*_):
        if stop:raise KeyboardInterrupt
        stop.append(True)
        print('Will seal the archive and save a checkpoint.',flush=True)
    signal.signal(signal.SIGINT,interrupt)
    # Transfer ownership so the initial FP64 arrays can be freed after upload.
    pending=[restart]
    del restart
    evolve(c,p,a.output,None if a.until_limit or a.stop_t is not None else a.steps,
           stop_t=a.stop_t,restart=pending.pop(),wall=a.wall_seconds,
           request=lambda:bool(stop) or (a.stop_file is not None and a.stop_file.is_file()),
           max_dt=a.max_dt,gravity_cfl=a.gravity_cfl,lapse_driver=a.lapse_driver,
           warn_surface=a.warn_surface,adaptive_time=a.adaptive_time,v5=a.v5,v7=a.v7,
           v8=a.v8,v9=a.v9,adaptive_v10=a.adaptive_v10,h_restore=a.h_restore,adm_filter=a.adm_filter,quality_limit=a.quality_limit,
           constraint_gain=a.constraint_gain,gh_damping=a.gh_damping,ko_strength=a.ko_strength,
           rim_planes=a.rim_planes,face_batch=a.face_batch,volume_jump=a.volume_jump,
           check_every=a.check_every,stride=a.stride,window=window,raw=raw,
           project_every=a.project_every,project_amount=a.project_amount,pipeline=a.pipeline,
           checkpoint_every=a.checkpoint_every,budget=budget,reserve=reserve,workers=a.workers,
           tol=tol,fingerprint=True)


if __name__=='__main__':main()
