"""Exact central, normal-incidence dust cube in a purely rolling portal.

Uses precisely the quintic interpolation in proper-portal/core.js. Units are
metres and seconds, or the corresponding c=1 scale. No time stepping needed.
"""
import pathlib,json,time,hashlib
import numpy as np,h5py
HERE=pathlib.Path(__file__).resolve().parent
R,A,H=2.,.3,.12
L=np.pi*H/2
U=.5
OMEGA=.5/R
HALF=.44
START=-3.

def smooth(s):
    z=np.clip((np.asarray(s)+L)/(2*L),0,1)
    return z**3*(10-15*z+6*z*z)

def integrated_profile(s):
    """G(s)=integral from -L to s of f(s') ds', exact in all regions."""
    s=np.asarray(s);z=np.clip((s+L)/(2*L),0,1)
    g=2*L*z**4*(2.5-3*z+z*z)
    return np.where(s>=L,s,np.where(s<=-L,0.,g))

def labels(n=64):
    axis=np.linspace(-HALF,HALF,n+1)
    z,y,x=np.meshgrid(axis,axis,axis,indexing='ij')
    return np.stack([x,y,z],axis=-1).reshape(-1,3)

def config(c,n=64):
    gamma=1/np.sqrt(1-(U/c)**2)
    return dict(schema='portal-rolling-dust-template-2',c=c,R=R,a=A,h=H,
                rest_half_width=HALF,n=n,particles=(n+1)**3,
                entry_velocity_world=[0,0,-U],entry_edge_speed_at_R=.5,
                omega_local_z=OMEGA,outermost_rim_speed=OMEGA*(R+A),
                entry_center=[3.,0,0],exit_center=[-3.,0,0],
                mouth_bases='both identity; physical +Z rolling at entry; preserve gluing',
                offset=0,twist=0,entry_gamma=gamma,start_tau=START,final_tau=48.,
                time_convention='cube center crosses entry mouth central plane at tau=0; mouth phases equal at tau=0',
                size_convention='0.88 cube in its rest frame; laboratory longitudinal extent is 0.88/gamma',
                profile='f(s)=smoothstep5((s+L)/(2L)), clipped; L=pi*h/2',
                method='exact Hamiltonian geodesics; no ODE timestep error',
                state_columns=['x','y','s','p_x_per_rest_mass','p_y_per_rest_mass','p_s_per_rest_mass','elapsed_particle_proper_time'],
                matter='collisionless noninteracting dust; neglect self gravity',
                full_state_restoration='solve.state(labels(n),tau,c) from one unit-radius template plus layer entry times; no independent per-particle solve',
                metric_source_sha256=hashlib.sha256((HERE.parents[1]/'proper-portal/core.js').read_bytes()).hexdigest())

def state(ref,t,c):
    ref=np.asarray(ref);gamma=1/np.sqrt(1-(U/c)**2)
    Z=ref[...,2]/gamma;s=L-A+Z-U*t
    # Entry gluing reflects x, and the physical axial rotation maps to -Omega
    # in the common chart. phi_dot=+Omega*f, not the physical frame's spin.
    effective_time=(Z-A+L-integrated_profile(s))/U
    theta=OMEGA*effective_time;co=np.cos(theta);si=np.sin(theta)
    x=-ref[...,0]*co-ref[...,1]*si;y=-ref[...,0]*si+ref[...,1]*co
    out=np.zeros((*ref.shape[:-1],7));out[...,0]=x;out[...,1]=y;out[...,2]=s
    out[...,5]=-gamma*U;out[...,6]=(t-START)/gamma
    return out

def coord_velocity(st):
    f=smooth(st[...,2]);return np.stack([-OMEGA*f*st[...,1],OMEGA*f*st[...,0],np.full_like(f,-U)],axis=-1)

def world(ref,t,c):
    """Exterior lab positions at equal lab time t (mouth centers stationary).

    NaNs for throat particles. Columns are world X,Y,Z; sheet id 0 exit,
    1 entry, -1 throat. No auxiliary embedding is treated as physical space.
    """
    st=state(ref,t,c);side=np.where(st[:,2]>=L,1,np.where(st[:,2]<=-L,0,-1))
    out=np.full((len(ref),3),np.nan);entry=side==1;exit=side==0
    gamma=1/np.sqrt(1-(U/c)**2)
    out[entry]=ref[entry]*[1,1,1/gamma]+[3,0,-U*t]
    out[exit]=st[exit,:3]*[1,1,-1]+[-3,0,A-L]
    return out,side

def generate(c,label):
    begin=time.perf_counter();cfg=config(c);dest=HERE/'results'/label;dest.mkdir(parents=True,exist_ok=True)
    ref=labels(cfg['n']);initial=state(ref,START,c);final=state(ref,48,c)
    ts=np.arange(-180,181,dtype=float)/60
    zlayers=np.linspace(-HALF,HALF,cfg['n']+1);gamma=cfg['entry_gamma']
    # Exact factorization saves repeated transverse rotations of 274625 labels.
    s=L-A+zlayers[None,:]/gamma-U*ts[:,None]
    phase=OMEGA*(zlayers[None,:]/gamma-A+L-integrated_profile(s))/U
    tentry=(zlayers/gamma-A)/U;texit=tentry+2*L/U
    total_twist=OMEGA*2*HALF/(gamma*U)
    report=dict(label=label,particles=len(ref),c=c,omega=OMEGA,
                first_entry_time=float(tentry[0]),last_entry_time=float(tentry[-1]),
                first_exit_time=float(texit[0]),last_exit_time=float(texit[-1]),
                throat_duration=2*L/U,final_front_back_twist_radians=total_twist,
                final_front_back_twist_degrees=float(np.degrees(total_twist)),
                final_world_velocity=[0.,0.,U],final_speed_dispersion=0.,final_spin_rate=0.,
                final_transverse_velocity=0.,max_radius=float(np.sqrt(2)*HALF),
                energy_gain=0.,wall_seconds=None,
                note='zeros are exact identities of this specified normal-incidence solution, not rounded measurements')
    with h5py.File(dest/'simulation.h5','w') as f:
        f.attrs['config_json']=json.dumps(cfg)
        # Common template uses xi=time since crossing the entry boundary, r=1.
        xi=np.arange(-180,181,dtype=float)/60;template_s=L-U*xi
        template_phase=OMEGA*(L-integrated_profile(template_s))/U
        for key,value in [('reference_rest_axis',zlayers),
                          ('template/time_since_entry',xi),('template/s',template_s),
                          ('template/unit_xy',np.column_stack([np.cos(template_phase),np.sin(template_phase)])),
                          ('template/phase',template_phase),
                          ('initial/layer_state',initial.reshape(65,65,65,7)[:,0,0,:]),
                          ('final/layer_state',final.reshape(65,65,65,7)[:,0,0,:]),
                          ('layer_trajectory/tau',ts),('layer_trajectory/reference_rest_z',zlayers),
                          ('layer_trajectory/s',s),('layer_trajectory/rotation_phase',phase),
                          ('layer_trajectory/entry_tau',tentry),('layer_trajectory/exit_tau',texit)]:
            f.create_dataset(key,data=value,compression='gzip',compression_opts=4,shuffle=True)
        f['initial'].attrs['tau']=START;f['final'].attrs['tau']=48.
        f['initial'].attrs['layer_state_reference_xy']=[-HALF,-HALF]
        f['final'].attrs['layer_state_reference_xy']=[-HALF,-HALF]
        f['final'].attrs['full_reconstructed_state_sha256']=hashlib.sha256(final.tobytes()).hexdigest()
        f['template'].attrs['formula']='s=L-u*xi; delta=omega*(L-G(s))/u; xy=(cos(delta),sin(delta)). Rotate by omega*t_entry, multiply reflected reference xy; t_entry=(Z_rest/gamma-a)/u.'
        report['wall_seconds']=time.perf_counter()-begin;f.attrs['summary_json']=json.dumps(report)
    (dest/'config.json').write_text(json.dumps(cfg,indent=2));(dest/'summary.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True);return report

def restore(path,tau=48):
    with h5py.File(path) as f:
        cfg=json.loads(f.attrs['config_json']);ref=labels(cfg['n'])
    return cfg,ref,state(ref,tau,cfg['c'])

if __name__=='__main__':
    reports=[generate(1.,'relativistic'),generate(299792458.,'si')]
    (HERE/'results/summary.json').write_text(json.dumps(reports,indent=2))
