import pathlib,subprocess,sys,time,json
HERE=pathlib.Path(__file__).resolve().parent
record=[];start=time.perf_counter()
for kind in ['rel','soft']:
    for n,dt,end,name in [(24,1/300,48,'check_n24'),(24,1/600,8,'check_n24_half_dt')]:
        cmd=[sys.executable,'-u','run.py','--gpu','--law','causal','--mu','.18','--lam','0','--muv','.1','--n',str(n),'--end',str(end),'--pilot','--dt',str(dt),'--radius','-1','--spin','.25','--body-speed','.5','--speed','0','--name',name]
        t=time.perf_counter()
        with (HERE/kind/(name+'.log')).open('w') as f:subprocess.run(cmd,cwd=HERE/kind,stdout=f,stderr=subprocess.STDOUT,check=True)
        record.append(dict(case=kind,stage=name,wall_seconds=time.perf_counter()-t));print(record[-1],flush=True)
        (HERE/'pipeline_timing.json').write_text(json.dumps(record,indent=2))
# The preexisting high resolution flipping solve uses the same GPU.
while not (HERE.parent/'results/production_edge_far_n48/summary.json').exists():time.sleep(5)
for kind in ['rel','soft']:
    name='production_n48';t=time.perf_counter()
    cmd=[sys.executable,'-u','run.py','--gpu','--law','causal','--mu','.18','--lam','0','--muv','.1','--n','48','--end','60','--settle','0.000002','--sample',str(1/60),'--dt',str(1/300),'--radius','-1','--spin','.25','--body-speed','.5','--speed','0','--name',name]
    with (HERE/kind/(name+'.log')).open('w') as f:subprocess.run(cmd,cwd=HERE/kind,stdout=f,stderr=subprocess.STDOUT,check=True)
    record.append(dict(case=kind,stage=name,wall_seconds=time.perf_counter()-t));print(record[-1],flush=True)
    (HERE/'pipeline_timing.json').write_text(json.dumps(record,indent=2))
print('ALL COMPLETE',time.perf_counter()-start,flush=True)
