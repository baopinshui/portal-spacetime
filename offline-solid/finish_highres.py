"""Validate, summarize, and package only the three authorized production cases."""
import json,pathlib,time,datetime,shutil,hashlib
import numpy as np,h5py
from reader import restore,restore_at
from solid import motion_stats,sound_bound,ELL
from refresh_rotation import refresh
from coast import prepare
HERE=pathlib.Path(__file__).resolve().parent

def finish():
    records=[];checks=[]
    for label,offset in [('near',-1),('center',0),('far',1)]:
        dest=HERE/'results'/f'production_axis15_{label}_n48';path=dest/'simulation.h5'
        refresh(path);summary=json.loads((dest/'summary.json').read_text());rows=json.loads((dest/'diagnostics.json').read_text());cfg=json.loads((dest/'config.json').read_text())
        coast=prepare(path)
        with h5py.File(path,'r+') as f:
            ts=f['trajectory/tau'][:];nv=(cfg['n']+1)**3;clearance=np.inf;finite=True
            n=cfg['n'];nc=n**3;el=np.arange(nc);ix=el%n;iy=(el//n)%n;iz=el//(n*n)
            conn=np.stack([ix+(b&1)+(n+1)*(iy+((b>>1)&1)+(n+1)*(iz+(b>>2))) for b in range(8)],axis=1).astype('i4')
            if 'hex_connectivity' not in f:f.create_dataset('hex_connectivity',data=conn,compression='lzf')
            f.attrs['state_layout_json']=json.dumps(dict(q=dict(offset=0,shape=[nv,3]),v=dict(offset=3*nv,shape=[nv,3]),Z=dict(offset=6*nv,shape=[nc,8,3,3]),heat=dict(offset=6*nv+72*nc,shape=[nc,8])))
            cfg['geometry'].update(entry_rotation_axis_origin=[0,0,0],entry_rotation_axis_direction=[0,1,0],exit_center=[-10,0,0])
            cfg['units']=dict(c=1,reference_rest_energy_density=1,coordinate_time='shared mouth central proper time tau')
            f.attrs['config_json']=json.dumps(cfg);(dest/'config.json').write_text(json.dumps(cfg,indent=2))
            # Stream; never load the tens-of-GB full trajectory into RAM.
            for k,t in enumerate(ts):
                q=f['trajectory/q'][k];v=f['trajectory/v'][k]
                finite=bool(finite and np.isfinite(q).all() and np.isfinite(v).all())
                mask=np.abs(q[:,2])<=ELL
                if mask.any():clearance=min(clearance,float(np.min(2-np.linalg.norm(q[mask,:2],axis=1))))
            assert finite and clearance>0
            with restore(path) as state:
                assert np.array_equal(state.y,f['final/state'][:]);d,p,e=state.diag();computed=motion_stats(state,d,p,e)|sound_bound(state,d)
                assert abs(computed['energy']/summary['energy']-1)<1e-12
            tail=[r for r in rows if r['t']>=summary['t']-4-1e-9]
            settled=len(tail)>=20 and all(r.get('nonrigid_v_rms',1)<2e-6 and r.get('nonrigid_v_max',1)<1e-5 for r in tail)
            summary.update(settled=settled,settled_criterion=dict(rms_max=2e-6,point_max=1e-5,hold_time=4,adaptive_termination=False),continuation_validation=coast)
            f.attrs['summary_json']=json.dumps(summary)
        (dest/'summary.json').write_text(json.dumps(summary,indent=2))
        coarse=json.loads((HERE/'results'/f'causal_axis15_{label}_n24'/'summary.json').read_text())
        halfdir=HERE/'results'/f'causal_axis15_{label}_n24_halfdt'
        refresh(halfdir/'simulation.h5');half=json.loads((halfdir/'summary.json').read_text())
        reference=json.loads((HERE/'results'/f'causal_axis15_{label}_n12'/'summary.json').read_text())
        w=lambda s:-s['omega_rest_chart'][1];speed=lambda s:float(np.linalg.norm(s['center_velocity']))
        rec=dict(label=label,offset=offset,summary=summary,wall_seconds=json.loads((dest/'process_timing.json').read_text())['wall_seconds'],speed=speed(summary),omega=w(summary),period=2*np.pi/abs(w(summary)),coast=coast,
          convergence=dict(omega_n12=w(reference),omega_n24=w(coarse),omega_n24_small_dt=w(half),omega_n48=w(summary),
          delta_time_omega=abs(w(half)-w(coarse)),delta_space_omega=abs(w(summary)-w(half)),richardson_omega_error_estimate=abs(w(summary)-w(half))/3,
          delta_time_velocity=float(np.linalg.norm(np.array(half['center_velocity'])-coarse['center_velocity'])),delta_space_velocity=float(np.linalg.norm(np.array(summary['center_velocity'])-half['center_velocity']))))
        records.append(rec);checks.append(dict(label=label,all_trajectory_finite=finite,rim_clearance_all_saved_frames=clearance,full_state_restore_identical=True,coast=coast))
        print('POSTPROCESSED',label,json.dumps(rec['convergence']),flush=True)
    # Reproduce a complete nontrivial interval, including strain and heat.
    path=HERE/'results'/'production_axis15_far_n48'/'simulation.h5'
    with h5py.File(path) as f:
        groups=sorted([(float(g.attrs['tau']),name) for name,g in f['checkpoints'].items()]);idx=int(np.argmin([abs(t) for t,name in groups]));t0,key=groups[idx];t1,nextkey=groups[idx+1];target=f['checkpoints/'+nextkey+'/state'][:];ts=f['trajectory/tau'][:];cfg=json.loads(f.attrs['config_json'])
    wall=time.perf_counter()
    with restore(path,'checkpoints/'+key,gpu=True) as state:
        for t in ts[(ts>t0+1e-12)&(ts<=t1+1e-12)]:state.advance(float(t),cfg['dt_max'])
        state.sync();error=float(abs(state.y-target).max());assert error<1e-9,error
    restart=dict(t0=t0,t1=t1,max_absolute_full_state_error=error,wall_seconds=time.perf_counter()-wall)
    result=dict(cases=records,validation=checks,restart=restart)
    (HERE/'results'/'high_resolution_report.json').write_text(json.dumps(result,indent=2))
    (HERE/'results'/'production_summary.json').write_text(json.dumps([dict(name=f"production_axis15_{x['label']}_n48",**x['summary']) for x in records],indent=2))
    print('RESTART',restart,flush=True)
    # Keep an exact executable-source snapshot alongside the results.
    snapshot=HERE/'highres-source';snapshot.mkdir(exist_ok=True)
    for name in ['solver.cpp','build.cmd','solid.py','gpu.py','run.py','production.py','reader.py','coast.py','refresh_rotation.py','finish_highres.py']:
        shutil.copy2(HERE/name,snapshot/name)
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in snapshot.iterdir() if p.is_file()}
    (snapshot/'sha256.json').write_text(json.dumps(manifest,indent=2))
    return result

if __name__=='__main__':finish()
