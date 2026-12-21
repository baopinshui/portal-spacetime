"""Material normal-coordinate remapping for a synchronized local collision."""
from dataclasses import asdict,replace
from copy import deepcopy
import math
import numpy as np
if __package__:
    from . import impact_solver as solver, impact_mesh as grid, impact_oblique as oblique, impact_enclosure
    from . import impact_power as power, impact_material as mat
else:
    import impact_solver as solver, impact_mesh as grid, impact_oblique as oblique, impact_enclosure
    import impact_power as power, impact_material as mat


def target(mesh,n,grading=None):
    """Keep the physical material interval and the two fitted surfaces."""
    if type(n)!=int or n<4 or (grading is not None and not 0.<=grading<=1.):
        raise ValueError('invalid number of layers or grading')
    if grading is None:
        if n==mesh.layers:return mesh
        if mesh.normal_widths is not None or mesh.tail_growth:
            w=np.diff(mesh.reach(np.linspace(0.,mesh.layers,n+1)))
            return replace(mesh,layers=n,depth=float(w[0]),normal_widths=tuple(w),
                           normal_prefix=n if mesh.tail_growth else 0,
                           wall_spacing=mesh.wall_pitch if mesh.wall else None)
        # Divide every old cell in logical space. Match the physical map
        # d(i)=h*i*(1+g*(i-1)/2) at all coincident logical coordinates.
        q=mesh.layers/n
        grading=mesh.grading*q/(1.+.5*mesh.grading*(q-1.))
    depth=mesh.reach(mesh.layers)/(n*(1.+.5*grading*(n-1.)))
    return replace(mesh,layers=n,depth=depth,grading=grading,
                   normal_prefix=n if mesh.tail_growth else 0,
                   wall_spacing=mesh.wall_pitch if mesh.wall else None,normal_widths=None)


def _overlap(a,b):
    x=a.reach(np.arange(a.layers+1))
    y=b.reach(np.arange(b.layers+1))
    y[-1]=x[-1]
    cells=np.minimum(y[1:,None],x[None,1:])-np.maximum(y[:-1,None],x[None,:-1])
    return np.maximum(cells,0.)


def _blank(c,mesh):
    cfg=deepcopy(c.config)
    cfg['mesh']=asdict(mesh)
    new=solver.Collision.from_layout(cfg)
    if cfg.get('thermal') and hasattr(c.material,'contact_memory'):
        new.material.contact_memory=deepcopy(c.material.contact_memory)
    for i in range(6):
        if i not in (2,3):new.state[i][:]=c.state[i]
    new.t,new.step=c.t,c.step
    new.trace_monitor=c.trace_monitor
    return new


def _measure(c):
    m=c.material
    u,ut,D,dp=c.state[:4]
    g,dg,xx,xyz=m.metric(c.t,D,u,c.origin)
    P=m.p0+dp
    Q=m.q0+m.gradient(D,np.zeros_like(c.face))
    slip,pi,*thermal=oblique.tail(c.state)
    face,checks=oblique.surface(m,c.t,g,Q,P,c.face,D,slip,pi)
    Q[...,0,:,:]+=mat._outer(face,m.face_r)
    _,det=mat._inverse(Q)
    if not np.all(det*m.orientation>0.):raise ArithmeticError('inverted volume')
    v,a,H,ds,dpi=oblique.matter(m,g,Q,P,pi,checks,*thermal)
    dv=v-m.v0
    if c.mesh.normal_inertia:
        vf=v[...,0,:]+ds
    else:
        f=m.volume_force(a,dg)[0]-m.force0
        f[...,0,:]+=oblique.vector(m,dpi)
        gdot=power.metric_rate(m,c.t,xyz,dg,ut,v,c.origin)
        _,vf,_=power.rate(m,c.t,g,gdot,Q,P,dv,f,face,pi,ds,dpi,checks)
    y=(m.xface+c.t*m.v0[...,0,:]+face).reshape(-1,3)
    speed=c.clock_at(c.t,y,vf.reshape(-1,3),u)[1]
    dot=mat._dot
    H0=dot(m.p0,m.v0)-m.ref.L
    load=m.vol*(H-H0+dot(m.force0,D)-dot(m.v0,dp))
    if c.mesh.normal_inertia:
        f0=-((m.ref.dQ[...,0,:,:]@m.hat[...,0,:,:].swapaxes(-1,-2))*m.vol[...,0,None,None])[...,2]/m.widths[0]
        load[...,0]+=dot(f0,face)
    else:
        load[...,0]+=dot(m.f0*m.sgn[...,0,None],face)*m.vol[...,0]
    force=(dpi*m.vol[...,0,None] if c.mesh.normal_inertia
           else np.array([o['zforce'] for o in checks]))
    return dict(face=face,vf=vf,load=load,force=force,det=det*m.orientation,xyz=xyz,xx=xx,dg=a.dg,
        speed=speed,g=g,Q=Q,checks=checks,dv=dv,energy=load.sum(axis=(2,3,4)),
        P=(dp*m.vol[...,None]).sum(axis=-2),H=H)

def split(mesh,first=None,last=None,factor=2):
    """Subdivide [first,last) along each normal without shifting either wall."""
    if first is None:first=guard(mesh)
    if last is None:last=mesh.layers
    if not (all(type(i)==int for i in (first,last,factor)) and
            0<=first<last<=mesh.layers and factor>=2):
        raise ValueError('empty or invalid normal split')
    w=mesh.widths
    y=np.r_[w[:first],np.repeat(w[first:last]/factor,factor),w[last:]]
    return replace(mesh,layers=len(y),depth=float(y[0]),normal_widths=tuple(y),
                   normal_prefix=len(y) if mesh.tail_growth else 0,
                   wall_spacing=mesh.wall_pitch if mesh.wall else None)


def guard(mesh):
    # For an algebraic trace, the instantaneous velocity differentiates
    # the first acceleration. D_n.T uses rows up to the stencil radius,
    # each of those uses another radius. Keep the same two radii on
    # massive surfaces to protect the adjacent accelerated material.
    r={'sbp':2,'sbp4':2,'midpoint':1,'biased':1,'endpoint':1}[mesh.normal_scheme]
    return 1+2*r


def _displacement(m,n,T,fixed):
    """Least-squares transfer of dD/ds in physical material depths s.

    Use the same discrete change of coordinates as Volume.gradient.
    At a spacing transition, Dn@s differs from the cell thickness.
    The constant and linear normal profiles must transfer exactly.
    """
    x,y=m.Dn@m.nodes,n.Dn@n.nodes
    if min(x.min(),y.min())<=0.:
        raise ValueError('nonmonotone discrete depth coordinate')
    A=(T/x[None,:]*y[:,None])@m.Dn
    A[:,:fixed]-=n.Dn[:,:fixed]
    a=(n.nodes[-1]-m.nodes[-1])/(m.nodes[-1]-m.nodes[-2])
    A[:,-1]-=(1.+a)*n.Dn[:,-1]
    A[:,-2]+=a*n.Dn[:,-1]
    weight=(n.widths**.5/y)[:,None]
    B,_,rank,_=np.linalg.lstsq(n.Dn[:,fixed:-1]*weight,A*weight,rcond=None)
    if rank!=len(B):raise ArithmeticError('underdetermined displacement transfer')
    return B,a


def _pinned(old,new,base):
    m,n=old.material,new.material
    X,Y=m.mesh,n.mesh
    C=_overlap(X,Y)
    fixed=0
    for a,b in zip(X.widths,Y.widths):
        if a!=b:break
        fixed+=1
    if fixed<guard(X) and not X.normal_inertia:
        raise ValueError('changing thickness at a loaded algebraic trace requires a new stationary solve')
    if fixed<guard(X) and old.config.get('thermal'):
        raise ValueError('loaded thermal quadratures require an unchanged surface stencil')
    T=C/Y.widths[:,None]
    den=grid.along(T.T,n.w*n.vol,-1)
    D,dp=old.state[2:4]
    d,p=new.state[2:4]
    p[:]=grid.along(T,dp*(m.vol/den)[...,None],4)*n.w[...,None]
    p[...,:fixed,:]=dp[...,:fixed,:]
    B,a=_displacement(m,n,T,fixed)
    d[...,:fixed,:]=D[...,:fixed,:]
    F=base['face'][...,None,:]
    shifted=fixed<1+(guard(X)-1)//2
    d[...,fixed:-1,:]=(grid.along(B,D-F,4)+F if shifted else grid.along(B,D,4))
    d[...,-1,:]=D[...,-1,:]+a*(D[...,-1,:]-D[...,-2,:])
    slip,pi,*thermal=oblique.tail(new.state)
    old_slip,old_pi,*old_thermal=oblique.tail(old.state)
    slip[:]=old_slip
    pi[:]=old_pi
    if thermal:
        # The same positive column-normalized overlap used for dp keeps
        # a comoving heat increment paired with its momentum. Each phase
        # and each stream retains its own reference-volume integral.
        heat,face_heat=thermal
        before,old_face_heat=old_thermal
        face_heat[:]=old_face_heat
        heat[:]=grid.along(T,before*(m.vol/den),-1)*n.w
        heat[...,:fixed]=before[...,:fixed]
    new.face[:]=old.face
    if shifted:
        # The physical surface is a Hamiltonian node in this case.
        # Invert p_A on the new metric, preserving the original velocity.
        face=base['face']
        slip[:]=face-d[...,0,:]
        g=n.metric(new.t,d,new.state[0],new.origin)[0][...,0,:,:]
        Q=(n.q0+n.gradient(d,face))[...,0,:,:]
        P=mat.evaluate(g,Q,base['vf']+n.vround[...,0,:],n.w[...,0],
                       n.c[...,0,:],n.sgn[...,0]).p
        pi[:]=((P-n.p0[...,0,:])-p[...,0,:])/3.
        new.face[:]=face
    return fixed


def _energy(c,base,a,fixed):
    m=c.material
    u,ut,D,dp=c.state[:4]
    z=np.s_[...,fixed:,:]
    w=m.w[...,fixed:]
    vol=m.vol[...,fixed:]
    p0=m.p0[z]
    v0=m.v0[z]
    roundoff=m.vround[z]
    v=a['dv'][z]
    args=(a['g'][...,fixed:,:,:],a['Q'][...,fixed:,:,:])
    params=(w,m.c[z],m.sgn)
    heat=c.state[8][...,fixed:] if c.config.get('thermal') else None
    # Retain each column momentum. The direction changes only the
    # velocity spread. The sign of the mass term is essential.
    active=(dp[z]!=0.).any(axis=-1)
    weights=vol*w*active
    mean=(weights[...,None]*v).sum(axis=-2)
    den=weights.sum(axis=-1,keepdims=True)
    mean/=np.where(den>0.,den,1.)
    direction=(m.sgn*w*active)[...,None]*(v-mean[...,None,:])
    H=a['H'][...,fixed:]
    target=base['energy']-a['energy']
    scale=abs(base['load']).sum(axis=(2,3,4))
    lam=np.zeros_like(target)
    diff=target
    dv=v
    for it in range(8):
        need=abs(diff)>8.e-12*scale
        if not need.any():return it,float(abs(dv-v).max())
        slope=(vol*mat._dot(dv,direction)).sum(axis=(2,3,4))
        if np.any(need & (slope*m.sgn[...,0,0,0]<=0.)):
            raise ArithmeticError(f'no energy gradient at {it}: {abs(diff).max()}')
        lam[need]+=diff[need]/slope[need]
        amp=lam[...,None,None,None,None]*direction
        p=p0+dp[z]+amp
        vel=mat.velocity(*args,p,*params,heat=heat)-roundoff
        dv=vel-v0
        L=mat.evaluate(*args,vel,*params,heat=heat).L
        delta=mat._dot(p,vel)-L-H-mat._dot(amp,v0)
        diff=target-(vol*delta).sum(axis=(2,3,4))
        if (abs(diff)<=8.e-12*scale).all():
            dp[z]+=amp
            return it+1,float(abs(dv-v).max())
    raise ArithmeticError(f'missed energy {abs(diff).max()}')


def _ratio(x,y):
    a,b=np.linalg.norm(x),np.linalg.norm(y)
    return float(a/b) if b else (0. if a==0. else None)


def _check_live(c,r):
    if not r['speed']<1.:raise ArithmeticError('non-timelike instantaneous contact')
    m=c.material
    F=r['face']
    if c.mesh.normal_inertia:
        if __package__:from . import impact_elastic_trace as elastic
        else:import impact_elastic_trace as elastic
        gap=min(elastic.gap(m,y) for y in (m.xface+c.t*m.v0[...,0,:]+F))
    elif c.mesh.wall:gap=solver.impact_oblique_gap(m,c.t,F)
    elif c.mesh.tangent:
        gap=float(oblique.trace.wall_gap(m,c.t,c.state[2],F).min())
    else:
        points=m.xface+c.t*m.v0[...,0,:]+F
        gap=min(float(solver.impact_contact.overlay(x.reshape(-1,3),m.top)[3].min(initial=0.))
                for x in points)
    if gap< -1.e-8*c.mesh.depth:raise ArithmeticError('surface penetration')
    return gap


def _journal(c,new):
    if c.work_audit is None:return
    if __package__:from .impact_work import Work
    else:from impact_work import Work
    Work(new,history=c.work_audit)


def rezone(c,mesh,*,velocity_tol=.01,density_tol=.01,max_bytes=None):
    """Propose a resolution change at fixed clock and fixed Eulerian lattice.

    Return (collision, report). Inapplicable proposals retain the original
    object. A nonphysical old solution raises. No RK substep is repeated.
    """
    if not c.config.get('mixed') or not c.config.get('compatible'):
        raise ValueError('need mixed surface and compatible field history')
    if (not math.isfinite(velocity_tol) or velocity_tol<0. or
            not math.isfinite(density_tol) or density_tol<0.):
        raise ValueError('finite transfer error budgets required')
    m=c.mesh
    locked=lambda x:replace(x,layers=4,depth=1.,grading=0.,normal_widths=None,
                           normal_prefix=4 if x.tail_growth else 0,
                           wall_spacing=x.wall_pitch if x.wall else None)
    if (locked(mesh)!=locked(m) or not math.isclose(mesh.reach(mesh.layers),m.reach(m.layers),
                                                    rel_tol=2.e-14,abs_tol=0.)):
        raise ValueError('same chart, transverse labels, wall pitch and depth interval required')
    report=dict(t=c.t,step=c.step,before=m.widths.tolist(),after=mesh.widths.tolist(),
                accepted=False,velocity_tol=velocity_tol,density_tol=density_tol)
    if np.array_equal(mesh.widths,m.widths):
        report['reason']='unchanged'
        return c,report
    if __package__:from . import impact_expand
    else:import impact_expand
    available=impact_expand._available() if max_bytes is None else None
    budget=max_bytes if max_bytes is not None else (
        int(.75*available) if available is not None else None)
    if budget is not None:
        try:
            memory=impact_expand._memory(mesh,c.xyz.shape[:3],budget,None)
            report['host_bytes']=memory['host_bytes']
        except MemoryError as e:
            report['reason']=str(e)
            return c,report
    cold=c.t<=0. and not any(x.any() for x in (*c.state,c.face))
    if not cold:
        old=_measure(c)
        _check_live(c,old)
    try:
        new=_blank(c,mesh)
        if not np.array_equal(c.xyz,new.xyz) or not np.array_equal(c.material.xface,new.material.xface):
            raise ValueError('reference geometry moved')
        if cold:
            if any(x.any() for x in (*new.state,new.face)):raise AssertionError('cold remap')
            report['cold']=True
        else:
            fixed=_pinned(c,new,old)
            mid=_measure(new)
            report.update(fixed_layers=fixed,energy_before=_ratio(mid['energy']-old['energy'],old['energy']))
            first=1 if mesh.normal_inertia else (3 if mesh.normal_scheme in ('sbp','sbp4') else 2)
            if c.config.get('thermal'):first=fixed
            count,vfix=_energy(new,old,mid,first)
            post=_measure(new) if count else mid
            report.update(energy_steps=count,velocity_correction=vfix)
            _diagnostics(c,new,old,post,report)
        cert=impact_enclosure.certificate(new,c.t)
        if not cert['valid']:raise ValueError(', '.join(cert['reasons']))
        _journal(c,new)
    except (ValueError,ArithmeticError,np.linalg.LinAlgError) as e:
        report['reason']=str(e)
        return c,report
    report.update(reason='cold' if cold else 'matched',accepted=True)
    return new,report


def _diagnostics(c,n,a,b,r):
    peak=solver.peak
    den=abs(a['load']).sum(axis=(2,3,4))
    err=abs(b['energy']-a['energy'])
    # Compare velocities at common material control volumes. A new point
    # generally has no coincident old point. Weight as in the p transfer.
    T=_overlap(c.mesh,n.mesh).T/n.mesh.widths[None,:]
    m=n.material
    w=m.vol*m.w
    recovered=grid.along(T,w[...,None]*b['dv'],4)/grid.along(T,w,-1)[...,None]
    def density(x,y):return x.density(y['xyz'],y['xx'],y['dg'])[...,0,:]
    dens=density(c,a)
    diff=density(n,b)-dens
    local=peak(grid.along(T.T,a['dv'],4)-b['dv'])
    r.update(face_shift=peak(a['face']-b['face']),face_velocity_change=peak(a['vf']-b['vf']),
             phase_force_change=peak(b['force']-a['force']),gap=_check_live(n,b),
             old_face_speed=a['speed'],new_face_speed=b['speed'],
             velocity_change=peak(recovered-a['dv']),local_velocity_change=local,
             density_change=_ratio(diff,dens),density_peak_change=_ratio(peak(diff),peak(dens)),
             column_momentum_error=peak(b['P']-a['P']),min_orientation=float(b['det'].min()),
             max_relative_energy_error=peak(err/np.where(den>0.,den,1.)))
    if (r['face_shift']>1.e-12 or r['face_velocity_change']>1.e-10 or
            r['phase_force_change']>2.e-11*peak(a['force'])+1.e-18):
        raise ArithmeticError('contact discontinuity')
    scale=peak((c.material.vol[...,None]*abs(c.state[3])).sum(axis=-2))
    if r['column_momentum_error']>3.e-13*scale:raise ArithmeticError('column momentum')
    if c.config.get('thermal'):
        if __package__:from .impact_expand import heat_columns
        else:from impact_expand import heat_columns
        old,new=heat_columns(c),heat_columns(n)
        r['column_heat_error']=peak(new-old)
        if not (np.allclose(new,old,rtol=3.e-13,atol=0.) and
                np.array_equal(n.state[9],c.state[9]) and np.array_equal(n.state[8][...,0],c.state[8][...,0])
                and np.all(n.state[8]>=0.)):
            raise ArithmeticError('column heat')
    if np.any(err>2.e-11*den):raise ArithmeticError('energy')
    if max(r['velocity_correction'],r['velocity_change'],local)>r['velocity_tol']:
        raise ArithmeticError('velocity transfer budget')
    if any(v is None or v>r['density_tol'] for v in (r['density_change'],r['density_peak_change'])):
        raise ArithmeticError('material density transfer budget')


def refine(c,factor=2,first=None,last=None,**kwargs):
    """By default refine in front of the wave and outside the contact stencil."""
    if first is None:
        if c.t<=0. and not any(x.any() for x in (*c.state,c.face)):first=0
        else:
            cert=impact_enclosure.certificate(c,c.t)
            if not cert['valid']:raise ValueError(', '.join(cert['reasons']))
            deep=cert.get('material_reach',(0.,0.,0.))[2]
            first=max(guard(c.mesh),math.ceil(c.mesh.index(deep)))
            if first>=(c.mesh.layers if last is None else last):
                return c,dict(t=c.t,step=c.step,accepted=False,reason='no layers beyond the wave and contact stencil')
    return rezone(c,split(c.mesh,first,last,factor),**kwargs)
