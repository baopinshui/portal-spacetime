import subprocess,sys,pathlib,json,time,datetime
HERE=pathlib.Path(__file__).resolve().parent
steps=[('c10',['--n','12','--c','10']),('c100',['--n','12','--c','100']),('n24',['--n','24']),('n24_dt',['--n','24','--dt',str(1/300)]),('n48',['--n','48','--sample',str(1/60),'--dt',str(1/300)])]
start=time.perf_counter();record=dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='running',stages=[])
for label,args in steps:
 print('BEGIN',label,flush=True);wall=time.perf_counter()
 with (HERE/f'soft_{label}.log').open('w') as log:subprocess.run([sys.executable,'-u','soft_batch.py',*args],cwd=HERE,stdout=log,stderr=subprocess.STDOUT,check=True)
 record['stages'].append(dict(name=label,wall_seconds=time.perf_counter()-wall));(HERE/'soft_pipeline_timing.json').write_text(json.dumps(record,indent=2));print('COMPLETE',record['stages'][-1],flush=True)
record.update(status='complete',wall_seconds=time.perf_counter()-start,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());(HERE/'soft_pipeline_timing.json').write_text(json.dumps(record,indent=2))
