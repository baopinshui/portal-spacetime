import subprocess,sys,pathlib,json,time,datetime
HERE=pathlib.Path(__file__).resolve().parent
record=dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='running',stages=[]);wall=time.perf_counter()
for p,rate in [(8,120),(12,120),(16,120),(16,240)]:
 name=f'p{p}_dt{rate}';begin=time.perf_counter()
 with (HERE/f'hard_{name}.log').open('w') as log:subprocess.run([sys.executable,'-u','hard_elastic.py','--p',str(p),'--dt',str(1/rate)],cwd=HERE,stdout=log,stderr=subprocess.STDOUT,check=True)
 record['stages'].append(dict(name=name,wall_seconds=time.perf_counter()-begin));(HERE/'hard_pipeline_timing.json').write_text(json.dumps(record,indent=2));print('COMPLETE',record['stages'][-1],flush=True)
record.update(status='complete',wall_seconds=time.perf_counter()-wall,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());(HERE/'hard_pipeline_timing.json').write_text(json.dumps(record,indent=2))
