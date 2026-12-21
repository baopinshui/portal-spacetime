"""Local normal collision of equal portions of *one* signed material.

Independent CPU experiment, c=1. Work in a local orthonormal frame, with
the collision plane at rest. Freeze material coefficients at the two (matched)
labels. A and B are the quadratic and constant terms of E/(sigma*w).
The 1D reduction is exact for a principal direction, no tangential stretch.
No time stepping of the portal spacetime or production fields occurs here.
"""
import math
import json
import numpy as np


def phase(C_normal, C_t1, C_t2):
    """C_i=3+sigma*W_i/(2*w), w>0. Return A,B."""
    if not all(math.isfinite(x) and x > 0. for x in (C_normal, C_t1, C_t2)):
        raise ValueError("nonpositive constitutive coefficient")
    return .5*(C_normal+3.), .5*(C_t1+C_t2)


def surface(x, y, sigma, R=2., a=.3):
    """Principal coefficients at a free surface. x=s/h and y=theta.

    Restrict to exactly s=+-a (s-normal) or y=+-pi/2 (theta-normal).
    At their intersection w=0, so no wave speed or impulse is assigned.
    """
    L=math.pi/2
    x,y=abs(x),abs(y)
    if (sigma not in (-1,1) or not (R>a>0.) or not (max(x,y)==L and x<=L and y<=L)):
        raise ValueError("require a principal outer surface and a signed phase")
    if x==L and y==L:
        return dict(w=0.,sigma=sigma,A=None,B=None)
    # On the s-normal surface cos x=0, so W=0. On the theta-normal
    # surface cos y=0, hence W=(-j,-j,0), w=cos x.
    if x==L:
        z=L*math.cos(y)
        w=z/(1.+z)
        A,B=phase(3.,3.,3.)
    else:
        w=math.cos(x)
        c=3.-sigma*.5/(L-w)
        A,B=phase(c,c,3.)
    return dict(w=w,sigma=sigma,A=A,B=B)


def _validate(v,A,B,w,sigma):
    if not (0.<v<1. and A>1.5 and B>0. and w>0. and sigma in (-1,1)
            and all(map(math.isfinite,(v,A,B,w)))):
        raise ValueError("require 0<v<1, positive weight and regular material")
    return 1./math.sqrt((1-v)*(1+v))


def _state(q,u,A,B):
    """Signed-normalized nodal momentum, Hamiltonian and pressure."""
    if np.any(q<=0.) or np.any(abs(u)>=1.):
        raise FloatingPointError("lost orientation or timelike velocity")
    g=1./np.sqrt((1.-u)*(1.+u))
    return (2.*A/q+6.*g)*u, A*(1.+u*u)/q+6.*g+B*q, A*(1.-u*u)/q**2-B


def _discrete_gradient(q,u,q1,u1,A,B):
    """Exact two-state identity H1-H=U*(p1-p)-P*(q1-q)."""
    g=1./np.sqrt((1.-u)*(1.+u))
    g1=1./np.sqrt((1.-u1)*(1.+u1))
    bar=.5*(u1+u)
    a=A*(1./q+1./q1)
    dg=2.*bar*(g*g1)**2/(g+g1)
    mass=a+6.*(.5*(g+g1)+bar*dg)
    U=(a*bar+6.*dg)/mass
    P=A*(1.+.5*(u*u+u1*u1)-2.*bar*U)/(q*q1)-B
    return U,P,mass


def _step(q,u,A,B,lam,sweeps):
    """One contact-active step, free left end, mirror plane at right.

    The implicit phase-space gradient uses fixed-budget Jacobi iterations.
    No clipping, restitution parameter, diffusion, or retry.
    """
    q1,u1=q,u
    for _ in range(sweeps):
        U,P,mass=_discrete_gradient(q,u,q1,u1,A,B)
        dq=-lam*U
        dq[:-1]+=lam*U[1:]
        dp=-lam*P
        dp[1:]+=lam*P[:-1]
        q2=q+dq
        u2=u+(dp+A*(u+u1)*dq/(q*q2))/mass
        if not (q2.min()>0. and abs(u2).max()<1.):
            raise FloatingPointError("non-admissible iteration")
        q1,u1,q0,u0=q2,u2,q1,u1
    err=max(abs(q1-q0).max(),abs(u1-u0).max())
    if err>1.e-11:raise ArithmeticError(f"implicit solve residual {err}")
    if P[-1]<0.:raise ArithmeticError("tensile reaction, contact must open")
    return q1,u1,P[-1],err


def chain(v=.5,A=3.,B=3.,w=1.,sigma=1,*,cells=64,duration=.25,
          length=1.,steps_per_cell=32,sweeps=14,profile=False):
    """Two mirror-symmetric finite rods, in planar elastic compression.

    Integrate the left portion; the right portion is its exact mirror. The
    right face of the last cell is the zero normal velocity contact plane.
    The returned signed impulse is on the left portion. No transfer between
    unlike signs. This is a dispersive discretization, not an entropy shock.
    """
    g=_validate(v,A,B,w,sigma)
    if A!=B:raise ValueError("free initial surface requires A=B")
    if not (cells>=2 and steps_per_cell>=1 and length>0. and duration>0. and sweeps>=2):
        raise ValueError("invalid spatial or temporal data")
    h=length/cells
    nstep=math.ceil(duration*steps_per_cell/h)
    dt=duration/nstep
    q=np.full(cells,1./g)
    u=np.full(cells,float(v))
    p0,H0,_=_state(q,u,A,B)
    impulses=[]
    max_err=0.
    qmin=q[0]
    vmax=v
    max_energy_error=0.
    for _ in range(nstep):
        q,u,p,err=_step(q,u,A,B,dt/h,sweeps)
        qmin=min(qmin,q.min())
        vmax=max(vmax,abs(u).max())
        max_err=max(err,max_err)
        max_energy_error=max(max_energy_error,abs(np.sum(_state(q,u,A,B)[1]-H0))*h)
        impulses.append(float(p))
    P,H,_=_state(q,u,A,B)
    signed=sigma*w
    impulse=-signed*dt*math.fsum(impulses)
    result=dict(sigma=sigma,w=w,A=A,B=B,v=v,cells=cells,duration=duration,length=length,
        steps=nstep,dt=dt,sweeps=sweeps,iteration_defect=float(max_err),
        left_impulse=impulse,mean_pressure=-impulse/duration,
        min_normalized_pressure=min(impulses),max_normalized_pressure=max(impulses),
        minimum_stretch=float(qmin),max_abs_v=float(vmax),
        energy_error=float(signed*h*np.sum(H-H0)),
        peak_abs_energy_error=float(w*max_energy_error),
        impulse_error=float(signed*h*np.sum(P-p0)-impulse))
    if profile:
        result.update(left_faces=(-h*np.cumsum(q[::-1])[::-1]).tolist(),
                      u=u.tolist(),stretch=q.tolist(),pressure=[signed*x for x in impulses])
    return result


if __name__=="__main__":
    L=math.pi/2
    # Limiting per-unit-weight data on the s-normal side. At the exact
    # edge the physical force is zero, never an order-one impulse.
    out=dict(resolved_compression=[chain(v=.8,cells=n,duration=.125,steps_per_cell=96,
                                        sweeps=18,profile=True) for n in (16,32,64)],
        edge=[surface(L,L,s) for s in (1,-1)],
        chains=[chain(cells=n) for n in (32,64,128,256)],
        halves=[chain(cells=64,steps_per_cell=64)],
        signed=[chain(cells=64,**surface(.9*L,L,s)) for s in (1,-1)])
    print(json.dumps(out,indent=2,allow_nan=False))
