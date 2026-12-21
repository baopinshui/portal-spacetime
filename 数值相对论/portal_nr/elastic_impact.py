"""Two-node unilateral, frictionless elastic impact in a common local tetrad.

The spatial axes are orthonormal, the contact time is shared, and c=1.
The fixed-configuration Hamiltonian is that of elastic.cu:transport_p.
Signs multiply the physical momenta AND Hamiltonian. Only like phases
are paired. The orientation of n is from body A towards body B.
"""
import math
import numpy as np


def _vec(v):
    x=np.asarray(v,dtype=np.float64)
    if x.shape!=(3,) or not np.isfinite(x).all():raise ValueError('expected finite three-vector')
    return x


def _gamma(v):
    s=1.-v@v
    if not s>0.:raise ValueError('expected subluminal local velocity')
    return 1./math.sqrt(s)


class Node:
    """w=REF(5), coeff=REF(2:5), volume=reference quadrature volume.
    Columns of Q are lab spatial positions differentiated w.r.t. proper
    material labels. One Q per oriented edge triple, or a single 3x3 Q.
    weights are the full positive normalized edge quadrature weights.
    """
    def __init__(self,sign,w,coeff,volume=1.,Q=None,weights=None):
        if sign not in (-1,1):raise ValueError('phase sign')
        self.sign=int(sign)
        self.w=float(w)
        self.volume=float(volume)
        self.mass=self.volume*self.w
        if not (self.volume>0. and 0.<self.mass<math.inf):
            raise ValueError('need positive integrated material weight, use a finite cell at a zero-weight edge')
        self.coeff=_vec(coeff).copy()
        rho=3.+self.sign*self.coeff/self.w
        if not np.all((rho>0.)&np.isfinite(rho)):raise ValueError('nonpositive elastic coefficient')
        Q=np.asarray(np.eye(3) if Q is None else Q,dtype=float)
        if Q.shape==(3,3):Q=Q[None,:,:]
        if Q.ndim!=3 or Q.shape[1:]!=(3,3) or len(Q)==0 or not np.isfinite(Q).all():
            raise ValueError('expected one or more edge matrices')
        weights=np.asarray(np.full(len(Q),1./len(Q)) if weights is None else weights,float)
        if weights.shape!=(len(Q),) or not np.all(weights>0.) or abs(weights.sum()-1.)>1.e-12:
            raise ValueError('invalid quadrature')
        J=np.linalg.det(Q)
        if not np.all(J>0.):raise ValueError('material map lost orientation')
        C=np.linalg.inv(Q)
        # Normalize by the true integrated w first, never by a tiny impulse.
        self.K=np.einsum('i,ijk,j,ijl->kl',weights*J,C,rho,C)
        self.bulk=float(weights@(3./J))
        self.D=self.K+self.bulk*np.eye(3)
        self.d,self.U=np.linalg.eigh(self.D)
        if not np.all(self.d>0.):raise ValueError('nonpositive inertia')
        self.rest=6.+.5*(self.bulk+self.K.trace())

    def _p(self,v,gamma):
        return self.D@v+(6.*gamma)*v

    def momentum(self,v):
        v=_vec(v)
        return self.sign*self.mass*self._p(v,_gamma(v))

    def _kinetic(self,v,gamma):
        return 6.*(v@v)*gamma*gamma/(1.+gamma)+.5*v@(self.D@v)

    def energy(self,v):
        v=_vec(v)
        return self.sign*self.mass*(self.rest+self._kinetic(v,_gamma(v)))

    def _inverse(self,p):
        # Concave Newton for the reciprocal square root of the normalization.
        # This is the scalar Legendre inverse from transport_p in principal axes.
        q=self.U.T@p
        g=1.
        for _ in range(12):
            den=self.d+6.*g
            x=q/den
            h=1./g**2+x@x
            if abs(h-1.)<=4.e-16:break
            slope=1./g**3+6.*(x@(x/den))
            g+=h*(h-1.)/((math.sqrt(h)+1.)*slope)
        v=self.U@(q/(self.d+6.*g))
        actual=_gamma(v)
        if np.linalg.norm(self._p(v,actual)-p)>3.e-11*(1.+np.linalg.norm(p)):
            raise FloatingPointError('Legendre inversion lost accuracy')
        return v,actual

    def velocity(self,signed_p):
        return self._inverse(_vec(signed_p)/(self.sign*self.mass))[0]

    def compliance(self,v,n):
        g=_gamma(v)
        return float(n@np.linalg.solve(self.D+6.*g*np.eye(3)+6.*g**3*np.outer(v,v),n))


def _work_fraction(v,w,g,h,jump):
    # Exact divided difference of the nonlinear (dust) part after removing
    # v_avg . delta_p. This avoids subtracting two large rest energies.
    if jump==0.:return 0.
    d=w-v
    return 1.5*((h-g)/jump)*((1./h-1./g)**2+d@d)


def _solve(a,b,v,u,n,c,ga,gb,p,q,ra,rb):
    # In units of the smaller nodal inertia the paired momentum changes
    # are -j n and +j n. The positive root of the divided energy difference
    # excludes j=0. Convexity holds after removing the common phase sign.
    # A Legendre trial velocity on the lighter side and convex support from
    # the other side give an analytic upper bound, without a bracket search.
    if ra==1.:light,v0,p0,g0,e,other=a,v,p,ga,-n,u@n
    else:light,v0,p0,g0,e,other=b,u,q,gb,n,-v@n
    trial=.5*(1.-other)*e
    L=6.*(1.-math.sqrt(1.-trial@trial))+.5*trial@(light.D@trial)
    hi=(light._kinetic(v0,g0)+L-trial@p0)/(.5*(1.+other))
    lo=0.
    j=2.*c/(ra*a.compliance(v,n)+rb*b.compliance(u,n))
    if not 0.<j<hi:j=.5*hi
    for k in range(56):
        x,g=a._inverse(p-(ra*j)*n)
        y,h=b._inverse(q+(rb*j)*n)
        after=(x-y)@n
        f=-.5*(c+after)+_work_fraction(v,x,ga,g,ra*j)+_work_fraction(u,y,gb,h,rb*j)
        if abs(f)<=1.e-14*max(c,1.e-2) and after<0.:
            return x,y,j,k+1
        if f<0.:lo=j
        else:hi=j
        # Safeguard the scalar event root only. No time step is recomputed.
        d=-after-f
        t=j*(1.-f/d) if d>0. else math.inf
        j=t if lo<t<hi else .5*(lo+hi)
    raise FloatingPointError('no resolved separating elastic impulse')


def impact(a,b,va,vb,normal=(0.,0.,1.)):
    """At an already located contact event, return outgoing states and checks.
    Positive closing_before means approach. The caller supplies the geometry
    and must handle non-isolated or sustained contact as a separate problem.
    """
    if a.sign!=b.sign:raise ValueError('opposite phases do not collide')
    v,u,n=_vec(va),_vec(vb),_vec(normal)
    norm=np.linalg.norm(n)
    if not 0.<norm<math.inf:raise ValueError('invalid contact normal')
    n=n/norm
    ga,gb=_gamma(v),_gamma(u)
    p,q=a._p(v,ga),b._p(u,gb)
    c=float((v-u)@n)
    scale=min(a.mass,b.mass)
    ra,rb=scale/a.mass,scale/b.mass
    k=0
    if c<=0.:
        x,y,j=v.copy(),u.copy(),0.
    elif (np.linalg.norm(np.cross(n,a.D@n))<=1.e-14*a.d.max()
          and np.linalg.norm(np.cross(n,b.D@n))<=1.e-14*b.d.max()
          and abs((p@n)*rb+(q@n)*ra)<=2.e-15*abs((p@n)*rb)):
        # At matching normal momenta with principal normal, the exact
        # solution is specular reflection on both sides.
        x,y=v-2.*(n@v)*n,u-2.*(n@u)*n
        j=2.*(p@n)/ra
    else:
        x,y,j,k=_solve(a,b,v,u,n,c,ga,gb,p,q,ra,rb)
    impulse=a.sign*scale*j*n
    da=a.momentum(x)-a.momentum(v)
    db=b.momentum(y)-b.momentum(u)
    de=a.sign*(a.mass*(a._kinetic(x,_gamma(x))-a._kinetic(v,ga))
               +b.mass*(b._kinetic(y,_gamma(y))-b._kinetic(u,gb)))
    return dict(va=x,vb=y,impulse_a=-impulse,impulse_b=impulse,
                closing_before=c,closing_after=float((x-y)@n),iterations=k,
                energy_error=float(abs(de)),momentum_error=float(abs(da+db).max()),
                tangent_error=float(max(abs(da-n*(da@n)).max(),abs(db-n*(db@n)).max())),
                impulse_error=float(max(abs(da+impulse).max(),abs(db-impulse).max())))


def _law(dist,xi,R,a):
    # solver.materials evaluated at x=pi/2-dist/h and |theta|=pi/2-xi.
    # Use the inward distance directly to resolve the vanishing corner.
    L=math.pi/2
    if not (R>a>0. and 0.<=dist<=a and 0.<=xi<=L):raise ValueError('outside the rim half-section')
    c,z=math.sin(L*dist/a),math.sin(xi)
    b=L-c
    t=c/b
    q=c*z/(R*L/a+b*z)
    r=math.hypot(c,L*z)
    if r==0.:raise ValueError('zero-weight corner requires a finite cell')
    u=r+8.*(c/r)*(L*z)
    return np.array([-.5*(t+q),.5*t*(q-1.),.5*q*(t-1.),u/(1.+u-c)])


def _axes(xi,speed,az,side):
    if side not in (-1,1) or not 0.<=speed<1.:raise ValueError('invalid inertial mouth')
    radial=np.array([math.cos(az),math.sin(az),0.])
    axial=np.array([0.,0.,1.])
    s,t=math.sin(xi),-side*math.cos(xi)
    # Choose the third label sign to preserve orientation. The quadratic
    # action does not depend on independent reversals of the label axes.
    Q=np.column_stack((s*radial+t*axial,-t*radial+s*axial,np.cross(radial,axial)))
    Q[2]*=math.sqrt((1.-speed)*(1.+speed))
    return Q


def portal_edge(sign,dist,xi,speed=.5,volume=1.,R=2.,a=.3,az=0.,side=-1):
    """Unstrained incoming point expressed in an orthonormal lab frame.
    dist is positive inward arclength, xi=pi/2-|theta| in radians. The
    lower mouth (side=-1) moves along +Z. volume is proper reference volume.
    """
    d=_law(dist,xi,R,a)
    return Node(sign,d[3],d[:3],volume,_axes(xi,speed,az,side))


def portal_face(sign,speed=.5,volume=1.,R=2.,a=.3,x=0.,az=0.,side=-1):
    return portal_edge(sign,a*(1.-abs(x)/(math.pi/2)),0.,speed,volume,R,a,az,side)


def portal_corner(sign,speed=.5,*,R=2.,a=.3,nx=64,ny=64,nz=128,phi=0.,side=-1):
    """One-sided quarter-cell rule from solver.materials, in length units."""
    if min(nx,ny,nz)<2:raise ValueError('grid too small')
    L=math.pi/2
    dx,dy,dz=math.pi/nx,math.pi/ny,2.*math.pi*R/nz
    nodes,weights=np.polynomial.legendre.leggauss(4)
    d=np.zeros(4)
    for i,s in enumerate(nodes):
        for j,t in enumerate(nodes):
            d+=.25*weights[i]*weights[j]*_law((1.+s)*dx*a/(4.*L),(1.+t)*dy/4.,R,a)
    vol=(a/L)**2*(L*.25)*dx*dy*dz
    return Node(sign,d[3],d[:3],vol,_axes(0.,speed,phi,side))
