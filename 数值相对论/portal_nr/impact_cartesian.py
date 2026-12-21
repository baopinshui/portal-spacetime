"""Two-level Cartesian evolution on the disk and the common exterior.

The parent is the only public history. Patches return an increment of
the current step, never a replacement of the initial metric or its slope.
Patch placement is selected at synchronized knots only. Leave the parent
active everywhere so that a vacated cell has a complete Cauchy history.
"""
import numpy as np
if __package__:
    from . import impact_cartesian_amr as mesh,impact_cartesian_subcycle as sub
    from .impact_cartesian_sources import Sources
    from .impact_stationary_strain import measure
else:
    import impact_cartesian_amr as mesh,impact_cartesian_subcycle as sub
    from impact_cartesian_sources import Sources
    from impact_stationary_strain import measure


def spec(p):
    return dict(chart=int(p.chart),lo=p.lo.tolist(),hi=p.hi.tolist(),order=p.order,halo=p.width)


class Hierarchy:
    def __init__(self,run,budget,interval):
        self.run=run
        self.budget,self.interval=budget,interval
        self.patches=[]
        self.fine=[]
        self.source=None
        self.limit=0.
        mesh.ensure_collar(run)

    def contraction(self):
        if not self.run.config.get('strain'):return 0.
        return max((.5*measure(*p.reference()[:2],u,w,p.active)['max_contraction']
                    for p,(u,w) in zip(self.patches,self.fine)),default=0.)

    def diffusion_radius(self):
        """Parabolic limit in parent time units; two fine steps per parent.

        Re-evaluate at the current knot. A fresh patch, or a change of
        dissipation operator, invalidates the previous spectral bound.
        """
        if __package__:from .impact_stationary_viscosity import speeds
        else:from impact_stationary_viscosity import speeds
        bound=0.
        for p,(u,_) in zip(self.patches,self.fine):
            nu=p.field.viscosity
            if hasattr(p.field.lap,'prepare'):
                # Include both halo rows used for the first of the two
                # applications of the diffusion operator.
                _,nu=speeds(p.reference()[0],u,np.ones_like(p.active),nu)
            bound=max(bound,6.*nu/p.h)
        return bound

    def layout(self):
        return dict(boxes=[spec(p) for p in self.patches],rate=self.limit)

    def restore(self,layout):
        self.patches=[]
        self.fine=[]
        for a in layout['boxes']:
            p=mesh.Patch(self.run.fields[a['chart']],a['lo'],a['hi'],order=a['order'],halo=a['halo'])
            self.patches.append(p)
            self.fine.append(tuple(np.zeros(p.shape+(4,4)) for k in range(2)))
        self.limit=float(layout['rate'])
        self.source=Sources(self.run,self.patches) if self.patches else None

    def arrays(self):
        for i,(u,w) in enumerate(self.fine):
            yield 'fine_u'+str(i),u
            yield 'fine_w'+str(i),w

    def prepare(self,borrowed):
        r=self.run
        if r.steps%self.interval:return
        # Score the direct matter source on the current Cauchy slice.
        # At first contact use the actual two pairs of intersection sites.
        sources={}
        if r.steps:
            get=r.sampler(r.states,borrowed)
            stage=r.solid.evaluate(r.rim,get,r.s)
            sources=r._source(r.rim,stage)
        chosen=[]
        for i in (0,1,3):
            f=r.fields[i]
            # Source strength, with the local second difference in U as
            # a second indicator for waves leaving the material.
            u=borrowed[i][0]
            err=np.zeros(f.active.shape)
            for axis in range(3):
                sl=[slice(None)]*3
                sl[axis]=slice(1,-1)
                err[tuple(sl)]+=np.max(abs(np.diff(u,n=2,axis=axis)),axis=(-1,-2))
            q=mesh.indicator(f,source=sources.get(i))
            q+=.25*mesh.indicator(f,error=err)
            if r.steps and i==0 and r.config.get('strain'):
                q+=mesh.compression_score(f,u)
            if not r.steps:
                if i==0:q=mesh.contact_score(f)
                else:
                    pair=r.solid.pair
                    y=0. if i==1 else np.sqrt(pair.R**2-(pair.b*.5)**2)
                    xyz=f.site.xyz
                    q=np.exp(-(xyz[...,0]**2+(abs(xyz[...,1])-y)**2+xyz[...,2]**2)/(8*f.h**2))
            chosen+=mesh.select(f,q,size=4 if i==0 else 6,maximum=self.budget,order=1,threshold=1.e-7)
        if [spec(p) for p in chosen]==[spec(p) for p in self.patches]:return
        borrowed=mesh.borrow(r,r.states,chosen)
        previous=[(p,(u,p.reference()[1]+w)) for p,(u,w) in zip(self.patches,self.fine)]
        fine=[]
        for p in chosen:
            u,w=borrowed[p.chart]
            _,(U,V)=mesh.regrid([p],(u,p.field.V+w),previous)[0]
            fine.append((U,V-p.reference()[1]))
        self.patches=chosen
        self.fine=fine
        # Re-evaluate the CFL on new fine nodes before the first step.
        self.limit=max((.5*sub.sg.speed((p.reference()[0]+u)[p.active])/p.h
                        for p,(u,w) in zip(chosen,fine)),default=0.)
        self.source=Sources(r,chosen) if chosen else None

    def accumulate(self,x,stage,weight,total):
        if not self.patches:return None
        a,b=self.source.deposit(x,stage.stress)
        if total is None:
            m=self.run.solid
            base,subloads=self.source.deposit(m.positions(m.state0.X),m.cold)
            total=(-base,[-v for v in subloads])
        coarse,fine=total
        coarse+=weight*a
        for old,value in zip(fine,b):old+=weight*value
        return total

    def evolve(self,result,dt,stress,loads):
        if not self.patches:return [],[],0.
        r=self.run
        left=mesh.borrow(r,r.states,self.patches)
        right=mesh.borrow(r,result,self.patches)
        src=self.source
        coarse,fine=src.distribute(stress[0])
        smooth=src.complete(coarse,[a+b for a,b in zip(fine,stress[1])])
        impulse=[(t,src.complete(*src.distribute(d))) for t,d in loads]
        states=[]
        reports=[]
        rate=0.
        for i,(p,x) in enumerate(zip(self.patches,self.fine)):
            j=p.chart
            batch=[(t,L[i]) for t,L in impulse if L[i].any()]
            step=sub.advance(p,left[j],right[j],dt,state=x,source=smooth[i],events=batch,t0=r.s)
            for y,d in zip(result[j],step.delta):y[p.donor]+=d[p.donor]
            states.append(step.fine)
            reports.append(dict(step.report,box=spec(p)))
            # Two substeps per cycle. Measure the fine cone separately.
            rate=max(rate,.5*step.report['speed_max']/p.h)
        return states,reports,rate

