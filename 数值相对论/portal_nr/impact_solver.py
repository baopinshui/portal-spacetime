"""Early interaction of a connected pair, evolving one shared 3-D metric.

The field is represented by two analytically transported reference branches
and ONE nonlinear remainder. The rest of the manifold remains the incident
solution only while the causal support stays inside the two mirrored domains.
No trajectory of the loaded material is prescribed. Units are metres, c=1.
"""
from dataclasses import asdict
import math
import numpy as np

if __package__:
    from .impact_mesh import Volume,Mesh,Pair,mat,geom,scatter
    from . import impact_gravity as gh, impact_io, impact_bond,impact_contact,compatible_flux,impact_trace,impact_blocks,impact_oblique,impact_power
else:
    from impact_mesh import Volume,Mesh,Pair,mat,geom,scatter
    import impact_gravity as gh, impact_io, impact_flux,impact_bond,impact_contact,compatible_flux,impact_trace,impact_blocks,impact_oblique,impact_power

def peak(a):return float(np.max(np.abs(a),initial=0.))

def impact_oblique_gap(m,t,face):
    """Independent graph audit of the complete fitted cap and side wall."""
    points=m.xface+t*m.v0[...,0,:]+face
    worst=0.
    for sides in points:
        x=impact_trace._wall_coordinates(sides,m.top[0],np.pi/4.)
        worst=min(worst,float(impact_contact.overlay(x,m.top)[3].min(initial=0.)))
    if worst< -1.e-8*m.mesh.depth:raise ArithmeticError(f'wall penetration: {worst} m')
    return worst


def incident_screen(pair,t):
    # Upper bound on either excess radius. No solid contact on the open disk.
    return math.sqrt(4.*pair.a*pair.gamma*pair.v*max(t,0.))

def tangent_screen(pair,t):
    """Largest |Y| of first collisions between two incident envelopes.

    The convex cap sag f(p)=a-sqrt(a*a-p*p) obeys
    2 f(sqrt(R*R+Y*Y)-R) <= f(p1)+f(p2) <= 2 gamma v t.
    The linear triangular trace lies inside the same convex sublevel set.
    A separate cone is needed for secondary contact and wave transport.
    """
    u=pair.gamma*pair.v*max(t,0.)
    if u>=pair.a:raise ValueError('contact screen reaches the equator')
    p=math.sqrt(u*(2.*pair.a-u))
    return math.sqrt(p*(2.*pair.R+p))


def bound(pair,m):
    """Geometric estimate of the time interval covered by the chart."""
    H=m.pitch
    # The light cone of a point in the approaching material can travel
    # transversely by t in the flat limit. Exclude the outer two columns.
    width=float(m.radius(m.positive-2))
    if m.tangent:
        Y=(m.negative-1.-.5*m.stagger)*m.tangent
        if m.wall and m.tail_growth:
            # Reserve light travel in Y in addition to the symmetric
            # geometric tip. Use an upper estimate of the time in the
            # subtraction, so the resulting interval is conservative.
            e=Y*Y/(pair.R+math.hypot(pair.R,Y))
            t0=e*e/(2.*pair.a*pair.gamma*pair.v)
            if t0<.5*Y:
                y=Y-t0
                e=math.sqrt(2.)*y*y/(pair.R+math.hypot(pair.R,y))
            width=min(width,e)
        else:width=min(width,Y*Y/(pair.R+math.hypot(pair.R,Y)))
    r=math.sqrt(pair.a*pair.gamma*pair.v)
    transverse=(width/(math.sqrt(r*r+width)+r))**2
    return min(transverse,(m.negative-1)*(m.tangent or H),
               m.reach(m.layers-2)/(pair.gamma*(1.+pair.v)))

def local_grid(vol,until):
    m,p=vol.mesh,vol.pair
    dx=m.dx
    center=np.array([0.,math.sqrt(p.R*p.R-.25*p.b*p.b),0.])
    x=vol.x.reshape(-1,3)-center
    pad=math.ceil((abs(until)*(1.+p.v))/dx)+3
    start=np.floor(x.min(0)/dx).astype(int)-pad
    stop=np.ceil(x.max(0)/dx).astype(int)+pad
    return center+dx*start,tuple(map(int,stop-start+1))

def plus(state,h,k):return tuple(x+h*y for x,y in zip(state,k))

class Collision:
    def __init__(self,pair=Pair(),mesh=Mesh(),*,t=0.,origin=None,shape=None,conservative=False,
                 compatible=False,bonds=False,commuting=False,mixed=False,analytic=False,
                 thermal=False,heat_rate=.25,heat_length=None):
        if not (pair.v>0. and t<=0.):raise ValueError('need approaching cold initial data')
        if mesh.wall and not mixed:raise ValueError('wall-fitted grid requires a mixed trace')
        if mesh.normal_inertia and not (mixed and compatible and bonds and commuting):
            raise ValueError('dynamic surface requires paired fluxes, bonds and mixed inertia')
        if thermal and not (mesh.normal_inertia and np.isfinite(heat_rate) and heat_rate>=0.):
            raise ValueError('thermal material requires a dynamic surface and nonnegative heat rate')
        if heat_length is not None and (not thermal or not np.isfinite(heat_length) or heat_length<=0.):
            raise ValueError('a fixed dissipation length needs a positive length and thermal material')
        self.pair,self.mesh=pair,mesh
        self.material=m=Volume(pair,mesh)
        self.limit=bound(pair,mesh)
        if origin is None:origin,shape=local_grid(m,max(self.limit,abs(t)))
        self.origin=np.asarray(origin,float)
        self.xyz=self.origin+mesh.dx*np.moveaxis(np.indices(shape),0,-1)
        self.config=dict(pair=asdict(pair),mesh=asdict(mesh),shape=list(shape),origin=self.origin.tolist())
        if mesh.tangent:self.config['chart']='throat'
        self.scatter=scatter
        if commuting:
            if __package__:from . import impact_projection as transfer
            else:import impact_projection as transfer
            self.scatter=transfer.scatter
            self.material.gather=transfer.gather
            self.config['commuting']=True
        self.t=float(t)
        self.step=0
        self.face=np.zeros(mesh.surface+(3,))
        self.state=(np.zeros(tuple(shape)+(4,4)),np.zeros(tuple(shape)+(4,4)),
                    np.zeros_like(m.p0),np.zeros_like(m.p0))
        if conservative or compatible:
            self.config['conservative']=True
            self.state+=(np.zeros(tuple(shape)+(4,)),)
        if compatible:
            self.config['compatible']=True
            self.state+=(np.zeros(tuple(shape)+(3,)),)
        if bonds:
            if not self.config.get('conservative'):raise ValueError('bond flux requires conservation')
            self.config['bonds']=True
        if mixed:
            self.config['mixed']=True
            self.state+=impact_oblique.seed(m,self.face,self.state[2])
        if thermal:
            self.config.update(thermal=True,heat_rate=float(heat_rate))
            if heat_length is not None:self.config.update(heat_length=float(heat_length),heat_stencil='partial_edge')
            self.state+=(np.zeros(mesh.shape),np.zeros(mesh.surface))
        self.last_wave=None
        if analytic:self.config['analytic']=True
        self.reference_derivatives=None
        self.work_audit=None
        self.trace_monitor=False
        self.feedback=None
        self.stress_sample=None
        self.background=None
        self.flow=None

    def activate_trace(self):
        """Lift a converged static face with zero relative kinetic energy."""
        if self.config.get('mixed'):return
        face=self.evaluate()[1].copy()
        tail=impact_oblique.seed(self.material,face,self.state[2])
        self.config['mixed']=True
        self.state+=tail
        self.face=face
        self.flow=None

    def references(self,t):
        if self.background is None or self.background[0]!=t:
            if self.config.get('analytic'):
                refs=[geom.cold(self.pair,t,self.xyz,side) for side in (-1,1)]
                self.reference_derivatives=tuple(d[...,1:,:,:] for g,d,T in refs)
                a,b=[(g,d[...,0,:,:],T,-s*self.pair.v) for (g,d,T),s in zip(refs,(-1,1))]
            else:a,b=[geom.reference(self.pair,t,self.xyz,side) for side in (-1,1)]
            self.background=(t,a,b)
        return self.background[1:]

    def metric(self):
        a,b=self.references(self.t)
        return (a[0]+(b[0]-geom.ETA)+self.state[0],a[1]+b[1]+self.state[1])

    def density(self,xyz,xx,dg):
        m=self.material
        h=self.mesh.dx
        # Scatter the same quadrature weights that differentiated the action.
        # Keep deposition of the moving reference separate for exact balance.
        norm=2.*m.vol[...,None,None]/(self.pair.h**2*h**3)
        live=np.zeros_like(self.state[0])
        ref=np.zeros_like(live)
        self.scatter(live,xyz.reshape(-1,3),h,self.origin,(norm*dg).reshape(-1,4,4))
        x0=np.broadcast_to(xx,xyz.shape).reshape(-1,3)
        self.scatter(ref,x0,h,self.origin,(norm*m.ref.dg).reshape(-1,4,4))
        return live-ref

    def source(self,xyz,xx,dg,g,a,b):
        dense=self.density(xyz,xx,dg)
        change=g@dense@g/np.sqrt(-np.linalg.det(g))[...,None,None]
        return (a[2]+b[2])+change,change

    def conserved_source(self,T,delta,M):
        if self.config.get('bonds'):
            self.evaluate()
            return self.last_source
        g,gt=self.metric()
        inv=np.linalg.inv(g)
        dense=(inv@delta@inv)*np.sqrt(-np.linalg.det(g))[...,None,None]
        return impact_blocks.flux(self,g,gt,dense,M,*self.references(self.t))[:2]

    def rhs(self,t,state,guess,*,flight=None):
        u,ut,D,dP=state[:4]
        m=self.material
        g,dg,xx,xyz=m.metric(t,D,u,self.origin)
        P=m.p0+dP
        Q=m.q0+m.gradient(D,np.zeros_like(guess))
        mixed=self.config.get('mixed')
        if mixed:
            tail=impact_oblique.tail(state)
            face,checks=impact_oblique.surface(m,t,g,Q,P,guess,D,*tail[:2])
        else:
            face,checks=m.surface(t,g,Q,P,guess)
        Q[...,0,:,:]+=mat._outer(face,m.face_r)
        if self.mesh.normal_inertia:
            if __package__:from . import impact_elastic_trace as elastic
            else:import impact_elastic_trace as elastic
            points=m.xface+t*m.v0[...,0,:]+face
            wall_gap=min(elastic.gap(m,y) for y in points)
            if wall_gap < -1.e-8*self.mesh.depth:raise ArithmeticError('surface penetration')
        elif self.mesh.wall:
            wall_gap=impact_oblique_gap(m,t,face)
        elif mixed and self.mesh.tangent:
            wall_gap=float(min(impact_trace.wall_gap(m,t,D,face)))
            if wall_gap< -1.e-8*self.mesh.depth:
                raise ArithmeticError(f'penetration on the throat side wall: {wall_gap} m')
        else:wall_gap=0.
        d=mat._dot
        if mixed:
            v,a,H,ds,dpi=impact_oblique.matter(m,g,Q,P,tail[1],checks,*tail[2:])
        else:
            v=mat.velocity(g,Q,P,m.w,m.c,m.sgn)-m.vround
            a=mat.evaluate(g,Q,v,m.w,m.c,m.sgn)
            H=d(P,v)-a.L
        force,traction=m.volume_force(a,dg)
        f=force-m.force0
        if mixed:f[...,0,:]+=impact_oblique.vector(m,dpi)
        dV=v-m.v0
        # Hamiltonian of the balanced semi-discrete volume. The potential
        # term is the virtual work of the constant quadrature correction.
        H0=d(m.p0,m.v0)-m.ref.L
        E=(m.vol*(H-H0+d(m.force0,D))).sum(axis=(2,3,4))
        if self.mesh.normal_inertia:
            f0=-((m.ref.dQ[...,0,:,:]@m.hat[...,0,:,:].swapaxes(-1,-2))*m.vol[...,0,None,None])[...,2]/m.widths[0]
            E+=d(f0,face).sum(axis=(2,3))
        else:E+=(d(m.f0*m.sgn[...,0,None],face)*m.vol[...,0]).sum(axis=(2,3))
        norm=(m.vol*abs(H0)).sum(axis=(2,3,4))
        # Fixed labels: the coordinate speed relative to a moving point
        # is -beta-v + alpha times the spatial unit sphere.
        rate,clock,material_speed,orientation=mat.mesh_rates(m,g,Q,v)
        # No derivative stencil after this point uses the label jet.
        del force,traction,H,H0
        if self.mesh.normal_inertia:del dg
        A,B=self.references(t)
        G=A[0]+(B[0]-geom.ETA)+u
        Gt=A[1]+B[1]+ut
        extra=()
        mismatch=0.
        skew=0.
        instant=0.
        if self.mesh.normal_inertia:
            if __package__:from .impact_dynamic import inner_clock
            else:from impact_dynamic import inner_clock
            vf=(v[...,0,:]+ds).reshape(-1,3)
            X=(m.xface+t*m.v0[...,0,:]+face).reshape(-1,3)
            instant=self.clock_at(t,X,vf,u)[1]
            if not instant<1.:raise ArithmeticError(f'non-timelike surface at {t:.15g}: {instant:.9g} c')
            _,inner_speed,inner_min=inner_clock(self,t,X,xyz[...,0,:],v[...,0,:],ds,u)
            if not inner_min>0.:raise ArithmeticError(f'non-timelike inner point at {t:.15g}: {inner_speed:.9g} c')
            if flight is not None:
                flight.finish((dV,f,ds,dpi),(face,g,Q,P))
            elif state is self.state:
                # The ballistic drift reads only the surface layer.
                # Copies release the volume tensors before the next stage.
                self.flight_aux=(face,g[...,:1,:,:].copy(),Q[...,:1,:,:].copy(),
                                 P[...,:1,:].copy())
        elif mixed and (self.trace_monitor or self.work_audit is not None):
            gdot=impact_power.metric_rate(m,t,xyz,dg,ut,v,self.origin)
            surface_data=impact_power.rate(m,t,g,gdot,Q,P,dV,f,face,tail[1],ds,dpi,checks)
            vf=surface_data[1].reshape(-1,3)
            X=(m.xface+t*m.v0[...,0,:]+face).reshape(-1,3)
            instant=self.clock_at(t,X,vf,u)[1]
            if not instant<1.:
                raise ArithmeticError(f'non-timelike instantaneous contact at {t:.15g}: {instant:.9g} c')
        if self.config.get('conservative'):
            dense=self.density(xyz,xx,a.dg)
            if self.config.get('bonds'):
                stats={}
                paths=impact_contact.surface_flux(self,t,face,checks)
                if mixed:paths+=impact_oblique.return_flux(self,t,face,xyz,g,tail[1],checks)
                correction=impact_bond.correction(self,t,D,face,a,xyz,metric=g,stats=stats,raw_add=paths)
                skew=stats['skew_peak']
                dense+=correction
                del correction,paths
            if flight is not None:
                if self.stress_sample is not None:
                    self.stress_sample(t,flight.dt,dense,state[4])
                dense[...,1:,1:]+=flight.stress
                if self.work_audit is not None:
                    self.work_audit.sample_impulses(t,ut,dense,state[5],u,flight)
            elif self.work_audit is not None and not self.mesh.normal_inertia:
                self.work_audit.sample(t,xyz,ut,face,checks,dense,state[5],u,surface_data)
            T,delta,mdot=impact_blocks.flux(self,G,Gt,dense,state[4],A,B)
            if self.config.get('bonds') and state is self.state and t==self.t:
                self.last_source=T,delta
                if self.mesh.normal_inertia and flight is None:
                    # Save the same stage's spatial stress for the parent
                    # exchange. Its lifetime follows evaluate()/flow.
                    self.endpoint_stress=dense
            mismatch=peak(state[4]-dense[...,0,:])
            extra=(mdot,)
            if self.config.get('compatible'):
                # D_i D_i = Lap_i + dx^2/4 Lap_i^2. Replace just the
                # twice-differenced normal stress by the GH stencil.
                # This is a flux divergence, not a constraint projection.
                compatible_flux.match_energy(mdot[...,0],state[5],self.mesh.dx)
                extra+=(np.diagonal(dense[...,1:,1:],axis1=-2,axis2=-1),)
        else:T,delta=self.source(xyz,xx,a.dg,G,A,B)
        del a,g,Q,P,xyz,xx
        acc,diag=impact_blocks.rhs(self,G,Gt,T,A,B)
        if self.feedback is not None:self.feedback.apply(self,t,u,ut,G,acc)
        if self.mesh.normal_inertia:diag.update(inner_speed=inner_speed,inner_clock=inner_min)
        guard=max(peak(y.take((1,-2),axis=k)) for y in (u,ut) for k in range(3))
        out=max(peak(dV[:,:,-1]),peak(dV[:,:,:,(0,-1)]),peak(dV[...,-1,:]))
        if self.mesh.wall:out=max(out,peak(dV[:,:,0]))
        diag.update(instant_face_speed=instant if mixed and (self.mesh.normal_inertia or self.trace_monitor or self.work_audit is not None) else None,
            min_clock=clock,min_det=orientation,density_mismatch=mismatch,
            skew=skew,max_speed=material_speed,
            matter_rate=rate,g=peak(u),gt=peak(ut),acc=peak(acc),
            stress_change=peak(delta),stress_peak=peak(T),velocity=peak(dV),displacement=peak(D),
            shear_motion=peak(D[...,:2]),phase_split=peak(D[0]-D[1]),guard=guard,matter_guard=out,
            contacts=[int(c['active']) for c in checks],wall_gap=wall_gap,
            gap=min(wall_gap,float(min(c['gap'] for c in checks))),
            iteration=float(max(c['update'] for c in checks)),dual=float(max(c['dual_error'] for c in checks)),
            contact_iterations=max(c['iterations'] for c in checks),
            relative_contact_force=float(max(c['relative_force'] for c in checks)),
            zforce=[float(k*c['zforce']/self.pair.h**2) for k,c in zip((-1,1),checks)],
            energy_delta=(E/(self.pair.h**2)).tolist(),relative_energy=(E.sum(axis=1)/norm.sum(axis=1)).tolist())
        if mixed:extra+=(ds,dpi)
        return (ut,acc,dV,f)+extra,face,diag

    def evaluate(self):
        if self.flow is None:self.flow=self.rhs(self.t,self.state,self.face)
        return self.flow

    def report(self):
        _,_,r=self.evaluate()
        return dict(t=self.t,step=self.step,T=self.pair.contact+self.t,**r)

    def trace_interval(self,t,dt,previous,face,u):
        """Chord measured by the physical metric at the segment midpoint."""
        m=self.material
        X=(m.xface+t*m.v0[...,0,:]+.5*(face+previous)).reshape(-1,3)
        v=(m.v0[...,0,:]+(face-previous)/dt).reshape(-1,3)
        return self.clock_at(t,X,v,u)

    def clock_at(self,t,X,v,u):
        m=self.material
        a,b=[geom.reference(self.pair,t,X,side)[0] for side in (-1,1)]
        g=a+(b-geom.ETA)+m.gather(u,X,m.mesh.dx,self.origin)[0]
        gamma,_,beta,a2,_=mat._metric(g)
        speed2=mat._dot(v+beta,mat._mv(gamma,v+beta))
        return (float(np.linalg.norm(v,axis=1).max()),float(np.sqrt((speed2/a2).max())),
                float((a2-speed2).min()))

    def advance(self,until,cfl=.32,dt_max=None):
        # Three stage order-three RK (Ralston). No rejected stages or resets.
        if not self.t<until<=self.limit:raise ValueError('requested time outside this domain')
        y,t=self.state,self.t
        k1,s1,r=self.evaluate()
        rate=max(r['matter_rate'],r['speed_max']/self.mesh.dx)
        dt=min(cfl/rate,until-t)
        if dt_max is not None:dt=min(dt,float(dt_max))
        if t<0. and t+dt>0.:dt=-t
        if not dt>0. or t+dt<=t:raise ValueError('step must advance lab time')
        # Before first contact the two exact incoming branches have
        # disjoint support. Preserve every accepted timestamp and ray
        # sample; omit the two internal solves only for a bitwise zero
        # perturbation AND zero measured rate. Never tolerance-test a wave.
        incident=(t<0. and t+dt<=0. and not any(r['contacts']) and not s1.any()
                  and (self.feedback is None or self.feedback.cold)
                  and not any(a.any() for a in y+k1))
        if incident:
            self.stage_faces=s1,s1
            self.last_wave=self.last_stress=None
            if self.mesh.normal_inertia:self.last_impacts=()
            self.face=s1
            self.flow=None
            self.t=until if dt==until-t else t+dt
            self.step+=1
            if self.work_audit is not None:self.work_audit.stages.clear()
            return dict(dt=dt,cfl=dt*rate,gap=r['gap'],analytic_incoming=True,
                        contact_iterations=r['contact_iterations'],iteration=r['iteration'],
                        instant_face_speed=r['instant_face_speed'] or 0.,
                        relative_contact_force=r['relative_contact_force'],impulse=[0.,0.])
        if self.mesh.normal_inertia:
            if __package__:from .impact_dynamic import advance
            else:from impact_dynamic import advance
            return advance(self,until,dt,k1,r)
        mid=plus(y,.5*dt,k1)
        k2,s2,q=self.rhs(t+.5*dt,mid,s1)
        if self.config.get('commuting'):
            # A projected edge can leave the overlap in one stage. In
            # that case even an exact force balance can be a different,
            # disconnected solution. Do not publish it as valid data.
            _,speed,clock=self.trace_interval(t+.25*dt,.5*dt,s1,s2,.5*(y[0]+mid[0]))
            if not clock>0.:
                raise ArithmeticError(f'non-timelike contact predictor after step {self.step}: {speed:.9g} c')
        del mid
        k3,s3,z=self.rhs(t+.75*dt,plus(y,.75*dt,k2),s2)
        if self.work_audit is not None:self.work_audit.integrate(t,dt)
        self.stage_faces=s2,s3
        new=tuple(x+(dt/9.)*(2.*a+3.*b+4.*c) for x,a,b,c in zip(y,k1,k2,k3))
        self.state=new
        self.face=s3
        self.flow=None
        self.step+=1
        self.t=until if dt==until-t else t+dt
        return dict(dt=dt,instant_face_speed=max(d['instant_face_speed'] or 0. for d in (r,q,z)),
                    cfl=dt*max(max(d['matter_rate'],d['speed_max']/self.mesh.dx)
                                     for d in (r,q,z)),
                    gap=min(d['gap'] for d in (r,q,z)),
                    contact_iterations=max(d['contact_iterations'] for d in (r,q,z)),
                    relative_contact_force=max(d['relative_contact_force'] for d in (r,q,z)),
                    impulse=((dt/9.)*sum(w*np.array(d['zforce']) for w,d in zip((2.,3.,4.),(r,q,z)))).tolist(),
                    iteration=max(d['iteration'] for d in (r,q,z)))

    def save(self,path):
        cfg=self.config
        if cfg.get('thermal'):
            cfg=dict(cfg,contact_memory=getattr(self.material,'contact_memory',[[],[]]))
        impact_io.save(path,cfg,self.t,self.step,self.state,self.face)

    @classmethod
    def from_layout(cls,cfg):
        """Allocate the original physical grid without importing any state."""
        s=cls(impact_io.pair_from(cfg),Mesh(**cfg['mesh']),origin=cfg['origin'],shape=cfg['shape'],
              conservative=cfg.get('conservative',False),compatible=cfg.get('compatible',False),
              bonds=cfg.get('bonds',False),commuting=cfg.get('commuting',False),mixed=cfg.get('mixed',False),analytic=cfg.get('analytic',False),
              thermal=cfg.get('thermal',False),heat_rate=cfg.get('heat_rate',.25),heat_length=cfg.get('heat_length'))
        if 'grid_anchor' in cfg:
            if __package__:from .impact_expand import restore_axes
            else:from impact_expand import restore_axes
            restore_axes(s,cfg)
        return s

    @classmethod
    def load(cls,path):
        cfg,t,n,state,face=impact_io.load(path)
        s=cls.from_layout(cfg)
        if tuple(a.shape for a in s.state)!=tuple(a.shape for a in state) or face.shape!=s.face.shape:
            raise ValueError('incompatible collision state')
        if cfg.get('thermal'):
            memory=cfg.get('contact_memory',[[],[]])
            if (len(memory)!=2 or any(len(row)!=16 or not np.isclose(np.linalg.norm(row[13:]),1.)
                                      for phase in memory for row in phase)):
                raise ValueError('invalid sliding contact history')
            s.material.contact_memory=memory
        s.t,s.step,s.state,s.face=t,n,state,face
        return s
