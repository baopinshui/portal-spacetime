"""C1-up-to-recorded-residual visual continuation in exterior Minkowski space.

This is an explicitly labelled approximation, never a replacement for the saved
full FEM state. Each material point is put on a uniformly rotating worldline in
the total-momentum rest frame, then transformed back with exact simultaneity.
"""
import json,pathlib
import h5py,numpy as np

def rotate(x,omega,t):
    w=np.linalg.norm(omega)
    if w<1e-18:return x.copy()
    axis=omega/w;a=np.asarray(t)*w;c=np.cos(a)[...,None];s=np.sin(a)[...,None]
    return x*c+np.cross(axis,x)*s+(x@axis)[...,None]*axis*(1-c)

def trajectory(parameters,shape,tau):
    V=np.array(parameters['velocity_chart']);C=np.array(parameters['center_chart']);omega=np.array(parameters['omega_rest_chart'])
    eps=parameters.get('inverse_c_squared',1/299792458.**2);v2=V@V;gamma=1/np.sqrt(1-eps*v2);boost=eps*gamma*gamma/(gamma+1)
    elapsed=np.asarray(tau)-parameters['tau0'];sigma=np.full(shape.shape[0],elapsed/gamma,dtype=float)
    for _ in range(12):
        r=rotate(shape,omega,sigma);u=np.cross(omega,r)
        delta=(gamma*(sigma+eps*(r@V))-elapsed)/(gamma*(1+eps*(u@V)));sigma-=delta
        if abs(delta).max()<2e-13:break
    r=rotate(shape,omega,sigma);u=np.cross(omega,r)
    q=C+np.outer(gamma*sigma,V)+r+boost*np.outer(r@V,V)
    v=(u+np.outer(gamma+boost*(u@V),V))/(gamma*(1+eps*(u@V)))[:,None]
    return q,v

def prepare(path):
    with h5py.File(path,'r+') as f:
        summary=json.loads(f.attrs['summary_json']);cfg=json.loads(f.attrs['config_json']);nv=(cfg['n']+1)**3
        if 'continuation' in f:
            prior=json.loads(f['continuation'].attrs['parameters_json'])
            if prior['omega_rest_chart']==summary['omega_rest_chart'] and prior['center_chart']==summary.get('rotation_center_chart'):
                return json.loads(f['continuation'].attrs['validation_json'])
        state=f['final/state'];q=state[:3*nv].reshape(-1,3);v=state[3*nv:6*nv].reshape(-1,3);weights=f['mass_weights'][:]
        if summary['max_s']>=-np.pi*.12/2:raise ValueError('The complete body must be in the static exterior.')
        if 'rotation_center_chart' not in summary:raise ValueError('Update the relativistic centroid diagnostic before preparing continuation.')
        V=np.array(summary['center_velocity']);center=np.array(summary['rotation_center_chart']);omega=np.array(summary['omega_rest_chart']);r=q-center
        c=cfg.get('solver_c',cfg['c_m_s']);eps=1/c**2 if c else 0.;gamma=1/np.sqrt(1-eps*(V@V));boost=eps*gamma*gamma/(gamma+1)
        rest=r+boost*np.outer(r@V,V);rest_time=-gamma*eps*(r@V);shape=rotate(rest,omega,-rest_time)
        pars=dict(inverse_c_squared=eps,c_m_s=cfg['c_m_s'],tau0=float(f['final'].attrs['tau']),velocity_chart=V.tolist(),center_chart=center.tolist(),omega_rest_chart=omega.tolist(),approximation='Uniform translation plus uniform rest-frame rotation; position-exact at handoff, velocity residual explicitly recorded. Does not continue the internal FEM state.')
        qc,vc=trajectory(pars,shape,pars['tau0']);mismatch=np.linalg.norm(vc-v,axis=1)
        checks=dict(position_jump_max=float(abs(qc-q).max()),velocity_jump_rms=float(np.sqrt(np.sum(weights*mismatch*mismatch)/weights.sum())),velocity_jump_max=float(mismatch.max()),max_rotational_speed_rest=float(np.linalg.norm(np.cross(omega,shape),axis=1).max()))
        dt=1e-3;qa,va=trajectory(pars,shape,pars['tau0']+10);qp,_=trajectory(pars,shape,pars['tau0']+10+dt);qm,_=trajectory(pars,shape,pars['tau0']+10-dt)
        checks['velocity_derivative_error']=float(abs((qp-qm)/(2*dt)-va).max())
        assert checks['position_jump_max']<1e-10 and checks['velocity_derivative_error']<1e-8
        assert eps*checks['max_rotational_speed_rest']**2<1
        if 'continuation' in f:del f['continuation']
        group=f.create_group('continuation');group.attrs['parameters_json']=json.dumps(pars);group.attrs['validation_json']=json.dumps(checks);group.create_dataset('body_shape_rest',data=shape,compression='lzf',shuffle=True)
    pathlib.Path(path).with_name('continuation.json').write_text(json.dumps(dict(parameters=pars,validation=checks),indent=2))
    return checks

def sample(path,tau,indices=None):
    with h5py.File(path) as f:
        pars=json.loads(f['continuation'].attrs['parameters_json']);shape=f['continuation/body_shape_rest'][:]
    if tau<pars['tau0']:raise ValueError('Use the saved numerical trajectory before the handoff.')
    if indices is not None:shape=shape[indices]
    return trajectory(pars,shape,tau)

if __name__=='__main__':
    import sys
    for path in sys.argv[1:]:print(path,prepare(path))
