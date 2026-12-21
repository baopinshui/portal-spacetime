"""Independent RK quadrature of mechanical work in an impact interval.

Only the interface power is relocated. A work pair applied at one event
has zero net contribution there, but deposits opposite work at distinct
first-layer quadrature points if the nodal Hamiltonians are binned. Keep
both charge comparisons, including the original discrepancy, at all times.
This diagnostic never changes the metric source or any dynamical variable.
"""
import json
from pathlib import Path
import numpy as np


def reference(ref):
    g,gt,T,_=ref
    u=np.linalg.inv(g)
    return (u@T@u)*np.sqrt(-np.linalg.det(g))[...,None,None]


def mechanical_rate(c,t,dense,u,ut,compatibility):
    """Independent energy -sqrt(-g) T^0_0 using only instantaneous material.

    The mixed current from time translation obeys
    d_t(-S^0a g_a0) = D_i (S^ia g_a0) - S^ab g_ab,t/2.
    Remove the two exact moving backgrounds algebraically. All four
    components of S^0a in this estimator come directly from the material
    action. No evolved temporal density, Christoffel kernel or reset.
    """
    A,B=c.references(t)
    a,b=reference(A),reference(B)
    eta=np.diag([-1.,1.,1.,1.])
    g=A[0]+(B[0]-eta)+u
    p=(A[0]-eta)+u
    q=(B[0]-eta)+u
    def col(x):return x[...,0,None]
    M=(dense@col(g)+a@col(q)+b@col(p))[...,0]
    def work(x,v):return np.einsum('...ij,...ij->...',x,v)
    rate=-.5*(work(a,B[1]+ut)+work(b,A[1]+ut)+work(dense,A[1]+B[1]+ut))
    for i in range(3):
        z=np.moveaxis(M[...,i+1],i,0)
        np.moveaxis(rate,i,0)[1:-1]+=(z[2:]-z[:-2])/(2.*c.mesh.dx)
    return rate-g[...,0,0]*compatibility


class Work:
    def __init__(self,c,history=None):
        if not (c.config.get('mixed') and c.config.get('compatible') and c.config.get('commuting')):
            raise ValueError('need a mixed compatible calculation')
        if c.t>0. and history is None:raise ValueError('need the matching work history for a loaded state')
        self.c=c
        self.stages=[]
        self.relocated=np.zeros_like(c.state[4][...,0])
        self.flux=np.zeros_like(self.relocated)
        self.correction=np.zeros_like(self.relocated)
        self.mechanical=np.zeros_like(self.relocated)
        self.peak={}
        self.work=np.zeros(2)
        self.absolute=np.zeros(2)
        if isinstance(history,Work):self._embed(history)
        elif history is not None:self.restore(history)
        c.flow=None
        c.work_audit=self

    def arrays(self):
        return dict(relocated=self.relocated,flux=self.flux,correction=self.correction,
                    mechanical=self.mechanical,work=self.work,absolute=self.absolute)

    def _embed(self,history):
        """Move completed integrals at fixed physical events on a nested grid."""
        old,c=history.c,self.c
        if (history.stages and (len(history.stages)!=1 or history.stages[0][0]!=c.t)):
            raise ValueError('unfinished work stage during grid transfer')
        if (old.t!=c.t or old.step!=c.step or old.pair!=c.pair or old.mesh.dx!=c.mesh.dx
                or old.mesh.normal_inertia!=c.mesh.normal_inertia):
            raise ValueError('incompatible work clocks or chart')
        shift=np.rint((old.origin-c.origin)/c.mesh.dx).astype(int)
        index=tuple(slice(i,i+n) for i,n in zip(shift,old.xyz.shape[:3]))
        if np.any(shift<0) or not np.array_equal(c.xyz[index],old.xyz):
            raise ValueError('work history needs a conforming field grid')
        for k in (0,1,4,5):
            if not np.array_equal(c.state[k][index],old.state[k]):
                raise ValueError('field or conservation history changed in transit')
        # Any sampled k1 belongs to the old grid. It will be recomputed
        # once on the new grid. It is not part of the accumulated work.
        for name,dest in self.arrays().items():
            source=getattr(history,name)
            if dest.ndim==3:dest[index]=source
            else:dest[:]=source
        self.peak=history.peak.copy()

    @staticmethod
    def path(checkpoint):
        p=Path(checkpoint)
        return p.with_name('work_'+p.stem+'.npz')

    def save(self,checkpoint):
        c=self.c
        meta=json.dumps(dict(step=c.step,t=c.t,peak=self.peak,grid=c.config),allow_nan=False)
        with self.path(checkpoint).open('xb') as f:np.savez_compressed(f,meta=meta,**self.arrays())

    def restore(self,checkpoint):
        c=self.c
        path=self.path(checkpoint)
        if not path.is_file():raise ValueError('missing work history '+str(path))
        with np.load(path,allow_pickle=False) as f:
            meta=json.loads(str(f['meta']))
            cfg=meta['grid']
            fields=('pair','compatible','bonds','mixed','commuting','analytic','analytic_gh','thermal','heat_rate','heat_length','heat_stencil')
            # JSON encodes an explicit tuple of layer widths as a list.
            mesh=json.loads(json.dumps(c.config['mesh']))
            if (meta['t']!=c.t or meta['step']!=c.step or
                    any(cfg.get(k)!=c.config.get(k) for k in fields) or
                    cfg['mesh'].get('normal_inertia',False)!=mesh.get('normal_inertia',False) or
                    cfg['mesh'].get('normal_widths')!=mesh.get('normal_widths') or
                    any(mesh.get(k)!=v for k,v in cfg['mesh'].items()
                        if k not in ('positive','negative','layers','wall'))):
                raise ValueError('work history belongs to a different calculation')
            off=(np.asarray(cfg['origin'])-c.origin)/c.mesh.dx
            if not np.allclose(off,np.rint(off),atol=2.e-11,rtol=0.) or (np.rint(off)<0.).any():
                raise ValueError('work archive is not on the same lattice')
            box=tuple(slice(int(i),int(i)+n) for i,n in zip(np.rint(off),cfg['shape']))
            for k,v in self.arrays().items():
                dest=v[box] if v.ndim==3 else v
                src=f[k]
                if src.shape!=dest.shape or src.dtype!=dest.dtype or not np.isfinite(src).all():
                    raise ValueError('incompatible work archive')
                dest[:]=src
            self.peak=meta['peak']

    def sample(self,t,xyz,ut,face,checks,dense,I,u,surface_data):
        c=self.c
        m=c.material
        h=m.mesh.dx
        work,vf,stats=surface_data
        for k in ('normal_rate','row_power','face_speed'):
            self.peak[k]=max(self.peak.get(k,0.),stats[k])
        # Independent action momentum transported through the spatial
        # stencil. It is not the integrated conservation-law momentum.
        r=np.zeros_like(self.flux)
        for k in range(3):
            y=np.moveaxis(dense[...,0,1+k],k,0)
            np.moveaxis(r,k,0)[1:-1]-=(y[2:]-y[:-2])/(2.*h)
        op=np.zeros_like(r)
        for k in range(3):
            y=np.moveaxis(I[...,k],k,0)
            a=.25*(y[4:]-2.*y[2:-2]+y[:-4])
            b=y[3:-1]-2.*y[2:-2]+y[1:-3]
            np.moveaxis(op,k,0)[2:-2]+=(b-a)/(h*h)
        norm=1./(m.pair.h**2*h**3)
        raw=np.zeros_like(dense)
        def deposit(points,values):
            value=np.zeros((values.size,4,4))
            value[:,0,0]=values.ravel()*norm
            c.scatter(raw,np.ascontiguousarray(points).reshape(-1,3),h,c.origin,value)
        deposit(xyz[...,0,:],-work*m.vol[...,0])
        # Keep even the measured nonzero common-point residual.
        for j,check in enumerate(checks):
            ids,weights,n,lam=check['reaction']
            if not len(lam):continue
            verts=(m.xface+t*m.v0[...,0,:]+face[j]).reshape(-1,3)[ids]
            center=np.einsum('ij,ijk->ik',abs(weights)*.5,verts)
            normal=np.einsum('ij,ijk,ik->i',weights,vf[j].reshape(-1,3)[ids],n)
            deposit(center,(1.-2.*j)*lam*normal)
        self.stages.append((t,raw[...,0,0].copy(),r,op,mechanical_rate(c,t,dense,u,ut,op),np.array(stats['net_power']),np.array(stats['absolute_power'])))

    def sample_impulses(self,t,ut,dense,I,u,flight):
        """Independent midpoint energy with discrete contact work at true events."""
        c=self.c
        dt=flight.dt
        h=c.mesh.dx
        raw=np.zeros_like(dense)
        net,absolute=np.zeros(2),np.zeros(2)
        def deposit(x,values):
            weight=np.zeros((values.size,4,4))
            weight[:,0,0]=values.ravel()/(dt*h**3)
            c.scatter(raw,np.ascontiguousarray(x).reshape(-1,3),h,c.origin,weight)
        for half in (flight.left,flight.right):
            for j,report in enumerate(half):
                events=report['events']
                if not len(events):continue
                work=report['event_work']
                net[j]+=work.sum()
                absolute[j]+=abs(work).sum()
                points=events[:,13:25].reshape(-1,4,3)
                center=.5*np.einsum('ij,ijk->ik',abs(events[:,4:8]),points)
                deposit(report['event_centers'],-work)
                deposit(center,work.sum(axis=1))
        for x,dH in getattr(flight,'wave_work',()):
            deposit(x,-dH)
            self.peak['wave_work']=max(self.peak.get('wave_work',0.),float(abs(dH).sum()))
        self.peak['face_speed']=max(self.peak.get('face_speed',0.),flight.speed)
        flux=np.zeros_like(self.flux)
        correction=np.zeros_like(self.correction)
        for k in range(3):
            y=np.moveaxis(dense[...,0,1+k],k,0)
            np.moveaxis(flux,k,0)[1:-1]-=(y[2:]-y[:-2])/(2.*h)
            y=np.moveaxis(I[...,k],k,0)
            a=.25*(y[4:]-2.*y[2:-2]+y[:-4])
            b=y[3:-1]-2.*y[2:-2]+y[1:-3]
            np.moveaxis(correction,k,0)[2:-2]+=(b-a)/(h*h)
        self.stages.append((t,raw[...,0,0].copy(),flux,correction,
                            mechanical_rate(c,t,dense,u,ut,correction),net/dt,absolute/dt))

    def integrate(self,t,dt):
        if self.c.mesh.normal_inertia:
            if len(self.stages)!=1 or self.stages[0][0]!=t+.5*dt:
                raise ArithmeticError('mismatched contact event history')
            for a,b in zip(self.arrays().values(),self.stages[0][1:]):a+=dt*b
            self.stages.clear()
            return
        if len(self.stages)!=3 or [r[0] for r in self.stages]!=[t,t+.5*dt,t+.75*dt]:
            raise ArithmeticError('work and mechanical RK stages differ')
        for alpha,stage in zip((2.,3.,4.),self.stages):
            for a,b in zip((self.relocated,self.flux,self.correction,self.mechanical,self.work,self.absolute),stage[1:]):
                a+=(dt/9.*alpha)*b
        self.stages.clear()

    def report(self):
        c=self.c
        m=c.material
        u,ut,D,dP,M=c.state[:5]
        g,xx,x=m.metric(c.t,D,u,c.origin,value_only=True,positions=True)
        face=c.evaluate()[1]
        Q=m.q0+m.gradient(D,face)
        if __package__:from .impact_oblique import constitutive
        else:from impact_oblique import constitutive
        a=constitutive(m,g,Q,m.p0+dP,*c.state[7:])[1]
        direct=c.density(x,xx,a.dg)[...,0,0]
        E=M[...,0]
        G=c.metric()[0]
        A,B=c.references(c.t)
        eta=np.diag([-1.,1.,1.,1.])
        direct_M=c.density(x,xx,a.dg)[...,0,:]
        def row(S,g):return np.einsum('...i,...i->...',S[...,0,:],g[...,0,:])
        term=(row(reference(A),B[0]-eta+u)+row(reference(B),A[0]-eta+u)
              +np.einsum('...i,...i->...',direct_M[...,1:],G[...,0,1:]))
        weak=(-self.mechanical-term)/G[...,0,0]
        norm=np.linalg.norm
        base=norm(direct-E)
        def compare(A):
            return dict(norm=float(norm(A)),error=float(norm(A-E)),
                        error_over_original=float(norm(A-E)/base) if base else None,
                        error_over_conserved=float(norm(A-E)/norm(E)) if norm(E) else None,
                        integral=float(c.mesh.dx**3*A.sum()))
        return dict(peak=self.peak,net_work=self.work.tolist(),absolute_work=self.absolute.tolist(),
                    mechanical=compare(weak),conserved=compare(E),unmodified=compare(direct),contact=compare(direct+self.relocated),
                    flux_no_connections=compare(self.flux),
                    flux_matched_no_connections=compare(self.flux+self.correction))
