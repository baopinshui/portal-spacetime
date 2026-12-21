"""Absolute-coordinate material for the shared stationary atlas.

Only the material triads, derivatives, reference volumes and equilibrium
loads are taken from the original Volume. Neither cold spacetime charts nor
a prescribed translation are evaluated after the handoff. Each call to
sample(t,x) takes (N,3) positions and returns g and its coordinate jets,
with derivative first. A spatial jet suffices for the dynamics. Supplying
all four derivatives also enables the metric work audit.

P and pi, all reported extensive quantities and work callbacks are in
reference-volume units, including the phase sign, before division by h².
Stage.stress is ready for deposition into the metric and already contains
2*dV/h². Only the Eulerian cell volume remains to divide out.
"""
from dataclasses import dataclass
from typing import NamedTuple
from types import SimpleNamespace
import math
import numpy as np

if __package__:
    from . import impact_material as mat,impact_elastic_trace as elastic
else:
    import impact_material as mat,impact_elastic_trace as elastic


class State(NamedTuple):
    X:np.ndarray
    P:np.ndarray
    A:np.ndarray
    pi:np.ndarray
    heat:np.ndarray
    face_heat:np.ndarray


@dataclass
class Stage:
    g:np.ndarray
    Q:np.ndarray
    velocity:np.ndarray
    face_velocity:np.ndarray
    force:np.ndarray
    relative_force:np.ndarray
    H:np.ndarray
    action:mat.State
    rate:float
    report:dict
    _weight:np.ndarray

    @property
    def stress(self):
        return self._weight[...,None,None]*self.action.dg


def old_balance(ref,Q,g,dg):
    """Cold spatial load after allowing for the old clock's momentum rate.

    On the opposite disk the old spatial labels are at rest while the
    native clock tau(s,x) changes slope. With a=tau_s and r=grad(tau),
    L=a L_native and p=p_native+(L_native I-dQ_native Q^T) r at v=0.
    Retain r_s=grad(a), where a=sqrt(-g00), in the equilibrium balance.
    Only the cold anchor uses this formula, never live metric samples.
    """
    spatial=dg[...,-3:,:,:]
    slope=.5*spatial[...,0,0]/g[...,0,0,None]
    rate=ref.L[...,None]*slope-mat._mv(ref.dQ@Q.swapaxes(-1,-2),slope)
    return np.einsum('...ij,...kij->...k',ref.dg,spatial)-rate


def from_collision(c):
    """Initial-slice identity in space. The time shift changes v, not P.

    Copy every dynamical quantity. A caller continuing contact must carry
    c.material.contact_memory into the first call to advance as well.
    """
    if not c.mesh.normal_inertia or len(c.state)!=10:
        raise ValueError('need the two-stream thermal collision state')
    m=c.material
    D,dP=c.state[2:4]
    slip,pi,heat,face_heat=c.state[6:]
    X=m.x+c.t*m.v0+D
    A=m.xface+c.t*m.v0[...,0,:]+(D[...,0,:]+slip)
    return State(X,m.p0+dP,A,pi.copy(),heat.copy(),face_heat.copy())


def _gradient(m,X,A):
    # Subtract one common translation per side and phase before applying
    # Dn. This avoids differentiating a growing absolute coordinate.
    d=X-m.x
    shift=d[:,:,:1,:1,:1].copy()
    d-=shift
    Q=m.q0+m.gradient(d,A-m.xface-shift[...,0,:])
    jac=mat._inverse(Q)[1]*m.orientation
    if not (jac>0.).all():raise ArithmeticError('folded stationary material')
    return Q


def _sample(sample,t,x):
    G,J=sample(t,x)
    J=np.asarray(J,dtype=float)
    if J.shape[-3:] not in ((3,4,4),(4,4,4)):
        raise ValueError('expected spatial or spacetime metric derivatives')
    return np.broadcast_to(G,(len(x),4,4)),np.broadcast_to(J,(len(x),)+J.shape[-3:])


def _values(sample,t,x,*,keep=False):
    a=np.empty(x.shape[:-1]+(4,4))
    out=a.reshape(-1,4,4)
    X=x.reshape(-1,3)
    values=getattr(sample,'values',None)
    for k in range(0,len(X),8192):
        r=slice(k,k+8192)
        out[r]=_sample(sample,t,X[r])[0] if values is None else values(t,X[r],keep,k==0)
    return a


def _kinematics(m,g,Q,state):
    # Use the established A/B Legendre transform without the roundoff
    # velocity of the former incident chart.
    B=SimpleNamespace(w=m.w,c=m.c,sgn=m.sgn,vround=np.zeros((1,3)))
    return elastic.constitutive(B,g,Q,state[1],state[3],*state[4:])


def _reference_face(m):
    return -((m.ref.dQ[...,0,:,:]@m.hat[...,0,:,:].swapaxes(-1,-2))*
             m.vol[...,0,None,None])[...,2]/m.widths[0]


def _phase(x):
    return np.sum(x,axis=(1,2,3,4))


def _action(m,state,Q,sample,t):
    """Pair material action and first metric jet in bounded column tiles."""
    X,P,A,pi,heat,face_heat=state
    K=m.mesh.layers
    g=np.empty(X.shape[:-1]+(4,4))
    velocity=np.empty_like(X)
    jump=np.empty_like(A)
    body=np.empty_like(X)
    H=np.empty_like(heat)
    action=mat.State(np.empty_like(heat),np.empty_like(P),np.empty_like(Q),np.empty_like(g))
    def bulk(x):
        return x.reshape((2,-1,K)+x.shape[5:])
    def face(x):
        return x.reshape((2,-1)+x.shape[4:])
    w=m.w.reshape(-1,K)
    c=m.c.reshape(-1,K,3)
    vol=m.vol.reshape(-1,K)
    width=max(1,8192//K)
    available=None
    power=np.zeros(2)
    for j in range(2):
        for i in range(0,len(w),width):
            r=slice(i,i+width)
            R=(j,r)
            x=bulk(X)[R]
            G,J=_sample(sample,t,x.reshape(-1,3))
            G=G.reshape(x.shape[:-1]+(4,4))
            J=J.reshape(x.shape[:-1]+J.shape[-3:])
            B=SimpleNamespace(w=w[r],c=c[r],sgn=m.sgn[j].reshape(1,1),vround=np.zeros((1,3)))
            v,a,y,u=elastic.constitutive(B,G,bulk(Q)[R],bulk(P)[R],face(pi)[R],
                                          bulk(heat)[R],face(face_heat)[R])
            bulk(g)[R]=G
            bulk(velocity)[R]=v
            face(jump)[R]=u
            for dst,src in zip(action,a):bulk(dst)[R]=src
            bulk(H)[R]=y
            bulk(body)[R]=np.einsum('...ij,...kij->...k',a.dg,J[...,-3:,:,:])
            full=J.shape[-3]==4
            if available is not None and full!=available:raise ValueError('inconsistent metric jet rank')
            available=full
            if full:
                power[j]-=(vol[r]*np.einsum('...ij,...ij->...',a.dg,J[...,0,:,:])).sum()
    if not np.isfinite(body).all() or not np.isfinite(H).all():
        raise ArithmeticError('nonfinite stationary material action')
    return g,velocity,jump,action,H,body,power if available else None


def _rates(m,state,sample,t,g,Q,v,jump):
    """CFL and proper clocks also at the two actual surface streams."""
    rate,clock,speed,jac=mat.mesh_rates(m,g,Q,v)
    C=state[0][...,0,:]
    A=state[2]
    B=C+(C-A)/3.
    V=v[...,0,:]
    thin=SimpleNamespace(hat=m.hat[...,0,:,:],orientation=m.orientation[...,0],
                         widths=m.widths[:1],mesh=m.mesh)
    for x,u in ((A,V+.75*jump),(B,V-.25*jump)):
        G=_values(sample,t,x)
        r,c,s,_=mat.mesh_rates(thin,G,Q[...,0,:,:],u)
        rate,clock,speed=max(rate,r),min(clock,c),max(speed,s)
    return rate,clock,speed,jac


def _energy(m,state,H,rate_scale,f0):
    # Time-independent virtual work of the finite-section preload.
    x=mat._dot(m.force0,state[0]-m.x)
    a=mat._dot(f0,state[2]-m.xface)
    return _phase(m.vol*(H+rate_scale*x))+rate_scale*a.sum(axis=(1,2,3))


def evaluate(m,state,sample,t,*,rate_scale=1.,parent_force=None):
    """Return canonical rates on one slice without a contact impulse.

    rate_scale = dt_old/ds at the identity handoff (1 central, gamma
    external). The original artificial-section prestress is a static
    load per unit new time. All metric-gradient terms, including those
    from a spatially varying shift, come only from the supplied jet.
    parent_force is a signed canonical load per unit reference volume.
    """
    if not (m.mesh.normal_inertia and 0.<rate_scale<math.inf and math.isfinite(t)):
        raise ValueError('expected a dynamic surface and finite positive clock scale')
    X,P,A,pi,heat,face_heat=state
    Q=_gradient(m,X,A)
    g,v,jump,a,H,body,power=_action(m,state,Q,sample,t)
    rate,clock,speed,jac=_rates(m,state,sample,t,g,Q,v,jump)
    force,surface=m._force(a,body)
    f0=_reference_face(m)
    force-=rate_scale*m.force0
    relative=(surface-rate_scale*f0)/m.vol[...,0,None]
    force[...,0,:]+=relative
    if parent_force is not None:force+=parent_force
    if not np.isfinite(force).all():raise ArithmeticError('nonfinite stationary force')
    report=dict(t=float(t),rate=rate,min_clock=clock,min_det=jac,max_speed=speed,
                energy=_energy(m,state,H,rate_scale,f0).tolist(),
                metric_power=None if power is None else power.tolist(),
                heat=elastic.stored(m,state).tolist())
    return Stage(g,Q,v,v[...,0,:]+.75*jump,force,relative,H,a,rate,report,
                 2.*m.vol/m.pair.h**2)


def kick(m,state,sample,t,impulse,*,rate_scale=1.,work=None):
    """Apply a parent impulse per reference volume, holding X,A and pi fixed.

    The same impulse density reaches both streams so their relative
    momentum is unchanged. The ledger is a Hamiltonian difference at
    fixed metric, not an approximate pre-kick velocity times impulse.
    """
    state=State(*state)
    if not (math.isfinite(t) and 0.<rate_scale<math.inf):raise ValueError('invalid clock')
    impulse=np.broadcast_to(impulse,state.P.shape)
    if not np.isfinite(impulse).all():raise ValueError('invalid parent impulse')
    Q=_gradient(m,state.X,state.A)
    g=_values(sample,t,state.X)
    before=_kinematics(m,g,Q,state)[2]
    new=state._replace(P=state.P+impulse)
    v,_,after,jump=_kinematics(m,g,Q,new)
    r,clock,speed,jac=_rates(m,new,sample,t,g,Q,v,jump)
    delta=m.vol*(after-before)
    if work is not None:
        ids=delta!=0.
        if np.any(ids):work(state.X[ids],delta[ids])
    return new,dict(work=float(delta.sum()),phase_work=_phase(delta).tolist(),
                    impulse=(m.vol[...,None]*impulse).sum(axis=(1,2,3,4)).tolist(),
                    rate=r,min_clock=clock,min_det=jac,max_speed=speed)


def _free_velocity(m,g,Q,state):
    """Two-stream Legendre inverse only, for the end drift predictor."""
    _,P,_,pi,heat,face_heat=state
    V=mat.velocity(g,Q,P,m.w,m.c,m.sgn,heat=heat)
    G,q0=g[...,0,:,:],Q[...,0,:,:]
    params=m.w[...,0],m.c[...,0,:],m.sgn[...,0]
    a=mat.velocity(G,q0,P[...,0,:]+3.*pi,*params,heat=face_heat)
    b=mat.velocity(G,q0,P[...,0,:]-pi,*params,heat=heat[...,0])
    V[...,0,:]=b+.25*(a-b)
    return V


def wave_reference(frame,chart,t,state,g,Q):
    """Coordinate part of the velocity on the frozen reference atlas.

    Bind frame and chart with functools.partial. Evaluate the drift at
    the current centroids, so translation or turning through the original
    chart does not leave a label-dependent velocity in the short-wave
    detector. Constant boosts and affine rigid motions already lie in
    its null space. Both first-layer streams share a metric at X.
    """
    x=state[0].reshape(-1,3)
    out=np.empty_like(x)
    for k in range(0,len(x),8192):
        r=slice(k,k+8192)
        J,_=frame.jet(chart,x[r])
        out[r]=-J[...,1:,0]
    return out.reshape(state[0].shape)


def advance(m,state,sample,t,dt,*,memory=None,rate_scale=1.,parent_force=None,
            heat_rate=.25,heat_length=None,wave_bias=None,deposit=None,transfer=None,flux=None,
            work=None,initial=None):
    """One explicit midpoint step with two swept half-drifts and wave heating.

    Supply initial=evaluate(...) to reuse a stage already used to set dt.
    The caller must use the same state, metric and loads. A deposit callback
    gets (t_mid,mid_state,mid_stage). Use its stress only once. The returned
    checks are the two separate contact records for elastic.impulse_flux.
    transfer(x,y,J), flux(x,y,J) and work(x,dH) receive signed integrated
    wave transfers at end time. The flux uses the raised spatial impulse.
    wave_bias may be a velocity field broadcastable to X or a callable
    (t_end,state,g,Q) at the actual end positions. Only the wave detector
    subtracts this field. Absolute velocities determine canonical work.
    """
    if __package__:from . import impact_stationary_contact as contact
    else:import impact_stationary_contact as contact
    h=.5*dt
    if not (t<t+h<t+dt<math.inf and 0.<=heat_rate<math.inf and
            (heat_length is None or 0.<heat_length<math.inf)):
        raise ValueError('invalid material time interval or heating parameters')
    state=State(*state)
    options=dict(rate_scale=rate_scale,parent_force=parent_force)
    stage=evaluate(m,state,sample,t,**options) if initial is None else initial
    if stage.report['t']!=t:raise ValueError('initial stage is at a different time')
    first=stage.report
    left,L,memory=contact.drift(m,h,state,stage.g,stage.Q,stage.velocity,memory=memory)
    x,p,a,pi,e,f=left
    mid=State(x,p+h*stage.force,a,pi+h*stage.relative_force,e,f)
    del initial,stage
    stage=evaluate(m,mid,sample,t+h,**options)
    middle=stage.report
    if deposit is not None:deposit(t+h,mid,stage)
    # The first half impulse already appears in p and pi. Retain it
    # exactly once, then add the full smooth midpoint change.
    before=State(x,p+dt*stage.force,a,pi+dt*stage.relative_force,e,f)
    X1=x+h*stage.velocity
    A1=a+h*stage.face_velocity
    del left,mid,stage,p,pi
    # The free endpoint supplies only inertia and velocities. The actual
    # second half starts at the midpoint with continuous swept contact.
    Q=_gradient(m,X1,A1)
    g=_values(sample,t+dt,X1)
    v=_free_velocity(m,g,Q,before)
    out,R,memory=contact.drift(m,h,before,g,Q,v,memory=memory)
    del before,Q,g,v,X1,A1
    Q=_gradient(m,out[0],out[2])
    g=_values(sample,t+dt,out[0])
    bias=wave_bias
    if heat_rate and callable(bias):bias=bias(t+dt,State(*out),g,Q)
    parameters={}
    if heat_rate and bias is not None:
        bias=np.broadcast_to(bias,out[0].shape)
        if not np.isfinite(bias).all():raise ValueError('nonfinite reference velocity')
        parameters['bias']=bias
    out,waves=contact.wave(m,dt,out,g,Q,heat_rate,length=heat_length,
                           transfer=transfer,flux=flux,work=work,**parameters)
    new=State(*out)
    v,_,H,jump=_kinematics(m,g,Q,new)
    rate,clock,speed,jac=_rates(m,new,sample,t+dt,g,Q,v,jump)
    energy=_energy(m,new,H,rate_scale,_reference_face(m))
    parent=np.zeros(2)
    if parent_force is not None:
        parent=_phase(m.vol*mat._dot(parent_force,new.X-state.X))
    power=middle['metric_power']
    balance=None if power is None else energy-first['energy']-parent-dt*np.asarray(power)
    peak_rate=max(first['rate'],middle['rate'],rate)
    report=dict(t=float(t+dt),dt=float(dt),rate=peak_rate,cfl=float(dt*peak_rate),
                min_clock=min(clock,first['min_clock'],middle['min_clock']),
                min_det=min(jac,first['min_det'],middle['min_det']),
                max_speed=max(speed,first['max_speed'],middle['max_speed']),
                heat=elastic.stored(m,new).tolist(),waves=waves,
                energy=energy.tolist(),parent_work=parent.tolist(),
                metric_work=None if power is None else (dt*np.asarray(power)).tolist(),
                energy_defect=None if balance is None else balance.tolist(),
                gap=min(o['gap'] for o in L+R),error=max(o['error'] for o in L+R),
                events=[len(o['events']) for o in L+R],
                impulse=[a['impulse']+b['impulse'] for a,b in zip(L,R)])
    return new,(L,R),memory,report
