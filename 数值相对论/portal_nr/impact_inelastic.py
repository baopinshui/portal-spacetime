"""Perfectly inelastic normal impact, with advected proper internal energy.

All inputs are sign-normalized (one phase only). A material quadrature
point stores a proper heat density e per unit reference volume. The term
-e d(tau)/dt in its Lagrangian increments R in the momentum map, leaving
D and B unchanged. The impact transfers only normal canonical momentum.

Write P_i' = P_i + J w_i n/V_i and R_i' = R_i + q |w_i|/V_i, where w_i
are the four signed shape coefficients at one contact. This partitions
the generated proper heat equally between the two contact sides. At
fixed q, the derivative of the total Hamiltonian with respect to J is
the outgoing normal separation speed F. Minimize in J, then set the
minimum energy to its incoming value. Its derivative with respect to q
is T = sum |w_i| d(tau_i)/dt > 0. This includes the change of inertia
during the impact itself. There is no tangential force or adhesive law.
"""
import math
import numpy as np
from numba import njit

if __package__:
    from . import impact_material_jit as jit
else:
    import impact_material_jit as jit


@njit
def _compliance(g,D,r,v,h,n,M,I,u,y):
    """n M^-1 n and n (dv/dr)|p, M = dp/dv. Positive rank-one form."""
    for k in range(3):
        u[k]=jit._dot(g[k+1,1:],v)+g[k+1,0]
        for j in range(3):
            M[k,j]=D[k,j]+(r/h)*g[k+1,j+1]
    jit._inv(M,I,True)
    for k in range(3):
        y[k]=jit._dot(I[k],u)
    b=h*h*h/r
    a=jit._dot(n,y)/(b+jit._dot(u,y))
    for k in range(3):
        y[k]=n[k]-a*u[k]
    m=b*a*a
    for k in range(3):
        m+=y[k]*jit._dot(I[k],y)
    return m,-a*h*h/r


@njit
def _cost(g,D,r,v,h,w,t,dv):
    """Exact Legendre remainder, quadratic even for grazing collisions."""
    for k in range(3):
        dv[k]=w[k]-v[k]
    z=(h-t)**2
    x=0.
    for j in range(3):
        z+=dv[j]*jit._dot(g[j+1,1:],dv)
        x+=dv[j]*jit._dot(D[j],dv)
    return .5*(x+(r/h)*z)


@njit(cache=not __package__)
def impulse(P,G,D,B,R,vol,weights,normal):
    """Return J, final velocities, energy defect/J, works and delta R.

    Holding the contact geometry fixed, H is jointly convex in J and q
    (a supremum of affine functions). Its minimum in J is convex in q.
    Newton tangents of this minimum give upper bounds on the heat. The
    inner monotone solve uses the exact momentum compliance.
    """
    v,h=jit._kinematics(G,P,D,B,R)
    e=np.empty((4,3))
    a=np.empty(4)
    I=np.empty((3,3))
    M=np.empty((3,3))
    u,y=np.empty(3),np.empty(3)
    beta=np.empty(3)
    F=A=limit=speed=clock_limit=0.
    for i in range(4):
        wi=weights[i]
        a[i]=abs(wi)/vol[i]
        for k in range(3):
            e[i,k]=(wi/vol[i])*normal[k]
        if wi==0.:continue
        F+=wi*jit._dot(normal,v[i])
        A+=wi**2/vol[i]*_compliance(G[i],D[i],R[i],v[i],h[i],normal,M,I,u,y)[0]
        # A lightlike *trial* in the Legendre supremum gives a rigorous
        # finite upper bound on J for all feasible heated states. This
        # keeps the head-on starting guess O(Gamma) rather than O(Gamma^3).
        a2,_=jit._adm(G[i],I,beta)
        clock_limit+=abs(wi)*math.sqrt(a2)
        for k in range(3):
            u[k]=jit._dot(I[k],normal)
        scale=math.copysign(math.sqrt(a2/jit._dot(normal,u)),wi)
        for k in range(3):
            u[k]=scale*u[k]-beta[k]
        speed+=wi*jit._dot(normal,u)
        limit+=vol[i]*_cost(G[i],D[i],R[i],v[i],h[i],u,0.,y)
    if not F<0.:raise ArithmeticError('inactive inelastic impact')
    if not speed>0.:raise ArithmeticError('no outgoing normal light cone')
    top=limit/speed
    J=min(-F/A,.5*top)
    # A triangular approximation to the work and the largest possible
    # proper clock give a warm start. Avoid a cold trial kick at a tiny
    # receiver, which can put even a finite boost below roundoff in 1-v².
    q=-.5*F*J/clock_limit
    work=np.empty(4)
    for step in range(24):
        r=R+q*a
        lo,hi=0.,top
        at_lo,at_hi=False,False
        for _ in range(70):
            w,t=jit._kinematics(G,P+J*e,D,B,r)
            F=A=C=T=0.
            for i in range(4):
                wi=weights[i]
                if wi==0.:continue
                F+=wi*jit._dot(normal,w[i])
                T+=abs(wi)*t[i]
                m,b=_compliance(G[i],D[i],r[i],w[i],t[i],normal,M,I,u,y)
                A+=wi**2/vol[i]*m
                C+=wi*a[i]*b
            if abs(F)<8.e-15 or (J==0. and F>0.) or (J==top and F<0.):break
            if F<0.:lo,at_lo=J,True
            else:hi,at_hi=J,True
            x=J-F/A
            if not lo<x<hi:
                if x<=0. and not at_lo:x=0.
                elif x>=top and not at_hi:x=top
                else:x=.5*(lo+hi)
            if x==J:
                if abs(F)<1.e-13:break
                raise ArithmeticError('unresolved normal separation speed')
            J=x
        else:raise ArithmeticError('inelastic normal impulse did not converge')

        # For each point, exactly
        # V DeltaH = J w n.v' + q |w| t' - V cost(v,h,v',t').
        # Subtracting the two total energies directly would lose small
        # increments, particularly for almost-tangent collisions.
        K=0.
        residual=0.
        for i in range(4):
            wi=weights[i]
            cost=vol[i]*_cost(G[i],D[i],R[i],v[i],h[i],w[i],t[i],y) if wi!=0. else 0.
            K+=cost
            work[i]=J*wi*jit._dot(normal,w[i])+q*abs(wi)*t[i]-cost
            residual+=work[i]
        if step and J>0. and q>0. and abs(F)<1.e-13 and abs(residual)<1.e-13*J:
            return J,w,residual/J,work,q*a
        # At an interior root F vanishes analytically. Do not let a
        # rounding residue in F overwhelm the O(J^2) grazing heat.
        next_q=K/T if 0.<J<top else (K-J*F)/T
        if not next_q>0.:
            raise ArithmeticError('nonpositive proper heat at active impact')
        guess=J-(C/A)*(next_q-q)
        if 0.<guess<top:J=guess
        q=next_q
    raise ArithmeticError('heat and normal impulse did not converge')
