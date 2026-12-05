"""Stream validation and comparison of the four new production data sets."""
import pathlib,json,hashlib,time,shutil,platform
import numpy as np,h5py
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent

def compare(coarse,fine,end=None):
    out=dict(position_rms_max=0.,velocity_rms_max=0.,position_point_max=0.,velocity_point_max=0.)
    with h5py.File(coarse/'simulation.h5') as a,h5py.File(fine/'simulation.h5') as b:
        ca=json.loads(a.attrs['config_json']);cb=json.loads(b.attrs['config_json']);na,nb=ca['n'],cb['n'];stride=nb//na;assert nb%na==0
        ta,tb=a['trajectory/tau'][:],b['trajectory/tau'][:];w=a['mass_weights'][:];w=w/w.sum();count=0
        for i,t in enumerate(ta):
            if t>tb[-1]+1e-9 or end is not None and t>end+1e-9:break
            j=int(np.argmin(abs(tb-t)))
            if abs(tb[j]-t)>1e-8:continue
            for variable,label in [('q','position'),('v','velocity')]:
                qa=a['trajectory/'+variable][i];qb=b['trajectory/'+variable][j].reshape(nb+1,nb+1,nb+1,3)[::stride,::stride,::stride].reshape(-1,3)
                d=np.linalg.norm(qa-qb,axis=1);out[label+'_rms_max']=max(out[label+'_rms_max'],float(np.sqrt(w@(d*d))));out[label+'_point_max']=max(out[label+'_point_max'],float(d.max()))
            count+=1
        out.update(common_frames=count,end=float(min(ta[-1],tb[-1],end if end is not None else np.inf)),n_coarse=na,n_fine=nb)
    return out

def validate(path):
    with h5py.File(path,'r+') as f:
        cfg=json.loads(f.attrs['config_json']);n=cfg['n'];nv=(n+1)**3;nc=n**3
        assert f['final/state'].shape==(6*nv+80*nc,)
        ts=f['trajectory/tau'][:];assert np.all(np.diff(ts)>0)
        clearance=np.inf;peak=0.
        for i in range(len(ts)):
            q=f['trajectory/q'][i];v=f['trajectory/v'][i];assert np.isfinite(q).all() and np.isfinite(v).all()
            mask=abs(q[:,2])<=np.pi*.12/2
            if mask.any():clearance=min(clearance,float((2-np.linalg.norm(q[mask,:2],axis=1)).min()))
        assert clearance>0
        el=np.arange(nc);ix=el%n;iy=(el//n)%n;iz=el//(n*n)
        if 'hex_connectivity' not in f:
            conn=np.stack([ix+(b&1)+(n+1)*(iy+((b>>1)&1)+(n+1)*(iz+(b>>2))) for b in range(8)],axis=1).astype('i4')
            f.create_dataset('hex_connectivity',data=conn,compression='lzf')
        f.attrs['state_layout_json']=json.dumps(dict(q=dict(offset=0,shape=[nv,3]),v=dict(offset=3*nv,shape=[nv,3]),Z=dict(offset=6*nv,shape=[nc,8,3,3]),heat=dict(offset=6*nv+72*nc,shape=[nc,8])))
        return dict(all_saved_trajectory_finite=True,rim_clearance_min=clearance,frames=len(ts),nodes=nv,elements=nc,final_state_finite=bool(np.isfinite(f['final/state'][:]).all()))

def plot_validation(allrows):
    fig,axs=plt.subplots(2,2,figsize=(11,8),layout='constrained')
    labels={'rel_roll':'Roll, c=1','si_soft_roll':'Roll, SI soft','rel_flip_edge_far':'Flip, axis R, offset +1'}
    colors={'rel_roll':'tab:blue','si_soft_roll':'tab:orange','rel_flip_edge_far':'tab:green'}
    for name,rows in allrows.items():
        t=np.array([r['t'] for r in rows]);axs[0,0].semilogy(t,np.maximum(1e-17,[abs(r['energy_relative_error']) for r in rows]),label=labels[name])
        mask=[r for r in rows if 'nonrigid_v_rms' in r];axs[0,1].semilogy([r['t'] for r in mask],[r['nonrigid_v_rms'] for r in mask],label=labels[name])
        axs[1,0].plot(t,[r['min_stretch'] for r in rows],color=colors[name]);axs[1,0].plot(t,[r['max_stretch'] for r in rows],ls='--',color=colors[name])
        if name!='rel_flip_edge_far':axs[1,1].plot(t,[r['angular_momentum'][2] for r in rows],label=labels[name])
    for ax in axs.flat:ax.grid(alpha=.25);ax.set_xlabel('Shared central proper time (s)')
    axs[0,0].set_ylabel('Relative energy drift');axs[0,1].set_ylabel('Nonrigid velocity RMS (m/s)');axs[1,0].set_ylabel('Principal stretch: min / max');axs[1,1].set_ylabel('Axial canonical angular momentum')
    axs[0,0].legend();axs[0,1].axhline(2e-6,color='gray',ls=':');axs[1,1].legend()
    fig.savefig(HERE/'validation.png',dpi=170);plt.close(fig)


def main():
    cases=[('rel_roll',HERE/'rel/results/production_n48',HERE/'rel/results/check_n24',HERE/'rel/results/check_n24_half_dt'),('si_soft_roll',HERE/'soft/results/production_n48',HERE/'soft/results/check_n24',HERE/'soft/results/check_n24_half_dt'),('rel_flip_edge_far',ROOT/'results/production_edge_far_n48',ROOT/'results/check_edge_far_n24',ROOT/'results/check_edge_far_n24_half_dt')]
    reports={};allrows={}
    for name,dest,coarse,half in cases:
        summary=json.loads((dest/'summary.json').read_text());rows=json.loads((dest/'diagnostics.json').read_text());allrows[name]=rows
        threshold=2e-4 if name=='rel_flip_edge_far' else 2e-6
        summary['settled_criterion']=dict(velocity_rms=threshold,velocity_point_max=5*threshold,hold_seconds=4.)
        summary['termination_reason']='criterion held for four seconds' if summary['settled'] else 'configured final time reached; residual motion retained in full state'
        (dest/'summary.json').write_text(json.dumps(summary,indent=2))
        with h5py.File(dest/'simulation.h5','r+') as f:f.attrs['summary_json']=json.dumps(summary)
        report=dict(path=str(dest/'simulation.h5'),summary=summary,validation=validate(dest/'simulation.h5'),space_refinement=compare(coarse,dest,end=8),time_refinement=compare(coarse,half,end=8))
        cr=json.loads((coarse/'diagnostics.json').read_text());hr=json.loads((half/'diagnostics.json').read_text())
        cs=json.loads((coarse/'summary.json').read_text())
        vs=np.asarray(summary['center_velocity']);vc=np.asarray(cs['center_velocity'])
        js=np.asarray(summary['rest_spin_angular_momentum_chart']);jc=np.asarray(cs['rest_spin_angular_momentum_chart'])
        report['bulk_space_refinement']=dict(speed_coarse=float(np.linalg.norm(vc)),speed_fine=float(np.linalg.norm(vs)),velocity_vector_difference=float(np.linalg.norm(vs-vc)),rest_spin_vector_difference=float(np.linalg.norm(js-jc)),comparison_note='Exterior late-time observables; final times and residual vibration differ. Spin angular momentum is preferred to instantaneous fitted angular velocity.')
        if name=='rel_flip_edge_far':
            report['bulk_space_refinement']['fitted_angular_speed_relative_difference']=float(abs(np.linalg.norm(summary['omega_rest_chart'])-np.linalg.norm(cs['omega_rest_chart']))/np.linalg.norm(summary['omega_rest_chart']))
        e1=max(abs(x['energy_relative_error']) for x in cr if x['t']<=8+1e-9);e2=max(abs(x['energy_relative_error']) for x in hr if x['t']<=8+1e-9)
        report['time_refinement'].update(coarse_energy_error=e1,half_step_energy_error=e2,energy_error_ratio=e1/e2)
        report['max_axial_angular_momentum_drift']=max(abs(r['angular_momentum'][2]-rows[0]['angular_momentum'][2]) for r in rows)
        if name!='rel_flip_edge_far':
            with h5py.File(dest/'simulation.h5') as f:
                ref=f['reference'][:];q=f['trajectory/q'][-1];w=f['mass_weights'][:]
                a=np.sum(w*ref[:,0]*q[:,0]);b=np.sum(w*ref[:,0]*q[:,1]);angle=float(np.arctan2(-b,-a))
            report['final_orientation_angle_radians']=angle;report['final_orientation_angle_degrees']=float(np.degrees(angle))
        reports[name]=report;print('VALIDATED',name,flush=True)
    reports['si_hard_roll']=dict(path=str(HERE/'results/hard_p16_dt480/simulation.h5'),summary=json.loads((HERE/'results/hard_p16_dt480/summary.json').read_text()))
    (HERE/'complete-report.json').write_text(json.dumps(reports,indent=2))
    plot_validation(allrows)
    snapshot=HERE/'flip-source';snapshot.mkdir(exist_ok=True)
    for name in ['solver.cpp','solid.py','gpu.py','run.py','reader.py','solid.dll','build.cmd','coast.py']:
        shutil.copy2(ROOT/name,snapshot/name)
    (HERE/'environment.json').write_text(json.dumps(dict(python=platform.python_version(),platform=platform.platform(),numpy=np.__version__,h5py=h5py.__version__),indent=2))
    manifest={str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.rglob('*') if p.is_file() and p.suffix in ['.py','.cpp','.dll'] and '__pycache__' not in str(p)}
    (HERE/'source-sha256.json').write_text(json.dumps(manifest,indent=2))
    print('COMPLETE',flush=True)

if __name__=='__main__':main()
