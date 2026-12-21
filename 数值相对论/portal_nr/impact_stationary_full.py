"""Free evolution from simultaneous first contact on one uncut material mesh.

The spacetime is the product of the *glued* initial slice with time.
A geometric stage never calls the incoming moving-cut solution at the
current time. All fields, material positions and momenta remain dynamical.
"""
from types import SimpleNamespace
import os
import numpy as np
from numba import njit

if __package__:
    from . import impact_stationary as st,impact_stationary_solid as solid,impact_stationary_elements as elements
    from . import impact_stationary_envelope as envelope,impact_bridge_exterior as ext
    from .impact_stationary_surface_map import Surface
    from .impact_stationary_flow import Frame
    from .impact_stationary_support import exterior_pad
    from .impact_stationary_window import center
    from .impact_stationary_strain import measure
else:
    import impact_stationary as st,impact_stationary_solid as solid,impact_stationary_elements as elements
    import impact_stationary_envelope as envelope,impact_bridge_exterior as ext
    from impact_stationary_surface_map import Surface
    from impact_stationary_flow import Frame
    from impact_stationary_support import exterior_pad
    from impact_stationary_window import center
    from impact_stationary_strain import measure

cs,sg=st.cs,st.sg


@njit(cache=not __package__)
def _axpy(x,y,h):
    return x+h*y


@njit(cache=not __package__)
def _stage(q,x,y,z,h):
    return q+h*(2.*x+3.*y+4.*z)


def _combine(pairs,rates,h):
    return [tuple(_axpy(x,y,h) for x,y in zip(a,b)) for a,b in zip(pairs,rates)]


def rk3(fields,k1,k2,k3,dt):
    return [tuple(_stage(q,x,y,z,dt/9.) for q,x,y,z in zip(*group))
            for group in zip(fields,k1,k2,k3)]


def _extrapolate(a,b):
    """Smooth source at c=3/4. RK weighted mean is exactly b."""
    return {i:1.5*b.get(i,0.)-.5*a.get(i,0.) for i in a.keys()|b.keys()}


def moments(checks,dt,delay=0.):
    """Both moments in common time, including events on either half-step."""
    for i,half in enumerate(checks):
        for rec in half:
            tau,x,F=envelope.packets(rec)
            if not len(x):continue
            S=np.zeros((len(x),4,4))
            S[:,1:,1:]=.5*(F+F.swapaxes(-1,-2))
            lag=delay+(1.-.5*i)*dt-tau
            yield x,lag[:,None,None]*S,S


def _report(rows,dt):
    out=rows[-1].copy()
    out.update(substeps=len(rows),dt=dt)
    if len(rows)==1:return out
    for field in ('min_clock','min_det','cell_volume_lower','min_proper_volume','cell_corner_ratio','gap'):
        out[field]=min(q[field] for q in rows)
    for field in ('rate','cell_rate','cfl','error','max_speed','unresolved_depth'):
        out[field]=max(q[field] for q in rows)
    out['cell_certified']=all(q['cell_certified'] for q in rows)
    for field in ('impulse','energy_defect','metric_work','events'):
        out[field]=np.sum([q[field] for q in rows],axis=0).tolist()
    waves=[q['waves'] for q in rows]
    w=out['waves']=waves[-1].copy()
    for k in ('peak_heat','peak_increment','max_load'):
        if k in w:w[k]=max(r[k] for r in waves)
    if 'min_multiplier' in w:w['min_multiplier']=min(r['min_multiplier'] for r in waves)
    for k in ('heat_added','active_edges','damped_points','rays','rows','limited_rows','coarse_rays',
              'truncated_rays','momentum_error','energy_error','angular_error'):
        if k in w:w[k]=np.sum([r[k] for r in waves],axis=0).tolist()
    return out


class Full:
    whole=True
    flow='transport'
    children=()

    def __init__(self,*,resolution=8,azimuth=24,nodes=None,grading=0.,heat_rate=12.,
                 heat_length=.0004,guard=14,layers=9,gauge_rate=55.,damping=35.,
                 viscosity=1.05,balance=False,corners=True,single_bank=True,compact=True,aligned=True,matched=True,angular=0,subcycles=3,inertial=1.,blocks=0,regrid=12,strain=True,exterior_viscosity=None,local_faces=False,collar_faces=False,face_start=None,collar_start=None,exterior_max_start=None,
                 exterior_fourth_start=None,exterior_fourth=2.,joint=False):
        if not (0.<=inertial<np.inf and type(blocks) is int and blocks>=0 and type(regrid) is int and regrid>0):
            raise ValueError('invalid exterior flow or refinement budget')
        if any(s is not None and not 0.<=s<np.inf for s in (face_start,collar_start,exterior_max_start,exterior_fourth_start)):
            raise ValueError('expected a finite nonnegative activation time')
        if exterior_fourth not in (0.,1.,2.):raise ValueError('invalid fourth-order multiplier')
        face_requested=any(s is not None for s in (face_start,exterior_max_start,exterior_fourth_start))
        if ((face_requested and (viscosity if exterior_viscosity is None else exterior_viscosity)==0.)
                or (collar_start is not None and viscosity==0.)):
            raise ValueError('characteristic dissipation requires a positive baseline')
        if exterior_viscosity is not None and not 0.<=exterior_viscosity<np.inf:
            raise ValueError('invalid exterior dissipation')
        if type(subcycles) is not int or subcycles<1:raise ValueError('invalid subcycle count')
        if (azimuth%6 or azimuth<12 or not 0.<=heat_rate<np.inf
                or not 0.<heat_length<np.inf):raise ValueError('invalid whole-rim configuration')
        if not (0.<=gauge_rate<np.inf and 0.<=damping<np.inf and 0.<=viscosity<np.inf):
            raise ValueError('invalid gauge or wave parameters')
        self.config=dict(resolution=resolution,azimuth=azimuth,nodes=nodes,grading=grading,
                         heat_rate=heat_rate,heat_length=heat_length,guard=guard,layers=layers,gauge_rate=gauge_rate,
                         damping=damping,viscosity=viscosity,balance=balance,
                         corners=corners,single_bank=single_bank,compact=compact,aligned=aligned,matched=matched,angular=angular,subcycles=subcycles,
                         inertial=inertial,blocks=blocks,regrid=regrid,strain=strain,exterior_viscosity=exterior_viscosity,local_faces=local_faces,collar_faces=collar_faces,
                         face_start=face_start,collar_start=collar_start,exterior_max_start=exterior_max_start,
                         exterior_fourth_start=exterior_fourth_start,exterior_fourth=exterior_fourth)
        clock=solid.clock(core=.009,shoulder=.129,inner=.43,outer=1.67,ramp=.32)
        g=cs.bg.Collar(cs.bg.bridge.Rim(slicing=clock),n=resolution,nz=azimuth,guard=guard,s=0.)
        radius=g.rim.pair.R-1.75*g.dx if compact else None
        d=cs.central.Disk(g,layers=layers,radius=radius)
        e=ext.Exterior(g,d,pad=exterior_pad(g))
        self.origin=SimpleNamespace(grid=g,disk=d,exterior=e)
        self.s=0.
        self.steps=0
        frame=self.frame=Frame(g,0.)
        frame.axial_ramp=.30
        frame.inertial=inertial
        frame.single_bank=single_bank
        incoming=e.graph(0.)
        if compact:
            # The Cartesian disk charts own the deep interior. Keep a
            # full band of meridional overlap around either rim.
            a,*other=incoming.active
            a=a&(abs(g.xyz[...,1])<2.*g.rim.pair.a+.1*g.dx)
            incoming=ext.exchange.Graph(e,0.,fixed=(a,*other))
            e._graph=incoming
        self.graph=sg.freeze(incoming)
        self.topology=sg.topology.connected(self.graph)
        self.fields=[sg.Field(frame,i,a,a.state[:2],graph=incoming)
                     for i,a in enumerate(incoming.sites)]
        self.states=[f.initial for f in self.fields]
        for f in self.fields:
            del f.initial
            f.gauge_rate=gauge_rate
            f.damping=damping
            f.balance=balance
            f.viscosity=(exterior_viscosity if f.chart==3 and exterior_viscosity is not None else viscosity)
            if strain and f.periodic:f.lap=sg.StrainLaplacian(f.G)
        if local_faces:self.enable_faces(3)
        if collar_faces:self.enable_faces(0)
        constructor=elements.Solid if corners else solid.Solid
        self.solid=m=constructor(g,frame,n=nodes,grading=grading,surface=Surface(frame))
        if joint:self.enable_joint()
        self.rim=solid.State(*(a.copy() for a in m.state0))
        self.memory=[{},{}]
        self.audit=[f.audit for f in self.fields]
        self.coverage=dict(periodic=True,material_shape=list(m.xyz.shape[:-1]),faces=4,
                           labels_per_phase=int(np.prod(m.xyz.shape[:3])),
                           momentum_handoff=m.handoff_error,volume=float(m.vol.sum()),
                           collar_limit=float((.5*g.size-1)*g.dx),
                           physical=dict(R=g.rim.pair.R,a=g.rim.pair.a,
                                         b=g.rim.pair.b,v=g.rim.pair.v))
        x=m.positions(self.rim.X)
        self.graph.support(x.reshape(-1,3))
        self.cold=g.ring.deposit(x,m.cold/g.dx**3)
        if aligned:self.coverage['frame_error']=sg.align(self.graph,self.fields)
        if matched:
            # The derivative of a spatially interpolated increment is
            # the interpolation of its full derivative. V0 on an analytic
            # ghost need not equal this discrete derivative.
            sg.fill(self.graph,[f.V for f in self.fields])
            for f in self.fields:
                if f.periodic:f.ref=tuple(sg.bg._periodic(a,1) for a in (f.G,f.V,f.T,f.Q))
        self.anchor_rate=[(f.V,f.V) for f in self.fields]
        self.ring_rate=self.fields[0].V if matched else self.graph.exchange(self.anchor_rate)[0][0]
        self.particles=self.graph
        if angular!=1:
            if __package__:from .impact_stationary_cloud import Cloud
            else:from impact_stationary_cloud import Cloud
            self.particles=Cloud(self.graph,angular)
        self.amr=None
        if blocks:
            if __package__:from .impact_cartesian import Hierarchy
            else:from impact_cartesian import Hierarchy
            self.amr=Hierarchy(self,blocks,regrid)
        self.verify()

    def enable_faces(self,chart):
        """Switch the spatial operator at a knot. No field or matter reset."""
        if chart not in (0,3):raise ValueError('expected the exterior or collar')
        if __package__:from .impact_stationary_viscosity import FaceOperator
        else:from impact_stationary_viscosity import FaceOperator
        f=self.fields[chart]
        if not isinstance(f.lap,FaceOperator):
            f.lap=FaceOperator(f.viscosity,f.lap if isinstance(f.lap,sg.StrainLaplacian) else None)
        self.config['local_faces' if chart==3 else 'collar_faces']=True

    def enable_joint(self):
        """Activate at a common knot without altering any material or field values."""
        if not self.config['corners']:raise ValueError('joint contact needs trilinear elements')
        self.config['joint']=True
        self.solid.joint=True

    def select_operators(self):
        # Scheduled changes act only on the next acceleration. The
        # endpoint metric, its first derivative and all labels stay put.
        for tkey,key,i in (('face_start','local_faces',3),('collar_start','collar_faces',0)):
            start=self.config[tkey]
            if start is not None and self.s>=start and not self.config[key]:
                self.enable_faces(i)
        start=self.config.get('exterior_max_start')
        if start is not None and self.s>=start:
            if not self.config['local_faces']:self.enable_faces(3)
            self.fields[3].lap.face_max=True
        start=self.config.get('exterior_fourth_start')
        if start is not None and self.s>=start:
            if not self.config['local_faces']:self.enable_faces(3)
            self.fields[3].fourth=self.config['exterior_fourth']

    def verify(self):
        return st.Evolution.verify(self)

    def sampler(self,fields,borrowed,device_step=None):
        # The predictor uses the same complete stage as the first GH RHS.
        # Rebuild its halo if a drift first needs an additional donor.
        graph=self.particles
        f=self.fields[0]
        cache=[]
        # The next material evaluation starts at this drift's endpoint.
        # Only the stationary background can survive the synchronized step.
        # Never carry the live increments, their rate or the predictor over.
        gpu=device_step is not None and graph is not self.graph
        if getattr(self,'_sample_frame',None) is not f.frame or getattr(self,'_sample_gpu',None)!=gpu:
            self._sample_frame=f.frame
            self._sample_gpu=gpu
            self._endpoint_reference=[]
        if gpu:
            if __package__:from .impact_stationary_resident import Sampling
            else:from impact_stationary_resident import Sampling
            return Sampling(device_step.device,graph,device_step.pairs).sampler(self,f)
        pending=self._endpoint_reference
        def evaluate(t,x,value_only=False,keep=False,first=False):
            if graph.support(x):cache.clear()
            if not cache:
                # The graph is linear, time independent. Exchange each
                # coefficient only once. Reuse the derivative for work.
                if graph is self.graph:
                    u,w=borrowed[0]
                    U=graph.gather(u,fields)
                    B=graph.gather(w,[(b,b) for a,b in fields])
                    B=B+graph.gather(self.ring_rate,self.anchor_rate)
                else:
                    U=graph.gather([a for a,b in fields])
                    B=graph.gather([f.V+b for f,(_,b) in zip(self.fields,fields)])
                cache[:]=[sg.bg._periodic(U,2),sg.bg._periodic(B,2)]
            receiver=getattr(graph,'window',None) or f.site
            (u,du),(v,dv)=sg.bg.mesh.gather_pair(*cache,x,f.h,receiver.ring.origin,value_only)
            a=t-self.s
            if keep:
                if first:pending.clear()
                g,dg=f.frame.spatial(0,x)
                pending.append((x.copy(),g,dg))
                return g+u+a*v
            if value_only:return f.frame.collar_value(x)+u+a*v
            if pending and np.array_equal(x.view(np.uint64),pending[0][0].view(np.uint64)):
                _,g,dg=pending.pop(0)
            else:
                pending.clear()
                g,dg=f.frame.spatial(0,x)
            return g+u+a*v,np.concatenate((v[:,None],dg+du+a*dv),axis=1)
        def sample(t,x):
            return evaluate(t,x)
        sample.values=lambda t,x,keep,first:evaluate(t,x,True,keep,first)
        return sample

    def _distribute(self,value,device):
        if not device:return self.particles.distribute(value)
        if self.particles is self.graph:
            return {i:sg.bg.gh.cp.asarray(a) for i,a in self.graph.distribute(value).items()}
        if __package__:from .impact_stationary_scatter_gpu import distribute
        else:from impact_stationary_scatter_gpu import distribute
        return distribute(self.particles,value,device=True)

    def _source(self,state,stage,device=False):
        g=self.origin.grid
        x=self.solid.positions(state[0])
        self.particles.support(x.reshape(-1,3))
        if device and self.particles is not self.graph:
            if __package__:from .impact_stationary_resident import deposit
            else:from impact_stationary_resident import deposit
            return self._distribute(deposit(self,x,stage.stress/g.dx**3,subtract=True),True)
        rho=(getattr(self.particles,'window',None) or g.ring).deposit(x,stage.stress/g.dx**3)
        return self._distribute(rho-center(self.cold,rho.shape[:3]),device)

    def _device_enabled(self):
        return (self.config['matched'] and self.amr is None and all(f.viscosity for f in self.fields)
                and self.fields[0].active.size>=30000 and os.environ.get('PORTAL_NR_V17_BACKEND')!='reference')

    def _atlas(self):
        if not hasattr(self,'device_atlas'):
            if __package__:from .impact_stationary_atlas_gpu import Atlas
            else:from impact_stationary_atlas_gpu import Atlas
            self.device_atlas=Atlas(self.fields,self.graph)
        return self.device_atlas

    def _rates(self,borrowed,sources):
        if self._device_enabled():
            return self._atlas().rates(self.fields,borrowed,sources)
        rates,checks=[],[]
        first=(sg.laplacians(self.fields,self.graph,borrowed)
               if self.config['matched'] and any(f.viscosity for f in self.fields) else [None]*len(self.fields))
        for i,(f,state) in enumerate(zip(self.fields,borrowed)):
            k,info=f.rhs(state,sources.get(i),diffusion=first[i])
            rates.append(k)
            checks.append(info)
        return rates,checks

    def _response(self,result,mid,events,bonds,dt,device=False):
        g=self.origin.grid
        loads=[]
        def apply(value,k,metric):
            if self.amr is not None:loads.append((k,value))
            for i,S in self._distribute(value,device).items():
                if device:
                    if __package__:from .impact_stationary_resident import impulse
                    else:from impact_stationary_resident import impulse
                    impulse(self.fields[i],metric[i][0],S,result[i][k])
                else:
                    ix,d=sg.jump(self.fields[i].G+metric[i][0],S)
                    result[i][k][ix]+=d
        if events:
            x=self.solid.positions(np.concatenate([r[0] for r in events]))
            self.particles.support(x)
            for k in (0,1):
                rho=np.concatenate([r[k+1] for r in events])/(g.rim.h**2*g.dx**3)
                if device and self.particles is not self.graph:
                    if __package__:from .impact_stationary_resident import deposit
                    else:from impact_stationary_resident import deposit
                    value=deposit(self,x,rho)
                else:value=(getattr(self.particles,'window',None) or g.ring).deposit(x,rho)
                apply(value,k,mid)
        if bonds:
            # Wave impulses occur at substep endpoints, not all at the
            # last gravitational time. Carry their remaining drift too.
            for k in (0,1):
                paths=[(x,y,J if k else J*lag) for lag,x,y,J in bonds if k or lag]
                if not paths:continue
                value=st._heat_path(getattr(self.particles,'window',None) or g,paths,
                                    device=device and self.particles is not self.graph)
                apply(value,k,result if k else mid)

        if not loads:return []
        # The two weighted loads have exactly the same impulse and
        # first temporal moment before conservative level splitting.
        left=sum(d for k,d in loads if not k)/dt
        right=sum(d for k,d in loads if k)-left
        return ([(0.,left)] if np.any(left) else [])+[(dt,right)]

    def advance(self,ds,cfl=.1):
        if not (np.isfinite(ds) and ds>0. and 0.<cfl<.35):raise ValueError('bad step')
        t=self.s
        self.select_operators()
        m=self.solid
        fields=self.states
        # The angular particle cloud gathers from active donor rows. Only
        # the point sampler and the host RHS require a separate host halo.
        device=self._device_enabled()
        step=None
        if device:
            if __package__:from .impact_stationary_resident import Step,sources,synchronized
            else:from impact_stationary_resident import Step,sources,synchronized
            step=Step(self._atlas(),self.fields,fields)
        borrowed=fields if device and self.particles is not self.graph else self.graph.exchange(fields)
        if self.amr is not None:self.amr.prepare(borrowed)
        sample=(self.amr.source.sampler(fields,self.amr.fine,direct=True)
                if self.amr is not None and self.amr.patches else self.sampler(fields,borrowed,step))
        first=m.evaluate(self.rim,sample,t)
        a=self._source(self.rim,first,device)
        k1,initial=step.rates(a) if step is not None else self._rates(borrowed,a)
        # Monitor all tangent directions, even if volume is expanding.
        # The linear predictor remains positive when dt*rate < 1.
        direction=[measure(f.G,f.V,u,w,f.active) for f,(u,w) in zip(self.fields,fields)]
        limit=max([first.rate/self.config['subcycles']]+
                  [d['speed_max']/f.h for f,d in zip(self.fields,initial)])
        if self.config['strain']:
            limit=max(limit,max(q['max_contraction'] for q in direction))
        if self.amr is not None:limit=max(limit,self.amr.limit,self.amr.contraction())
        # For the 3-D seven-point diffusion stencil |lambda|<=12 nu/h.
        # Leave room for the imaginary wave spectrum of the RK3 stages.
        spectral_radius=max(12.*getattr(f.lap,'peak',f.viscosity)/f.h for f in self.fields)
        dt=min(ds,cfl/limit)
        if self.amr is not None:spectral_radius=max(spectral_radius,self.amr.diffusion_radius())
        if spectral_radius:dt=min(dt,1.2/spectral_radius)
        if self.config['subcycles']>1:
            # A nearly empty extra substep costs as much as a full one.
            count=int(dt*first.rate/cfl)
            if count and dt*first.rate/cfl<count+.25:dt=count*cfl/first.rate
        if not t<t+.5*dt<t+dt:raise ValueError('unresolved stationary time step')
        new,mem=self.rim,self.memory
        events,bonds,rows=[],[],[]
        elapsed=0.
        integrated=refined=None
        g=self.origin.grid
        def collect(stamp,state,stage):
            nonlocal integrated,refined
            x=m.positions(state[0])
            self.particles.support(x.reshape(-1,3))
            if self.amr is not None:refined=self.amr.accumulate(x,stage,h/dt,refined)
            if device and self.particles is not self.graph:
                if __package__:from .impact_stationary_resident import deposit
                else:from impact_stationary_resident import deposit
                integrated=deposit(self,x,stage.stress/g.dx**3,subtract=True,fraction=h/dt,previous=integrated)
                return
            source=(getattr(self.particles,'window',None) or g.ring).deposit(x,stage.stress/g.dx**3)
            source-=center(self.cold,source.shape[:3])
            if h!=dt:source*=h/dt
            if integrated is None:integrated=source
            else:
                integrated=center(integrated,source.shape[:3])
                integrated+=source
        while elapsed<dt:
            remaining=dt-elapsed
            n=max(1,int(np.ceil(remaining*first.rate/cfl-1.e-13)))
            h=remaining/n
            endtime=dt if n==1 else elapsed+h
            if endtime<=elapsed:raise ArithmeticError('unresolved material time')
            lag=dt-endtime
            new,checks,mem,row=m.advance(new,sample,t+elapsed,h,initial=first,memory=mem,
                 heat_rate=self.config['heat_rate'],heat_length=self.config['heat_length'],
                 deposit=collect,flux=lambda *args:bonds.append((lag,*args)))
            events.extend(moments(checks,h,lag))
            rows.append(row)
            elapsed=endtime
            if elapsed<dt:first=m.evaluate(new,sample,t+elapsed)
        report=_report(rows,dt)
        window=getattr(self.particles,'window',None)
        if window:integrated=center(integrated,window.shape,sg.bg.gh.cp if device else np)
        b=self._distribute(integrated,device)
        del first,sample,borrowed
        del integrated
        deltas=sources(a,b) if device else _extrapolate(a,b)
        del a
        # Third order for the homogeneous wave part, midpoint for smooth
        # coupling. The two impulsive source moments are added separately.
        if step is not None:
            result,mid,info,end=step.finish(k1,b,deltas,dt,bool(events or bonds))
        else:
            mid=_combine(fields,k1,.5*dt)
            k2,info=self._rates(self.graph.exchange(mid),b)
            third=_combine(fields,k2,.75*dt)
            k3,end=self._rates(self.graph.exchange(third),deltas)
            result=rk3(fields,k1,k2,k3,dt)
            del k2,k3,third
        del b,deltas,k1,step
        loads=self._response(result,mid,events,bonds,dt,device)
        reports=[]
        if self.amr is not None:
            fine,reports,rate=self.amr.evolve(result,dt,refined,loads)
        if device:result,metrics=synchronized(self.device_atlas,result)
        else:metrics=[f.check(x) for f,x in zip(self.fields,result)]
        if self.amr is not None:self.amr.fine,self.amr.limit=fine,rate
        self.rim,self.memory,self.states=new,mem,result
        self.s=t+dt
        self.steps+=1
        window=getattr(self.particles,'window',None)
        pad=window.pad if window else np.zeros(2,dtype=int)
        reach=self.coverage['collar_limit']+pad*g.dx
        return dict(s=self.s,steps=self.steps,anchor=self.frame.s0,topology=self.topology,
                    characteristic_faces=[i for i in (0,3) if hasattr(self.fields[i].lap,'prepare')],
                    exterior_fourth=self.fields[3].fourth,
                    exterior_max=bool(getattr(self.fields[3].lap,'face_max',False)),
                    min_minus_gss=min(q[0] for q in metrics),min_spatial_det=min(q[1] for q in metrics),
                    ds=dt,cfl=dt*limit,start_direction=direction,geometry=info,material=[report],refinement=reports,
                    max_constraint=max(q['constraint_max'] for q in initial+info+end+reports),
                    collar_margin=float(np.min(reach-abs(new[0][...,:2]))),
                    material_pad=pad.tolist(),extra_receivers=int(window.mask.sum()) if window else 0,
                    max_displacement=sg.peak(new[0]-m.xyz))

