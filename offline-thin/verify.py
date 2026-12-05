"""Independent clipping, weak thin-layer and trajectory checks."""
import argparse
import json
from pathlib import Path
import sys
import h5py
import numpy as np
from scipy.spatial import ConvexHull
import hard
import hard_rigid as smooth
from run import library, mesh, save_json


def clipping_tests():
    dll=library()
    zero=np.zeros(3)
    vertices=np.vstack([zero,np.eye(3)])
    def independent(s):
        points=[vertices[i] for i in range(4) if s[i]>0]
        for i in range(4):
            for j in range(i):
                if (s[i]>0)!=(s[j]>0):
                    t=s[i]/(s[i]-s[j])
                    points.append(vertices[i]+t*(vertices[j]-vertices[i]))
        if len(points)<4:return 0.
        return 6*ConvexHull(points).volume
    rng=np.random.default_rng(73)
    states=np.r_[rng.uniform(-1,1,(128,4)),[[1,1,-1,-1],[1,1,1,-1],[1,-1,-1,-1]]]
    vol=gradient=0.
    for s in states:
        out=np.empty(5);dll.clipping(s,out)
        vol=max(vol,abs(out[0]-independent(s)))
        for j in range(4):
            delta=np.eye(4)[j]*1e-6
            gradient=max(gradient,abs(out[j+1]-(independent(s+delta)-independent(s-delta))/2e-6))
    assert vol<3e-14 and gradient<1e-8,(vol,gradient)
    return dict(tetrahedra=len(states),fraction_abs_error=vol,fraction_gradient_abs_error=gradient)


def thin_limit():
    # The independent legacy routine uses the actual quintic smooth-interior
    # fields and their derivatives, including shift and lapse, at finite L.
    # Integrate in material volume; evaluate at the same rigid state for each L.
    states=[smooth.initial(0).copy() for _ in range(4)]
    for y,(cx,cs,th) in zip(states,[(.11,-.31,.17),(.08,0,.07),(-.19,.21,-.28),(.04,.34,.08)]):
        y[:]=[cx,cs,-.013,-.39,th,.12]
    old=smooth.L
    rows=[]
    try:
        for thickness in [.02,.005,.001,.0001,.00001]:
            smooth.L=thickness
            errors=[np.max(abs(smooth.evaluate(y,16)-hard.load(y,10))) for y in states]
            rows.append(dict(half_thickness_m=thickness,max_acceleration_or_angular_acceleration_error=float(max(errors))))
    finally:smooth.L=old
    assert rows[-1]["max_acceleration_or_angular_acceleration_error"]<3e-6,rows
    return rows


def point_limit():
    """Independent relativistic mass shell for an initially lab-stationary dust probe."""
    from scipy.integrate import solve_ivp
    gamma=1/np.sqrt(1-.4**2)
    a=-.4**2*gamma**2/3; w=-.4*gamma**2/3
    rows=[]
    for x0,p0 in [(x,-gamma*.4) for x in [-.4,0.,.4]]+[(-.35,-.66),(.35,-.66)]:
        # Entrance tetrad is boosted normally by +0.4 relative to the lab.
        E=(1+a*x0)*np.hypot(1,p0)-(-w*x0)*p0
        # The circular orbit gives exactly E=gamma on this particular congruence.
        predicted=-np.sqrt((E-1)*(E+1))
        fgrid=np.linspace(0,1,201)
        D=E**2-(1+fgrid*a*x0)**2+(fgrid*w*x0)**2
        assert D.min()>0
        for L in [.01,.001,.0001]:
            def rhs(t,y):
                x,s,px,pz=y
                z=(s/L+1)/2
                if z<=0:f,df=0.,0.
                elif z>=1:f,df=1.,0.
                else:f,df=z**3*(10-15*z+6*z*z),15*z*z*(1-z)**2/L
                gam=np.sqrt(1+px*px+pz*pz)
                N=1+f*a*x
                return [N*px/gam-f*w*s,N*pz/gam+f*w*x,
                        -f*a*gam-f*w*pz,
                        -df*a*x*gam+w*(f+df*s)*px-df*w*x*pz]
            def exit_face(t,y):return y[1]+L
            exit_face.terminal=True;exit_face.direction=-1
            sol=solve_ivp(rhs,(0,15*L),[x0,L,0,p0],events=exit_face,method="DOP853",atol=2e-13,rtol=1e-12,max_step=L/6)
            assert sol.success and len(sol.t_events[0])==1
            px,pz=sol.y_events[0][0,2:]
            rows.append(dict(x=x0,incident_p_s=p0,predicted_outgoing_p_s=float(predicted),L=L,normal_error=float(abs(pz-predicted)),tangential_error=float(abs(px)),min_D=float(min(D))))
    assert max(r["normal_error"] for r in rows if r["L"]==.0001)<1e-6
    return rows


def hard_energy(folder):
    # Independent conserved rigid-energy integral for the sharp static metric.
    old=smooth.L
    try:
        smooth.L=0.
        with h5py.File(folder/"simulation.h5") as f:
            states=f["rigid_state"][::24]
        energies=[]
        for y in states:
            X,weights=smooth.quadrature(y[:2],y[4],7)
            q=y[:2]+X@smooth.basis(y[4]).T
            potential=(-smooth.V**2/smooth.D*q[:,0]-.5*smooth.OM**2*(q*q).sum(axis=1))*(q[:,1]>0)
            energies.append(.5*(y[2:4]@y[2:4]+smooth.I*y[5]**2)+weights@potential)
        drift=float(np.ptp(energies)/(.5*smooth.V**2))
        assert drift<1e-7,drift
        return dict(rigid_energy_drift_relative_to_incident_kinetic=drift)
    finally:smooth.L=old


def audit_fem(folder):
    with h5py.File(folder/"simulation.h5") as f:
        meta=json.loads(f.attrs["config_json"])
        p=f["q_v"]; cells=f["tetrahedra"][:]
        before=p[0,:,2]>0
        entered=np.zeros(len(before),int);returned=np.zeros_like(entered)
        min_speed=np.inf
        for idx in range(1,len(p),48):
            block=p[idx:idx+48]
            positive=block[:,:,2]>0
            old=np.vstack([before,positive[:-1]])
            down=old & ~positive
            up=~old & positive
            entered+=down.sum(axis=0);returned+=up.sum(axis=0)
            if np.any(down):min_speed=min(min_speed,float(np.min(abs(block[:,:,5][down]))))
            before=positive[-1]
        assert f.attrs["complete"] and np.all(entered==1) and np.all(returned==0)
        _,_,grad=mesh(meta["n"])
        assert np.max(abs(np.einsum("eai,eaj->eij",f["reference"][:][cells],grad)-np.eye(3)))<5e-13
        return dict(nodes=len(before),nodes_crossed_once=int(np.sum(entered==1)),return_crossings=int(returned.sum()),
                    min_sampled_abs_normal_chart_speed_at_crossing=min_speed)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    args=p.parse_args()
    out=dict(clipping=clipping_tests(),finite_thickness_weak_force=thin_limit(),finite_thickness_rel_dust=point_limit())
    for name in ["rel","soft"]:
        if (args.output/name/"summary.json").exists():out[name]=audit_fem(args.output/name)
    if (args.output/"hard"/"summary.json").exists():out["hard"]=hard_energy(args.output/"hard")
    save_json(args.output/"physics-checks.json",out)
    print(json.dumps(out,indent=2))
