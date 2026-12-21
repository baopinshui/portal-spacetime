"""Matched refinement of the folded contact region, zero GH remainder.

h controls all three spacings. The cap, wall and laboratory extents stay
fixed. The optional redistribution changes only the normal quadrature.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import numpy as np

if __package__:
    from . import impact_elastic_trial as trial, impact_wave, impact_mesh
else:
    import impact_elastic_trial as trial, impact_wave, impact_mesh

TARGET=(.00012,.00018,.00020,.00024)


def grid(h,scheme='sbp4',graded=False,corner='mixed',first_fraction=None,*,surface_h=None):
    """Normal refinement at fixed total depth, with an independent face mesh."""
    def cells(L,spacing):
        n=round(L/spacing)
        if abs(L-spacing*n)>1.e-14:
            raise ValueError('requested spacing cannot tile the fixed domain')
        return n
    n=cells(.0018,h)
    if first_fraction is None:first_fraction=.375 if graded else 1.
    if not 0.<first_fraction<=1.:raise ValueError('invalid first layer fraction')
    width=None
    if first_fraction<1.:
        width=tuple(h*(1.-(1.-first_fraction)*np.cos(np.linspace(0.,np.pi,n))))
    f=h if surface_h is None else surface_h
    return replace(trial.folded(h),layers=n,wall_spacing=1.5*f,wall=cells(.0018,1.5*f),
                   tangent=40.*f,negative=cells(.312,40.*f),
                   positive=cells(.0288,12.*f),pitch=12.*f,radial_scale=1.,radial_power=1.,
                   inclination=np.arctan(trial.Throat().gamma),normal_scheme=scheme,
                   depth=width[0] if width is not None else h,normal_widths=width,corner_scheme=corner)


def cumulative(events,t):
    a=np.asarray(events).reshape(-1,2)
    if np.any(np.diff(a[:,0])<0.):raise ValueError('unordered contact events')
    return np.r_[0.,np.cumsum(a[:,1])][np.searchsorted(a[:,0],t,side='right')]


def difference(coarse,fine,end):
    """Exact integral of the absolute difference of cumulative impulses."""
    x=np.array([t for e in (coarse,fine) for t,j in e if 0.<t<end])
    t=np.unique(np.r_[0.,x,end])
    a,b=(cumulative(e,t) for e in (coarse,fine))
    weight=np.diff(t)
    norm=abs(b[:-1])@weight
    if not norm>0. or b[-1]==0.:raise ValueError('no reference impact')
    return dict(relative_L1=float(abs(a[:-1]-b[:-1])@weight/norm),
                endpoint_relative_to_fine=float(abs(a[-1]/b[-1]-1.)))


def compare(coarse,fine):
    if any('failure' in s for s in (coarse,fine)):
        raise ValueError('incomplete experiment')
    end=min(s['samples'][-1]['t'] for s in (coarse,fine))
    return dict(end=end,per_phase=[difference(*pair,end)
                     for pair in zip(coarse['events'],fine['events'])])


def planar_jump(v):
    """Test a *single* stationary cold state behind the incident wave."""
    rapidity_factor=1./np.sqrt(1.-v*v)
    q=1./rapidity_factor
    p,E,T=impact_wave._state(q,-v,3.,3.)
    # In Lagrangian labels the compatibility and momentum jumps require
    # (q-x) 3(1/x^2-1) = -p v. This is strictly monotonic on (0,q).
    roots=np.roots([1.,-q+p*v/3.,-1.,q])
    x,=[float(r.real)for r in roots if np.isreal(r) and 0.<r.real<q]
    _,E1,P=impact_wave._state(x,0.,3.,3.)
    return dict(speed=v,incident_stretch=q,stopped_stretch=x,pressure=P,
                incident_energy=E,stationary_energy=E1,missing_fraction=1.-E1/E)


def planar_wave(method='sbp4',v=.8,targets=(.4,.6,.8,1.,1.2,1.6,2.,4.,8.,16.),
                steps_per_cell=200,sweeps=16):
    """Stationary contact plane, incoming right half of a mirror pair.

    The exact discrete work identity uses D for stretch and D.T for
    momentum. The source at the plane is its constrained trace force.
    These equations apply only to the planar normal benchmark.
    """
    q0=np.sqrt((1.-v)*(1.+v))
    n=24+int(np.ceil(4.*targets[-1]/q0))
    _,D=impact_mesh.normal_grid(impact_mesh.Mesh(depth=1.,layers=n,normal_scheme=method))
    q=np.full(n,q0)
    u=np.full(n,-v)
    p0,H0,_=impact_wave._state(q,u,3.,3.)
    t=J=energy=balance=error=0.
    records=[]
    for end in targets:
        count=round((end-t)*steps_per_cell)
        dt=(end-t)/count
        for _ in range(count):
            y,z=q,u
            for it in range(sweeps):
                U,P,mass=impact_wave._discrete_gradient(q,u,y,z,3.,3.)
                dq=dt*(D@U)
                dp=dt*(D.T@P)
                q1=q+dq
                u1=u+(dp+3.*(u+z)*dq/(q*q1))/mass
                if not (q1.min()>0. and abs(u1).max()<1.):
                    raise ArithmeticError('invalid cold planar iterate')
                if it==sweeps-1:
                    error=max(error,float(abs(q1-y).max()),float(abs(u1-z).max()))
                y,z=q1,u1
            if error>1.e-11 or P[0]<0.:
                raise ArithmeticError('unresolved planar wave or separation')
            q,u=y,z
            J+=dt*P[0]
            p,H,_=impact_wave._state(q,u,3.,3.)
            energy=max(energy,float(abs((H-H0).sum())))
            balance=max(balance,float(abs((p-p0).sum()-J)))
        t=end
        records.append(dict(duration_over_depth=end,mean_pressure=float(J/t),
                            hamiltonian_error=energy,impulse_error=balance,
                            iteration_residual=error,far_change=float(abs(p[-1]-p0[-1]))))
    return records


def dispersion(n=10000):
    """Actual interior stencil sampled on k h in (0, pi]."""
    x=np.pi*np.arange(1,n+1)/n
    out={}
    for method in ('sbp','sbp4'):
        _,D=impact_mesh.normal_grid(impact_mesh.Mesh(depth=1.,layers=11,normal_scheme=method))
        symbol=np.exp(1j*x[:,None]*np.arange(-2,3))@D[5,3:8]
        omega=abs(symbol)
        out[method]=dict(rms_phase_error=float(np.sqrt(np.mean((omega/x-1.)**2))),
                         max_group_speed=float(np.gradient(omega,x).max()),
                         nyquist_ratio=float(omega[-1]/np.pi))
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('h',type=float)
    p.add_argument('--normal',choices=('sbp','sbp4'),default='sbp4')
    p.add_argument('--corner',choices=('mixed','cap'),default='mixed')
    p.add_argument('--graded',action='store_true')
    p.add_argument('--first-fraction',type=float,help='first layer over mean spacing')
    p.add_argument('--surface-h',type=float,help='independent surface scale in metres')
    p.add_argument('--cfl',type=float,default=.2)
    p.add_argument('--end',type=float,default=TARGET[-1])
    p.add_argument('--spatial',action='store_true',help='keep all impact spacetime coordinates')
    p.add_argument('--compact',action='store_true',help='save event coordinates next to the JSON as compressed NPZ')
    p.add_argument('--thermal',action='store_true',help='normal sticking with advected internal energy')
    p.add_argument('--heat-rate',type=float,default=.25)
    p.add_argument('--heat-length',type=float,help='fixed short-wave length in metres')
    a=p.parse_args()
    if a.compact:
        a.spatial=True
        if a.out.suffix!='.json' or a.out.with_suffix('.npz').exists():
            p.error('compact format requires unused .json and .npz paths')
    if a.out.exists():p.error('supply an unused output name')
    m=grid(a.h,a.normal,a.graded,a.corner,a.first_fraction,surface_h=a.surface_h)
    target=tuple(v for v in TARGET if v<a.end)+(a.end,)
    if a.thermal:target=tuple(sorted(set(target+((.00006,) if a.end>.00006 else ()))))
    if a.spatial:
        if __package__:from . import impact_spatial_review
        else:import impact_spatial_review
        sample=impact_spatial_review.run(m,target,a.cfl,a.out,thermal=a.thermal,heat_rate=a.heat_rate,heat_length=a.heat_length,compact=a.compact)
    else:
        sample=trial.run(m,target=target,cfl=a.cfl,progress=60,thermal=a.thermal,heat_rate=a.heat_rate,heat_length=a.heat_length)
        with a.out.open('x') as f:json.dump(sample,f,indent=2,allow_nan=False)
    if 'failure' in sample:raise SystemExit(1)
