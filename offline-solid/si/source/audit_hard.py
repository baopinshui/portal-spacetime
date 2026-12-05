"""Space/time convergence and first-order elastic feedback on bulk motion."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import pathlib,json,time
import h5py,numpy as np
from scipy.interpolate import CubicSpline
from scipy.integrate import solve_ivp
from hard_elastic import shapes,reconstruct
from hard_rigid import evaluate,basis,field,I
HERE=pathlib.Path(__file__).resolve().parent

def feedback(path,dt=.05):
    wall=time.perf_counter()
    with h5py.File(path) as f:
        ts=f['t'][:];Y=f['rigid_state'][:];S=f['elastic_state'][:];U=f['eigenvectors'][:];p=json.loads(f.attrs['summary_json'])['polynomial_order']
    # A fine grid through the throat, then slower sampling of relaxation.
    ix=np.unique(np.r_[np.arange(0,np.searchsorted(ts,10),round(dt/(ts[1]-ts[0]))),np.arange(np.searchsorted(ts,10),len(ts),48),len(ts)-1]).astype(int)
    jac=[];drive=[];coef=S[:,:,:2]@U.T if False else np.einsum('tmk,bm->tbk',S[:,:,:2],U)
    for k in ix:
        y=Y[k];rhs,A,W,_,_=evaluate(y,18,True);R=basis(y[4]);r=A@R.T;J=lambda x:np.column_stack([x[:,1],-x[:,0]])
        q=y[:2]+r;v=y[2:4]+y[5]*J(r);u=reconstruct(A,coef[k,:,0],p);du=reconstruct(A,coef[k,:,1],p);ur=u@R.T;vr=du@R.T
        f0=field(q,v)[0];df=field(q+ur,v+vr+y[5]*J(ur))[0]-f0
        di=2*np.sum(W*np.sum(A*u,axis=1));didot=2*np.sum(W*np.sum(A*du,axis=1))
        torque=np.sum(W*(np.sum(J(ur)*f0,axis=1)+np.sum(J(r)*df,axis=1)))
        drive.append(np.r_[0,0,W@df,0,(torque-rhs[5]*di-y[5]*didot)/I])
        mat=np.zeros((6,6));mat[0,2]=mat[1,3]=mat[4,5]=1
        if ts[k]<8:
            for j in range(6):
                h=1e-5;dy=np.zeros(6);dy[j]=h;mat[:,j]=(evaluate(y+dy,18)-evaluate(y-dy,18))/(2*h)
        jac.append(mat)
    jac=CubicSpline(ts[ix],np.array(jac));drive=CubicSpline(ts[ix],np.array(drive))
    sol=solve_ivp(lambda t,z:jac(t)@z+drive(t),[ts[0],ts[-1]],np.zeros(6),method='DOP853',rtol=2e-9,atol=1e-17,max_step=.05,dense_output=True)
    assert sol.success
    correction=sol.sol(ts).T
    return correction,dict(dt=dt,final_correction=correction[-1].tolist(),max_abs_correction=np.max(abs(correction),axis=0).tolist(),wall_seconds=time.perf_counter()-wall)

def space_time(label):
    roots={p:HERE/'results'/f'hard_{label}_p{p}_dt120' for p in [8,12,16]}
    ts=None;coefs={};out={}
    for p,root in roots.items():
        with h5py.File(root/'simulation.h5') as f:
            ts=f['t'][:];s=f['elastic_state'][:,:,0];U=f['eigenvectors'][:];a=s@U.T
            coefs[p]=a
    for p in [8,12]:
        nb=(p+1)**2;ids=np.array([j*17+i for j in range(p+1) for i in range(p+1)]);ids=np.r_[ids,289+ids]
        padded=np.zeros_like(coefs[16]);padded[:,ids]=coefs[p]
        # Legendre mass orthonormality gives the exact volume RMS difference.
        diff=np.linalg.norm(padded-coefs[16],axis=1)
        out[f'p{p}_vs_p16_max_displacement_rms_m']=float(diff.max())
    with h5py.File(HERE/'results'/f'hard_{label}_p16_dt240'/'simulation.h5') as f:
        fine=f['elastic_state'][::2];U=f['eigenvectors'][:];a=fine[:,:,0]@U.T
        out['dt120_vs_dt240_max_displacement_rms_m']=float(np.linalg.norm(a-coefs[16],axis=1).max())
        out['max_displacement_rms_m']=float(np.linalg.norm(fine[:,:,0],axis=1).max())
    return out

if __name__=='__main__':
    allrows={}
    for label in ['near','center','far']:
        path=HERE/'results'/f'hard_{label}_p16_dt240'/'simulation.h5'
        coarse,a=feedback(path,.1);fine,b=feedback(path,.05)
        audit=dict(convergence=space_time(label),feedback_coarse=a,feedback_fine=b,feedback_refinement_max_difference=np.max(abs(fine-coarse),axis=0).tolist())
        with h5py.File(path,'r+') as f:
            if 'rigid_first_order_correction' in f:del f['rigid_first_order_correction']
            f.create_dataset('rigid_first_order_correction',data=fine,compression='lzf',shuffle=True)
            summary=json.loads(f.attrs['summary_json']);y=f['rigid_state'][-1]+fine[-1]
            summary.update(first_order_elastic_feedback=True,leading_omega_world=summary['omega_world'],leading_speed=summary['speed'],omega_world=-float(y[5]),speed=float(np.linalg.norm(y[2:4])),center_velocity_chart=y[2:4].tolist(),feedback_audit=audit)
            f.attrs['summary_json']=json.dumps(summary)
        path.with_name('summary.json').write_text(json.dumps(summary,indent=2));allrows[label]=audit
        print(label,json.dumps(audit),flush=True)
    (HERE/'hard_convergence.json').write_text(json.dumps(allrows,indent=2))
