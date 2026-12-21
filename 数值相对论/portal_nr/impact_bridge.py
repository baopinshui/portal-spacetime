"""Moving collar extension of the common disk clock.

Physical chart (s, x, y, z) = (evolution clock, signed rim distance,
h*theta, R*phi), all in metres. At x=0 the ring is regular. The old
inward chart (T,X,Y,Z) need only overlap the outside of the collar.
Never extrapolate that chart through its degenerate u=0 boundary.

On an inward bank the height u is measured in the old incident chart.
The clock profile is F(u) from the disk atlas, with a plateau that
eliminates u entirely in the curved core. On the other face reflect
F-F(0), and transition back to a simultaneous lab slicing in the far
vacuum. The transition only changes coordinates, never the metric.
"""
import math
import numpy as np
from numba import njit,prange
if __package__:
    from . import geometry, impact_geometry as inc, impact_atlas as at, cartesian
else:
    import geometry, impact_geometry as inc, impact_atlas as at, cartesian

L=math.pi/2


@njit
def _s(w,p):
    """The meridian radial coordinate and its derivative at fixed p."""
    d=L-w
    k=L-math.sin(d)
    A=math.cos(d)/k-1./w
    f=.5*p*p*d*d/(p*p+d*d)
    fw=-d*(p*p/(p*p+d*d))**2
    return w+A*f,1.+(math.sin(d)/k-A*(math.cos(d)/k+1./w))*f+A*fw


@njit
def _height(x,y,core):
    """Return overlap flag and (value, x, y, xx, xy, yy) of u/h.

    The invalid sector has a perfectly regular clock, constant on the
    plateau. No inverse of the old meridian is attempted there.
    """
    b=abs(x)
    side=1. if x>0 else -1.
    eps=1. if y>0 else -1.
    c=math.cos(y)
    s=math.sin(y)
    if b>L:
        return True,b*abs(s),side*abs(s),b*c*eps,0.,side*c*eps,-b*abs(s)
    n=L-math.cos(b)
    p=n*c
    if p*p+core*core>=L*L or b<=_s(math.hypot(core,p),p)[0]:
        return False,0.,0.,0.,0.,0.,0.
    # s(w,p) is strictly increasing on the donor overlap; constant
    # workload, independent of the current dynamical fields.
    w=b
    for _ in range(7):
        r,rw=_s(w,p)
        w-=(r-b)/rw
    if not (w>p and abs(_s(w,p)[0]-b)<3.e-14):
        raise ValueError('meridian inverse outside overlap')
    u=math.sqrt((w-p)*(w+p))
    j=inc._meridian(1.,L,p,u,w)
    a,d,A,C,D=j[4],j[5],j[8],j[9],j[10]
    px,py=math.sin(x)*c,-n*s
    vx,vy=(side-d*px)/a,-d*py/a
    def second(v,w,h,k,p2):
        return -(A*v*w+C*(v*k+w*h)+D*h*k+d*p2)/a
    return (True,u,vx,vy,second(vx,vx,px,px,math.cos(x)*c),
            second(vx,vy,px,py,-math.sin(x)*s),second(vy,vy,py,py,-p))


@njit
def _heights(coords,core,mask,u):
    for i in range(len(coords)):
        x,y=coords[i,0],coords[i,1]
        if abs(y)>L:continue
        j=_height(x,y,core)
        mask[i]=j[0]
        u[i,0],u[i,1],u[i,2],u[i,3],u[i,4],u[i,5]=j[1:]


def _chain(v,f,g,h):
    """Jet of f(v). g=f', h=f''."""
    return np.column_stack((f,g*v[:,1],g*v[:,2],g*v[:,3]+h*v[:,1]**2,
                            g*v[:,4]+h*v[:,1]*v[:,2],g*v[:,5]+h*v[:,2]**2))


def _outer_blend(u,a,span):
    """C3 ramp confined to outward vacuum. Max derivative 35/(16*span)."""
    b=(u-a)/span
    mid=(b>0.)&(b<1.)
    p=np.where(mid,b,0.)
    f=p**4*(35.-p*(84.-p*(70.-20.*p)))
    d=140.*(p*(1.-p))**3/span
    dd=420.*(p*(1.-p))**2*(1.-2.*p)/span**2
    return np.where(b>=1.,1.,f),d,dd


def _jet(a):
    d=a[...,1:3]
    m=np.empty(a.shape[:-1]+(2,2))
    m[...,0,0],m[...,0,1],m[...,1,0],m[...,1,1]=np.moveaxis(a[...,[3,4,4,5]],-1,0)
    return d,m


def _array(xyz):
    x=np.asarray(xyz,dtype=float)
    if not (x.shape[-1:]==(3,) and np.isfinite(x).all()):
        raise ValueError('finite collar positions required')
    return x


@njit(cache=not __package__,parallel=True)
def _clock_gradient(dg,J,H,G):
    """Spatial derivatives of a static metric under T'=T+f(x).

    The Jacobian differs from the identity only in row zero. Its Hessian
    only adds H[0,k,i] G[0,j] and the transpose. The old time derivative
    vanishes on both stationary clock changes. Keep the two matrix product
    orders of at.pullback rather than combining the clock shifts.
    """
    for p in prange(len(G)):
        for k in range(1,4):
            # (J^T dg_k) using the unmodified row zero.
            for i in range(1,4):
                for j in range(4):
                    dg[p,k,i,j]+=J[p,0,i]*dg[p,k,0,j]
            for i in range(4):
                c=dg[p,k,i,0]
                for j in range(4):
                    if j:dg[p,k,i,j]+=c*J[p,0,j]
                    dg[p,k,i,j]+=H[p,0,k,i]*G[p,0,j]+H[p,0,k,j]*G[p,0,i]


def _clock_pullback(g,dg,J,H):
    G=at.tensor(g,J)
    if dg is not None:_clock_gradient(dg,J,H,G)
    return G,dg


class Rim:
    """The original material collar on the *same* s as Atlas."""

    def __init__(self,atlas=None,*,slicing=None):
        if slicing is not None:
            if atlas is not None and atlas is not slicing.atlas:raise ValueError('clock and atlas disagree')
            atlas=slicing.atlas
        self.slicing=slicing
        self.atlas=a=at.Atlas() if atlas is None else atlas
        self.pair=p=a.pair
        self.h=p.h
        self.D=p.R/p.h
        # On the distant outward vacuum sheet u is an inertial length.
        # Leave strict spacelike slack even at maximum ramp derivative.
        self.span=max(4.*p.a,7.5*a.F0*p.v/(1.-p.v))

    def offset(self,Y):
        return 0. if self.slicing is None else self.slicing.profile(Y)[0]

    def exterior_zero(self):
        return float(self.atlas.from_external(0.)) if self.slicing is None else 0.

    def exterior_s(self,t):
        return self.exterior_zero()+np.asarray(t)/self.pair.gamma

    def lab_clock(self,s):
        return self.pair.contact+(s-self.exterior_zero())*self.pair.gamma

    def meridian(self,xyz):
        """Return q, rho, xi jets in metres and availability of the lab chart."""
        a=self.atlas
        h=self.h
        X=_array(xyz)
        flat=X.reshape(-1,3)/h
        x,y=flat[:,:2].T
        if np.any(abs(x)>cartesian.MAX_X):
            raise ValueError('outside certified collar extension')
        mask=np.zeros(len(x),bool)
        u=np.zeros((len(x),6))
        _heights(flat,a.core/h,mask,u)
        side=np.sign(x)
        eps=np.where(y>0.,1.,-1.)
        n=np.where(abs(x)<=L,L-np.cos(x),abs(x))
        d=np.where(abs(x)<=L,np.sin(x),side)
        e=np.where(abs(x)<=L,np.cos(x),0.)
        c,s=np.cos(y),np.sin(y)
        rho=np.column_stack((self.D+n*c,d*c,-n*s,e*c,-d*s,-n*c))
        xi=u*(side*eps)[:,None]
        face=abs(y)>L
        if face.any():
            j=face
            A,Ax,At,Axx,Axt,Att,B,Bx,Bt,Bxx,Bxt,Btt=geometry._flat(
                x[j],abs(y[j])-L,n[j],d[j],e[j])
            if not np.all((Ax*Bt-At*Bx>0.)&(B<self.D)):
                raise ValueError('collar reaches axis or loses orientation')
            t=eps[j]
            rho[j]=np.column_stack((self.D-B,-Bx,-t*Bt,-Bxx,-t*Bxt,-Btt))
            xi[j]=np.column_stack((t*A,t*Ax,At,t*Axx,Axt,t*Att))
            u[j]=xi[j]*(side[j]*t)[:,None]
            mask[j]=True
        for z in (u,rho,xi):
            z[:,0]*=h
            z[:,3:]/=h
        v=u[:,0]
        f,df,ddf=a.profile(v)
        # q=F0-eps*(F(u)-F0). Its derivatives vanish identically where
        # the inverse height does not exist, including x=0 in the solid.
        q=_chain(u,f,df,ddf)*(-eps)[:,None]
        q[:,0]+=a.F0
        shift=_chain(u,*_outer_blend(v,self.pair.a,self.span))
        q-=np.where((eps>0.)[:,None],2.*a.F0*shift,0.)
        shape=X.shape[:-1]
        return (q.reshape(shape+(6,)),rho.reshape(shape+(6,)),
                xi.reshape(shape+(6,)),mask.reshape(shape))

    def _time(self,q):
        dq,ddq=_jet(q)
        m=q.shape[:-1]
        J=np.broadcast_to(np.eye(4),m+(4,4)).copy()
        H=np.zeros(m+(4,4,4))
        J[...,0,1:3]=-self.pair.v*dq
        H[...,0,1:3,1:3]=-self.pair.v*ddq
        return J,H

    def reference(self,xyz,*,meridian=None,source=True,value_only=False):
        """Static moving-frame cold g, dg, covariant source and spacelike margin."""
        X=_array(xyz)
        x,y=np.moveaxis(X[...,:2]/self.h,-1,0)
        q,rho,_,_=self.meridian(X) if meridian is None else meridian
        G,d=geometry.metric(x,y,self.D)
        g=np.moveaxis(G,(0,1),(-2,-1))
        dg=T=None
        if not value_only:
            dg=np.zeros(g.shape[:-2]+(4,4,4))
            dg[...,1:3,:,:]=np.moveaxis(d,(0,1,2),(-3,-2,-1))/self.h
        J,H=self._time(q)
        if source:
            inside=(abs(x)<=L)&(abs(y)<=L)
            C=np.where(inside,np.cos(x),0.)
            B=L-C
            j=C/B
            t=C*np.cos(y)/(self.D+B*np.cos(y))
            T=np.zeros_like(g)
            T[...,0,0]=j*t-j-t
            T[...,1,1]=-j*t
            T[...,2,2]=t*B**2
            T[...,3,3]=j*(1.+B*np.cos(y)/self.D)**2
            T=at.tensor(T/self.h**2,J)
        clock_only=value_only or (meridian is not None and g.ndim==3)
        if clock_only:g,dg=_clock_pullback(g,dg,J,H)
        else:g,dg=at.pullback(g,dg,J,H)
        if self.slicing is not None:
            _,J,H=self.slicing.collar(0.,self,X,rho=rho)
            if clock_only:g,dg=_clock_pullback(g,dg,J,H)
            else:g,dg=at.pullback(g,dg,J,H)
            if source:T=at.tensor(T,J)
        margin=-np.linalg.inv(g)[...,0,0]
        if not np.all(margin>0.):
            raise ValueError('collar slicing is no longer spacelike')
        return g,dg,T,margin

    def event(self,clock,xyz,host,*,meridian=None):
        """Map to a lab bank (+/-1) or the central disk (0), with J and H.

        Only query the old charts in actual overlap. Reaching an invalid
        lab map need not stop a collar evolution or a ray in this chart.
        """
        p,a=self.pair,self.atlas
        X=_array(xyz)
        q,rho,xi,mask=self.meridian(X) if meridian is None else meridian
        if host not in (-1,0,1):raise ValueError('invalid chart')
        if not np.all(mask):raise ValueError('collar point outside lab overlap')
        if host and np.any(X[...,0]*host<0.):
            raise ValueError('lab event on wrong bank')
        if host==0 and np.any(X[...,1]>=-p.a):
            raise ValueError('need the inward disk for central chart')
        J,H=self._time(q)
        phi=X[...,2]/p.R
        c,s=np.cos(phi),np.sin(phi)
        r=rho[...,0]
        if self.slicing is not None:clock=np.asarray(clock)+self.offset(r*s)
        E=np.empty(X.shape[:-1]+(4,))
        E[...,0]=a.throat.contact+np.asarray(clock)+p.v*(a.F0-q[...,0])
        E[...,1],E[...,2],E[...,3]=r*c,r*s,xi[...,0]
        for i,v,d in ((1,c,-s/p.R),(2,s,c/p.R)):
            J[...,i,1:3]=rho[...,1:3]*v[...,None]
            J[...,i,3]=d*r
            H[...,i,1:3,1:3]=_jet(rho)[1]*v[...,None,None]
            H[...,i,3,1:3]=H[...,i,1:3,3]=rho[...,1:3]*d[...,None]
            H[...,i,3,3]=-v*r/p.R**2
        J[...,3,1:3],H[...,3,1:3,1:3]=_jet(xi)
        J[...,3,3]=0.
        if host:
            B=p.boost(host)
            E=E@B.T
            E[...,1]+=host*p.b/2
            E[...,3]+=host*p.d/2
            J=B@J
            H=np.einsum('ab,...bjk->...ajk',B,H)
            outer=((X[...,1]<0.)&(abs(xi[...,0])>=a.shoulder))|(
                    (X[...,1]>0.)&(abs(xi[...,0])>=p.a+self.span))
            E[...,0]=np.where(outer,a.clock(clock),E[...,0])
            J[...,0,1:]=np.where(outer[...,None],0.,J[...,0,1:])
        if self.slicing is not None:
            _,L,K=self.slicing.collar(0.,self,X,rho=rho)
            H=np.einsum('...ijk,...ja,...kb->...iab',H,L,L,optimize=True)+np.einsum('...ij,...jab->...iab',J,K)
            J=J@L
        if not np.isfinite(E).all():raise ValueError('nonfinite event')
        return E,J,H

    def inverse(self,event,host):
        """Return s, collar coordinates and jets d(collar)/d(donor).

        phi is periodic. A cut point at exactly x=0 needs a chosen face.
        """
        p=self.pair
        E=np.asarray(event,dtype=float)
        if host not in (-1,0,1) or E.shape[-1:]!=(4,) or not np.isfinite(E).all():
            raise ValueError('invalid received event')
        shape=E.shape[:-1]
        V=E.reshape(-1,4)
        if host:
            V=(V-np.array([0.,host*p.b/2,0.,host*p.d/2]))@p.boost(-host).T
        T,X,Y,Z=V.T
        rho=np.hypot(X,Y)
        out=np.empty((len(V),3))
        b=np.full(len(V),host) if host else np.where(Z>=0.,-1,1)
        dr=rho-p.R
        dr=np.where(abs(dr)<=16.*np.finfo(float).eps*p.R,0.,dr)
        inside=(dr>=0.)&(np.hypot(dr,Z)<p.a)
        if host==0 and np.any(dr>=0.):raise ValueError('outside the central disk')
        if inside.any():
            j=inside
            u=abs(Z[j])
            if np.any(u<=self.atlas.core):raise ValueError('use collar in the core')
            w=np.hypot(dr[j],u)
            d=p.a-w
            k=p.a-self.h*np.sin(d/self.h)
            s=w+(np.cos(d/self.h)/k-1./w)*(.5*dr[j]**2*d**2/(dr[j]**2+d**2))
            theta=np.sign(host*Z[j])*np.arccos(dr[j]/(p.a-self.h*np.cos(s/self.h)))
            out[j]=np.column_stack((host*s,self.h*theta,p.R*np.arctan2(Y[j],X[j])))
        if (~inside).any():
            j=~inside
            x,y,z,_=cartesian.inverse((1-b[j])//2,X[j]/p.h,Y[j]/p.h,Z[j]/p.h,self.D)
            out[j]=np.column_stack((x,y,z))*p.h
        xyz=out.reshape(shape+(3,))
        q=self.meridian(xyz)[0][...,0]
        clock=T.reshape(shape)-self.atlas.throat.contact+p.v*(q-self.atlas.F0)-self.offset(E[...,2])
        back,J,H=self.event(clock,xyz,host)
        if not np.allclose(E,back,atol=1.e-13,rtol=1.e-14):
            raise ValueError('event is not in the chart overlap')
        return clock,xyz,*at.inverse_jet(J,H)

    def receive(self,history,clock,xyz,host):
        """Transfer a live remainder. Keep the other incident branch in it.

        The collar already carries its own static source. Both incident
        references must be retained when entering from the shared disk.
        """
        a=self.atlas
        if history.pair!=(a.pair if host else a.throat):
            raise ValueError('incorrect donor')
        E,J,H=self.event(clock,xyz,host)
        if host and np.any(host*E[...,3]+self.pair.v*E[...,0]>=.5*self.pair.d):
            raise ValueError('old incident history only covers the inward bank')
        g,dg=history.sample(E,residual=True)
        for side in ((-host,) if host else (-1,1)):
            A,d,_=inc.cold(history.pair,E[...,0]-history.pair.contact,E[...,1:],side)
            g+=A-inc.ETA
            dg+=d
        return at.pullback(g,dg,J,H)
