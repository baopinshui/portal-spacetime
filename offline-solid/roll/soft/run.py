import argparse,json,time,hashlib,sys,datetime
import h5py
from solid import *

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--n',type=int,default=12);ap.add_argument('--end',type=float,default=40);ap.add_argument('--dt',type=float);ap.add_argument('--name',default='pilot');ap.add_argument('--mu',type=float,default=.18);ap.add_argument('--lam',type=float,default=0.);ap.add_argument('--muv',type=float,default=.10);ap.add_argument('--relax',type=float,default=.4);ap.add_argument('--threads',type=int,default=8);ap.add_argument('--pilot',action='store_true');ap.add_argument('--resume');ap.add_argument('--settle',type=float,default=2e-4)
    ap.add_argument('--gpu',action='store_true');ap.add_argument('--sample',type=float,default=1/120);ap.add_argument('--diagnostic-dt',type=float,default=.2);ap.add_argument('--speed',type=float,default=.5);ap.add_argument('--offset',type=float,default=0)
    ap.add_argument('--radius',type=float,default=6);ap.add_argument('--spin',type=float,default=.2);ap.add_argument('--body-speed',type=float,default=.5);ap.add_argument('--start',type=float,default=-3)
    ap.add_argument('--law',choices=['lognh','causal'],default='causal')
    ap.add_argument('--light-speed',type=float,default=C_SI);ap.add_argument('--density',type=float,default=1000.);ap.add_argument('--newtonian',action=argparse.BooleanOptionalAction,default=None)
    args=ap.parse_args()
    if args.newtonian is None:
        # The SI low-speed experiment has been checked against the exact,
        # cancellation-free equations. Keep finite-c for every other regime.
        args.newtonian=(args.light_speed==C_SI and max(abs(args.speed),abs(args.body_speed),abs(args.spin)*2.3,np.sqrt(2*(args.mu+args.muv)))<1.)
    
    if args.name=='production_n48':args.end=max(args.end,60.);args.settle=2e-6
    dest=HERE/'results'/args.name;dest.mkdir(parents=True,exist_ok=True)
    dt=args.dt or .16*(.88/args.n)/.8;params={k:getattr(args,k) for k in DEFAULT}
    config=dict(schema='portal-solid-si-1',n=args.n,dt_max=dt,start=-3,end=args.end,material=params,geometry=dict(R=2,a=.3,h=.12,axis_distance=6,center_speed=.5,center_gamma=2/np.sqrt(3),lab_omega=1/12,gluing='preserve',twist=0),cube_half=.44,quadrature='8 vertex points / trilinear hexahedron',integrator='SSPRK3',solver_sha256=hashlib.sha256((HERE/'solver.cpp').read_bytes()).hexdigest())
    (dest/'config.json').write_text(json.dumps(config,indent=2));wall=time.perf_counter();rows=[];settled_since=None
    timing=dict(evolution=0.,diagnostics=0.,trajectory_output=0.,checkpoints=0.)
    config['started_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    config['driver_sha256']=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
    config['gpu_sha256']=hashlib.sha256((HERE/'gpu.py').read_bytes()).hexdigest()
    config['c_m_s']=args.light_speed;config['solver_c']=0. if args.newtonian else args.light_speed;config['approximation']='analytic Newtonian limit, checked against cancellation-free finite-c solver' if args.newtonian else 'full finite-c equations';config['density_kg_m3']=args.density;config['units']=dict(length='m',time='s',velocity='m/s',specific_energy='J/kg',moduli='Pa divided by reference density');config['law']=args.law;config['start']=args.start;config['geometry'].update(axis_distance=args.radius,center_speed=args.speed if args.radius else 0,center_gamma=1/np.sqrt(1-(args.speed/args.light_speed)**2) if args.light_speed else 1 if args.radius else 1,lab_omega=args.speed/args.radius if args.radius else args.spin,cube_radial_offset=args.offset,body_speed=args.body_speed if args.radius==0 else 0)
    assert args.radius<0, 'This driver is specifically for axial roll.'
    config['geometry'].update(motion='axial_roll',axis_distance=0.,center_speed=0.,center_gamma=1.,lab_omega=args.spin,edge_speed=2*args.spin,body_speed=args.body_speed,phase_convention='undisturbed incoming center extrapolates to the entry central plane at t=0; mouth roll phase zero there')
    if args.light_speed and max(abs(args.body_speed),abs(args.spin)*2.3)>=args.light_speed:raise ValueError('Timelike admission failed')
    factory=Solid
    if args.gpu:
        from gpu import GPUSolid
        factory=GPUSolid
    config['backend']='CUDA float64' if args.gpu else 'CPU float64';config['sample_dt']=.2 if args.pilot else args.sample
    (dest/'config.json').write_text(json.dumps(config,indent=2))
    with factory(args.n,args.threads,params,t=args.start,speed=args.speed,offset=args.offset,radius=args.radius,spin=args.spin,body_speed=args.body_speed,law=args.law,c=config['solver_c']) as s,h5py.File(dest/'simulation.h5','w') as f:
        if s.q[:,2].min()<=ELL and not args.resume:raise ValueError('Initial cube already overlaps the throat; choose an earlier, genuinely external initial state.')
        f.attrs['config_json']=json.dumps(config);f.create_dataset('reference',data=s.reference);f.create_dataset('mass_weights',data=s.weights);f.create_dataset('surface_indices',data=s.surface)
        if args.resume:
            with h5py.File(args.resume) as prev:s.y[:]=prev['final/state'][:];settime(s.h,float(prev['final'].attrs['tau']))
            if args.gpu:s.upload()
        frames=f.create_group('trajectory');check=f.create_group('checkpoints')
        def series(name,shape):return frames.create_dataset(name,shape=(0,*shape),maxshape=(None,*shape),dtype='f8',chunks=(1,*shape),compression='lzf',shuffle=True)
        tq=series('q',(s.nv,3));tv=series('v',(s.nv,3));tt=frames.create_dataset('tau',(0,),maxshape=(None,),dtype='f8')
        sample=.2 if args.pilot else args.sample;diagnostic_dt=args.diagnostic_dt;nextdiag=s.t;nextcheck=s.t;index=0;nextlog=time.perf_counter();E0=None
        timing['setup']=time.perf_counter()-wall
        def checkpoint(name):
            if args.gpu:s.sync()
            g=check.create_group(name);g.attrs['tau']=s.t;g.create_dataset('state',data=s.y,compression='lzf',shuffle=True);f.flush()
        while True:
            if s.t>=nextdiag-1e-9:
                clock0=time.perf_counter()
                if args.gpu:row=s.fast_stats()
                else:
                    d,p,e=s.diag();row=motion_stats(s,d,p,e);row.update(sound_bound(s,d))
                rows.append(row)
                if E0 is None:E0=row['energy']
                row['energy_relative_error']=(row['energy']-E0)/max(abs(E0),float(s.weights.sum())*args.speed**2,1e-8)
                interior=np.abs(s.q[:,2])<=ELL
                if np.any(np.linalg.norm(s.q[interior,:2],axis=1)>=2):raise RuntimeError('Material reached the rim: face-only chart is insufficient; not continuing an invalid approximation.')
                if args.light_speed and row['sound_speed_upper_bound']>=args.light_speed:
                    checkpoint('material_limit');(dest/'material_limit.json').write_text(json.dumps(row,indent=2))
                    raise RuntimeError('Conservative acoustic speed certificate exceeds c; adjust constitutive parameters before production.')
                if row.get('nonrigid_v_rms',1)<args.settle and row.get('nonrigid_v_max',1)<5*args.settle and s.t>8:
                    if settled_since is None:settled_since=s.t
                else:settled_since=None
                nextdiag+=diagnostic_dt
                timing['diagnostics']+=time.perf_counter()-clock0
                if time.perf_counter()>=nextlog:
                    print(json.dumps({k:row.get(k) for k in ['t','min_s','max_s','min_stretch','max_stretch','nonrigid_v_rms','omega_rest_chart','energy_relative_error','sound_speed_upper_bound']}),flush=True);nextlog=time.perf_counter()+20
                    (dest/'progress.json').write_text(json.dumps(dict(row,wall_seconds=time.perf_counter()-wall),indent=2))
            clock0=time.perf_counter()
            tq.resize(index+1,axis=0);tv.resize(index+1,axis=0);tt.resize(index+1,axis=0);tq[index]=s.q;tv[index]=s.v;tt[index]=s.t;index+=1
            timing['trajectory_output']+=time.perf_counter()-clock0
            if s.t>=nextcheck-1e-9:
                clock0=time.perf_counter();checkpoint(f'{index:07d}');nextcheck+=2 if not args.pilot else 5
                timing['checkpoints']+=time.perf_counter()-clock0
            if s.t>=args.end-1e-9 or settled_since is not None and s.t-settled_since>=4:break
            target=min(args.end,s.t+sample);clock0=time.perf_counter();s.advance(target,dt)
            timing['evolution']+=time.perf_counter()-clock0
        if args.gpu:s.sync()
        final=f.create_group('final');final.attrs['tau']=s.t;final.create_dataset('state',data=s.y,compression='lzf',shuffle=True)
        d,p,e=s.diag();final.create_dataset('quadrature_diagnostics',data=d,compression='lzf',shuffle=True);final.create_dataset('canonical_momentum',data=p);final.create_dataset('nodal_energy',data=e)
        summary=motion_stats(s,d,p,e)|sound_bound(s,d)|dict(wall_seconds=time.perf_counter()-wall,nodes=s.nv,elements=s.nc,quadrature_points=8*s.nc,frames=index,settled=settled_since is not None and s.t-settled_since>=4,max_energy_relative_error=max(abs(r['energy_relative_error']) for r in rows),peak_min_stretch=min(r['min_stretch'] for r in rows),peak_max_stretch=max(r['max_stretch'] for r in rows),max_sound_bound=max(r['sound_speed_upper_bound'] for r in rows))
        summary.update(timing_seconds=timing,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        f.attrs['summary_json']=json.dumps(summary);(dest/'diagnostics.json').write_text(json.dumps(rows,indent=2));(dest/'summary.json').write_text(json.dumps(summary,indent=2));f.flush();print('COMPLETE '+json.dumps(summary),flush=True)

if __name__=='__main__':main()
