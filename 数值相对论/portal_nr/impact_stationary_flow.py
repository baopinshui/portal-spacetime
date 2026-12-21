"""A common axial flow on the portal atlas at handoff.

The spatial chart labels remain identical on the handoff slice. Extend
them with a C3 axial velocity in exterior (s,X,Y,w). Close to either
mouth it follows the grid speed exactly, so both disk traces and every
point lacking a Cartesian image have zero local velocity. In the gap it
is odd in w. In distant vacuum it vanishes. Chart transitions are thus
stationary through the second jet without using derivatives of the
steep parts of the tilted clock to choose the velocity.
"""
import numpy as np
if __package__:
    from .impact_stationary_tensor import material_frame
    from . import impact_stationary_map as base
    from . import impact_stationary_support as support
    from .impact_stationary_map import transform,time_pair,material,transition
else:
    from impact_stationary_tensor import material_frame
    import impact_stationary_map as base
    import impact_stationary_support as support
    from impact_stationary_map import transform,time_pair,material,transition


def _receiver(J,H,remote):
    """Express a flow at a donor point in the receiver's spatial labels."""
    A,B=remote
    L=base.mat._inverse(J[:,1:,1:])[0]
    n=np.ones((len(J),4))
    n[:,1:]=base.mat._mv(L,A[:,1:,0]-J[:,1:,0])
    R=np.einsum('nijk,nk->nij',H[:,1:],n)
    grad=L@(B[:,1:,0,1:]@J[:,1:,1:]-R[:,:,1:])
    acc=base.mat._mv(L,B[:,1:,0,0]-base.mat._mv(R,n))
    return n[:,1:],grad,acc


class Frame(base.Frame):
    """Same interface as the normal frame, with an exterior axial flow.

    The reference generally has a nonzero shift. Both the value and all
    mixed spatial derivatives are retained by spatial() and anchor().
    """
    _normal=False
    axial_ramp=None
    single_bank=False
    inertial=0.

    def _axial(self,s,y,z,side,X):
        """Return dz/ds, partial_Y, partial_z and the material acceleration.

        w=z+side*W. The exterior itself uses side=0. W_s=-k is constant,
        so a_collar = a_exterior for fixed transverse coordinates.
        """
        r=self.rim
        p=r.pair
        k=p.gamma**2*p.v
        W=base.mp.W(r,s,y)
        Wy=0. if r.slicing is None else -k*r.slicing.profile(y)[1]
        w=z+side*W
        width=W-r.atlas.core
        if np.any(width<=0.):raise ValueError('mouth plateaux do not leave an axial overlap')
        u=w/width
        inside=abs(u)<1.
        a=np.where(inside,u,0.)
        # The odd C3 polynomial has exact constant extensions on both
        # sides. Its derivative is proportional to (1-u^2)^3.
        if self.axial_ramp is None:
            b=a*a
            P=np.where(inside,a*(35.-b*(35.-b*(21.-5.*b)))/16.,np.sign(u))
            dP=np.where(inside,(35./16.)*(1.-b)**3/width,0.)
        else:
            # Integrate a quintic fall-off of the slope. A broad central
            # plateau resolves almost uniform deformation on coarse meshes.
            delta=self.axial_ramp
            x=np.where(abs(a)>1.-delta,(abs(a)-(1.-delta))/delta,0.)
            I=abs(a)-delta*x**4*(2.5+x*(x-3.))
            P=np.where(inside,np.sign(a)*I/(1.-.5*delta),np.sign(u))
            dP=np.where(inside,(1.-x**3*(10.+x*(6.*x-15.)))/((1.-.5*delta)*width),0.)
        T,dT,_=base.bridge._outer_blend(abs(w)-W,p.a,1.5*p.a)
        Ux=np.zeros_like(P)
        if self.single_bank:
            # Where the opposite mouth has no disk there is no gap
            # to contract. Continue the one physical bank across w=0.
            lo,hi=base.mp.lateral(r)
            t,dt,_=base.bridge._outer_blend(abs(X),lo,hi-lo)
            Ux=-k*dt*np.sign(X)*(np.sign(X)-P)*(1.-T)
            P=P+t*(np.sign(X)-P)
            dP=dP*(1.-t)
        U=-k*P*(1.-T)
        Uw=-k*(dP*(1.-T)-P*dT*np.sign(w))
        UW=k*(a*dP*(1.-T)-P*dT)
        return U+side*k,Ux,(UW+side*Uw)*Wy,Uw,U*Uw-k*UW

    def _collar(self,s,x,mask,J,H,prepared=None):
        r=self.rim
        p=r.pair
        X=x@self.grid.basis[1:,1:] if prepared is None else prepared.physical
        _,rho,xi,valid=r.meridian(X) if prepared is None else prepared.meridian
        # No Cartesian inverse through the curved core. On its boundary
        # the axial flow is already exactly at rest in local coordinates.
        sel=valid&~mask&(abs(xi[:,0])>r.atlas.core)
        if sel.any():
            a,z=rho[sel],xi[sel]
            phi=X[sel,2]/p.R
            sn=np.sin(phi)
            side=np.where(X[sel,0]<0.,-1.,1.)
            V,Lx,Y,Z,A=self._axial(s,a[:,0]*sn,z[:,0],side,a[:,0]*np.cos(phi)+side*p.b*.5)
            # phi and rho stay fixed. Differentiate the 2x2 meridian
            # map in metres and retain the numerical azimuthal scaling.
            det=a[:,1]*z[:,2]-a[:,2]*z[:,1]
            if not np.all(np.isfinite(det)&(det!=0.)):
                raise ValueError('singular meridian on axial overlap')
            L=np.stack((z[:,2],-a[:,2],-z[:,1],a[:,1]),axis=-1).reshape(-1,2,2)
            L/=det[:,None,None]
            v=L[:,:,1]*V[:,None]
            dh=np.stack((base.bridge._jet(a)[1],base.bridge._jet(z)[1]),axis=1)
            d=-np.einsum('nijk,nk->nij',dh,v)
            d[:,1]+=Z[:,None]*z[:,1:3]+(Y*sn+Lx*np.cos(phi))[:,None]*a[:,1:3]
            grad=np.empty((len(a),2,3))
            grad[:,:,:2]=L@d
            az=(Y*np.cos(phi)-Lx*sn)*a[:,0]*self.grid.basis[3,3]/p.R
            grad[:,:,2]=L[:,:,1]*az[:,None]
            acc=L[:,:,1]*A[:,None]-base.mat._mv(L,np.einsum('nijk,nj,nk->ni',dh,v,v))
            J[sel,1:3,0]=v
            H[sel,1:3,0,1:]=H[sel,1:3,1:,0]=grad
            H[sel,1:3,0,0]=acc
        if self.inertial:
            # Outside both physical rims the same flat laboratory
            # translation is admissible on every overlap.
            sel=valid&~mask&(abs(rho[:,0]*np.sin(X[:,2]/p.R))>p.R+p.a)
            if sel.any():
                A=np.empty((sel.sum(),4,4))
                D=np.empty((len(A),4,4,4))
                y=np.empty(len(A))
                for side in (-1,1):
                    j=X[sel,0]*side>0.
                    if not j.any():continue
                    E,B,C=r.event(s,X[sel][j],side)
                    A[j]=B@self.grid.basis
                    D[j]=base.at.tensor(C,self.grid.basis)
                    y[j]=E[:,2]
                self._inertial(y,A,D,sel,J,H)
        if mask.any():
            # The receiver here belongs to the opposite disk, possibly
            # past its cut. Use that actual event and both clock jets.
            transfer=base.inset.jets(self.grid,s,x[mask]) if prepared is None else prepared.transfer
            P,B,D=transfer[:3]
            P,B,D=support.continue_disk(r,s,np.sign(x[mask,0]),P,B,D)
            remote=self._jet(1,s,P,False,None,1.,None,None)
            v,grad,acc=_receiver(B,D,remote)
            J[mask,1:,0]=v
            H[mask,1:,0,1:]=H[mask,1:,1:,0]=grad
            H[mask,1:,0,0]=acc

    def _inertial(self,y,A,D,sel,J,H):
        """Fade the handoff congruence into the lab's inertial flow.

        A,D are the first and second derivatives of the lab event. For
        n = gamma d/dT, d_i n = -A^-1 (d_i A) n. Both the mixed jet and
        the acceleration of the blended vector enter the Cauchy data.
        """
        p=self.rim.pair
        w,dw,_=base.bridge._outer_blend(abs(y),p.R+p.a,self.inertial)
        inv=np.linalg.inv(A)
        n=inv[:,:,0]*p.gamma
        dn=-inv@np.einsum('nijk,nj->nik',D,n)
        old=J[sel,:,0]
        do=H[sel,:,0,:]
        do[:,:,0]-=base.mat._mv(do[:,:,1:],old[:,1:])
        mix=old+w[:,None]*(n-old)
        d=do+w[:,None,None]*(dn-do)
        d+=base.mat._outer(n-old,(np.sign(y)*dw)[:,None]*A[:,2])
        J[sel,:,0]=mix
        H[sel,:,0,1:]=H[sel,:,1:,0]=d[:,:,1:]
        H[sel,:,0,0]=base.mat._mv(d,mix)

    def _jet(self,chart,s,x,opposite,mask,k,g,dg,prepared=None):
        J=np.broadcast_to(np.eye(4),(len(x),4,4)).copy()
        H=np.zeros((len(x),4,4,4))
        J[:,0,0]=k
        if chart==0:
            self._collar(s,x,mask,J,H,prepared)
        else:
            side=0.
            if chart in (1,2,'central'):
                side=np.where(x[:,2]>=0.,1.,-1.)*(1. if chart==2 else -1.)
                side=np.where(opposite,-side,side)
            # For the outer contact patch w=gamma Z and t=gamma s.
            v,dx,y,z,a=self._axial(s,x[:,1],k*x[:,2],side,x[:,0]+side*.5*self.rim.pair.b)
            H[:,3,0,1]=H[:,3,1,0]=dx/k
            J[:,3,0]=v/k
            H[:,3,0,2]=H[:,3,2,0]=y/k
            H[:,3,0,3]=H[:,3,3,0]=z
            H[:,3,0,0]=a/k
            if chart==3 and self.inertial:
                sel=abs(x[:,1])>self.rim.pair.R+self.rim.pair.a
                if sel.any():
                    _,L,K=self.rim.slicing.lab_event(s,x[sel])
                    self._inertial(x[sel,1],L,K,sel,J,H)
        return J,H

    def collar_value(self,x):
        """Only the value, on the same physical branch as spatial(0,x)."""
        return self._evaluate(0,x,False,None,'value')[0]

    def _spatial(self,chart,x,opposite,mask,k,g,dg,prepared=None):
        J,H=self._jet(chart,self.s0,x,opposite,mask,k,g,dg,prepared)
        if prepared is not None and dg is not None:return material_frame(g,dg,J,H)
        G=base.at.tensor(g,J)
        if dg is None:return (G,)
        d=base.at.tensor(dg[:,1:],J[:,None])
        # The only changing column at the handoff is column zero.
        c=H[:,:,0,1:].swapaxes(-1,-2)@(g@J)
        d[:,:,0,:]+=c
        d[:,:,:,0]+=c
        return G,d
