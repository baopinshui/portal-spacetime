"""Sharp-interface, small-strain SI hard cube. Reference coordinates are metres."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "2"
import h5py
import numpy as np
from scipy.integrate import solve_ivp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rebuild-11" / "hardflip"))
import hard_elastic as elastic
from hard_rigid import H, D, V, OM, I, basis, gauss, initial
from storage import exclusive_output


def load(y, order, degree=None):
    """Bulk body force and the surface delta, integrated in reference volume."""
    rot = basis(y[4])
    a, b = rot[1]
    outer, inner = (0, 1) if abs(b) >= abs(a) else (1, 0)
    a, b = rot[1, outer], rot[1, inner]
    cuts = [-H, H]
    if a:
        cuts.extend(x for edge in (-H, H)
                    if -H < (x := (-y[1] - b * edge) / a) < H)
    cuts = np.sort(cuts)
    g, w = gauss(order)
    width = np.diff(cuts)[:, None] / 2
    ox = ((cuts[:-1, None] + width) + width * g).ravel()
    ow = (width * w).ravel()
    interface = -(y[1] + a * ox) / b
    end = np.clip(interface, -H, H)
    lo, hi = (end, np.full_like(end, H)) if b > 0 else (np.full_like(end, -H), end)
    half = (hi - lo) / 2
    X = np.empty((len(ox), len(g), 2))
    X[:, :, outer] = ox[:, None]
    X[:, :, inner] = (lo + half)[:, None] + half[:, None] * g
    X = X.reshape(-1, 2)
    weights = (ow[:, None] * half[:, None] * w / (2*H)**2).ravel()
    r = X @ rot.T
    q = y[:2] + r
    vel = y[2:4] + y[5] * r[:, ::-1] * [1, -1]
    # beta=(w*s,-w*x), Phi=acc*x on the positive side.
    spin = -OM
    acc = -V*V/D
    F = spin**2*q + 2*spin*vel[:, ::-1]*[-1, 1] - [acc, 0]
    cuts_body = (interface > -H) & (interface < H)
    surface = np.empty((sum(cuts_body), 2))
    surface[:, outer] = ox[cuts_body]
    surface[:, inner] = interface[cuts_body]
    rs = surface @ rot.T
    x = y[0] + rs[:, 0]
    # [dL/dq] - d[p]/dt cancels the normal shift term linear in v_s.
    surface_load = ow[cuts_body] / (abs(b)*(2*H)**2) * (.5*(spin*x)**2-acc*x)
    weighted = weights[:, None]*F
    total = weighted.sum(axis=0) + [0, surface_load.sum()]
    torque = (r[:, 1]*weighted[:, 0]-r[:, 0]*weighted[:, 1]).sum() - rs[:, 0]@surface_load
    rhs = np.r_[y[2:4], total, y[5], torque/I]
    if degree is None:
        return rhs
    def project(pts, forces):
        return elastic.shapes(pts, degree).T @ (forces @ rot)
    projected = project(X, weighted)
    if len(surface):
        projected += project(surface, np.column_stack([np.zeros_like(surface_load),surface_load]))
    # In the body's moving frame subtract centrifugal acceleration of its
    # rigid rotation. Uniform acceleration and angular acceleration are rigid
    # modes and disappear on projection onto elastic eigenvectors.
    # Integral of A_i against normalized P1(A_i/H) equals H/sqrt(3).
    projected[1, 0] += y[5]**2 * H/np.sqrt(3)
    projected[degree+1, 1] += y[5]**2 * H/np.sqrt(3)
    return rhs, projected.T.ravel()


def run(folder, degree, hz, end=48):
    folder.mkdir(parents=True, exist_ok=True)
    if (folder/"simulation.h5").exists():
        raise FileExistsError(folder/"simulation.h5")
    partial=folder/"simulation.partial.h5"
    if partial.exists():
        partial.rename(folder/f"interrupted-{time.time_ns()}.h5")
    elastic.HERE = folder
    lam, U = elastic.modes(degree)
    order = degree+2
    sol = solve_ivp(lambda t,y: load(y, 5), (-6, 6), initial(0), method="DOP853",
                    rtol=2e-11, atol=2e-12, max_step=.04, dense_output=True)
    if not sol.success:
        raise RuntimeError(sol.message)
    if end<6:
        raise ValueError("Specify an end time of at least 6 s")
    ts = np.arange(round((end+6)*hz)+1)/hz-6
    ys = sol.sol(np.minimum(ts, 6)).T
    after = ts > 6
    ys[after, :2] += (ts[after]-6)[:, None]*ys[after, 2:4]
    ys[after, 4] += (ts[after]-6)*ys[after, 5]
    coefficient = np.empty((len(ts), U.shape[0]))
    stop = 12*hz
    for k in range(stop+1):
        coefficient[k] = load(ys[k], order, degree)[1]
    corners = np.array([[-H,-H],[H,-H],[-H,H],[H,H]])
    # Verify entire cube remains in the exit chart throughout free coasting.
    if ys[stop,1] + np.sqrt(2)*H >= 0 or ys[stop,3] >= 0:
        raise ValueError("Coasting would encounter the entrance")
    coefficient[stop+1:] = coefficient[stop]
    F = coefficient@U
    state, heat, roundoff = elastic.evolve(F, lam, 1/hz)
    grid = np.linspace(-H,H,33)
    X = np.stack(np.meshgrid(grid,grid),axis=-1).reshape(-1,2)
    _, dx, dz = elastic.shapes(X, degree, True)
    nb = dx.shape[1]
    def strains(co):
        return np.stack([co[:, :nb]@dx.T, co[:, nb:]@dz.T,
                         (co[:, :nb]@dz.T + co[:, nb:]@dx.T)/2], axis=-1)
    path = folder/"simulation.partial.h5"
    final = folder/"simulation.h5"
    if final.exists():
        raise FileExistsError(final)
    peak = 0.
    stretch = 0.
    clearance = np.inf
    with h5py.File(path, "x") as f:
        f.attrs.update(model="sharp s=0; Newtonian small-strain Maxwell Ritz",
                       thickness_m=0., fracture=False, degree=degree, density=1000.,
                       mu_Pa=4.5e9, maxwell_modulus_Pa=2.5e9, relax_s=.4, c_m_s=299792458.)
        for name, val in dict(t=ts,rigid_state=ys,elastic_state=state,eigenvectors=U,
                stiffness_eigenvalues=lam,modal_heat=heat,modal_force=F,stress_points_xz=X).items():
            f.create_dataset(name,data=val,compression="lzf",shuffle=True)
        stress_ds=f.create_dataset("stress_Pa_xx_zz_xz",(len(ts),len(X),3),dtype="f8",chunks=(1,len(X),3),compression="lzf",shuffle=True)
        for k in range(0,len(ts),48):
            sl=slice(k,k+48)
            e=strains(state[sl,:,0]@U.T)
            z=strains(state[sl,:,2]@U.T)
            sig=2e3*(elastic.MU*e+elastic.MUV*(e-z))
            stress_ds[sl]=sig
            def principal_max(s):
                return np.max(abs((s[...,0]+s[...,1])/2)+np.hypot((s[...,0]-s[...,1])/2,s[...,2]))
            peak=max(peak,float(principal_max(sig)))
            stretch=max(stretch,float(principal_max(e)))
        for y in ys[:stop+1]:
            q=corners@basis(y[4]).T+y[:2]
            if q[:,1].min() <= 0 <= q[:,1].max():
                clearance=min(clearance,2-np.hypot(np.abs(q[:,0]).max(),H))
        if not (stretch<1e-4 and clearance>0 and np.isfinite(peak)):
            raise RuntimeError("Small-strain or face-only assumption failed")
        summary=dict(complete=True,case="hard",degree=degree,hz=hz,frames=len(ts),
                 end=float(ts[-1]),max_abs_principal_stress_Pa=peak,max_abs_principal_strain=stretch,
                 exit_velocity=ys[-1,2:4].tolist(),rim_clearance_lower_bound_m=clearance,
                 heat_roundoff_specific=float(roundoff),polynomial_order=degree)
        f.attrs["summary_json"]=json.dumps(summary)
        f.attrs["complete"]=True
    os.replace(path,final)
    temp=folder/"summary.tmp"
    temp.write_text(json.dumps(summary,indent=2))
    os.replace(temp,folder/"summary.json")
    print(json.dumps(summary),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--degree",type=int,default=10)
    p.add_argument("--hz",type=int,default=120)
    p.add_argument("--end",type=float,default=48)
    a=p.parse_args()
    with exclusive_output(a.output):
        run(a.output,a.degree,a.hz,a.end)
