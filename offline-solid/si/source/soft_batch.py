import pathlib,sys,subprocess,time,json,datetime,argparse
HERE=pathlib.Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--n',type=int,default=12);ap.add_argument('--sample',type=float,default=.2);ap.add_argument('--dt',type=float);ap.add_argument('--c',type=float,default=299792458.);ap.add_argument('--end',type=float,default=48.);args=ap.parse_args()
rows=[];started=time.perf_counter()
for label,offset in [('near',-1),('center',0),('far',1)]:
 name=f'soft_{label}_n{args.n}'+('' if args.c==299792458. else f'_c{args.c:g}')+('_fine_dt' if args.dt else '')
 dest=HERE/'results'/name;dest.mkdir(parents=True,exist_ok=True)
 if not (dest/'summary.json').exists():
  cmd=[sys.executable,'-u','run.py','--gpu','--n',str(args.n),'--start','-6','--end',str(args.end),'--speed','.4','--radius','3','--offset',str(offset),'--name',name,'--sample',str(args.sample),'--settle','0','--diagnostic-dt','.2','--light-speed',str(args.c)]
  if args.dt:cmd+=['--dt',str(args.dt)]
  print('BEGIN',name,flush=True);wall=time.perf_counter()
  with (dest/'run.log').open('w') as log:subprocess.run(cmd,cwd=HERE,stdout=log,stderr=subprocess.STDOUT,check=True)
  (dest/'process_timing.json').write_text(json.dumps(dict(wall_seconds=time.perf_counter()-wall,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
 s=json.loads((dest/'summary.json').read_text());rows.append(dict(name=name,**s));print(json.dumps({k:rows[-1][k] for k in ['name','center_velocity','omega_rest_chart','nonrigid_v_rms','max_energy_relative_error','wall_seconds']}),flush=True)
(HERE/f'soft_batch_n{args.n}_c{args.c:g}.json').write_text(json.dumps(rows,indent=2));print('BATCH WALL',time.perf_counter()-started,flush=True)
