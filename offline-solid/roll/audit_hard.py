import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import pathlib,json,time
import numpy as np,h5py
from scipy.interpolate import CubicSpline
from scipy.integrate import solve_ivp
from numpy.polynomial.legendre import legvander
from hard import HERE,H,L,OMEGA,INERTIA,segments,switch,fields,MU,MUV

def coefficients(path,step=8):
    with h5py.File(path) as f:
        ts=f['t'][::step];S=f['elastic_state'][::step];U=f['eigenvectors'][:];ids=f['basis_indices'][:]
        coef=np.einsum('tmk,bm->tbk',S,U,optimize=True)
    return ts,coef,ids

def compare(path1,path2,step1=8,step2=8):
    t,a,ids=coefficients(path1,step1);t2,b,ids2=coefficients(path2,step2)
    assert np.max(abs(t-t2))<1e-12
    lookup={tuple(row):i for i,row in enumerate(ids2)};pad=np.zeros_like(b)
    for i,row in enumerate(ids):pad[:,lookup[tuple(row)]]=a[:,i]
    return dict(displacement_rms_max=float(np.linalg.norm(pad[:,:,0]-b[:,:,0],axis=1).max()),velocity_rms_max=float(np.linalg.norm(pad[:,:,1]-b[:,:,1],axis=1).max()))

def feedback(path,stride=2):
    with h5py.File(path) as f:
        ts=f['t'][::stride];Y=f['rigid_state'][::stride];ids0=f['basis_indices'][:]
        keep=np.flatnonzero((ids0[:,1]<=2)&(ids0[:,2]<=2));ids=ids0[keep]
        U=f['eigenvectors'][keep];S=f['elastic_state'][::stride,:,:2]
        coef=np.einsum('tmk,bm->tbk',S,U,optimize=True)
    p=int(ids[:,3].max());a,i,j,k=ids.T;m=H/np.sqrt(3);m2=2*H*H/(3*np.sqrt(5))
    uzr2=(a==2)*((i==0)*(j==0)*INERTIA+(((i==2)&(j==0))|((i==0)&(j==2)))*m2)
    dotr=((a==0)*(i==1)*(j==0)+(a==1)*(i==0)*(j==1))*m
    # J is reversed in the material chart by the parity-preserving gluing.
    cross=((a==0)*(i==0)*(j==1)-(a==1).astype(int)*(i==1)*(j==0))*m
    rows=[]
    for ix,(C,V,theta) in enumerate(Y):
        if abs(C)>L+H:
            rows.append([0.,0.,0.,0.]);continue
        z,W=segments(C,p+4);f,fp=switch(C+z);zz=np.clip((C+z+L)/(2*L),0,1)
        fpp=60*zz*(1-zz)*(1-2*zz)/(4*L*L)
        B=legvander(z/H,p)*np.sqrt(2*np.arange(p+1)+1);F=W@f;Fp=W@fp;omega=OMEGA*F
        moment=lambda g,shape,v:np.dot((B.T@(W*g))[k]*shape,coef[ix,:,v])
        dw=OMEGA/INERTIA*(moment(fp,uzr2,0)+2*moment(f-F,dotr,0))
        da=OMEGA*(moment((OMEGA*f-omega)*fpp+OMEGA*fp*fp,uzr2,0)+2*moment(fp*(OMEGA*f-omega),dotr,0)-INERTIA*Fp*dw-moment(fp,cross,1))
        jac=OMEGA**2*INERTIA*(W@(fp*fp+f*fpp)-Fp*Fp-F*(W@fpp))
        rows.append([da,dw,jac,OMEGA*Fp])
    cs=CubicSpline(ts,np.array(rows))
    def rhs(t,y):
        da,dw,jac,wc=cs(t);return [y[1],jac*y[0]+da,wc*y[0]+dw]
    sol=solve_ivp(rhs,(ts[0],ts[-1]),np.zeros(3),method='DOP853',rtol=1e-9,atol=2e-20,dense_output=True,max_step=.02)
    assert sol.success
    return sol,dict(final=sol.y[:,-1].tolist(),max_abs=np.max(abs(sol.sol(ts)),axis=1).tolist())

def field_audit(path):
    with h5py.File(path) as f:
        rate=round(.1/(f['t'][1]-f['t'][0]));ts=f['t'][::rate];Y=f['rigid_state'][::rate];S=f['elastic_state'][::rate];U=f['eigenvectors'][:];ids=f['basis_indices'][:]
    # 13^3 points, all faces included; no sampling-based upper-bound claim.
    g=np.linspace(-H,H,13);A=np.stack(np.meshgrid(g,g,g,indexing='ij'),-1).reshape(-1,3)
    rows=[];peakstrain=peakstress=peakdisp=residual=0.
    K=lambda r:np.column_stack([r[:,1],-r[:,0],np.zeros(len(r))])
    for it,t in enumerate(ts):
        if t>8 and it%5:continue
        coef=U@S[it];values,grad=fields(A,ids,coef,True)
        u,udot=values[:,:,0],values[:,:,1];eps=.5*(grad[:,:,:,0]+grad[:,:,:,0].swapaxes(1,2));z=.5*(grad[:,:,:,2]+grad[:,:,:,2].swapaxes(1,2))
        stress=2*1000*(MU*eps+MUV*(eps-z));ev=np.linalg.eigvalsh(eps)
        strain=float(abs(ev).max());st=float(abs(np.linalg.eigvalsh(stress)).max());disp=float(np.linalg.norm(u,axis=1).max())
        peakstrain=max(peakstrain,strain);peakstress=max(peakstress,st);peakdisp=max(peakdisp,disp)
        if t<=4:
            C,V,theta=Y[it];zz,ww=segments(C,16);ff,fp0=switch(C+zz)
            omega=OMEGA*(ww@ff);wdot=OMEGA*(ww@fp0)*V
            def external(r,du):
                f,fp=switch(C+r[:,2]);v=omega*K(r)+du+[0,0,V]
                acc=2*OMEGA*f[:,None]*K(v)+OMEGA*fp[:,None]*v[:,2,None]*K(r)
                acc[:,:2]+=OMEGA**2*f[:,None]**2*r[:,:2]
                acc[:,2]=OMEGA**2*f*fp*np.sum(r[:,:2]**2,axis=1)-OMEGA*fp*np.sum(K(r)*v,axis=1)
                return acc
            delta=external(A+u,udot)-external(A,np.zeros_like(A))-2*omega*K(udot)-wdot*K(u)
            delta[:,:2]+=omega**2*u[:,:2]
            residual=max(residual,float(np.linalg.norm(delta,axis=1).max()))
        rows.append(dict(t=float(t),max_principal_strain=strain,max_principal_stress_Pa=st,max_displacement_m=disp))
    return dict(sampled_peak_principal_strain=peakstrain,sampled_peak_principal_stress_Pa=peakstress,sampled_peak_displacement_m=peakdisp,neglected_external_acceleration_residual_m_s2=residual,field_samples=rows)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--p',type=int,default=12);args=ap.parse_args()
    wall=time.perf_counter();root=HERE/'results';paths={p:root/f'hard_p{p}_dt240/simulation.h5' for p in [8,10,12]};fine=root/'hard_p12_dt480/simulation.h5'
    report=dict(p8_vs_p12=compare(paths[8],paths[12]),p10_vs_p12=compare(paths[10],paths[12]),dt240_vs_dt480=compare(paths[12],fine,8,16))
    if args.p!=12:
        finer=root/f'hard_p{args.p}_dt480/simulation.h5'
        report[f'p12_vs_p{args.p}']=compare(fine,finer,16,16);fine=finer
    print('CONVERGENCE',json.dumps(report),flush=True)
    coarse,a=feedback(fine,4);sol,b=feedback(fine,2)
    with h5py.File(fine,'r+') as f:
        ts=f['t'][:];corr=sol.sol(ts).T
        if 'rigid_first_order_correction' in f:del f['rigid_first_order_correction']
        f.create_dataset('rigid_first_order_correction',data=corr,compression='lzf',shuffle=True)
        report['feedback']=b;report['feedback_refinement_max']=np.max(abs(coarse.sol(ts).T-corr),axis=0).tolist()
        summary=json.loads(f.attrs['summary_json']);summary['final_center_speed_corrected']=-float(f['rigid_state'][-1,1]+corr[-1,1]);summary['final_angle_corrected']=float(f['rigid_state'][-1,2]+corr[-1,2]);summary['first_order_elastic_feedback']=True
        summary['heat_speed_loss_check']=float(summary['final_center_speed_corrected']-np.sqrt(.25-2*summary['final_heat_specific']))
        f.attrs['summary_json']=json.dumps(summary)
    print('FEEDBACK',json.dumps(report),flush=True)
    report.update(field_audit(fine));report['wall_seconds']=time.perf_counter()-wall
    with h5py.File(fine,'r+') as f:
        summary=json.loads(f.attrs['summary_json']);summary['audit']={k:v for k,v in report.items() if k!='field_samples'};f.attrs['summary_json']=json.dumps(summary)
    fine.with_name('summary.json').write_text(json.dumps(summary,indent=2));(HERE/'hard_audit.json').write_text(json.dumps(report,indent=2))
    print('COMPLETE',report['wall_seconds'],flush=True)
