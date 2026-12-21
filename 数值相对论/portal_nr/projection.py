"""Periodic, synchronized whole-slice projection for the coupled solver.

The nonlinear defect is evaluated with the actual stress before AND after
the solve. One approximate elliptic Newton update is attempted at a knot.
On ADM grids hold Y and its canonical conjugate fixed, reconstruct V.
No time-step retry or pointwise velocity limiter.
"""
from time import perf_counter
import numpy as np
if __package__:
    from . import projection_atlas,projection_residual as residual
    from . import projection_fields as fields,projection_elliptic as elliptic
else:
    import projection_atlas,projection_residual as residual
    import projection_fields as fields,projection_elliptic as elliptic


def _norm(stats):
    h,m,c,v,r,n,_=np.sum(stats,axis=0)
    return dict(norm=float(np.sqrt(h+m)),hamiltonian=float(np.sqrt(h)),
                momentum=float(np.sqrt(m)),gauge=float(np.sqrt(c)),volume=float(v),
                coordinate_rms=float(np.sqrt(r/n)) if n else 0.,sites=int(n),
                peak=max(s[6] for s in stats))


def scalar_relaxation(max_f,rate,speed,dt):
    # For |a|<=F, |exp(r a)-1| <= |a| expm1(r F)/F. Use the same
    # scalar coefficient on all patches, including ghosts. This bounds
    # the conformal change at active sites by half a step at peak speed.
    if rate==0 or max_f==0:return 1.
    return min(1.,np.log1p(.5*dt*speed*max_f/rate)/max_f)


class Projector:
    def __init__(self,q,*,reset_gauge=False):
        self.q=q
        self.reset_gauge=reset_gauge
        self.relax=q.info.get('adm_transfer',False)
        self.atlas=a=projection_atlas.ProjectionAtlas(q)
        self.patches=[fields.Patch(q,a,i) for i in range(1+len(a.levels))]

    def _residual(self,i,u,stress,gauge_only):
        if i==0:
            r,c=residual.collar(u.reshape(20,*self.q.shape),stress,self.q.info,
                                gauge_only=gauge_only)
            return None if gauge_only else r.reshape(4,-1),c.reshape(4,-1)
        l=self.atlas.levels[i-1]
        return residual.cartesian(u,self.atlas.sites[i-1],l.w,l.h,gauge_only=gauge_only)

    def _measure(self,state,stress,prepare,gauge=None):
        stats,rhs,diag=[],[],[]
        for i,(patch,u) in enumerate(zip(self.patches,state)):
            r,c=self._residual(i,u,stress,False)
            values,a=patch.measure(u,r,c,prepare)
            stats.append(values)
            if prepare:
                rhs.append(r)
                diag.append(a)
            if gauge is not None:gauge.append(c)
            del r,c
        report=_norm(stats)
        report['collar']=_norm(stats[:1])
        if len(stats)>1:report['exterior']=_norm(stats[1:])
        return report,rhs,diag

    @staticmethod
    def _upload(s,ext,state):
        s.U.set(state[0].reshape(s.U.shape))
        if ext is not None:
            for p,u in zip(ext.layers,state[1:]):p.u.set(u)
            ext.exchange()
            ext.projection_edge(s,2)
            s.U.get(out=state[0].reshape(s.U.shape))
            for p,u in zip(ext.layers,state[1:]):p.u.get(out=u)

    def project(self,local,frame,dt,*,amount=1.):
        """Enter/leave with stage zero prepared (check=True) at a sync knot."""
        t=perf_counter()
        s,ext=local.s,local.external
        if s.mesh is not self.q or local.pending or not local._prepared:
            raise RuntimeError('projection requires a prepared synchronized mesh')
        if not np.isfinite(dt) or dt<=0 or not 0.<amount<=1.:
            raise ValueError('invalid projection step or relaxation')
        if self.relax:
            ref=self.q.info.get('projection',{}).get('reference_dt',dt)
            amount*=min(1.,dt/ref)
        if len(self.atlas.levels)!=(len(ext.layers) if ext else 0):
            raise ValueError('projection/evolution atlas mismatch')
        s.U.get(out=frame)
        old=[frame.reshape(20,-1)]
        if ext:old.extend(p.u.get() for p in ext.layers)
        gauge=None if self.reset_gauge else []
        before,rhs,diag=self._measure(old,s.T.get(),True,gauge)
        t1=perf_counter()
        if before['peak']<=64*np.finfo(float).eps:
            return dict(before=before,after=before,status='roundoff',amount=0.,
                        elapsed_s=t1-t,max_delta_g=0.,max_delta_v=0.)
        potentials=elliptic.solve(self.atlas,self.q,rhs,diag)
        del rhs,diag
        t2=perf_counter()
        f=max(float(abs(p[0]).max()) for p in potentials)*amount
        scalar=1.
        if self.relax:
            scale,v=np.max([p.scales(u,x) for p,u,x in zip(self.patches,old,potentials)],axis=0)
            scalar=float(scalar_relaxation(f,amount*scale,v,dt))
            for p in potentials:p[0]*=scalar
        candidate=[u.copy() for u in old]
        for patch,u,p in zip(self.patches,candidate,potentials):
            patch.apply(u,p,amount)
        del potentials
        event,warning=s.event,s.surface_warning
        saved_velocity=None
        transfer=None
        try:
            if ext:
                # Keep the old RK metric and old donor at the edge. Only the
                # difference between the two donor samples may change the metric.
                ext.projection_edge(s,0)
                for give in ext.outgoing:give()
                ext.projection_edge(s,1)
            self._upload(s,ext,candidate)
            for i,(patch,u) in enumerate(zip(self.patches,candidate)):
                _,c=self._residual(i,u,None,True)
                if gauge is not None:
                    if self.relax:gauge[i]*=1.-amount
                    c-=gauge[i]
                patch.fix_gauge(u,c)
                del c
            del gauge
            self._upload(s,ext,candidate)
            if self.relax:
                transfer=s.projected_velocity()
                saved_velocity=s.M[3:].get()
                s.M[3:]=s.Macc[:3]
            local.stage(check=True)
            s._check('projected state')
            # The stage recomputes strains and deposits T at the corrected metric.
            trial,_,_=self._measure(candidate,s.T.get(),False)
            changes=[fields.change(x,y,p.sites,dt) for x,y,p in zip(old,candidate,self.patches)]
            dg,dv,mid,vmax=map(float,np.max(changes,axis=0))
            accepted=trial['norm']<before['norm'] and (not self.relax or trial['gauge']<=before['gauge']+1.e-12)
            status='applied' if accepted else 'no_descent'
        except FloatingPointError as exc:
            # Only the optional candidate can fail here. The physical step
            # was checked separately before entry. Revalidate it below.
            trial=dict(reason=str(exc),code=(s.event or {}).get('code'))
            accepted=False
            status='invalid_candidate'
            vmax=None
        if not accepted:
            # A failed descent changes no knot. Keep the original completed
            # state, refresh its RHS once and report the entire attempted norm.
            s.fail.fill(0)
            s.event,s.surface_warning=event,warning
            s.U.set(frame)
            if saved_velocity is not None:s.M[3:].set(saved_velocity)
            if ext:
                for p,u in zip(ext.layers,old[1:]):p.u.set(u)
            local.stage(check=True)
            s._check('unmodified synchronized state')
        policy='relax_covariant' if self.relax else 'preserve_covariant'
        report=dict(before=before,after=trial if accepted else before,
                    status=status,gauge_policy='reset' if self.reset_gauge else policy,
                    scalar_amount=amount*scalar if accepted else 0.,
                    amount=amount if accepted else 0.,max_abs_f=f*scalar if accepted else 0.,
                    max_delta_g=dg if accepted else 0.,max_delta_v=dv if accepted else 0.,
                    prior_max_v=vmax,delta_tau=dt,
                    hermite_midpoint_delta_v=mid if accepted else 0.,
                    hermite_delta_v_bound=1.5*dg/dt+dv if accepted else 0.,
                    seconds=dict(measure=t1-t,solve=t2-t1,apply_and_check=perf_counter()-t2),
                    elapsed_s=perf_counter()-t)
        if transfer is not None:report['material_transport']=transfer
        if not accepted:report['trial']=trial
        return report
