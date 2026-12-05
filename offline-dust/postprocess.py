import json,pathlib,time
import h5py,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from dust import *
from reader import restore,exterior_events

def main():
    plot,axes=plt.subplots(2,5,figsize=(16,6.4),layout='constrained')
    data=[];details=[]
    for row,label in enumerate(['relativistic_center','si_center']):
        path=HERE/'results'/label/'simulation.h5'
        with h5py.File(path) as f:
            cfg=json.loads(f.attrs['config_json']);summary=json.loads(f.attrs['summary_json'])
            n=cfg['n'];side=n+1;ids=np.arange(side*side).reshape(side,side)[::4,::4].ravel()
            ts=f['trajectory/tau'][:];ct=float(f['coast'].attrs['tau']);cs=f['coast/state'][:];eps=1/cfg['c']**2
            trajectories=f['trajectory/state'][:,ids,:2]
            item=dict(label=label,c=cfg['c'],side=len(range(0,side,4)),times=ts[::2].round(8).tolist(),
                      q=trajectories[::2].round(7).tolist(),coast_tau=ct,coast_q=cs[ids,:2].tolist(),
                      coast_v=outgoing_velocity(cs,eps)[ids].tolist())
            data.append(item)
            # Final saved state and reader are bit-identical at final/frame epochs.
            _,_,check=restore(path,48);assert np.array_equal(check,f['final/state'][:])
            _,_,check=restore(path,float(ts[100]));assert np.array_equal(check,f['trajectory/state'][100])
            # Cross-check FULL production grid against doubled timestep at coast epoch.
            initial=f['initial_state'][:];coarse=initial.copy();advance(coarse,ct+6,1/1920,eps)
            coarse_error=float(abs(coarse[:,:4]-cs[:,:4]).max())
            assert coarse_error<3e-7
            # Trapezoid refinement of integrated outgoing observables on nested labels.
            gridv=outgoing_velocity(cs,eps).reshape(side,side,2)
            means={str(k): (trapezoid_weights(n//k)@gridv[::k,::k].reshape(-1,2)).tolist() for k in [1,2,4]}
            # Spatial Jacobian in label space: zero means a fold of the dust sheet,
            # not an ODE failure. Outgoing flow is affine in time for each label.
            q=cs[:,:2].reshape(side,side,2);v=gridv;dx=.88/n
            qz,qx=np.gradient(q,dx,axis=(0,1),edge_order=2)
            vz,vx=np.gradient(v,dx,axis=(0,1),edge_order=2)
            det=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
            A=det(vx,vz);B=det(vx,qz)+det(qx,vz);C0=det(qx,qz)
            disc=B*B-4*A*C0;roots=[]
            for sign in [-1,1]:
                with np.errstate(invalid='ignore',divide='ignore'):
                    r=(-B+sign*np.sqrt(disc))/(2*A)
                roots.extend(r[(disc>=0)&(r>=0)&(abs(A)>1e-15)].ravel().tolist())
            near=abs(A)<=1e-15
            with np.errstate(divide='ignore',invalid='ignore'):rr=-C0/B
            roots.extend(rr[near&(rr>=0)&np.isfinite(rr)].ravel().tolist())
            caustic=ct+min(roots) if roots else None
            # Do not promote very remote, noise-sensitive extrapolations to a prediction.
            if caustic is not None and caustic>48:caustic=None
            # Check orientation across saved frames, useful for caustics in throat.
            first_fold=None;initial_sign=-1
            for j in range(0,len(ts),4):
                q0=f['trajectory/state'][j,:,:2].reshape(side,side,2)
                zz,xx=np.gradient(q0,dx,axis=(0,1),edge_order=2)
                if np.any(det(xx,zz)*initial_sign<=0):first_fold=float(ts[j]);break
            detail=dict(label=label,production_dt_comparison_max_state_error=coarse_error,
                        mean_velocity_chart_by_grid_stride=means,
                        estimated_first_outgoing_caustic_within_tau48=caustic,
                        first_sampled_fold_tau=first_fold,
                        caustic_method='finite differences in initial labels, quadratic determinant of exact ballistic map; estimate, not a rigorous minimum',
                        restore_bitwise_verified=True)
            details.append(detail)
        for col,T in enumerate([-3.,0.,3.,12.,48.]):
            _,_,st=restore(path,T);q=st[:,:2].reshape(side,side,2)
            center=trapezoid_weights(n)@st[:,:2];q=q-center
            ax=axes[row,col]
            for k in range(0,side,8):
                ax.plot(q[k,:,0],-q[k,:,1],color=plt.cm.viridis(k/n),lw=.55)
                ax.plot(q[:,k,0],-q[:,k,1],color=plt.cm.viridis(k/n),lw=.55)
            ax.set_aspect('equal',adjustable='datalim');ax.grid(alpha=.2)
            ax.set_title(f'{label.split("_")[0]} | tau={T:g}')
            ax.set_xlabel('x - mean(x)');ax.set_ylabel('-s + mean(s)')
    plot.suptitle('Collisionless central dust sheet | each panel follows its centroid\nLines connect initial particle labels only: no springs; common portal-time slices, not optical images')
    plot.savefig(HERE/'snapshots.png',dpi=150);plt.close(plot)
    (HERE/'results/validation.json').write_text(json.dumps(details,indent=2))
    template=(HERE/'preview-template.html').read_text(encoding='utf8')
    (HERE/'preview.html').write_text(template.replace('__DATA__',json.dumps(data,separators=(',',':'))),encoding='utf8')
    print(json.dumps(details,indent=2),flush=True)

if __name__=='__main__':main()
