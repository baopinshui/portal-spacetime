"""Recover the complete saved linear modal model and reconstruct material points.

Coordinates are metres, times seconds. This is a small-strain approximation;
it is not a checkpoint of the nonlinear FEM model used for the soft material.
The polynomial coefficients, Maxwell amplitudes, modal heat and rigid motion
are all retained. Exterior continuation preserves the residual modal motion.
"""
import json
import h5py,numpy as np
from hard_elastic import shapes,evolve
from hard_rigid import basis

def state_at(path,t):
    with h5py.File(path) as f:
        ts=f['t'][:]
        if t<ts[0]-1e-12:raise ValueError('Time is before the initial state.')
        k=min(len(ts)-1,max(0,int(np.searchsorted(ts,t,side='right')-1)))
        y=f['rigid_state'][k];s=f['elastic_state'][k];heat=f['modal_heat'][k]
        if 'rigid_first_order_correction' in f:y+=f['rigid_first_order_correction'][k]
        U=f['eigenvectors'][:];lam=f['stiffness_eigenvalues'][:]
        F=f['modal_force'][k];summary=json.loads(f.attrs['summary_json'])
        dt=t-ts[k]
        if dt>1e-12:
            if k+1<len(ts):
                h=ts[k+1]-ts[k];u=dt/h;y1=f['rigid_state'][k+1]
                if 'rigid_first_order_correction' in f:y1+=f['rigid_first_order_correction'][k+1]
                # Hermite interpolation of the center and rigid orientation.
                a=y[[0,1,4]].copy();b=y1[[0,1,4]];va=y[[2,3,5]].copy();vb=y1[[2,3,5]]
                y[[0,1,4]]=(2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*h*va+(-2*u**3+3*u*u)*b+(u**3-u*u)*h*vb
                y[[2,3,5]]=(6*u*u-6*u)/h*(a-b)+(3*u*u-4*u+1)*va+(3*u*u-2*u)*vb
                F1=F+u*(f['modal_force'][k+1]-F)
            else:
                y[:2]+=dt*y[2:4];y[4]+=dt*y[5];F1=F
            ss,hh,_=evolve(np.stack([F,F1]),lam,dt,s,heat);s=ss[-1];heat=hh[-1]
    return dict(t=float(t),rigid=y,elastic=s,modal_heat=heat,eigenvectors=U,eigenvalues=lam,summary=summary)

def reconstruct(state,material_points,gradients=False):
    A=np.asarray(material_points,dtype=float);p=state['summary']['polynomial_order'];U=state['eigenvectors'];s=state['elastic'];y=state['rigid']
    B,Gx,Gz=shapes(A[:,[0,2]],p,True);nb=B.shape[1];coef=U@s
    fields=np.stack([B@coef[:nb],B@coef[nb:]],axis=1)
    u=fields[:,:,0];udot=fields[:,:,1];R=basis(y[4]);r=(A[:,[0,2]]+u)@R.T
    q=A.copy();q[:,[0,2]]=y[:2]+r
    v=np.zeros_like(q);v[:,[0,2]]=y[2:4]+udot@R.T+y[5]*np.column_stack([r[:,1],-r[:,0]])
    ans=dict(q=q,v=v,displacement_body=u,velocity_elastic_body=udot,relaxed_displacement_body=fields[:,:,2])
    if gradients:
        exx=Gx@coef[:nb,0];ezz=Gz@coef[nb:,0];exz=.5*(Gz@coef[:nb,0]+Gx@coef[nb:,0])
        zxx=Gx@coef[:nb,2];zzz=Gz@coef[nb:,2];zxz=.5*(Gz@coef[:nb,2]+Gx@coef[nb:,2])
        strain=np.stack([exx,exz,exz,ezz],-1).reshape(-1,2,2);relaxed=np.stack([zxx,zxz,zxz,zzz],-1).reshape(-1,2,2)
        ans.update(strain_body=strain,stress_Pa=2*1000*(4.5e6*strain+2.5e6*(strain-relaxed)))
    return ans

def sample(path,t,material_points,gradients=False):
    return reconstruct(state_at(path,t),material_points,gradients)
