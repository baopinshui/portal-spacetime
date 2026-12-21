"""Sequential high-resolution jobs: one GPU run at a time, with exact timings."""
import subprocess,sys,json,time,datetime,pathlib
HERE=pathlib.Path(__file__).resolve().parent
records=[];begin=time.perf_counter()
for label,offset in [('near',-1),('center',0),('far',1)]:
    name=f'production_axis15_{label}_n48';dest=HERE/'results'/name;dest.mkdir(parents=True,exist_ok=True)
    if not (dest/'summary.json').exists():
        cmd=[sys.executable,'-u','run.py','--gpu','--law','causal','--mu','.18','--lam','0','--muv','.1','--n','48','--end','48','--settle','0','--sample',str(1/60),'--diagnostic-dt','.2','--dt',str(1/300),'--radius','3','--offset',str(offset),'--speed','.4','--start','-6','--name',name]
        print('BEGIN '+name,flush=True);wall=time.perf_counter()
        with (dest/'run.log').open('w') as log:code=subprocess.call(cmd,cwd=HERE,stdout=log,stderr=subprocess.STDOUT)
        elapsed=time.perf_counter()-wall
        if code:raise RuntimeError(name+' failed: '+(dest/'run.log').read_text()[-2500:])
        (dest/'process_timing.json').write_text(json.dumps(dict(wall_seconds=elapsed,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
    summary=json.loads((dest/'summary.json').read_text());records.append(dict(name=name,**summary))
    (HERE/'results'/'production_summary.json').write_text(json.dumps(records,indent=2))
    print(json.dumps({k:records[-1][k] for k in ['name','wall_seconds','center_velocity','omega_rest_chart','nonrigid_v_rms','max_energy_relative_error']}),flush=True)
print('PRODUCTION BATCH WALL SECONDS',time.perf_counter()-begin,flush=True)
