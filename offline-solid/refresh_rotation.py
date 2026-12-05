"""Recompute only postprocessing; preserve the saved physical trajectories."""
import pathlib,json,sys
import h5py,numpy as np
from solid import rotation_stats,ELL

def refresh(path):
    path=pathlib.Path(path);root=path.parent;rows=json.loads((root/'diagnostics.json').read_text());summary=json.loads((root/'summary.json').read_text())
    changed='rotation_center_chart' not in summary
    with h5py.File(path,'r+') as f:
        ts=f['trajectory/tau'][:];weights=f['mass_weights'][:];nv=len(weights)
        for row in rows:
            if row['max_s']>=-ELL or 'rotation_center_chart' in row:continue
            changed=True
            k=int(np.argmin(abs(ts-row['t'])));assert abs(ts[k]-row['t'])<1e-7
            q=f['trajectory/q'][k];v=f['trajectory/v'][k]
            row['legacy_nonrigid_v_rms_about_lab_centroid']=row['nonrigid_v_rms']
            row.update(rotation_stats(q,v,weights,row['energy'],row['momentum'],row['center'],row['angular_momentum']))
        state=f['final/state'];q=state[:3*nv].reshape(-1,3);v=state[3*nv:6*nv].reshape(-1,3)
        if 'rotation_center_chart' not in summary:summary['legacy_nonrigid_v_rms_about_lab_centroid']=summary['nonrigid_v_rms']
        summary.update(rotation_stats(q,v,weights,summary['energy'],summary['momentum'],summary['center'],summary['angular_momentum']))
        f.attrs['summary_json']=json.dumps(summary)
        if changed and 'continuation' in f:del f['continuation']
    (root/'summary.json').write_text(json.dumps(summary,indent=2));(root/'diagnostics.json').write_text(json.dumps(rows,indent=2))
    return dict(omega=summary['omega_rest_chart'][1],residual=summary['nonrigid_v_rms'])

if __name__=='__main__':
    for path in sys.argv[1:]:print(path,refresh(path))
