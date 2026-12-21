"""Two ballistic half steps with a midpoint elastic and gravitational force.

The finite surface mass belongs to the first material cell. A hard normal
impulse already applied to P and pi is supplied to the field through its
space-time integrated stress only. No projection of a completed metric.
"""
import numpy as np
from numba import njit,prange
if __package__:
    from . import impact_projection as proj,impact_heat_wave as heat
    from . import impact_elastic_trace as contact,impact_geometry as geom,impact_material as mat
else:
    import impact_projection as proj,impact_heat_wave as heat
    import impact_elastic_trace as contact,impact_geometry as geom,impact_material as mat


def _part(y):
    return (y[2],y[3],*y[6:])


def inner_clock(c,t,X,centroid,v,ds,u):
    """Check the second quadrature stream at its own physical position.

    The endpoint belongs to one quarter of the first reference volume.
    The other three quarters carry the balance of the first moment.
    """
    center=centroid.reshape(-1,3)
    inner=center+(center-X.reshape(-1,3))/3.
    return c.clock_at(t,inner,(v-ds/3.).reshape(-1,3),u)


def response(c,J):
    """Linear contribution of an additional spatial stress to the predictor.

    J = delta(sqrt(-g) T^ij). Compute only on the touched lattice sites.
    This is the algebraic difference of the GH and conservation kernels
    at identical g,g_t,M,I. Boundary rates vanish for the original fields.
    """
    da=np.zeros_like(c.state[0])
    dm=np.zeros_like(c.state[4])
    I=np.diagonal(J,axis1=-2,axis2=-1)
    if not J.any():return da,dm,I
    G,gt=c.metric()
    r=.5/c.mesh.dx
    for i in range(3):
        z=np.moveaxis(J[...,i,:],i,0)
        np.moveaxis(dm[...,1:],i,0)[1:-1]-=r*(z[2:]-z[:-2])
    for i in range(3):np.moveaxis(dm,i,0)[[0,-1]]=0.
    ijk=np.argwhere(np.any(J[1:-1,1:-1,1:-1],axis=(-1,-2)))+1
    if not len(ijk):return da,dm,I
    ix=tuple(ijk.T)
    g=G[ix]
    inv=np.linalg.inv(g)
    a=J[ix]
    tensor=g[:,:,1:]@a@g[:,1:,:]
    tr=np.einsum('nij,nij->n',g[:,1:,1:],a)
    da[ix]=(tr[:,None,None]*g-2.*tensor)/(inv[:,0,0]*np.sqrt(-np.linalg.det(g)))[:,None,None]
    dg=np.empty((len(g),4,4,4))
    dg[:,0]=gt[ix]
    ref=c.reference_derivatives
    x=G if ref is None else c.state[0]
    for i,di in enumerate(np.eye(3,dtype=int)):
        dg[:,1+i]=r*(x[tuple((ijk+di).T)]-x[tuple((ijk-di).T)])
        if ref is not None:
            for b in ref:dg[:,i+1]+=b[ix][:,i]
    force=np.einsum('nij,nibj->nb',a,dg[:,1:,:,1:])-.5*np.einsum('nij,nbij->nb',a,dg[:,:,1:,1:])
    dm[ix]-=np.einsum('nab,nb->na',inv,force)
    return da,dm,I


def _speed(c,t,dt,events,u_end):
    """Measure both one-sided velocities at each vertex of an impact."""
    peak=0.
    for b,half in enumerate(events):
        for row in half:
            e=row['events']
            if not len(e):continue
            x=e[:,13:25].reshape(-1,3)
            r=np.repeat(e[:,12]+b*.5*dt,4)
            take=None
            if 'contact_counts' in row and row['contact_counts'][2]:
                # Different impulses during the same local solve share
                # one metric sample. Check *all* one-sided velocities.
                _,first,take=np.unique(np.column_stack((r,e[:,:4].ravel())),axis=0,
                                       return_inverse=True,return_index=True)
                x,r=x[first],r[first]
            A=geom.covariant(c.pair,t+r,x,-1)
            B=geom.covariant(c.pair,t+r,x,1)
            def at(U):return c.material.gather(U,x,c.mesh.dx,c.origin)[0]
            g=A+(B-geom.ETA)+at(c.state[0])+(r/dt)[:,None,None]*at(u_end-c.state[0])
            if take is not None:g=g[take.ravel()]
            gamma,_,beta,a2,_=mat._metric(g)
            for key in ('event_in','event_out'):
                v=row[key].reshape(-1,3)+beta
                ratio=mat._dot(v,mat._mv(gamma,v))/a2
                if not (ratio<1.).all():raise ArithmeticError('non-timelike surface impact')
                peak=max(peak,float(np.sqrt(ratio.max())))
    return peak


@njit(parallel=True)
def _paths(buf,x,y,F,origin,h):
    for b in prange(len(buf)):
        for i in range(b*len(x)//len(buf),(b+1)*len(x)//len(buf)):
            proj.compact_path(buf[b],x[i],y[i],F[i],1.,origin,h)


def wave_stress(c,dt,bonds):
    """Integrate the signed impulse received at x from y over the same
    spatial basis as the elastic stress. Include the endpoint virial.
    """
    if not bonds:return None
    x,y,J=(np.concatenate(values) for values in zip(*bonds))
    h=c.mesh.dx
    F=-J/(dt*h**3*c.pair.h**2)
    buf=np.zeros((8,3,3)+c.xyz.shape[:3]).transpose(0,3,4,5,1,2)
    _paths(buf,x,y,F,c.origin,h)
    raw=proj.finish_bonds(buf)
    point=np.zeros((len(x),4,4))
    point[:,1:,1:]=mat._outer(F,y-x)
    grid=np.zeros_like(c.state[0])
    c.scatter(grid,x,h,c.origin,point)
    raw+=grid[...,1:,1:]
    return .5*(raw+raw.swapaxes(-1,-2))


class Flight:
    def __init__(self,c,dt,initial):
        self.c=c
        self.dt=dt
        self.y=_part(c.state)
        self.mid,self.left=contact.first(c.material,c.t,self.y,dt,_part(initial),c.flight_aux)
        self.half=c.t+.5*dt
        u,ut,_,_,M,I=c.state[:6]
        h=dt*.5
        dv=dm=di=0.
        if any(len(row['events']) for row in self.left):
            raw=contact.impulse_flux(c,c.t,self.y,h,self.left)
            dv,dm,di=response(c,.5*(raw+raw.swapaxes(-2,-1)))
        v=ut+h*(initial[1]+dv)
        self.u_end=u+dt*v
        self.state=(u+h*ut,v,*self.mid[:2],M+h*(initial[4]+dm),I+h*(initial[5]+di),*self.mid[2:])

    def finish(self,K,aux):
        c=self.c
        self.end,self.right=contact.second(c.material,c.t,self.y,self.dt,self.mid,K,aux,
                                           c.origin,self.u_end,self.left)
        self.speed=_speed(c,c.t,self.dt,(self.left,self.right),self.u_end)
        raw=contact.impulse_flux(c,c.t,self.y,self.dt,self.left,self.right)
        self.stress=.5*(raw+raw.swapaxes(-2,-1))
        self.thermal={}
        self.wave_work=[]
        self.wave_stress=None
        if c.config.get('thermal'):
            m=c.material
            gain=np.zeros(2)
            for half in (self.left,self.right):
                for j,k in enumerate(half):
                    gain[j]+=contact.BETA*(k['heat_gain']*m.vol[...,0]).sum()
            bonds=[]
            def work(x,dH):self.wave_work.append((x,dH/c.pair.h**2))
            def flux(x,y,J):bonds.append((x,y,J))
            self.end,report=heat.wave(m,c.t+self.dt,self.end,c.origin,self.u_end,self.dt,
                      c.config['heat_rate'],length=c.config.get('heat_length'),flux=flux,work=work if c.work_audit is not None else None)
            self.wave_stress=wave_stress(c,self.dt,bonds)
            if self.wave_stress is not None:self.stress+=self.wave_stress
            counts=np.stack([a['contact_counts']+b['contact_counts'] for a,b in zip(self.left,self.right)])
            self.thermal=dict(contact_counts=counts.tolist(),impact_heat=(gain/c.pair.h**2).tolist(),
                              wave_heat=(np.asarray(report['heat_added'])/c.pair.h**2).tolist(),
                              stored_heat=(contact.stored(m,self.end)/c.pair.h**2).tolist(),
                              wave_stress_peak=(float(np.max(abs(self.wave_stress)))
                                                if self.wave_stress is not None else 0.),wave=report)


def advance(c,until,dt,initial,r):
    y,t=c.state,c.t
    flight=Flight(c,dt,initial)
    k,face,q=c.rhs(flight.half,flight.state,c.face,flight=flight)
    checks=flight.left+flight.right
    final=(flight.u_end,y[1]+dt*k[1],*flight.end[:2],y[4]+dt*k[4],y[5]+dt*k[5],*flight.end[2:])
    endpoint=final[2][...,0,:]+final[6]
    actual=max(flight.speed,r['instant_face_speed'],q['instant_face_speed'])
    total=[a['impulse']+b['impulse'] for a,b in zip(flight.left,flight.right)]
    events=[len(a['events'])+len(b['events']) for a,b in zip(flight.left,flight.right)]
    own=[int(a['same_side'].sum()+b['same_side'].sum()) for a,b in zip(flight.left,flight.right)]
    error=max(row['error'] for row in checks)
    if c.work_audit is not None:c.work_audit.integrate(t,dt)
    c.state=final
    c.face=endpoint
    c.stage_faces=(face,)
    c.last_impacts=(flight.left,flight.right)
    c.last_wave=flight.wave_stress
    c.last_stress=flight.stress
    c.flow=c.flight_aux=None
    c.step+=1
    c.t=until if dt==until-t else t+dt
    return dict(dt=dt,cfl=dt*max(max(d['matter_rate'],d['speed_max']/c.mesh.dx) for d in (r,q)),
                instant_face_speed=actual,gap=min(d['gap'] for d in checks),
                impact_events=events,self_impacts=own,impact_energy_defect=error,
                inner_speed=max(q['inner_speed'],r['inner_speed']),
                contact_iterations=0,iteration=0.,relative_contact_force=0.,impulse=total,**flight.thermal)
