import argparse,json,time,hashlib,datetime
import h5py,numpy as np
from dust import *

def run(label,c,n=128,dt=1/3840):
    begin=time.perf_counter();eps=1/c**2;state,ref,axis=initialize(n,eps);weights=trapezoid_weights(n)
    dest=HERE/'results'/label;dest.mkdir(parents=True,exist_ok=True)
    config=dict(schema='portal-dust-sheet-1',c=c,n=n,axis_distance=3,R=2,a=.3,h=.12,
                center_speed=.4,cube_half=.44,offset=0,start=-6,sample_dt=1/60,dt_max=dt,
                motion='uniform circular orbit and co-rotation; lab omega=0.4/3',
                initial_state='dust at rest in entry laboratory; uniform rest density',
                matter='collisionless noninteracting test particles; no self gravity',
                gluing='preserve',twist=0,exit_center=[-10,0,0],
                state_columns=['x','s','p_x_per_rest_mass','p_s_per_rest_mass','elapsed_particle_proper_time'],
                symmetry='single central sheet y=0, p_y=0; no three-dimensional reconstruction',
                particles=(n+1)**2,independent_trajectories=(n+1)**2,
                integrator='float64 classical RK4; analytic outgoing inertial propagation',
                time_definition='shared mouth central proper time tau; entry lab T differs from tau',
                entry_lab_time_formula='T=gamma*(tau+speed*(0.3+s-L)/c^2)',
                exit_lab_mapping='T=tau; X=-10+x; Y=0; Z=0.3-L-s',
                continued_to_tau=48.,source_hashes=json.loads((HERE/'source-hashes.json').read_text()))
    (dest/'config.json').write_text(json.dumps(config,indent=2))
    E0=diagnostic(state,eps)[:,0];maxerr=0.;rows=[];maxrad=0.;first=None;lastlog=begin
    with h5py.File(dest/'simulation.h5','w') as f:
        f.attrs['config_json']=json.dumps(config)
        f.create_dataset('reference_xz',data=ref)
        f.create_dataset('quadrature_weights_xz',data=weights)
        f.create_dataset('initial_state',data=state)
        times=f.create_dataset('trajectory/tau',(0,),maxshape=(None,),dtype='f8')
        states=f.create_dataset('trajectory/state',(0,len(state),5),maxshape=(None,len(state),5),dtype='f8',chunks=(1,len(state),5),compression='lzf',shuffle=True)
        for frame in range(1201):
            tau=-6+frame/60
            if frame:advance(state,1/60,dt,eps)
            inside=abs(state[:,1])<=L
            if np.any(inside):maxrad=max(maxrad,float(abs(state[inside,0]).max()))
            err=float(abs(diagnostic(state,eps)[:,0]-E0).max());maxerr=max(maxerr,err)
            times.resize(frame+1,axis=0);states.resize(frame+1,axis=0);times[frame]=tau;states[frame]=state
            out=state[:,1]<-L
            if first is None and np.any(out):first=tau
            if frame%30==0:rows.append(dict(tau=tau,exit_fraction=float(weights@out),max_energy_error=err))
            if time.perf_counter()-lastlog>20:
                print(label,'tau',tau,'exit',out.mean(),'elapsed',time.perf_counter()-begin,flush=True);lastlog=time.perf_counter()
            if np.all(out):break
        if not np.all(out):raise RuntimeError('Not all particles exited by tau=14; inspect before extending.')
        f.create_dataset('coast/state',data=state);f['coast'].attrs['tau']=tau
        end=coast(state,48-tau,eps);f.create_dataset('final/state',data=end);f['final'].attrs['tau']=48.
        vel=outgoing_velocity(state,eps);mean=weights@vel;dv=vel-mean
        # Equal exit LAB time quantities, not a best-fit rigid body's spin.
        samples=[]
        for T in [tau,6.,12.,24.,48.]:
            q=coast(state,T-tau,eps)[:,:2];center=weights@q;r=q-center
            L_y=float(weights@(r[:,1]*state[:,2]-r[:,0]*state[:,3]))
            spread=np.sqrt(weights@(r*r))
            samples.append(dict(tau=T,center_xs=center.tolist(),rms_size_xs=spread.tolist(),
                                bounds_xs=[q.min(0).tolist(),q.max(0).tolist()],specific_angular_momentum_y=L_y,
                                fitted_rotation_rate_y=float(weights@(r[:,1]*dv[:,0]-r[:,0]*dv[:,1])/(weights@np.sum(r*r,axis=1)))))
        summary=dict(label=label,wall_seconds=time.perf_counter()-begin,particles=len(state),
                     first_exit_sample_tau=first,all_exited_sample_tau=tau,frames=frame+1,
                     max_sampled_face_radius=maxrad,max_specific_energy_error=maxerr,
                     exit_speed_range=np.linalg.norm(vel,axis=1)[[np.argmin(np.linalg.norm(vel,axis=1)),np.argmax(np.linalg.norm(vel,axis=1))]].tolist(),
                     mean_exit_velocity_world=[float(mean[0]),0.,float(-mean[1])],
                     velocity_dispersion_rms=float(np.sqrt(weights@np.sum(dv*dv,axis=1))),
                     outgoing_samples=samples,completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        f.attrs['summary_json']=json.dumps(summary)
    (dest/'summary.json').write_text(json.dumps(summary,indent=2));(dest/'diagnostics.json').write_text(json.dumps(rows,indent=2))
    print('COMPLETE '+json.dumps(summary),flush=True)
    return summary

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--n',type=int,default=128);ap.add_argument('--dt',type=float,default=1/3840);args=ap.parse_args()
    results=[run('relativistic_center',1.,args.n,args.dt),run('si_center',299792458.,args.n,args.dt)]
    (HERE/'results/summary.json').write_text(json.dumps(results,indent=2))
