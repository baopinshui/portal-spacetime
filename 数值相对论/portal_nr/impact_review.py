"""Read-only comparison of measured short windows. No simulation by default.

Use --output NEW.json for a persistent report. The table deliberately keeps
the pointwise action estimate distinct from the independent mixed-index
energy quadrature. The latter uses the same compatible spatial stencil.
"""
import argparse
import json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent/'logs'/'common'
WINDOWS=('outer_final','integral_fine','sbp15','sbp10','align15','central_final',
         'trace_resume_audit','trace_d10','weak_d6','weak_d14','weak_wall',
         'analytic_c6','analytic_d14','analytic_out','jet_c6','jet_c14',
         'jet_wall','jet_out','jet_fine','fitted_m15','fitted_m10','face_c6','face_wall','face_out','face_fine',
         'face_fitted30','face_fitted15')


def measure(folder):
    d=json.loads((folder/'result.json').read_text(encoding='utf-8'))
    p,r=d['peaks'],d['constraint']
    w=d.get('work',{})
    contact=lambda k:r[k]['contact']['analytic']
    t=d['terminal']
    return dict(clock=d.get('clock','exterior c*t'),start=d['initial']['t'],end=t['t'],step=t['step'],
        shape=d['config']['shape'],mesh=d['config']['mesh'],
        impulse_per_domain=d['impulse_this_domain'],peak_barycentric_speed=p['bulk_speed'],
        chord=p.get('stage_chord_speed'),instant=p.get('instant_face_speed'),
        penetration=p['penetration_m'],relative_energy=p['relative_energy'],
        hamiltonian_momentum=contact('evolved')['over_change'],
        absolute_constraint_rms=contact('evolved')['rms'],
        variational_constraint=contact('variational')['over_change'],
        action_energy_difference=r['energy_mismatch'],action_momentum_difference=r['momentum_mismatch'],
        action_total_difference=r['mismatch_over_direct'],
        acceleration_response=(r.get('acceleration_sensitivity') or {}).get('relative_l2'),
        independent_energy=w.get('mechanical',{}).get('error_over_conserved'),
        work=w.get('net_work'),frequency_jump=d['ray']['time_continuity']['frequency_jump'],
        metric_jump=d['ray']['time_continuity']['metric_jump'],
        derivative_jump=d['ray']['time_continuity']['derivative_jump'])


def _history(folder,case):
    """Use accepted RK impulses, not the trapezoid rule on output forces."""
    if case.get('mesh',{}).get('normal_inertia'):
        raise ValueError('discrete elastic impacts require impact_event_review.history')
    data=json.loads((folder/'initial.json').read_text(encoding='utf-8'))
    clocks,forces,increments=[data['t']],[data['zforce']],[[0.,0.]]
    with (folder/'steps.jsonl').open(encoding='utf-8') as source:
        for line in source:
            item=json.loads(line)
            clocks.append(item['state']['t'])
            forces.append(item['state']['zforce'])
            increments.append(item['advance']['impulse'])
    t,f,J=np.asarray(clocks),np.asarray(forces),np.cumsum(increments,axis=0)
    if (t[0]!=case['start'] or t[-1]!=case['end'] or not np.all(np.diff(t)>0.)
            or not np.isfinite(f).all() or not np.isfinite(J).all()
            or not np.allclose(J[-1],case['impulse_per_domain'],atol=0.,rtol=2.e-13)):
        raise ValueError(f'inconsistent step history in {folder}')
    return t,f,J


def history_change(left,right):
    """Compare signed forces and impulses over identical physical intervals.

    Reconstruct impulse from its endpoint values and slopes on each step.
    Integrate squared force differences exactly for this interpolant over
    the union of the two meshes. Also provide a constant-force control.
    """
    if any(left[0][j]!=right[0][j] for j in (0,-1)):
        raise ValueError('mismatched history clocks')
    times=np.union1d(left[0],right[0])
    nodes,w=np.polynomial.legendre.leggauss(3)
    dt=np.diff(times)
    weights=(.5*dt[:,None]*w).reshape(-1,1)
    def sample(history):
        t,f,J=history
        i=np.searchsorted(t,times[:-1],side='right')-1
        h=np.diff(t)[i,None]
        u=((times[:-1]-t[i])[:,None]+.5*dt[:,None]*(1.+nodes))/h
        slope=((J[i+1]-J[i])/h)[:,None,:]
        z=u[...,None]
        force=(6.*z*(1.-z)*slope+(1.-z)*(1.-3.*z)*f[i,None,:]
               +z*(3.*z-2.)*f[i+1,None,:])
        return force.reshape(-1,2),np.broadcast_to(slope,force.shape).reshape(-1,2)
    def relative(a,b):
        norm=lambda x:np.sqrt(np.sum(weights*x*x,axis=0))
        ref=norm(b)
        return [float(num/den) if den else None for num,den in zip(norm(a-b),ref)]
    a,am=sample(left)
    b,bm=sample(right)
    def both(x):return x.sum(axis=1,keepdims=True)
    one,two=(float(x[2][-1].sum()) for x in (left,right))
    return dict(force_l2_over_second=relative(a,b),constant_force_control=relative(am,bm),
                signed_impulse=[one,two],signed_impulse_ratio=two/one if one else None,
                signed_force_l2_over_second=relative(both(a),both(b))[0],
                signed_constant_force_control=relative(both(am),both(bm))[0],
                terminal_force_ratio=[float(y/x) if x else None for x,y in zip(left[1][-1],right[1][-1])])


def compare(root=ROOT):
    rows={a:measure(root/a) for a in WINDOWS if (root/a/'result.json').is_file()}
    changes={}
    for x,y in [('sbp15','sbp10'),('jet_out','jet_fine'),('weak_d6','jet_c6'),
                ('weak_d14','jet_c14'),('weak_wall','jet_wall'),('jet_c14','jet_c6'),
                ('jet_wall','fitted_m15'),('jet_c6','face_c6'),('jet_wall','face_wall'),
                ('fitted_m15','face_fitted15'),('jet_out','face_out'),
                ('face_wall','face_fitted15'),('face_fitted30','face_fitted15'),('face_out','face_fine')]:
        if x not in rows or y not in rows:continue
        a,b=rows[x],rows[y]
        if any(a[k]!=b[k] for k in ('clock','start','end')):
            raise ValueError('do not compare impulses over different time windows')
        changes[x+' to '+y]=dict(
            impulse_ratio=(np.asarray(b['impulse_per_domain'])/a['impulse_per_domain']).tolist(),
            constraint_ratio=b['hamiltonian_momentum']/a['hamiltonian_momentum'])
        if x.startswith('face_') and y.startswith('face_'):
            changes[x+' to '+y].update(history_change(_history(root/x,a),_history(root/y,b)))
    return dict(rows=rows,changes=changes)


def phase_report(folder):
    """Recompute EACH sign before subtraction, without advancing a solution."""
    if __package__:
        from . import impact_solver as model
    else:
        import impact_solver as model
    case=measure(folder)
    c=model.Collision.load(folder/f"checkpoint_{case['step']:08d}.npz")
    m=c.material
    u,_,D,dP,M=c.state[:5]
    g,xx,x=m.metric(c.t,D,u,c.origin,value_only=True,positions=True)
    P=m.p0+dP
    Q=m.q0+m.gradient(D,np.zeros_like(c.face))
    if c.config.get('mixed'):
        face,_=model.impact_oblique.surface(m,c.t,g,Q,P,c.face,D,*model.impact_oblique.tail(c.state)[:2])
    else:
        face,_=m.surface(c.t,g,Q,P,c.face)
    Q[...,0,:,:]+=model.mat._outer(face,m.face_r)
    if c.config.get('mixed'):
        v,action,H,_=model.impact_oblique.constitutive(m,g,Q,P,*model.impact_oblique.tail(c.state)[1:])
    else:
        v=model.mat.velocity(g,Q,P,m.w,m.c,m.sgn)-m.vround
        action=model.mat.evaluate(g,Q,v,m.w,m.c,m.sgn)
        H=model.mat._dot(P,v)-action.L
    h=c.mesh.dx
    scale=2.*m.vol/(c.pair.h**2*h**3)
    def scatter(points,density):
        dst=np.zeros_like(u)
        weight=np.zeros((density.size,4,4))
        weight[:,0,0]=(density*scale).ravel()
        c.scatter(dst,points.reshape(-1,3),h,c.origin,weight)
        return dst[...,0,0].copy()
    phase=[scatter(x[j],action.dg[j,...,0,0])-scatter(xx,m.ref.dg[j,...,0,0]) for j in (0,1)]
    E=phase[0]+phase[1]
    norm=np.linalg.norm
    missing=norm(E-M[...,0])
    reference=sum(map(norm,phase))
    delta=(H-(model.mat._dot(m.p0,m.v0)-m.ref.L))*m.vol/c.pair.h**2
    return dict(phase_norm=list(map(float,map(norm,phase))),signed_sum_norm=float(norm(E)),
                cancellation_ratio=float(norm(E)/reference) if reference else None,
                error_over_phase_sum=float(missing/reference) if reference else None,
                error_over_signed_sum=float(missing/norm(E)) if norm(E) else None,
                by_depth=delta.sum(axis=(1,2,3)).tolist())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--output',type=Path)
    p.add_argument('--phase',nargs='+',choices=WINDOWS)
    a=p.parse_args()
    data=compare(a.root)
    if a.phase:data['phase']={name:phase_report(a.root/name) for name in a.phase}
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:json.dump(data,f,indent=2,allow_nan=False)
    print(json.dumps(data['changes'],indent=1,allow_nan=False))


if __name__=='__main__':main()
