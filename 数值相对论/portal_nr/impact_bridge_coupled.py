"""Symmetric split of a curved collar and disjoint contact patches.

The contact code keeps all its canonical variables, including both
streams and each hard collision. The partial-volume collar energy uses
the same material-label restriction in its gradient and in its adjoint.
The two half evolutions are performed with the child coordinates fixed,
not with an externally estimated force in the child RK stages.

The parent comprises the collar, optional inner disk, and optionally
the common exterior plus the outward disk. In the full configuration
both moving collision patches supply continuous and impulsive stress
and receive the incident gravitational characteristic. The finite box
uses a first-order radiation boundary.
"""
import json
from pathlib import Path
import numpy as np
from numba import njit
if __package__:
    from . import impact_bridge_volume as vol, impact_bridge_grid as bg
    from . import impact_material as mat, impact_oblique as ob
    from . import impact_bond as bond, impact_contact as contact
    from . import impact_elastic_trace as elastic
    from . import impact_work, impact_solver, impact_bridge_disk as central
else:
    import impact_bridge_volume as vol,impact_bridge_grid as bg
    import impact_material as mat,impact_oblique as ob
    import impact_bond as bond,impact_contact as contact
    import impact_elastic_trace as elastic
    import impact_work, impact_solver, impact_bridge_disk as central


def _material(c,dP):
    """Evaluate the same instantaneous two-stream action as Collision.rhs."""
    m=c.material
    u,_,D=c.state[:3]
    g=m.metric(c.t,D,u,c.origin,value_only=True)
    xx=m.x+c.t*m.v0
    x=xx+D
    Q=m.q0+m.gradient(D,np.zeros_like(c.face))
    P=m.p0+dP
    face,checks=ob.surface(m,c.t,g,Q,P,c.face,D,*c.state[6:8])
    Q[...,0,:,:]+=mat._outer(face,m.face_r)
    v,a,H,ds,dp=ob.matter(m,g,Q,P,c.state[7],checks,*c.state[8:])
    return a,face,checks,g,xx,x,H


def _stress(c):
    """Joint residual only, with all continuous contact-path fluxes."""
    if c.mesh.normal_inertia and c.flow is not None:
        S=c.endpoint_stress.copy()
        S[...,0,:]=S[...,:,0]=c.state[4]
        return S
    a,face,checks,g,xx,x,_=_material(c,c.state[3])
    S=c.density(x,xx,a.dg)
    paths=contact.surface_flux(c,c.t,face,checks)
    paths+=ob.return_flux(c,c.t,face,x,g,c.state[7],checks)
    S+=bond.correction(c,c.t,c.state[2],face,a,x,metric=g,raw_add=paths)
    S[...,0,:]=S[...,:,0]=c.state[4]
    return S


def _kick(c,impulse):
    """Canonical exchange at fixed (D,slip,pi,u,u_t).

    Advect neither matter nor the metric during a kick. Carry the exact
    change of the local action row, including energy, into M. This adds a
    physical source to M and does not project M onto the mechanical row.
    """
    peak=vol._peak
    if not impulse.any():
        return dict(impulse=0.,charge=0.,row_change_error=0.,work=0.)
    m=c.material
    old=_material(c,c.state[3])
    old_dg,old_H=old[0].dg,old[-1]
    del old
    momentum=c.state[3]+impulse
    a,face,_,_,xx,x,H=_material(c,momentum)
    factor=2.*m.vol[...,None,None]/(c.pair.h**2*c.mesh.dx**3)
    changes=np.zeros_like(c.state[0])
    c.scatter(changes,x.reshape(-1,3),c.mesh.dx,c.origin,
              (factor*(a.dg-old_dg)).reshape(-1,4,4))
    delta=changes[...,0,:]
    M=c.state[4]+delta
    energy=m.vol*(H-old_H)/c.pair.h**2
    del a,old_dg,old_H
    work=float(energy.sum())
    report=dict(impulse=peak(impulse),charge=peak(delta),
                row_change_error=peak((M-c.state[4])-delta),work=work)
    audit=c.work_audit
    if audit is not None:
        # Independent Hamiltonian ledger. It never reads M, and a kick
        # is not relocated to an unrelated two-body contact point.
        if audit.stages and (len(audit.stages)!=1 or audit.stages[0][0]!=c.t):
            raise ArithmeticError('unfinished work stage before parent exchange')
        deposited=np.zeros_like(changes)
        row=np.zeros((energy.size,4,4))
        row[:,0,0]=energy.ravel()/c.mesh.dx**3
        c.scatter(deposited,x.reshape(-1,3),c.mesh.dx,c.origin,row)
        audit.mechanical+=deposited[...,0,0]
        audit.flux+=delta[...,0]
        audit.peak['collar_step_work']=max(audit.peak.get('collar_step_work',0.),abs(work))
        # Any k1 previously sampled by the CFL estimate was for the
        # pre-exchange momentum. Its quadrature weight is exactly zero.
        audit.stages.clear()
        report['work_deposition_error']=abs(float(deposited[...,0,0].sum()*c.mesh.dx**3)-work)
    c.state=(*c.state[:3],momentum,M,*c.state[5:])
    c.face=face
    c.flow=c.flight_aux=None
    if hasattr(c,'last_source'):del c.last_source
    return report


def _deposit(grid,c,S,t,mirror):
    """Push forward an integrated weight +1 tensor on a common time slice."""
    if c.mesh.tangent:raise ValueError('keep the central chart in Cartesian coordinates')
    s=float(grid.rim.exterior_s(t))
    h=grid.dx
    # dt/ds multiplies the spatial quadrature, independently of the
    # orientation of the chart. The volume determinant cancels.
    factor=c.pair.gamma*(c.mesh.dx/h)**3
    result=np.zeros_like(grid.G)
    xyz=c.xyz.reshape(-1,3)
    d=S.reshape(-1,4,4)
    for host in (-1,1):
        mask=(np.where(xyz[:,2]>=0.,1,-1)==host)&np.any(d!=0.,axis=(1,2))
        if not mask.any():continue
        E=np.column_stack((np.full(mask.sum(),c.pair.contact+t),xyz[mask]))
        clock,X,I,K=grid.rim.inverse(E,host)
        if np.max(abs(clock-s))>4.e-15 or np.max(abs(I[:,0,1:]))>1.e-13:
            raise ValueError('need a time history for a tilted packet')
        x=X@grid.inv[1:,1:]
        x[:,2]%=grid.ring.length
        L=grid.inv@I
        amount=factor*(L@d[mask]@L.swapaxes(-1,-2))
        result+=grid.ring.deposit(x,amount)
        if mirror:
            # Reflection acts in the target (s,x,h theta,R phi) triad.
            R=np.diag([1.,1.,1.,-1.])
            x[:,2]=(-x[:,2])%grid.ring.length
            result+=grid.ring.deposit(x,R@amount@R)
    return result


class Partial:
    """Potential on the uncovered parent volume and its exact transpose."""
    def __init__(self,mosaic,exterior=None,stresses=None):
        self.mo=mosaic
        mosaic.restrict()
        g=mosaic.grid
        m=g.ring
        r=self.frac=mosaic.remaining/mosaic.vol
        self.embed=mat._mv(m.Q0,mosaic.integrals[0]/mosaic.vol[...,None])
        self.cold=m.scatter(np.broadcast_to(m.xyz,m.p0.shape),r[...,None,None]*m.ref.dg)
        self.fine=np.zeros_like(g.G)
        self.forces=[]
        if 'outer+' in mosaic.regions:
            c=mosaic.regions['outer+'].origin
            S=stresses[c] if stresses is not None and c in stresses else _stress(c)
            mirror='outer-' in mosaic.regions
            self.fine=_deposit(g,c,S,c.t,mirror)
            if exterior is not None:exterior.source=exterior.deposit(c,S,c.t,mirror)

    def mean(self,D):
        return self.frac[...,None]*D+self.embed

    def response(self,m,a,x,dg):
        # Variational derivative with respect to Dbar, divided by V.
        # Parent dr/dD is r/V. Dividing by the uncovered inertia r
        # leaves the same force per weight as on each lifted fine DOF.
        f=m.elastic(a.dQ-m.ref.dQ,self.mo.remaining)
        self.forces.append(f)
        def body(A,B):return np.einsum('...ij,...kij->...k',A,B)
        natural=body(a.dg,dg)-body(m.ref.dg,m.dg0)
        cold=self.cold if m is self.mo.grid.ring else m.scatter(
            np.broadcast_to(m.xyz,m.p0.shape),self.frac[...,None,None]*m.ref.dg)
        delta=m.scatter(x,self.frac[...,None,None]*a.dg)-cold
        return f+natural,delta+self.fine

    def impulses(self,dt):
        a,b,c=self.forces
        dp=(dt/9.)*(2.*a+3.*b+4.*c)
        self.mo._check()
        P=mat._mv(self.mo.grid.ring.Q0.swapaxes(-2,-1),dp)
        children={}
        for part in self.mo.regions.values():
            o=part.origin
            force=part.momentum(P).reshape(o.state[3].shape)
            # The only duplicate is the Y reflection of one exterior.
            if o in children:force=.5*(children[o]+force)
            children[o]=force
        return children


def _parent(grid,disk,exterior):
    if exterior is not None:
        if disk is None:raise ValueError('the exterior needs a live Cartesian disk')
        return exterior.joined(grid,disk)
    return bg.Banks(grid) if disk is None else central.Joined(grid,disk)


@njit
def _periodic_paths(raw,x,y,J,origin,h,scale):
    for i in range(len(x)):
        r=y[i]-x[i]
        F=-scale*J[i]
        bond._line(raw,x[i],y[i],F,1.,origin,h,3)
        a=(x[i]-origin)/h
        bond._add(raw,a[0],a[1],a[2],np.outer(F,r),1.,None,3)


def _ring_wave(grid,remaining,dt,rate,graph,disk,length=None):
    """Periodic material impulse and integrated spatial stress on the
    uncovered fraction. Route the stress through the metric adjoint.
    """
    if __package__:from . import impact_ring_heat
    else:import impact_ring_heat
    bonds=[]
    def flux(x,y,J):bonds.append((x,y,J))
    stats=impact_ring_heat.wave(grid,remaining,dt,rate,graph=graph,disk=disk,flux=flux,length=length)
    if not bonds:return stats
    n=grid.nz
    h=grid.dx
    halo=3
    raw=np.zeros((grid.size,grid.size,n+2*halo,3,3))
    origin=grid.origin-np.array([0.,0.,halo*h])
    for x,y,J in bonds:
        _periodic_paths(raw,x,y,J,origin,h,1./(grid.rim.h**2*h**3))
    for k in range(halo):
        for j in (k,k+n+halo):raw[:,:,halo+(j-halo)%n]+=raw[:,:,j]
    S=np.zeros_like(grid.G)
    z=raw[:,:,halo:halo+n]
    S[...,1:,1:]=.5*(z+z.swapaxes(-1,-2))
    packets=graph.distribute(S) if graph is not None else {0:S}
    for i,A in packets.items():
        tile=grid if i==0 else graph.sites[i]
        ix,dv=_jump(tile,A,1.)
        tile.state[1][ix]+=dv
    stats['stress_integral_peak']=vol._peak(S)
    return stats


def _half(grid,children,s,end,mirror,disk,exterior=None,*,prepare=None,mo=None,stresses=None):
    """One Ralston half flow, keeping child D fixed throughout the flow."""
    if mo is None:
        mo=vol.Mosaic._split(grid,s)
        for c in children:mo.attach(c,mirror=mirror)
    b=_parent(grid,disk,exterior)
    try:
        p=Partial(mo,exterior,stresses)
        if disk is not None and 'disk' in mo.regions:
            fine=mo.regions['disk'].origin
            S=stresses[fine] if stresses is not None and fine in stresses else _stress(fine)
            # Keep the native weights. Joined.rhs resolves any halo terms
            # with the same clock and graph used by each metric exchange.
            disk.source=disk.deposit(fine,S)
        grid.ring.transfer=p
        initial=None
        if prepare is not None:
            # The actual first Ralston derivative includes the uncovered
            # material fraction. Use this same stage to choose the CFL.
            initial=b.rhs(b.s,b.state)
            end=prepare(initial[1]['speed_max'])
        info=b.advance(end,initial=initial)
        if b.s!=end:raise ArithmeticError('parent step exceeds the declared CFL')
        impulses=p.impulses(info['dt'])
        b.commit()
        if children[0].config.get('thermal'):
            info['wave']=_ring_wave(grid,mo.remaining,info['dt'],children[0].config['heat_rate'],
                                    getattr(b,'graph',None),disk,children[0].config.get('heat_length'))
        return dict(parent=info,source=vol._peak(p.fine),
                    exterior_source=vol._peak(exterior.source) if exterior is not None and exterior.source is not None else 0.,
                    disk_source=vol._peak(disk.source) if disk is not None and disk.source is not None else 0.,
                    children=[_kick(c,impulses[c]) for c in children])
    finally:
        grid.ring.transfer=None
        if disk is not None:disk.source=None
        if exterior is not None:exterior.source=None


def _jump(target,stress,ds):
    """Linear densitized source response only where the impulse is nonzero."""
    ix=np.nonzero(np.any(stress!=0.,axis=(-1,-2)))
    G=target.G[ix]+target.state[0][ix]
    a=stress[ix]
    tr=np.einsum('...ij,...ji->...',G,a)
    factor=(np.linalg.inv(G)[...,0,0]*np.sqrt(-np.linalg.det(G)))[...,None,None]
    return ix,ds*(tr[...,None,None]*G-2.*G@a@G)/factor


def _integral(grid,c,S,t,component,dt,mirror,disk,exterior):
    # Both the smooth residual and the two hard-impulse moments enter
    # the synchronized midpoint metric, on its current set of live DOFs.
    inner=c.mesh.tangent
    bulk=disk.deposit(c,S) if inner else _deposit(grid,c,S,t,mirror)
    if exterior is None:
        packets=[(disk if inner else grid,bulk)]
    else:
        graph=exterior.graph(grid.s)
        pieces=graph.distribute(bulk,receiver=1 if inner else 0)
        packets=[(graph.sites[j],x) for j,x in pieces.items()]
        if not inner:packets.append((exterior,exterior.deposit(c,S,t,mirror)))
    peak=0.
    for target,stress in packets:
        if stress is None:continue
        ix,dv=_jump(target,stress,dt)
        target.state[component][ix]+=dv
        peak=max(peak,vol._peak(dv))
    return peak


class Moments:
    """Smooth source quadrature in each fine grid's fixed affine basis.

    The two parent halves already integrate endpoint sources, held
    constant over half an interval each. Subtract their two moments
    before applying the fine midpoint quadrature. Hard impulses enter
    separately via _impacts at their actual times.
    """
    def __init__(self,c):
        self.rate=1. if c.mesh.tangent else c.pair.gamma
        self.start=c.t
        self.mass=np.zeros_like(c.state[0])
        self.first=np.zeros_like(self.mass)
        self.elapsed=0.

    def sample(self,t,dt,dense,M):
        F=dt*dense
        F[...,0,:]=F[...,:,0]=dt*M
        self.mass+=F
        self.first+=(t-self.start)*F
        self.elapsed+=dt

    def residual(self,end,a,b):
        h=end-self.start
        vol._same(self.elapsed,h)
        # M0 = int S ds. M1 = int (s_mid - s) S ds.
        return ((self.mass-.5*h*(a+b))/self.rate,
                (.5*h*self.mass-self.first-.125*h*h*(a-b))/self.rate**2)

    def apply(self,grid,c,a,b,mirror,disk,exterior):
        t=.5*(self.start+c.t)
        dv,du=self.residual(c.t,a,b)
        return dict(velocity=_integral(grid,c,dv,t,1,1.,mirror,disk,exterior),
                    drift=_integral(grid,c,du,t,0,1.,mirror,disk,exterior))


def _impacts(grid,c,t,dt,mirror,disk,exterior=None):
    """Integrate velocity and displacement moments of each actual impulse.

    Across a step [l,r], a source J at time e adds J to V(r) and
    (r-e) J to U(r). Advancing V by J at mid supplies (r-mid) J.
    The remaining (mid-e) J is the drift integral of the impulse.
    Never expose the internal splitting stages to a geodesic reader.
    """
    if not c.mesh.normal_inertia or (c.mesh.tangent and disk is None):return 0.
    if not getattr(c,'last_impacts',()):return 0.
    k=1. if c.mesh.tangent else c.pair.gamma
    start=t if c.mesh.tangent else float(grid.rim.exterior_s(t))
    offset=grid.s-start
    timed=[]
    for j,half in enumerate(c.last_impacts):
        for h in half:
            weight=offset-(j*.5*dt+h['events'][:,12])/k
            timed.append(dict(h,event_forces=h['event_forces']*weight[:,None,None]))
    peak=0.
    for component,events in ((1,c.last_impacts),(0,(timed,))):
        if component and getattr(c,'last_stress',None) is not None:
            raw=c.last_stress
        else:
            raw=elastic.impulse_flux(c,t,None,dt,*events)
            # The wave transfer is an end-of-drift operator.
            if getattr(c,'last_wave',None) is not None:
                raw+=(1. if component else offset-dt/k)*c.last_wave
        if not raw.any():continue
        S=np.zeros_like(c.state[0])
        S[...,1:,1:]=.5*(raw+raw.swapaxes(-1,-2))
        jump=_integral(grid,c,S,t+.5*dt,component,dt/k,mirror,disk,exterior)
        if component==1:peak=jump
    return peak


def planned_ds(c,cfl,subcycles):
    """Common-clock ceiling shared by live steps and donor reservation."""
    r=c.evaluate()[2]
    k=1. if c.mesh.tangent else c.pair.gamma
    rate=max(r['matter_rate'],r['speed_max']/c.mesh.dx)
    planned=subcycles*cfl/(k*rate)
    # The first half flow changes momentum before the native CFL is
    # measured. Keep a single substep off the floating-point threshold.
    if subcycles==1 and c.mesh.normal_inertia:
        planned*=1.-np.sqrt(np.finfo(float).eps)
    return float(planned)


def step(grid,children,ds,*,mirror=True,cfl=.2,disk=None,exterior=None,feedback=False,subcycles=1,
         observers=None):
    """Split one synchronized interval, without re-running any impact step.

    Input ds is a maximum. Choose the earliest active CFL, chart end,
    or exact incident contact once. Children may then subcycle under
    their own controller to that same endpoint. The caller supplies
    live, synchronized states, with the *uncovered* parent material.
    """
    children=tuple(children)
    if observers is not None and len(observers)!=len(children):
        raise ValueError('need one contact observer per patch')
    if not children or not (np.isfinite(ds) and ds>0. and 0.<cfl<.35
                            and type(subcycles) is int and subcycles>0):
        raise ValueError('expected a positive step and at least one patch')
    if grid.ring.transfer is not None:raise ValueError('already in a split step')
    # The exterior graph reserves dx/16 of sweep per parent half step.
    if exterior is not None:ds=min(ds,grid.dx/8.)
    mo=vol.Mosaic(grid)
    s=grid.s
    for c in children:
        if not all(c.config.get(x) for x in ('mixed','compatible','commuting','bonds')):
            raise ValueError('require the mixed conservative solver')
        mo.attach(c,mirror=mirror)
        k=1. if c.mesh.tangent else c.pair.gamma
        ds=min(ds,planned_ds(c,cfl,subcycles),(c.limit-c.t)/k)
        if c.t<0.:ds=min(ds,-c.t/k)
    interval=None
    def prepare(speed):
        nonlocal ds,interval
        ds=min(ds,cfl*grid.dx/speed)
        mid=s+.5*ds
        if not s<mid<s+ds:raise ValueError('need a resolved step within each live chart')
        if feedback:
            if __package__:from .impact_bridge_feedback import Interval
            else:from impact_bridge_feedback import Interval
            interval=Interval(grid,children,ds,disk=disk,exterior=exterior)
        return mid
    moment={c:Moments(c) for c in children if c.mesh.normal_inertia
            and c.t>=0. and (not c.mesh.tangent or disk is not None)}
    initial={c:_stress(c) for c in moment}
    left=_half(grid,children,s,None,mirror,disk,exterior,prepare=prepare,mo=mo,stresses=initial)
    del mo
    end=s+ds
    goals=[]
    for c in children:
        # Derive the local endpoint from the common clock each time.
        # Repeatedly adding dt independently to two clocks loses phase.
        stop=0. if c.t<0. else c.limit
        if c.mesh.tangent:goal=end
        else:goal=(end-grid.rim.exterior_zero())*c.pair.gamma
        if ds==(stop-c.t)/(1. if c.mesh.tangent else c.pair.gamma):goal=stop
        goals.append(min(goal,stop))
    native=[]
    exchange=None
    try:
        if interval is not None:interval.midpoint(goals)
        for i,(c,goal) in enumerate(zip(children,goals)):
            if c in moment:c.stress_sample=moment[c].sample
            reports=[]
            while c.t<goal:
                t=c.t
                r=c.advance(goal,cfl=cfl)
                if observers is not None and getattr(c,'last_impacts',()):
                    observers[i](c.material,t,r['dt'],*c.last_impacts)
                r['parent_impulse']=_impacts(grid,c,t,r['dt'],mirror,disk,exterior)
                reports.append(r)
            native.append(reports)
    finally:
        for c in moment:c.stress_sample=None
        if interval is not None:exchange=interval.close()
    # Parent is halfway, child positions already at the endpoint.
    # The restriction is evaluated at the child endpoint, with the
    # halfway parent coordinates held fixed by the split flow.
    final={c:_stress(c) for c in moment}
    quadrature=[moment[c].apply(grid,c,initial[c],final[c],mirror,disk,exterior)
                if c in moment else None for c in children]
    del moment,initial
    right=_half(grid,children,end,end,mirror,disk,exterior,stresses=final)
    if interval is not None:exchange=interval.audit()
    for c in children:vol._same(end,vol._clock(grid.rim,c))
    return dict(s=end,ds=ds,left=left,right=right,native=native,exchange=exchange,
                quadrature=quadrature)


class Bundle:
    """One complete, restartable split state, without overwriting older data."""
    def __init__(self,grid,children,*,mirror=True,disk=None,exterior=None,feedback=False,subcycles=1):
        self.grid=grid
        self.children=tuple(children)
        self.mirror=mirror
        self.disk=disk
        self.exterior=exterior
        self.feedback=bool(feedback)
        self.subcycles=subcycles
        if type(subcycles) is not int or subcycles<1:raise ValueError('invalid subcycle ratio')
        if not self.children:raise ValueError('missing a contact state')
        laws={(c.config.get('thermal',False),c.config.get('heat_rate'),c.config.get('heat_length')) for c in self.children}
        if len(laws)!=1:raise ValueError('inconsistent material laws')
        thermal,rate,length=laws.pop()
        if thermal and getattr(grid.ring,'heat',None) is None:
            if grid.steps or any(c.step for c in self.children):
                raise ValueError('missing internal energy on evolved collar')
            grid.ring.heat=np.zeros(grid.state[2].shape[:-1])
        if not thermal and getattr(grid.ring,'heat',None) is not None:
            raise ValueError('cold contacts with thermal collar')
        self._check()

    def _check(self):
        if self.grid.ring.transfer is not None:raise ValueError('unfinished parent exchange')
        if self.exterior is not None:_parent(self.grid,self.disk,self.exterior)
        elif self.disk is not None:central.Joined(self.grid,self.disk)
        mo=vol.Mosaic(self.grid)
        for c in self.children:mo.attach(c,mirror=self.mirror)
        mo.restrict()

    def advance(self,ds,cfl=.2,*,observers=None):
        row=step(self.grid,self.children,ds,mirror=self.mirror,cfl=cfl,disk=self.disk,
                 exterior=self.exterior,feedback=self.feedback,subcycles=self.subcycles,observers=observers)
        if self.exterior is not None:
            if __package__:from . import impact_topology
            else:import impact_topology
            row['topology']=impact_topology.current(self)
        return row

    def save(self,path):
        self._check()
        dst=Path(path)
        dst.mkdir(parents=True,exist_ok=False)
        self.grid.save(dst/'collar.npz')
        if self.disk is not None:self.disk.save(dst/'disk.npz')
        if self.exterior is not None:self.exterior.save(dst/'exterior.npz')
        sectors=[]
        for i,c in enumerate(self.children):
            file=dst/f'child_{i}.npz'
            c.save(file)
            if c.work_audit is not None:c.work_audit.save(file)
            sectors.append(dict(step=c.step,t=c.t,work=c.work_audit is not None,
                                trace=c.trace_monitor))
        # A directory without a completed manifest is not a checkpoint.
        meta=dict(version=2 if self.exterior is not None or self.feedback or self.subcycles!=1 else 1,
                  s=self.grid.s,steps=self.grid.steps,
                  exterior=self.exterior is not None,feedback=self.feedback,subcycles=self.subcycles,
                  children=sectors,mirror=self.mirror,disk=self.disk is not None)
        if self.children[0].config.get('thermal'):
            meta.update(version=3,thermal=True,heat_rate=self.children[0].config['heat_rate'])
            if 'heat_length' in self.children[0].config:meta['heat_length']=self.children[0].config['heat_length']
        with (dst/'manifest.json').open('x',encoding='utf-8') as f:
            json.dump(meta,f,allow_nan=False,indent=2)

    @classmethod
    def load(cls,path,exchange=None,ends=None):
        src=Path(path)
        meta=json.loads((src/'manifest.json').read_text(encoding='utf-8'))
        if meta['version'] not in (1,2,3):raise ValueError('unknown coupled state layout')
        grid=bg.Collar.load(src/'collar.npz',exchange)
        if meta['s']!=grid.s or meta['steps']!=grid.steps:
            raise ValueError('collar and manifest are not from the same step')
        children=[]
        for i,sector in enumerate(meta['children']):
            file=src/f'child_{i}.npz'
            c=impact_solver.Collision.load(file)
            if c.t!=sector['t'] or c.step!=sector['step']:
                raise ValueError('contact and manifest are not from the same step')
            c.trace_monitor=sector['trace']
            if sector['work']:impact_work.Work(c,file)
            if (c.config.get('thermal',False)!=(meta['version']==3) or
                any(c.config.get(k)!=meta.get(k) for k in ('heat_rate','heat_length'))):
                raise ValueError('contact law inconsistent with coupled manifest')
            children.append(c)
        if meta['version']==3 and getattr(grid.ring,'heat',None) is None:
            raise ValueError('missing thermal collar checkpoint')
        disk=central.Disk.load(grid,src/'disk.npz',ends) if meta.get('disk') else None
        exterior=None
        if meta.get('exterior'):
            if __package__:from . import impact_bridge_exterior as outer
            else:import impact_bridge_exterior as outer
            exterior=outer.load(grid,disk,src/'exterior.npz')
        return cls(grid,children,mirror=meta['mirror'],disk=disk,exterior=exterior,
                   feedback=meta.get('feedback',False),subcycles=meta.get('subcycles',1))
