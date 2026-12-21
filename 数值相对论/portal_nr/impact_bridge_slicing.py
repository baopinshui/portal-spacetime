"""Same transverse change of simultaneity on all three bridge charts.

s_old = s + H(Y).  The physical Y is unchanged by either axial boost
and by either untwisted mouth transition.  Length units throughout.
"""
import math
import numpy as np
if __package__:
    from . import impact_atlas as at, impact_bridge as bridge
else:
    import impact_atlas as at,impact_bridge as bridge


def compose(J,K,L,M):
    """Second jet of the map with jet (J,K) after the map (L,M)."""
    return J@L,(np.einsum('...ijk,...ja,...kb->...iab',K,L,L,optimize=True)
                +np.einsum('...ij,...jab->...iab',J,M))


def _array(x):
    x=np.asarray(x,dtype=float)
    if x.shape[-1:]!=(3,) or not np.isfinite(x).all():raise ValueError('expected finite xyz')
    return x


def _unit(shape):
    return np.broadcast_to(np.eye(4),shape+(4,4)).copy()


def _collar(rim,xyz):
    """Physical collar coordinates, accepting a Collar in its lattice basis."""
    X=_array(xyz)
    if hasattr(rim,'rim'):
        return rim.rim,X@rim.basis[1:,1:],rim.basis
    return rim,X,np.eye(4)


class Slicing:
    def __init__(self,atlas=None,inner=.36,outer=1.55,ramp_fraction=0.,overlap=False):
        self.atlas=a=at.Atlas(core=.044,shoulder=.088) if atlas is None else atlas
        self.inner,self.outer=float(inner),float(outer)
        p=a.pair
        if p.v<=0. or not 0.<=self.inner<self.outer<=math.sqrt((p.R-.5*p.b)*(p.R+.5*p.b)):
            raise ValueError('need disjoint flat plateaus around all contacts')
        self.s_ext=float(a.from_external(0.))
        if overlap not in (0,1):raise ValueError('invalid chart choice')
        self.overlap=bool(overlap)
        self.ramp_fraction=f=float(ramp_fraction)
        if not 0.<=f<=.5:raise ValueError('clock shoulder fraction must lie in [0,1/2]')
        self.slope=(1./(1.-f) if f else 35./16.)*abs(self.s_ext)/(self.outer-self.inner)
        # In the flat regions dY is unit and orthogonal to the axial
        # normal. The outward ramp adds 2 F0 times the septic derivative.
        span=bridge.Rim(a).span
        self.inner_margin=1.-self.slope**2-p.v**2
        self.outer_margin=1.-self.slope**2-(p.v*(1.+2.*a.F0*35./(16.*span)))**2
        if self.outer_margin<=0.:
            raise ValueError('transverse clock cannot remain spacelike on both banks')

    def parameters(self):
        if self.overlap:return (self.inner,self.outer,self.ramp_fraction,1.)
        return (self.inner,self.outer)+((self.ramp_fraction,) if self.ramp_fraction else ())

    def profile(self,Y):
        """Exact constant plateaus, C3 transition and two derivatives."""
        y=np.asarray(Y,dtype=float)
        if not np.isfinite(y).all():raise ValueError('nonfinite transverse coordinate')
        w=self.outer-self.inner
        t=(abs(y)-self.inner)/w
        inside=(abs(y)>self.inner)&(abs(y)<self.outer)
        z=np.where(inside,t,0.)
        a=np.where(z<.5,z,1.-z)
        if self.ramp_fraction:
            # Integrate a quintic turn-on of the clock slope, followed
            # by a straight portion and its reflection. This reduces the
            # maximum tilt without changing either simultaneous plateau.
            h=self.ramp_fraction
            q=np.where(a<h,a/h,1.)
            f=np.where(a<h,h*q**4*(2.5+q*(q-3.)),a-.5*h)/(1.-h)
            f=np.where(z<.5,f,1.-f)
            f=np.where(abs(y)>=self.outer,1.,f)
            d=q**3*(10.+q*(6.*q-15.))/((1.-h)*w)
            dd=30.*(q*(1.-q))**2/((1.-h)*h*w*w)
            return self.s_ext*f,self.s_ext*np.sign(y)*d,self.s_ext*np.where(z<.5,dd,-dd)
        f=a**4*(35.-a*(84.-a*(70.-20.*a)))
        f=np.where(z<.5,f,1.-f)
        f=np.where(abs(y)>=self.outer,1.,f)
        d=140.*(a*(1.-a))**3/w
        dd=420.*(a*(1.-a))**2*(1.-2.*z)/w**2
        return self.s_ext*f,self.s_ext*np.sign(y)*d,self.s_ext*dd

    def jet(self,s,Y,dY,d2Y=None,*,old=False):
        """Pointwise old clock and d(old)/d(new), d²(old)/d(new)².

        dY and d2Y are spacetime derivatives in the new basis by
        default. old=True supplies derivatives in old coordinates at
        this same event. Stationary Y gives exactly the same result.
        """
        v=np.asarray(dY,float)
        a=np.zeros((4,4)) if d2Y is None else np.asarray(d2Y,float)
        if v.shape[-1:]!=(4,) or a.shape[-2:]!=(4,4):
            raise ValueError('need a spacetime gradient and Hessian of Y')
        f,b,c=self.profile(Y)
        shape=np.broadcast_shapes(np.shape(s),np.shape(Y),v.shape[:-1],a.shape[:-2])
        t=np.broadcast_to(np.asarray(s,float)+f,shape)
        if not (np.isfinite(t).all() and np.isfinite(v).all() and np.isfinite(a).all()):
            raise ValueError('invalid clock jet')
        J=_unit(shape)
        K=np.zeros(shape+(4,4,4))
        Q=c[...,None,None]*v[...,None,:]*v[...,None]+b[...,None,None]*a
        if old:
            det=1.-b*v[...,0]
            if not (det>0.).all():raise ValueError('time orientation reversed')
            J[...,0,:]+=(b/det)[...,None]*v
            K[...,0,:,:]=at.tensor(Q,J)/det[...,None,None]
        else:
            J[...,0,:]+=b[...,None]*v
            if not (J[...,0,0]>0.).all():raise ValueError('time orientation reversed')
            K[...,0,:,:]=Q
        return t,J,K

    def disk(self,s,xyz):
        return self.jet(s,_array(xyz)[...,1],np.array([0.,0.,1.,0.]))

    def exterior(self,s,xyz):
        return self.disk(s,xyz)

    def collar(self,s,rim,xyz,*,rho=None):
        """The Y jet exists at the entire curved rim, even at x=0."""
        r,X,B=_collar(rim,xyz)
        if r.pair!=self.atlas.pair:raise ValueError('different portal pair')
        if rho is None:rho=r.meridian(X)[1]
        inv=1./r.pair.R
        phi=X[...,2]*inv
        u,v=np.sin(phi),np.cos(phi)*inv
        Y=rho[...,0]*u
        d=np.zeros(Y.shape+(4,))
        dd=np.zeros(Y.shape+(4,4))
        d[...,1:3]=rho[...,1:3]*u[...,None]
        d[...,3]=rho[...,0]*v
        dd[...,1:3,1:3]=bridge._jet(rho)[1]*u[...,None,None]
        dd[...,1:3,3]=dd[...,3,1:3]=rho[...,1:3]*v[...,None]
        dd[...,3,3]=-Y*inv**2
        return self.jet(s,Y,d@B,at.tensor(dd,B))

    def disk_event(self,s,xyz,host=0):
        """To a physical disk event, optionally boosted to a laboratory bank."""
        t,J,K=self.disk(s,xyz)
        E,L,M=self.atlas.event(t,_array(xyz),host)
        return E,*compose(L,M,J,K)

    def collar_event(self,s,rim,xyz,host):
        """To a bank on a genuine overlap, in physical or lattice coordinates."""
        t,J,K=self.collar(s,rim,xyz)
        r,X,B=_collar(rim,xyz)
        # Apply the transverse tilt exactly once for a sliced Rim too.
        if r.slicing is not None:r=bridge.Rim(self.atlas)
        E,L,M=r.event(t,X,host)
        M=np.einsum('...ijk,ja,kb->...iab',M,B,B,optimize=True)
        return E,*compose(L@B,M,J,K)

    def lab_event(self,s,xyz):
        """Full lab event and jet from the transverse-tilted vacuum grid."""
        if __package__:from . import impact_bridge_exterior_map as mapping
        else:import impact_bridge_exterior_map as mapping
        X=_array(xyz)
        t,J,K=self.exterior(s,X)
        r=bridge.Rim(slicing=self)
        p=r.pair
        w=np.broadcast_to(X[...,2],t.shape)
        y=p.gamma*(.5*p.d-p.v*self.atlas.clock(t))
        if np.any(y<mapping.limit(r)):raise ValueError('overlapping axial clock ramps')
        f,d,b,_=np.moveaxis(mapping.profile(r,abs(w)-y).reshape(t.shape+(4,)),-1,0)
        sig=np.where(w<0.,-1.,1.)
        col=np.zeros(t.shape+(4,))
        col[...,0],col[...,3]=-p.gamma*p.v,sig*p.gamma*p.v**2
        row=np.zeros_like(col)
        row[...,0],row[...,3]=p.gamma**2*p.v,sig
        # Lateral suppression of the opposite mouth's axial clock in
        # distant vacuum. Keep its mixed spatial and time derivatives.
        lo,hi=mapping.lateral(r)
        cut,dc,ddc=bridge._outer_blend(-sig*X[...,0],lo,hi-lo)
        slope=((1.-cut)*d)[...,None]*row
        slope[...,1]+=sig*dc*f
        hess=((1.-cut)*b)[...,None,None]*row[...,None,:]*row[...,None]
        mixed=(sig*dc*d)[...,None]*row
        hess[...,1,:]+=mixed
        hess[...,:,1]+=mixed
        hess[...,1,1]-=ddc*f
        L=np.diag([p.gamma,1.,1.,1./p.gamma])+col[...,None]*slope[...,None,:]
        M=col[...,None,None]*hess[...,None,:,:]
        f=f*(1.-cut)
        E=np.empty_like(col)
        E[...,0]=self.atlas.clock(t)+col[...,0]*f
        E[...,1:3]=X[...,:2]
        E[...,3]=w/p.gamma+col[...,3]*f
        if self.overlap and np.any(abs(w)+y<self.atlas.shoulder):
            j,Q,add,dg,ddg,_=mapping.opposite(r,w.ravel(),y.ravel(),sig.ravel(),
                                               np.broadcast_to(X[...,0],t.shape).ravel())
            E.reshape(-1,4)[j]+=Q*add[:,None]
            L.reshape(-1,4,4)[j]+=Q[:,:,None]*dg[:,None,:]
            M.reshape(-1,4,4,4)[j]+=Q[:,:,None,None]*ddg[:,None,:,:]
            if np.any(np.linalg.det(L.reshape(-1,4,4)[j])<=0.):
                raise ValueError('reversed exterior clock')
        return E,*compose(L,M,J,K)
