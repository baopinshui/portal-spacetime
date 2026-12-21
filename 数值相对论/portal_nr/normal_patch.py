"""First-contact inner expansion for the connected pair, lab lengths in m (c=1).

Individual material rays use the longitudinal reduction of the 3D law.
This short-time approximation retains normal compression on *both* sides.
Transverse gradients, curvature corrections and gravitational feedback are
not included here. The outer Minkowski solution is only initial data.
"""
import math
import numpy as np
from numba import njit, prange
if __package__:
    from .common_space import Pair
else:
    from common_space import Pair


def rays(pair, delay, order):
    """Exact ballistic arrivals. Polar quadrature in sqrt(sag) variables.

    Count both rim intersections; the lens interior has no material.
    Output p_A,p_B, active duration, projected area, first contact Z.
    """
    a,b,R=pair.a,pair.b,pair.R
    radius=math.sqrt(4*a*pair.gamma*pair.v*delay)
    if not 0.<radius<math.sqrt(2)*a or order<2:
        raise ValueError('invalid local patch or quadrature')
    x,w=np.polynomial.legendre.leggauss(order)
    r=(x[:,None]+1)*.5
    theta=(x+1)*(math.pi/4)
    l=radius*r*np.cos(theta)
    k=radius*r*np.sin(theta)
    def offset(u):
        t=.25*(u/a)**2
        return u*np.sqrt(1.-t),(1.-2.*t)/np.sqrt(1.-t)
    p,dp=offset(l)
    q,dq=offset(k)
    X=(p-q)*(2.*R+p+q)/(2*b)
    Y2=(R+p-X-.5*b)*(R+p+X+.5*b)
    if radius>=b or not np.all(Y2>0.):
        raise ValueError('the rim intersection is not transverse on this patch')
    area=2.*(R+p)*(R+q)/(b*np.sqrt(Y2))*dp*dq*radius**2*r
    area*=math.pi/8*w[:,None]*w
    return np.column_stack([u.ravel() for u in (p,q,delay*(1.-r**2)+0*p,area,
                                               (k*k-l*l)/(4*a*pair.gamma))])


def coefficients(pair, offsets, depth):
    """Local volume and longitudinal A. See solver.materials, elastic.cu.

    q=dx/dX along Z, the other principal stretches are one. In units of
    signed w, subtracting the balanced prestress changes B*q to A*q.
    """
    L=math.pi/2
    a,h=pair.a,pair.h
    p=offsets[:,None]
    z=np.sqrt((a-p)*(a+p))-depth
    s=np.hypot(p,z)
    if not np.all((z>0.)&(s<a)):raise ValueError('column leaves the material patch')
    ct=p/s
    c=np.sin((a-s)/h)
    b=L-c
    x,y=c/b,c*ct/(pair.R/h+b*ct)
    r=np.hypot(c,L*ct)
    t=r+8*c*L*ct/r
    w=t/(1.+t-c)
    normal=-.5*((x+y)*(z/s)**2+x*(1.-y)*ct**2)
    # Convert reference label volume to local (projected area * depth).
    volume=(b*h/s)*(pair.R+b*h*ct)/(pair.R+p)
    return w*volume, normal/(2*w)


@njit
def _join(L,R,Kl,Kr,span):
    """Massless normal face. Solve complementarity in closed form.

    q'_i = (free length)_i * K_i/(K_i+pressure).
    span is the length available for these two terminal cells and gap.
    """
    if not (L>0. and R>0. and span>0.):raise ArithmeticError('lost normal orientation')
    excess=L+R-span
    if excess<=0.:return L,R,0.,-excess
    b=Kl*(span-L)+Kr*(span-R)
    c=Kl*Kr*excess
    root=math.sqrt(b*b+4.*span*c)
    pressure=2.*c/(root+b) if b>=0. else (root-b)/(2.*span)
    return L*Kl/(Kl+pressure),R*Kr/(Kr+pressure),pressure,0.


@njit
def _terminal(q,q1,u,u1,A,U,free,K):
    """Differentiate volume response at fixed end momentum.

    Linearize only the numerator of the discrete pressure as a function
    of q1. The denominator and the interface complementarity stay exact.
    This removes a stiff local velocity/length coupling even as dt -> 0.
    """
    g=1./math.sqrt((1.-u)*(1.+u))
    h=1./math.sqrt((1.-u1)*(1.+u1))
    avg=.5*(u+u1)
    a=A*(1./q+1./q1)
    r=(g*h)**2/(g+h)
    dg=2.*avg*r
    hp=u1*h**3
    d2=r+dg*hp*(2./h-1./(g+h))
    mass=a+6.*(.5*(g+h)+avg*dg)
    dU=(.5*a+6.*d2-6.*U*(.5*(hp+dg)+avg*d2))/mass
    dudq=(2.*A*u1/q1)/(2.*A+6.*q1*h**3)
    deriv=((u1-U-2.*avg*dU)*dudq+2.*avg*A*(avg-U)/(mass*q1*q1))/q
    return (free-deriv*q1)/(1.-deriv),K*(1.-deriv)


@njit
def _null_source(w,A,q,u,dx,v,t,radius,left,gap):
    """Intersection of label cells with a backwards 1+1 light cone.

    Return the change of both null contractions of stress integrated on
    one lab slice, relative to the incident sheets. No endpoint samples
    at vacuum boundaries. The reference is subtracted before integration.
    """
    m=len(w)//2
    q0=math.sqrt((1.-v)*(1.+v))
    plus=minus=0.
    for side in (-1,1):
        face=left if side<0 else left+gap*dx
        edge=-side*v*t
        for j in range(m):
            i=m-1-j if side<0 else m+j
            end=face+side*dx*q[i]
            ref=edge+side*dx*q0
            if min(side*face,side*edge)>=radius:break
            length=max(0.,min(radius,side*end)-max(-radius,side*face))
            length0=max(0.,min(radius,side*ref)-max(-radius,side*edge))
            g=1./math.sqrt((1.-u[i])*(1.+u[i]))
            a=length*(2.*A[i]/q[i]+6.*g)/q[i]
            b=length0*(2.*A[i]+6.)/(q0*q0)
            plus+=w[i]*(a*(1.-u[i])**2-b*(1.+side*v)**2)
            minus+=w[i]*(a*(1.+u[i])**2-b*(1.-side*v)**2)
            face,edge=end,ref
    return plus,minus


@njit
def _column(w,A,v,dx,duration,steps,sweeps):
    """Stagger on the two sides in mirror orientation. Keep both end
    pressures equal on contact. Release each end at zero traction.
    """
    n=len(w)
    m=n//2
    invg=math.sqrt((1.-v)*(1.+v))
    q=np.full(n,invg)
    u=np.full(n,v)
    u[m:]=-v
    K=w*A
    dt=duration/steps
    lam=dt/dx
    mass,vel,pres=np.empty(n),np.empty(n),np.empty(n)
    pf=np.zeros(n+1)
    vf=np.empty(n+1)
    q1,u1=q.copy(),u.copy()
    energy0=np.sum(w*(2.*A+6.))/invg
    impulse=move=err=peak=speed=defect=gap=work=work_err=0.
    Eleft0=np.sum(w[:m]*(2.*A[:m]+6.))/invg
    free=np.empty(n)
    minp=1.e300
    plus=minus=0.
    minq=invg
    for step in range(steps):
        for it in range(sweeps):
            for i in range(n):
                g=1./math.sqrt((1.-u[i])*(1.+u[i]))
                g1=1./math.sqrt((1.-u1[i])*(1.+u1[i]))
                avg=.5*(u[i]+u1[i])
                a=A[i]*(1./q[i]+1./q1[i])
                dg=2.*avg*(g*g1)**2/(g+g1)
                mass[i]=a+6.*(.5*(g+g1)+avg*dg)
                vel[i]=(a*avg+6.*dg)/mass[i]
                free[i]=(1.+.5*(u[i]**2+u1[i]**2)-2.*avg*vel[i])/q[i]
                pres[i]=K[i]*(free[i]/q1[i]-1.)
            # Quarter-cell staggering. The two trace stencils are
            # complementary, so internal work cancels identically. In
            # particular the shortest wavelength has a nonzero symbol.
            vf[0],vf[n]=vel[0],vel[n-1]
            for i in range(1,n):
                f=.25 if i<m else .75
                pf[i]=(1.-f)*pres[i-1]+f*pres[i]
                vf[i]=f*vel[i-1]+(1.-f)*vel[i]
            span=gap+q[m-1]+q[m]+lam*(vf[m+1]-vf[m-1])
            j=m-1
            L,Kl=_terminal(q[j],q1[j],u[j],u1[j],A[j],vel[j],free[j],K[j])
            R,Kr=_terminal(q[m],q1[m],u[m],u1[m],A[m],vel[m],free[m],K[m])
            ql,qr,pf[m],nextgap=_join(L,R,Kl,Kr,span)
            face=vf[m-1]+(ql-q[m-1])/lam
            right=vf[m+1]-(qr-q[m])/lam
            residual=0.
            for i in range(n):
                if i==m-1:dq=ql-q[i]
                elif i==m:dq=qr-q[i]
                else:dq=lam*(vf[i+1]-vf[i])
                dp=lam*(pf[i]-pf[i+1])/w[i]
                q2=q[i]+dq
                # Invert p(q2,u2) at the updated stretch. Retain du times
                # dq in the inertia, especially in strongly compressed cells.
                g1=1./math.sqrt((1.-u1[i])*(1.+u1[i]))
                dust=mass[i]-A[i]*(1./q[i]+1./q1[i])
                slope=2.*A[i]/q2+6.*g1**3
                du=u1[i]-u[i]
                u2=u1[i]+(dp+2.*A[i]*u[i]*dq/(q[i]*q2)-(2.*A[i]/q2+dust)*du)/slope
                if not (q2>0. and abs(u2)<1.):
                    raise FloatingPointError('invalid stretch or velocity')
                residual=max(residual,abs(q1[i]-q2),abs(u1[i]-u2))
                q1[i]=q2
                u1[i]=u2
        err=max(err,residual)
        if gap>0. and pf[m]>0.:raise ArithmeticError('a second impact needs its own event time')
        gap=nextgap
        move+=dt*face
        impulse+=dt*pf[m]
        work+=lam*pf[m]*face
        minp=min(minp,pf[m])
        peak=max(peak,pf[m])
        speed=max(speed,abs(face),abs(right))
        E=0.
        for i in range(n):
            q[i],u[i]=q1[i],u1[i]
            minq=min(minq,q[i])
            g=1./math.sqrt((1.-u[i])*(1.+u[i]))
            E+=w[i]*(A[i]*((1.+u[i]**2)/q[i]+q[i])+6.*g)
            if i==m-1:work_err=max(work_err,abs(E-Eleft0+work)/Eleft0)
        defect=max(defect,abs(E-energy0)/energy0)
        # Incident perturbation vanishes at t=0, cone width at t=duration.
        if step+1<steps:
            t=(step+1)*dt
            a,b=_null_source(w,A,q,u,dx,v,t,duration-t,move,gap)
            plus+=dt*a
            minus+=dt*b
    pL=pR=0.
    for i in range(n):
        dp=w[i]*dx*((2.*A[i]/q[i]+6./math.sqrt((1.-u[i])*(1.+u[i])))*u[i]
                       -(2.*A[i]+6.)*(v if i<m else -v)/invg)
        if i<m:pL+=dp
        else:pR+=dp
    guard=max(abs(v-u[0]),abs(v+u[-1]))
    return (impulse,move,minp,peak,minq,speed,err,defect,
            max(abs(impulse+pL),abs(impulse-pR)),guard,work_err,gap*dx,plus,minus),q,u


@njit(parallel=True)
def _many(weights,coeff,v,dx,ages,steps,sweeps):
    out=np.full((len(ages),14),np.nan)
    for i in prange(len(ages)):
        s,q,u=_column(weights[i],coeff[i],v,dx[i],ages[i],steps,sweeps)
        for j in range(14):out[i,j]=s[j]
    return out


def patch(pair=Pair(),delay=.001,order=8,cells=64,rate=64,sweeps=20):
    if not pair.v or delay<=0. or cells<4 or rate<=0 or sweeps<2:
        raise ValueError('invalid local evolution')
    rays0=rays(pair,delay,order)
    # Fit each column to its own incident causal region. A fixed label
    # pitch would leave the youngest contacts with less than one cell.
    dx=4.*pair.gamma*rays0[:,2]/cells
    steps=math.ceil(cells*rate/(4.*pair.gamma))
    x=dx[:,None]*(np.arange(cells)+.5)
    l=coefficients(pair,rays0[:,0],x[:,::-1])
    r=coefficients(pair,rays0[:,1],x)
    w,c=[np.hstack((a,b)) for a,b in zip(l,r)]
    out=dict(delay=delay,area=float(np.sum(rays0[:,3])),order=order,cells_per_side=cells,
             dx_range=[float(dx.min()),float(dx.max())],steps=steps,sweeps=sweeps)
    null=np.zeros((2,len(rays0)))
    for sign in (1,-1):
        data=_many(w,3.+sign*c,pair.v,dx,rays0[:,2],steps,sweeps)
        if not np.isfinite(data).all():raise FloatingPointError('nonfinite material response')
        J,z,pmin,peak,qmin,vmax,err,defect,mismatch,guard,work,gap,plus,minus=data.T
        if vmax.max()>=1.:raise FloatingPointError('contact face is not timelike')
        if err.max()>1.e-10 or max(defect.max(),work.max())>1.e-10:
            raise ArithmeticError('unresolved discrete work equations')
        if guard.max()>1.e-10:raise ArithmeticError('outgoing wave has reached the patch boundary')
        null+=sign*np.array([plus,minus])/pair.h**2
        out[str(sign)]=dict(signed_impulse_on_A=float(-sign*(J@rays0[:,3])/pair.h**2),
            min_compression_pressure=float(pmin.min()),max_compression_pressure=float(peak.max()),
            min_stretch=float(qmin.min()),interface_travel=float(abs(z).max()),
            interface_speed=float(vmax.max()),iteration_error=float(err.max()),
            max_relative_energy_error=float(defect.max()),max_impulse_error=float(mismatch.max()),
            max_relative_work_error=float(work.max()),max_final_gap=float(gap.max()),
            far_velocity_change=float(guard.max()))
    out['linear_planar_delta_gkk_peak']=float(abs(null).max())
    out['null_mirror_residual']=float(abs(null[0].reshape(order,order)-
                                          null[1].reshape(order,order)[:,::-1]).max())
    return out
