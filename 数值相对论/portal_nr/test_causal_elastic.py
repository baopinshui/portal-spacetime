"""Verify the causal material kernels by varying the *original* action on CPU.

The reference includes both signs, quarter cells, the curved moving dual-cell
stencil, a time-dependent metric and the full 12 J dust term. No evolution.
Running this module as a script writes causal_elastic_check.json next to it.
"""
import itertools
import json
from pathlib import Path

import numpy as np
import geometry


I,J=np.triu_indices(4)
EPS=1.e-24


def diff(func,h=.0003):
    return (8*(func(h)-func(-h))-(func(2*h)-func(-2*h)))/(12*h)


def hat(lo,hi):
    # Two exact trapezoids on the rising and falling sides. Endpoints of
    # a translated material cell move together under displacement variation.
    a,b=np.maximum(-1.,lo),np.minimum(hi,0.)
    c,d=np.maximum(0.,lo),np.minimum(hi,1.)
    left,right=np.maximum(0.,b-a),np.maximum(0.,d-c)
    return .5*((2+a+b)*left+(2-c-d)*right)/(hi-lo),(left-right)/(hi-lo)


class Action:
    def __init__(self,q,coef):
        self.q=q
        self.ds=np.array([q.dx,q.dy,q.dz])
        self.idx=np.arange(2*q.mn)
        self.ph,self.x,self.y,self.z=np.unravel_index(self.idx,(2,*q.body))
        self.sign=1.-2*self.ph
        b,p,r0,r1,r2,self.w,self.vol=coef[:,self.x,self.y]
        self.scale=np.stack((np.ones_like(b),b,p),axis=1)
        self.W=2*np.stack((r0,r1,r2),axis=1)
        self.nb=np.empty((len(self.idx),2,3),int)
        for s,d in enumerate((-1,1)):
            for j,i in enumerate((self.x,self.y,self.z)):
                ids=[self.ph,self.x,self.y,self.z]
                ids[j+1]=(i+d)%q.body[j]
                address=np.ravel_multi_index(tuple(ids),(2,*q.body))
                if j<2:address[(i+d<0)|(i+d>=q.body[j])]=-1
                self.nb[:,s,j]=address
        # At a face, count the available one-sided tensor twice. This gives
        # eight equal weights at every point including material corners.
        side=np.array(list(itertools.product((0,1),repeat=3)))
        valid=self.nb[self.idx[:,None,None],side,np.arange(3)]>=0
        self.select=(self.idx[:,None,None],np.where(valid,side,1-side),np.arange(3))

    def edges(self,field):
        return ((field[self.nb]-field[:,None,None,:])/
                (np.array([-1,1])[None,:,None,None]*self.ds[None,None,:,None]))

    def sample(self,field,u):
        q=self.q
        g,grad=geometry.metric(q.rx[self.x]+u[:,0],q.ry[self.y]+u[:,1],q.D)
        P=np.zeros((4,4,4,len(u)))
        P[1:3]=grad
        shift=u/self.ds
        step=np.floor(shift+[.5,.5,0.]).astype(int)
        center=step+np.stack((self.x+q.ox,self.y+q.oy,self.z),axis=1)
        x,y,z=(shift-step).T
        def weights(f,k,n,h):
            d=f[None,:]-np.arange(-1,2)[:,None]
            lo=d-.5*(k>0)
            hi=d+.5*(k<n-1)
            a,b=hat(lo,hi)
            return a,b/h
        wx,dx=weights(x,self.x,q.mx,q.dx)
        wy,dy=weights(y,self.y,q.my,q.dy)
        wz=np.stack([-.5*z*(1-z)**2,1-2.5*z**2+1.5*z**3,
                     .5*z+2*z**2-1.5*z**3,-.5*z**2*(1-z)])
        dz=np.stack([-.5+2*z-1.5*z**2,-5*z+4.5*z**2,
                     .5+4*z-4.5*z**2,-z+1.5*z**2])/q.dz
        records=[]
        vals=np.zeros((5,10,len(u)))
        for i,j,k in itertools.product(range(3),range(3),range(4)):
            a,b,c=(center+[i-1,j-1,k-1]).T
            c%=q.c.nz
            w=wx[i]*wy[j]*wz[k]
            nodal=field[:,a,b,c]
            vals[0]+=w*nodal[:10]
            vals[1]+=w*nodal[10:]
            vals[2]+=dx[i]*wy[j]*wz[k]*nodal[:10]
            vals[3]+=wx[i]*dy[j]*wz[k]*nodal[:10]
            vals[4]+=wx[i]*wy[j]*dz[k]*nodal[:10]
            records.append((np.ravel_multi_index((a,b,c),q.shape),w))
        g[I,J]+=vals[0]
        g[J,I]=g[I,J]
        P[:,I,J]+=vals[1:]
        P[:,J,I]=P[:,I,J]
        return g.transpose(2,0,1),P.transpose(3,0,1,2),records

    def lagrangian(self,g,v,E,*,strain=False):
        # Build spacetime label gradients explicitly. The CUDA kernel instead
        # uses a reduced pullback and analytic contractions for these variations.
        F=np.eye(3)+E[self.select].swapaxes(-1,-2)
        projection=np.concatenate((-v[:,:,None],np.broadcast_to(np.eye(3),(len(v),3,3))),axis=2)
        labels=self.scale[:,None,:,None]*(np.linalg.inv(F)@projection[:,None])
        B=labels@np.linalg.inv(g)[:,None]@labels.swapaxes(-1,-2)
        if strain:return B
        density=np.sqrt(np.linalg.det(B))
        pre=.25*np.einsum('ni,nqii->nq',self.W,B)
        elastic=1.5*(np.trace(B,axis1=2,axis2=3)+density**2-4*density)
        potential=self.sign[:,None]*pre+self.w[:,None]*(12*density+elastic)
        weight=self.vol*np.sqrt(-np.linalg.det(g))/self.scale.prod(axis=1)
        return -weight*(np.linalg.det(F)*potential).mean(axis=1)

    def momentum(self,g,v,E):
        return np.stack([self.lagrangian(g,v+1j*EPS*e,E).imag/EPS for e in np.eye(3)],axis=1)

    def reference(self,field,mat,*,static=False):
        u,v=mat.reshape(6,-1)[:3].T,mat.reshape(6,-1)[3:].T
        g,P,records=self.sample(field,u)
        E=self.edges(u)
        up=np.zeros_like(g)
        for i,j in zip(I,J):
            h=np.zeros((4,4),complex)
            h[i,j]=h[j,i]=1j*EPS
            up[:,i,j]=up[:,j,i]=(2 if i==j else 1)*self.lagrangian(g+h,v,E).imag/EPS
        local=.5*np.einsum('nij,naij->na',up,P[:,1:])
        flux=np.zeros_like(E)
        force=local.copy()
        for s,j in np.ndindex(2,3):
            for i in range(3):
                h=np.zeros((2,3,3),complex)
                h[s,j,i]=1j*EPS
                flux[:,s,j,i]=self.lagrangian(g,v,E+h).imag/EPS
            other=self.nb[:,s,j]
            valid=other>=0
            pair=flux[valid,s,j]*(2*s-1)/self.ds[j]
            force[valid]-=pair
            np.add.at(force,other[valid],pair)
        if static:return force
        Edot=self.edges(v)
        gdot=P[:,0]+np.einsum('na,naij->nij',v,P[:,1:])
        transport=diff(lambda t:self.momentum(g+t*gdot,v,E+t*Edot))
        mass=np.stack([diff(lambda t:self.momentum(g,v+t*e,E)) for e in np.eye(3)],axis=2)
        stress=(g@up@g)[:,I,J]*self.sign[:,None]
        deposited=np.zeros((self.q.gn,10))
        for indices,weights in records:np.add.at(deposited,indices,weights[:,None]*stress)
        B=self.lagrangian(g,v,E,strain=True)
        assert np.linalg.eigvalsh(B).min()>0
        assert np.linalg.eigvalsh(.5*(mass+mass.transpose(0,2,1))).min()>0
        # Independent check of the stage diagnostics, including the moving
        # label-grid light cone. Use the spatial metric for the latter.
        C=(3+self.sign[:,None]*self.W/(2*self.w[:,None]))[:,:,None]*np.eye(3)
        L=np.linalg.cholesky(B)
        eig=np.linalg.eigvalsh(L.swapaxes(-1,-2)@C[:,None]@L)
        d=np.linalg.det(B)
        low=eig[...,0]
        high=eig[...,2]+3*d
        minv=(low/(low+3*d+6*np.sqrt(d))).min(axis=1)
        maxv=(high/(high+6*np.sqrt(d))).max(axis=1)
        invspace=np.linalg.inv(g[:,1:,1:])
        shift=(invspace@g[:,1:,0,None])[:,:,0]
        lapse=np.sqrt((shift*g[:,1:,0]).sum(axis=1)-g[:,0,0])
        a=np.linalg.inv(np.eye(3)+E[self.select].swapaxes(-1,-2))/self.ds[:,None]
        advection=np.linalg.norm((a@(shift+v)[:,None,:,None])[...,0],axis=2)
        speed=np.sqrt(np.trace(a@invspace[:,None]@a.swapaxes(-1,-2),axis1=2,axis2=3))
        cfl=self.q.dt*(advection+lapse[:,None]*speed).max(axis=1)
        # CPU octants use x as the high bit, GPU face slots use the z
        # direction as the high bit. Both actually available signs at
        # a missing boundary map to the same inward one-sided edge.
        xface=(self.x==0)|(self.x==self.q.mx-1)
        yface=(self.y==0)|(self.y==self.q.my-1)
        tri=np.triu_indices(3)
        def packed(mask,slots):
            return B[mask][:,slots][...,tri[0],tri[1]]
        return dict(inertia=mass,stress=stress,deposit=deposited,local=local-transport,
                    flux=flux.swapaxes(2,3),force=force-transport,
                    min_speed_sq=minv,max_speed_sq=maxv,material_cfl=cfl,
                    x_faces=packed(xface & ~yface,[0,2,1,3]),
                    y_faces=packed(yface & ~xface,[0,4,1,5]),
                    corners=packed(xface & yface,[0,1]),
                    strain=np.max(np.sum((B-np.eye(3))**2,axis=(2,3)),axis=1))


def data(a):
    q=a.q
    rng=np.random.default_rng(2817)
    field=rng.normal(scale=.009,size=(20,*q.shape))
    field[1:4]+=np.array([.065,-.04,.028])[:,None,None,None]
    field[10:]*=2.
    mat=rng.normal(scale=.003,size=(6,len(a.idx)))
    # Different affine compression and shear of the two bodies. Some
    # material faces cross grid knots, and both cross the angular seam.
    x,y=q.rx[a.x],q.ry[a.y]
    mat[0]+=-.235*x+.067*a.sign*y+.093*a.sign
    mat[1]+=.123*y-.044*a.sign*x-.089*a.sign
    mat[2]+=.61*q.dz*a.sign+.077*x-.043*y
    mat[3:]*=10.
    mat[3]+=.021*a.sign
    return field,mat.reshape(6,2,*q.body)


def check():
    from solver import Solver,Config
    solver=Solver(Config(sx=6,sy=8,nz=7,mode=0,amp=0.),cut=True,causal=True)
    q=solver.mesh
    a=Action(q,solver.coef.get())
    field,mat=data(a)
    solver.U.set(field)
    solver.M.set(mat)
    solver._matter(0.,report=True)
    # These off-shell data also trigger the conservative surface warning.
    # The exact projected half-space test is positive and should allow them.
    flags=solver.fail.get()
    assert not flags[0] and flags[42]==1,flags
    solver._check('causal material variations')
    projected=solver._surface('causal material variations')
    assert projected['face_eta_min']<np.sqrt(2)-1 and projected['face_impedance_min']>0.
    buf=solver.buf.get().reshape(-1,len(a.idx)).T
    ref=a.reference(field,mat)
    rest=a.reference(np.zeros_like(field),np.zeros_like(mat),static=True)
    accel=(np.linalg.inv(ref['inertia'])@(ref.pop('force')-rest)[:,:,None])[:,:,0]
    ref.update(rest=rest,acceleration=accel)
    face=solver.faces.get()
    fx=face[:,:2*q.my].reshape(2,2,q.my,q.c.nz,4,6)
    fy=face[:,2*q.my:].reshape(2,2,q.mx,q.c.nz,4,6)
    gpu=dict(inertia=np.linalg.inv(buf[:,21:30].reshape(-1,3,3)),
             local=buf[:,18:21],flux=buf[:,:18].reshape(-1,2,3,3),
             stress=buf[:,30:40],deposit=solver.T.get().reshape(10,-1).T,
             rest=np.repeat(solver.restF.get().reshape(3,-1).T,q.c.nz,axis=0),
             acceleration=solver.Macc.get()[3:].reshape(3,-1).T/q.dt,strain=buf[:,40],
             x_faces=fx[:,:,1:-1].reshape(-1,4,6),
             y_faces=fy[:,:,1:-1].swapaxes(1,2).reshape(-1,4,6),
             corners=np.take(fx,[0,-1],axis=2)[...,:2,:].reshape(-1,2,6),
             min_speed_sq=buf[:,46],max_speed_sq=buf[:,47],material_cfl=buf[:,48])
    assert np.max(ref['strain'])>.25
    report=dict(nodes=len(a.idx),max_strain=float(np.sqrt(np.max(ref['strain']))),
                min_inertia_eigenvalue=float(np.linalg.eigvalsh(ref['inertia']).min()),
                projected_surface=projected,errors={})
    for name,cpu in ref.items():
        peak=float(np.max(abs(cpu)))
        error=float(np.max(abs(cpu-gpu[name])))
        report['errors'][name]=dict(peak=peak,absolute=error)
        tol=2.e-9 if name in ('inertia','local','acceleration') else 2.e-11
        assert error<tol,(name,peak,error)
    return report


def test_causal_action():
    check()


if __name__=='__main__':
    result=json.dumps(check(),indent=2)
    print(result)
    Path(__file__).with_name('causal_elastic_check.json').write_text(result+'\n',encoding='utf8')
