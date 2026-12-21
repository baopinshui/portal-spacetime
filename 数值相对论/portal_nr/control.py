"""Rate, outer coverage and checkpoint policy for coupled v5 evolutions."""
import math
if __package__:
    from . import blocks,exterior_io,slicing
else:
    import blocks,exterior_io,slicing


def plan(q,old,state,first,step,end):
    """Rezone only at synchronization points, never across a restart join."""
    info=q.info
    current=old.get('atlas') if old else None
    transition=old and not old.get('smart_time')
    if step==first and transition:
        # Keep a bit-identical v4 checkpoint, then rezone at the next sync.
        end=min(end,step+2)
        info['handoff']=end
    elif current or info['exterior_until']>=info['atlas_handoff']:
        if current and step==first:
            info['atlas']=current
            margin=4 if info.get('adm_transfer') else 3
            if info['exterior_until']+math.pi/2+margin*current['h']>current['front']:
                # Preserve the first archived layout at a restart coinciding
                # with a grid change. Extend it at the next sync.
                end=min(end,step+2)
                info['handoff']=end
        elif step==first and old:
            # A v5 checkpoint from just before the first atlas epoch.
            end=min(end,step+2)
            info['handoff']=end
        elif not current and info['atlas_handoff']<6.45:
            # Wide rim: the rotation axis precludes the usual 6.25 + 2
            # overlap. Halve both vacuum spacings and keep a full coarse
            # interval outside the cut. blocks.layout checks both margins.
            info['atlas']=blocks.layout(q,h=1.,cut=4.)
        else:
            info['atlas']=blocks.layout(q,current,state.get('exterior') if state else None)
    if 'atlas' in info:
        info.update(boundary='two Cartesian vacuum sheets; two-way RK matching, monitored growing outer guard')
        info.pop('certified_static_until',None)
    else:
        cap=info['clock']['tau']+(end-step)*info['clock']['nominal']
        if cap>=info['clearance']:raise ValueError('insufficient causal margin for handoff')
    return end


def cost(q):
    spec=q.info.get('atlas')
    if not spec:return 0,0,0
    n=blocks.size(spec)
    # Second normal donor, flag, cubic/Jacobian weights, source/target indices.
    halo=2*(q.nx+q.ny)*q.c.nz*(11*8+21*8+3*4)
    return exterior_io.bound(n),blocks.memory(spec)+8*n+halo+64*2**20,n*160


def _characteristic_bound(dt,nominal,gravity,light,sound):
    """Absolute CFL ceiling at a synchronized state, including a restart."""
    if not all(math.isfinite(x) and x>0 for x in (dt,nominal,gravity,light,sound)):
        raise FloatingPointError('invalid characteristic speed or step')
    return min(nominal,dt*min(.44/max(gravity,sound),.56/max(gravity,light)))


def choose_dt(dt,nominal,gravity,light,sound):
    """Apply the growth policy once at each new synchronized knot."""
    return min(1.06*dt,_characteristic_bound(dt,nominal,gravity,light,sound))


def frame_interval(rate,target):
    """Step budget from the normal-frame metric derivative.

    For the linear predictor g+h*g_t let e=h*rate<1. The spatial block
    eigenvalues in the old triad lie in [1-e,1+e]. Relative shift drift
    is <= e/(1-e), and the lapse ratio <= 1/sqrt(1-e). With the absolute
    off-diagonal light-cone bound, the width of the cone can grow by at
    most sqrt(1+2e)/(1-e) in 3D. Use sqrt(1+2e) <= 1+e. The actual RK
    stages still check the nonlinear metric, including the hard .65 bound.
    """
    if not (0.<=rate<math.inf and 0.<target<.65):
        raise FloatingPointError('invalid normal-frame metric rate or CFL target')
    return (.65-target)/(.65+2.*target)/rate if rate else math.inf


def acceleration_interval(rate,accel,target):
    """Predicted change r h + a h²/2 inside the same cone budget."""
    budget=frame_interval(1.,target)
    if not (0.<=accel<math.inf and 0.<=rate<math.inf):
        raise FloatingPointError('invalid normal-frame acceleration or rate')
    denom=rate+math.hypot(rate,math.sqrt(2.*budget*accel))
    return 2.*budget/denom if denom else math.inf


def forecast_force(gain,courant,change):
    """Predict the next inner force limit without freezing its Jacobian.

    B = 7*gain*window*alpha*sqrt(d)*trace/max(trace,d), and d uses
    1/(h- h+) rather than the CFL's 1/min(h-,h+)^2. Therefore h*B at the
    *new* metric is bounded by 7*gain times the wave Courant value there,
    regardless of changes in trace or the shear components. For a normal
    frame update of norm e<1 the lapse and inverse spatial square root
    each grow by at most 1/sqrt(1-e). The bound is conditional on the
    predicted metric change; check the real B again at the midpoint.
    """
    return 7.*gain*courant/(1.-change) if 0.<=change<1. else math.inf


def paired_budget(h,frame_budget,clock_limit,force_fraction,gh_bound):
    """The inner feedback acts for h, never for the outer RK interval 2h.

    The frame, material clock and global GH estimates still have to cover
    the complete pair.
    """
    return (2.*h<=min(frame_budget,clock_limit) and
            2.*h*gh_bound<=1. and force_fraction<=1.)


def outer_budget(h,rate,accel):
    """Conditional Courant bound for a two-step collar interval.

    Invert nu*(1+2e)/(1-e) <= .65 from frame_interval. Evolve
    only when the measured outer cone fits. Leave at least .05 spare
    even at rest. No change to the Cartesian limit or RK stage checks.
    """
    e=2.*h*(rate+h*accel)
    return min(.60,.65*(1.-e)/(1.+2.*e)) if 0.<=e<1. else 0.


def clock_rate(s):
    """Additional rate for fast motion relative to a changing light cone.

    With r=h*a, use the signed total derivative of -g(u,u) before
    taking its magnitude. Keep the frozen-metric quadratic term even
    at exact cancellation. For p=|h*sd-2*u_i*r^i|/s and b=gamma(r,r)/s,
    the positive solution of p*x+b*x^2=1/2 is x=1/(p+sqrt(p*p+2*b)).
    This is a local step estimate. Actual stages still check s and signature.
    """
    if __package__:from .solver import cp
    else:from solver import cp
    if not hasattr(clock_rate,'kernel'):
        clock_rate.kernel=cp.RawKernel(r'''
        extern "C" __global__ void clock_speed(const double *m,const double *b,
                    double *out,int n,double h){
            int i=blockDim.x*blockIdx.x+threadIdx.x;
            if(i>=n)return;
            #define F(k) b[(k)*n+i]
            double x=m[3*n+i],y=m[4*n+i],z=m[5*n+i],s=F(42);
            double p=fabs(fma(h,F(55),-2.*(x*F(57)+y*F(58)+z*F(59))))/s;
            double q=(F(60)*x*x+F(63)*y*y+F(65)*z*z+
                     2.*(F(61)*x*y+F(62)*x*z+F(64)*y*z))/s;
            out[i]=(q>=0. && isfinite(q) && isfinite(p))?p+hypot(p,sqrt(q)*sqrt(2.)):1./0.;
            out[n+i]=s/F(56);
        }''','clock_speed')
    n=2*s.mesh.mn
    s.launch(clock_rate.kernel,n,(s.Macc,s.buf,s.clock_scale,cp.int32(n),cp.float64(s.dt)),256)
    rate=float(s.clock_scale[0].max().get())
    if not math.isfinite(rate):raise FloatingPointError('invalid material clock rate')
    return rate


def prepare(local,d,resume=False):
    s=local.s
    q=s.mesh
    d['gravity_courant']=float(s.monitor[1].max().get())
    gravity=d['gravity_courant']
    if not local.pending and local.exterior_rate:
        d['exterior_courant']=s.dt*local.exterior_rate
        gravity=max(gravity,d['exterior_courant'])
    for i,k in ((48,'material_courant'),(49,'material_acoustic_courant')):
        if k not in d:d[k]=float(s.buf[i].max().get())
    d.update(step_dt=s.dt,subcycle_span=local.span,subcycle_midpoint=local.pending)
    proposal=getattr(q,'rim_proposal',None)
    if q.info.get('adm_transfer'):
        d['clock_rate_step']=clock_rate(s)
        d['min_normal_margin']=float(s.clock_scale[1].min().get())
        d['clock_min']=float(s.buf[42].min().get())
        d['sample_lapse2_min']=float(s.buf[56].min().get())
    clock=q.info['clock']
    driver=q.info.get('slicing')
    frame_budget=math.inf
    multirate=local.adaptive_cfl and q.info.get('continuous',{}).get('version',1)>=2
    if driver:
        d['slice_margin']=float(s.monitor[2].min().get())
        if not d['slice_margin']>0.:raise FloatingPointError('lost spacelike slicing')
        d['lapse_max']=1./math.sqrt(d['slice_margin'])
        d['lapse_min']=1./math.sqrt(float(s.monitor[2].max().get()))
        d['slice_relative_rate']=float(s.monitor[3].max().get())
        if not (d['lapse_min']>0. and math.isfinite(d['slice_relative_rate'])):
            raise FloatingPointError('nonfinite slice rate or lapse')
        d['lapse_rate']=float(s.gauge_args()[0])
        if local.adaptive_cfl and not local.pending:
            d['frame_rate']=float(s.monitor[4].max().get())
            frame_budget=frame_interval(d['frame_rate'],min(.44,clock.get('gravity_cfl',.44)))
            if q.info.get('continuous'):
                d.update(s.force_stats)
                frame_budget=acceleration_interval(d['frame_rate'],d['frame_accel'],
                                                   min(.44,clock.get('gravity_cfl',.44)))
                d['gh_rate']=float(s.gh_rate())
                gh_bound=2.*max(s.c.damping,s.damping)*d['lapse_max']
                bound=max(d['force_bound'],gh_bound)
                d['force_budget']=1./bound if bound else None
                pair_frame_budget=frame_budget
                if bound:frame_budget=min(frame_budget,1./bound)
        elif multirate and local.pending:
            d.update(s.force_stats)
            d['gh_rate']=float(s.gh_rate())
            if not 0.<=s.dt*d['force_bound']<=1.:
                raise FloatingPointError('constraint feedback bound at fine midpoint')
        if q.info.get('adm_transfer'):d['proper_rates']=slicing.material_clocks(s)
    limited='max_dtau' in clock or 'gravity_cfl' in clock or driver is not None
    if not local.pending and (not resume or proposal is not None or limited or local.adaptive_cfl):
        start=s.dt if proposal is None else proposal
        scale=start/s.dt
        choose=_characteristic_bound if resume and proposal is None else choose_dt
        h=choose(start,clock['nominal'],scale*gravity,
                 scale*d['material_courant'],scale*d['material_acoustic_courant'])
        # The first prepared RHS uses the saved proposal. Only shorten it
        # at the join, keeping the accepted checkpoint and its time intact.
        if resume and proposal is None:h=min(h,s.dt)
        if limited:
            if 'max_dtau' in clock:h=min(h,clock['max_dtau'])
            if 'gravity_cfl' in clock:h=min(h,s.dt*clock['gravity_cfl']/gravity)
            if driver:
                # Resolve both the C2 ramp and the local coordinate-time
                # relaxation rate mu cosh(2 log alpha) of the lapse.
                if q.info['times'][-1]<driver['start']+driver['rise']:
                    h=min(h,driver['rise']/10.)
                peak=max(d['lapse_max'],1./d['lapse_min'])
                h=min(h,.8/(driver['rate']*(peak**2+peak**-2)))
                h=min(h,frame_budget)
        rate=d.get('clock_rate_step',0.)
        if rate>0 and h*rate>s.dt:h=s.dt/rate
        if q.info.get('adm_transfer'):
            # A new coarse step commits both fine intervals. Require
            # the same predicted clock budget for the entire pair.
            local.clock_pair_safe=2*h*rate<=s.dt and 2*h<=frame_budget
            if multirate and driver:
                change=h*(d['frame_rate']+.5*h*d['frame_accel'])
                force_fraction=forecast_force(q.info['continuous']['gain'],h/s.dt*gravity,change)
                local.clock_pair_safe=paired_budget(h,pair_frame_budget,
                        s.dt/rate if rate else math.inf,force_fraction,gh_bound)
                local.outer_budget=outer_budget(h,d['frame_rate'],d['frame_accel'])
                d.update(pair_budget_safe=local.clock_pair_safe,force_fraction=h*d['force_bound'],
                         predicted_force_fraction=force_fraction,outer_budget=local.outer_budget)
        if local.adaptive_cfl:
            # At sync only, the old step was a measurement scale. Verify
            # the actual step before arming the first RK stage. An in-flight
            # second fine half is still checked at every stage on the GPU.
            actual=h/s.dt*max(gravity,d['material_courant'],d['material_acoustic_courant'])
            if not 0.<actual<=.65:raise FloatingPointError('unsafe rescaled CFL')
            d['next_gravity_courant']=h/s.dt*gravity
        if proposal is not None:
            for k in ('gravity_courant','material_courant','material_acoustic_courant'):
                d[k]*=h/s.dt
            if 'exterior_courant' in d:d['exterior_courant']*=h/s.dt
            del q.rim_proposal
        local.change_dt(h)
        if local.adaptive_cfl:s._cfl_limit=h
    d['next_dt']=q.info['next_dt']=s.dt


def write(part,info,j,outer,d):
    part.info['next_dt']=info['next_dt']
    part.info['times']=list(info['times'])
    if 'quality_count' in info:part.info['quality_count']=info['quality_count']
    part.info['restart_phase']='dense midpoint' if d['subcycle_midpoint'] else 'synchronized'
    if outer is not None:d.update(exterior_io.write(part,j,outer))


def accepted(material,outer):
    a=dict(material=material)
    if outer is not None:a['exterior']=outer
    return a
