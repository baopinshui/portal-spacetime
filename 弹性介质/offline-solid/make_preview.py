import json,gzip,base64,pathlib
import h5py,numpy as np
from reader import surface_faces,ELL,restore
HERE=pathlib.Path(__file__).resolve().parent
specs=[('orbit_center','外轴 3R · 门速 0.5c',0),('orbit_near','外轴 3R · 门速 0.5c',-1),('orbit_far','外轴 3R · 门速 0.5c',1),('orbit_fast','外轴 3R · 门速 0.7c',0),('orbit_fast_far','外轴 3R · 门速 0.65c',.6),('edge_near','边框轴 R · 门速 0.4c',-1),('edge_center','边框轴 R · 门速 0.4c',0),('edge_far','边框轴 R · 门速 0.4c',1),('diameter_near','直径轴 · 方体入射 0.5c',-1),('diameter_center','直径轴 · 方体入射 0.5c',0),('diameter_far','直径轴 · 方体入射 0.5c',1)]
specs += [('axis15_near','外轴 1.5R · 门速 0.4c',-1),('axis15_center','外轴 1.5R · 门速 0.4c',0),('axis15_far','外轴 1.5R · 门速 0.4c',1)]
data=[];checks=[];table=[]
for name,label,offset in specs:
    dest=HERE/'results'/f'causal_{name}_n12';s=json.loads((dest/'summary.json').read_text());cfg=json.loads((dest/'config.json').read_text());diag=json.loads((dest/'diagnostics.json').read_text())
    with h5py.File(dest/'simulation.h5') as f:
        ix=f['surface_indices'][:];lookup=np.full(13**3,-1,dtype=int);lookup[ix]=np.arange(len(ix));faces=lookup[surface_faces(12)];assert faces.min()>=0
        q=f['trajectory/q'][:];v=f['trajectory/v'][:];ts=f['trajectory/tau'][:]
        mask=np.abs(q[:,:,2])<=ELL;clearance=float(np.min(2-np.linalg.norm(q[:,:,:2],axis=2)[mask]))
        assert np.isfinite(q).all() and np.isfinite(v).all() and clearance>0
        # Stored final state can recreate every internal DOF and the diagnostic.
        saved=f['final/state'][:];assert np.array_equal(saved[:3*13**3].reshape(-1,3),q[-1])
        with restore(dest/'simulation.h5') as restored:
            assert np.array_equal(restored.y,saved);d,p,e=restored.diag();energy_error=abs(float(e.sum())/s['energy']-1)
            assert energy_error<1e-12
        tail=[r for r in diag if r['t']>=40];omega=np.array([-r['omega_rest_chart'][1] for r in tail])
        checks.append(dict(name=name,rim_clearance_sampled=clearance,restore_energy_error=energy_error,omega_tail_range=[float(omega.min()),float(omega.max())],full_state_doubles=len(saved)))
        a=np.concatenate([q[:,ix].astype('<f4').ravel(),v[:,ix].astype('<f4').ravel()]);blob=base64.b64encode(gzip.compress(a.tobytes(),compresslevel=6)).decode()
        data.append(dict(name=name,label=label,offset=offset,geom=cfg['geometry'],summary=s,diag=diag,times=ts.tolist(),nv=len(ix),frames=len(ts),faces=faces.tolist(),binary=blob))
        w=-s['omega_rest_chart'][1];table.append(dict(name=name,label=label,offset=offset,outgoing_speed=float(np.linalg.norm(s['center_velocity'])),omega_world_rest=w,rotation_period=float(2*np.pi/abs(w)),peak_stretch=[s['peak_min_stretch'],s['peak_max_stretch']],residual=s['nonrigid_v_rms'],energy_error=s['max_energy_relative_error'],rim_clearance_sampled=clearance))
html=(HERE/'preview-template.html').read_text(encoding='utf8').replace('__DATA__',json.dumps(data,separators=(',',':'),ensure_ascii=False))
(HERE/'low-resolution-preview.html').write_text(html,encoding='utf8')
(HERE/'results'/'low_resolution_comparison.json').write_text(json.dumps(table,ensure_ascii=False,indent=2),encoding='utf8')
(HERE/'results'/'low_resolution_checks.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(table,ensure_ascii=False,indent=2));print('preview bytes',len(html.encode()))
