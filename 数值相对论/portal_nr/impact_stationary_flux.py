"""Spatial stress of material bonds and timed impulses on the fixed atlas.

The supplied Collision is the *unchanged handoff* including its cold
reference subtraction. Only its spatial grid, label data and fixed
reference time are needed. All live quantities use the new clock.
"""
from copy import copy
import numpy as np
if __package__:
    from . import impact_bond as bond,impact_oblique as ob,impact_dynamic as dynamic
    from . import impact_elastic_trace as elastic,impact_trace as trace
else:
    import impact_bond as bond,impact_oblique as ob,impact_dynamic as dynamic
    import impact_elastic_trace as elastic,impact_trace as trace


def correction(c,state,stage,frame):
    """Spatial density correction at a single smooth material stage.

    At the handoff dt_old=k ds, dX_old=dX+u ds. Pulling back the
    reference densitized contravariant tensor multiplies it by k and
    acts with the inverse Jacobian on both indices. For the bond
    correction the time row and column are zero, so all terms containing
    u drop out. This simplification does not apply to the point stress.
    The live dQ, relative force and velocity jump already use s.
    """
    X,_,A,pi,_,_=state
    m=c.material
    k=1. if c.mesh.tangent else frame.rim.pair.gamma
    if k!=1.:
        # Keep the original material usable for reference comparisons
        # and restarts. The large arrays other than dQ remain shared.
        c=copy(c)
        c.material=m=copy(m)
        m.ref=m.ref._replace(dQ=k*m.ref.dQ)
    face=A-(m.xface+c.t*m.v0[...,0,:])
    # With a massive surface trace there is no additional smooth
    # contact reaction. The hard pressure is integrated by impulses().
    jump=(stage.face_velocity-stage.velocity[...,0,:])/trace.jump_scale(m)
    checks=[dict(jump=v,dpi=f) for v,f in zip(jump,stage.relative_force)]
    raw=ob.return_flux(c,c.t,face,X,stage.g,pi,checks)
    return bond.correction(c,c.t,X,face,stage.action,X,metric=stage.g,raw_add=raw)


def _wave(c,bonds):
    if c.config.get('commuting'):
        return dynamic.wave_stress(c,1.,bonds)
    x,y,J=(np.concatenate(data) for data in zip(*bonds))
    h=c.mesh.dx
    F=-J/(h**3*c.pair.h**2)
    raw=np.zeros(c.xyz.shape[:3]+(3,3))
    trace._paths(bond._path,raw,x,y,F,c.origin,h)
    # The path kernel returns the difference from the nodal virial.
    point=np.zeros((len(x),4,4))
    point[:,1:,1:]=F[:,:,None]*(y-x)[:,None,:]
    grid=np.zeros(c.xyz.shape[:3]+(4,4))
    c.scatter(grid,x,h,c.origin,point)
    raw+=grid[...,1:,1:]
    return .5*(raw+raw.swapaxes(-2,-1))


def impulses(c,dt,checks,bonds):
    """Return integral S ds and integral (s_mid-s) S ds in grid units.

    checks=(left,right) contains offsets local to each half drift. A
    single set of reports is also valid over one full drift of length dt.
    Wave bonds (x,y,J) come from the raised flux callback at the end.
    Event records already carry integrated impulses, so the existing
    path routines use unit duration. No cold momentum is deposited.
    """
    if not np.isfinite(dt) or dt<=0.:raise ValueError('invalid impulse interval')
    if checks and isinstance(checks[0],dict):checks=(checks,)
    if len(checks)>2:raise ValueError('expected one drift or two half drifts')
    S=np.zeros(c.xyz.shape[:3]+(4,4))
    J=np.zeros_like(S)
    rows=[]
    weighted=[]
    for i,half in enumerate(checks):
        for r in half:
            if not len(r['events']):continue
            tau=r['events'][:,12]
            span=dt/len(checks)
            if not np.all((tau>=0.)&(tau<=span*(1.+4.*np.finfo(float).eps))):
                raise ValueError('contact event outside its drift')
            weight=.5*dt-i*span-tau
            rows.append(r)
            weighted.append(dict(r,event_forces=r['event_forces']*weight[:,None,None]))
    if rows:
        for out,data in ((S,rows),(J,weighted)):
            raw=elastic.impulse_flux(c,0.,None,1.,data)
            out[...,1:,1:]=.5*(raw+raw.swapaxes(-2,-1))
    if bonds:
        wave=_wave(c,bonds)
        S[...,1:,1:]+=wave
        J[...,1:,1:]-=.5*dt*wave
    return S,J
