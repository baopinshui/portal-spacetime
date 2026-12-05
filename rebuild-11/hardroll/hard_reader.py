"""Restore every mode/internal variable and reconstruct arbitrary material points.

The saved SI hard model is a controlled small-strain approximation. Coordinates
inside the throat belong to the intrinsic chart, not to exterior Euclidean space.
"""
import json
import numpy as np,h5py
from hard import evolve,fields,averages,OMEGA

def rigid_at_index(f,k,ts):
    y=f['rigid_state'][k];omega=OMEGA*averages(y[0])[0]
    if 'rigid_first_order_correction' in f:
        y+=f['rigid_first_order_correction'][k]
        # The correction is already O(1e-11); a symmetric derivative keeps
        # the interpolation error well below the leading angular motion.
        a=max(0,k-1);b=min(len(ts)-1,k+1)
        omega+=(f['rigid_first_order_correction'][b,2]-f['rigid_first_order_correction'][a,2])/(ts[b]-ts[a])
    return y,omega

def state_at(path,t):
    with h5py.File(path) as f:
        ts=f['t'][:]
        if t<ts[0]-1e-12:raise ValueError('Before initial state')
        k=min(len(ts)-1,max(0,int(np.searchsorted(ts,t,side='right')-1)))
        y,omega=rigid_at_index(f,k,ts);s=f['elastic_state'][k];heat=f['modal_heat'][k]
        dt=t-ts[k];F=f['modal_force'][k];lam=f['stiffness_eigenvalues'][:]
        if dt>1e-12:
            if k+1<len(ts):
                h=ts[k+1]-ts[k];u=dt/h;y1,w1=rigid_at_index(f,k+1,ts)
                a,b,va,vb=y[0],y1[0],y[1],y1[1]
                y[0]=(2*u**3-3*u*u+1)*a+(u**3-2*u*u+u)*h*va+(-2*u**3+3*u*u)*b+(u**3-u*u)*h*vb
                y[1]=(6*u*u-6*u)/h*(a-b)+(3*u*u-4*u+1)*va+(3*u*u-2*u)*vb
                angle0=y[2];angle1=y1[2];w0=omega
                y[2]=(2*u**3-3*u*u+1)*angle0+(u**3-2*u*u+u)*h*w0+(-2*u**3+3*u*u)*angle1+(u**3-u*u)*h*w1
                omega=(6*u*u-6*u)/h*(angle0-angle1)+(3*u*u-4*u+1)*w0+(3*u*u-2*u)*w1
                F1=F+u*(f['modal_force'][k+1]-F)
            else:y[0]+=dt*y[1];y[2]+=dt*omega;F1=F
            ss,hh,_=evolve(np.stack([F,F1]),lam,dt,s,heat);s,heat=ss[-1],hh[-1]
        return dict(t=float(t),rigid=y,omega=omega,elastic=s,modal_heat=heat,eigenvectors=f['eigenvectors'][:],eigenvalues=lam,basis_indices=f['basis_indices'][:],summary=json.loads(f.attrs['summary_json']))

def reconstruct(state,A,gradients=False):
    """Return intrinsic-chart q,v; strain/stress tensors use material body axes."""
    A=np.asarray(A,dtype=float);coef=state['eigenvectors']@state['elastic'];y=state['rigid'];w=state['omega']
    if gradients:values,grad=fields(A,state['basis_indices'],coef,True)
    else:values=fields(A,state['basis_indices'],coef)
    u,du=values[:,:,0],values[:,:,1];cc=np.cos(y[2]);ss=np.sin(y[2]);R=np.array([[-cc,-ss,0],[-ss,cc,0],[0,0,1.]])
    r=(A+u)@R.T;q=r+[0,0,y[0]];v=du@R.T+w*np.column_stack([-r[:,1],r[:,0],np.zeros(len(A))])+[0,0,y[1]]
    out=dict(q=q,v=v,displacement_body=u,velocity_elastic_body=du,relaxed_displacement_body=values[:,:,2])
    if gradients:
        strain=.5*(grad[:,:,:,0]+grad[:,:,:,0].swapaxes(1,2));z=.5*(grad[:,:,:,2]+grad[:,:,:,2].swapaxes(1,2))
        out.update(strain_body=strain,stress_Pa=2*1000*(4.5e6*strain+2.5e6*(strain-z)))
    return out

def sample(path,t,A,gradients=False):return reconstruct(state_at(path,t),A,gradients)
