"""Eight-corner variational quadrature of the stationary periodic rim.

Use a trilinear material map in each reference brick. A vertex has one
canonical momentum and velocity, with up to eight incident one-sided
deformation gradients. The Legendre map is averaged before inversion.
Each corner stress acts through its own three edges, including the
periodic seam. Only the direction supplied to geometric contact uses
the collocated gradient from the original rim.
"""
from dataclasses import dataclass
import math
import numpy as np
if __package__:
    from . import impact_stationary_solid as base,impact_stationary_envelope as contact
    from .impact_stationary_device import device_for
else:
    import impact_stationary_solid as base,impact_stationary_envelope as contact
    from impact_stationary_device import device_for

mat,State,clock=base.mat,base.State,base.clock


@dataclass
class Stage(base.Stage):
    mass:mat.Mass


def _hats(nodes,rim):
    """Integral of the two linear endpoint hats on each open interval."""
    q,w=np.polynomial.legendre.leggauss(12)
    s=.5*(1.+q)
    d=np.diff(nodes)[:,None]
    c=np.cos((nodes[:-1,None]+s*d)/rim.h)
    b=np.pi/2.-c
    parts=[]
    for hat in (1.-s,s):
        h=.5*d*w*hat
        parts.append(tuple((h*t).sum(1) for t in (1.,c,b,b*b)))
    return parts


def _blocks(nodes,rim):
    """Partition the original measure B*(1+B*Z/D) over incident cells."""
    terms=_hats(nodes,rim)
    total=np.zeros((len(nodes),len(nodes)))
    faces=slice(0,-1),slice(1,None)
    parts=[]
    for i,x in enumerate(faces):
        for j,y in enumerate(faces):
            _,_,b,b2=terms[i]
            unit,z,_,_=terms[j]
            V=np.outer(b,unit)+np.outer(b2,z)/rim.D
            total[x,y]+=V
            parts.append((x,y,V))
    # Both halves of the azimuthal hat have equal volume.
    return tuple((x,y,k,(.5*V/total[x,y])[...,None])
                 for x,y,V in parts for k in (0,1))


class Solid(base.Solid):
    def __init__(self,grid,frame,*,n=None,grading=0.,surface=None):
        super().__init__(grid,frame,n=n,grading=grading,surface=surface)
        self.blocks=_blocks(self.nodes,self.rim)
        self.hx=np.diff(self.nodes)[None,:,None,None,None]
        self.hy=np.diff(self.nodes)[None,None,:,None,None]
        self.force0=self.adjoint(tuple(self.ref.dQ[:,i,j] for i,j,_,_ in self.blocks))+self.body0
        # Establish the cold scatter and thermal roundoff reference in the
        # same summation order used by the moving material.
        X,P,e=self.state0
        g=np.broadcast_to(self.g0,X.shape[:-1]+(4,4))
        Q=self.corners(X)
        mass=self._mass(g,Q,e)
        v,a,_=self._action(g,Q,P,e,mass,False)
        self.vround=v-self.bias
        self.cold=self.weight[...,None,None]*a.dg
        self.device=device_for(self)

    def corners(self,X):
        D=X-self.xyz
        ex=np.diff(D,axis=1)/self.hx
        ey=np.diff(D,axis=2)/self.hy
        ez=(np.roll(D,-1,axis=3)-D)/self.dx
        seam=(ez,np.roll(ez,1,axis=3))
        out=[]
        for i,j,k,_ in self.blocks:
            q0=self.Q0[i,j]
            columns=np.stack((ex[:,:,j],ey[:,i],seam[k][:,i,j]),axis=-1)
            q=q0+columns*q0.diagonal(axis1=-2,axis2=-1)[...,None,:]
            if not np.all(mat._dot(np.cross(q[...,0],q[...,1]),q[...,2])>0.):
                raise ArithmeticError('folded trilinear material corner')
            out.append(q)
        return tuple(out)

    def adjoint(self,derivatives):
        """Exact transpose of the incident edge gradients with label measure."""
        n,z=self.n,self.nz
        fx=np.zeros((2,n-1,n,z,3))
        fy=np.zeros((2,n,n-1,z,3))
        fz=np.zeros((2,n,n,z,3))
        for (i,j,k,a),dQ in zip(self.blocks,derivatives):
            scale=self.Q0[i,j].diagonal(axis1=-2,axis2=-1)
            d=dQ*(a*self.vol[i,j])[...,None,None]*scale[...,None,:]
            fx[:,:,j]+=d[...,0]
            fy[:,i]+=d[...,1]
            fz[:,i,j]+=np.roll(d[...,2],-1,axis=3) if k else d[...,2]
        fx/=self.hx
        fy/=self.hy
        f=(np.roll(fz,1,axis=3)-fz)/self.dx
        f[:,1:]+=fx
        f[:,:-1]-=fx
        f[:,:,1:]+=fy
        f[:,:,:-1]-=fy
        return f/self.vol[...,None]

    def _mass(self,g,Q,e):
        D=np.zeros(e.shape+(3,3))
        b=np.zeros(e.shape+(3,))
        r=np.zeros_like(e)
        for (i,j,_,a),q in zip(self.blocks,Q):
            d,c,h=mat.mass_terms(g[:,i,j],q,self.w[i,j],self.coeff[i,j],self.sign,
                                 heat=e[:,i,j])
            D[:,i,j]+=a[...,None,None]*d
            b[:,i,j]+=a[...,None]*c
            r[:,i,j]+=a*h
        return mat.Mass(D,b,r)

    def mass_terms(self,X,g,heat):
        return self._assemble(X,g,heat)[1]

    def _assemble(self,X,g,e):
        if self.device is not None:
            return self.device.mass(self,X,g,e)
        Q=self.corners(X)
        return Q,self._mass(np.broadcast_to(g,X.shape[:-1]+(4,4)),Q,e)

    def _finish(self,g,X,Q,P,e,mass,force):
        if self.device is not None:
            vel,tau=self.device.inverse(Q,P,mass)
            result=self.device.finish(Q,vel,tau,e,force)
            if result is not None:
                a,f,info=result
                info.update(self.device.cells(Q,vel))
                info['rate']=max(info['rate'],info['cell_rate'])
                return vel.get(),a,f,info
            # A large boost needs the Gram formulation of the action.
            v,proper=vel.get(),tau.get()
            Q=self.corners(X)
        else:
            v,proper=mat._kernels.kinematics(g,P,*mass)
        v,a,f=self._action_at(g,Q,v,proper,e,force)
        return v,a,f,self._bounds(g,X,v,Q)

    def _action(self,g,Q,P,e,mass,force=True):
        # Retain the proper clock supplied by the same Legendre inversion
        # used by mat.canonical for the large-boost branch.
        v,proper=mat._kernels.kinematics(g,P,*mass)
        return self._action_at(g,Q,v,proper,e,force)

    def _action_at(self,g,Q,v,proper,e,force):
        result=mat.State(np.zeros_like(e),np.zeros_like(v),np.zeros(v.shape+(3,)),
                         np.zeros_like(g))
        gradients=[]
        for (i,j,_,a),q in zip(self.blocks,Q):
            args=(g[:,i,j],q,v[:,i,j],self.w[i,j],self.coeff[i,j],self.sign)
            value=mat.State(*mat._kernels.evaluate(*args,proper[:,i,j],e[:,i,j]))
            result.L[:,i,j]+=a*value.L
            result.p[:,i,j]+=a[...,None]*value.p
            result.dQ[:,i,j]+=a[...,None,None]*value.dQ
            result.dg[:,i,j]+=a[...,None,None]*value.dg
            if force:gradients.append(value.dQ-self.ref.dQ[:,i,j])
        return v,result,self.adjoint(gradients) if force else None

    def _bounds(self,g,X,v,Q):
        gamma,gi,beta,a2,detg=mat._metric(g)
        z=v+beta
        v2=mat._dot(z,mat._mv(gamma,z))/a2
        if not np.all(v2<1.):raise ArithmeticError('noncausal trilinear material')
        lapse=a2*(1.-v2)
        volume=np.sqrt(detg*a2/lapse)
        det=proper=math.inf
        rate=0.
        for (i,j,_,_),q in zip(self.blocks,Q):
            inv,jac=mat._inverse(q)
            det=min(det,float(jac.min()))
            proper=min(proper,float(np.min(jac*volume[:,i,j])))
            A=self.Q0[i,j]@inv
            A[...,0,:]/=self.hx
            A[...,1,:]/=self.hy
            A[...,2,:]/=self.dx
            r=abs(mat._mv(A,z[:,i,j])).sum(-1)
            r+=np.sqrt(a2[:,i,j]*abs(A@gi[:,i,j]@A.swapaxes(-1,-2)).sum((-2,-1)))
            rate=max(rate,float(r.max()))
        cells=self.cell_rates(X,v)
        return dict(rate=max(rate,cells['cell_rate']),min_clock=float(lapse.min()),
                    max_speed=float(np.sqrt(v2.max())),min_det=det,min_proper_volume=proper,
                    **cells)

    def _direction(self,X):
        if self.device is None:return self.deformation(X)[0]
        return self.device.direction(self,X)

    def evaluate(self,state,sample,t=0.):
        X,P,e=state
        points=self.positions(X).reshape(-1,3)
        G=np.empty((len(points),4,4))
        J=None
        for first in range(0,len(points),8192):
            k=slice(first,first+8192)
            g,d=base.local._sample(sample,t,points[k])
            G[k]=g
            if J is None:J=np.empty((len(points),)+d.shape[1:])
            J[k]=d
        G=G.reshape(X.shape[:-1]+(4,4))
        J=J.reshape(X.shape[:-1]+J.shape[1:])
        Q,mass=self._assemble(X,G,e)
        v,a,f,info=self._finish(G,X,Q,P,e,mass,True)
        H=mat._dot(v,P)-a.L
        f+=np.einsum('...ij,...kij->...k',a.dg,J[...,-3:,:,:])-self.body0
        if not np.isfinite(f).all():raise ArithmeticError('invalid element force')
        power=None
        if J.shape[-3]==4:
            power=-base._sum(self.vol*np.einsum('...ij,...ij->...',a.dg,J[...,0,:,:]))
        info.update(t=float(t),energy=self._energy(state,H).tolist(),
                    heat=base._sum(self.vol*e).tolist(),
                    metric_power=None if power is None else power.tolist())
        direction=self._direction(X)
        return Stage(G,direction,v,f,H,a,info['rate'],info,self.weight,mass)

    def wave(self,state,g,Q,dt,rate=.25,*,mass=None,**kwargs):
        if mass is None:mass=self.mass_terms(state[0],g,state[2])
        return super().wave(state,g,Q,dt,rate,mass=mass,**kwargs)

    def advance(self,state,sample,t,dt,*,memory=None,heat_rate=.25,heat_length=.0004,
                initial=None,deposit=None,transfer=None,flux=None,work=None):
        h=.5*dt
        if not (t<t+h<t+dt<math.inf and 0.<=heat_rate<math.inf and
                (heat_length is None or 0.<heat_length<math.inf)):
            raise ValueError('invalid step or wave parameters')
        stage=self.evaluate(state,sample,t) if initial is None else initial
        if stage.report['t']!=t:raise ValueError('stale element stage')
        start=stage.report
        left,L,memory=contact.drift(self,h,state,stage.g,stage.Q,stage.velocity,
                             self.surface,memory=memory,mass=stage.mass)
        X,P,e=left
        mid=State(X,P+h*stage.force,e)
        del stage,initial
        stage=self.evaluate(mid,sample,t+h)
        middle=stage.report
        if deposit is not None:deposit(t+h,mid,stage)
        before=State(X,P+dt*stage.force,e)
        pred=X+h*stage.velocity
        del stage,mid,left
        Q=self._direction(pred)
        g=base.local._values(sample,t+dt,self.positions(pred))
        pair,mass=self._assemble(pred,g,e)
        v=(mat.invert(g,before.P,*mass) if self.device is None
           else self.device.inverse(pair,before.P,mass)[0].get())
        del pair
        end,R,memory=contact.drift(self,h,before,g,Q,v,self.surface,memory=memory,mass=mass)
        del Q,g,v,pred,before,mass
        X,P,e=end
        g=base.local._values(sample,t+dt,self.positions(X),keep=True)
        Q,mass=self._assemble(X,g,e)
        direction=self._direction(X)
        new,waves=self.wave(end,g,direction,dt,heat_rate,length=heat_length,
                            transfer=transfer,flux=flux,work=work,mass=mass)
        mass=mat.Mass(mass.D,mass.b,mass.r+self.sign*(new.heat-e))
        v,a,_,out=self._finish(g,X,Q,new.P,new.heat,mass,False)
        for key in ('min_clock','min_det','min_proper_volume','cell_volume_lower','cell_corner_ratio'):
            out[key]=min(out[key],start[key],middle[key])
        for key in ('max_speed','rate','cell_rate'):
            out[key]=max(out[key],start[key],middle[key])
        energy=self._energy(new,mat._dot(v,new.P)-a.L)
        power=middle['metric_power']
        out.update(t=float(t+dt),dt=float(dt),cfl=float(out['rate']*dt),
                   cell_certified=out['cell_volume_lower']>0.,
                   energy=energy.tolist(),heat=base._sum(self.vol*new.heat).tolist(),waves=waves,
                   metric_work=None if power is None else (dt*np.asarray(power)).tolist(),
                   energy_defect=None if power is None else
                       (energy-start['energy']-dt*np.asarray(power)).tolist(),
                   events=[len(r['events']) for r in L+R],gap=min(r['gap'] for r in L+R),
                   unresolved_depth=max(r['unresolved_depth'] for r in L+R),
                   error=max(r['error'] for r in L+R),
                   impulse=[a['impulse']+b['impulse'] for a,b in zip(L,R)])
        return new,(L,R),memory,out
