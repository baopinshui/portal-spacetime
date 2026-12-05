"""Uniform-material pilots and selected mesh/time refinements."""
import subprocess,sys,json,argparse
from solid import HERE
ap=argparse.ArgumentParser();ap.add_argument('--n',type=int,default=12);ap.add_argument('--cases',default='all');ap.add_argument('--sample',type=float,default=.2);ap.add_argument('--dt',type=float);ap.add_argument('--end',type=float,default=48);args=ap.parse_args()
cases=[('orbit_center',6,0,.5),('orbit_near',6,-1,.5),('orbit_far',6,1,.5),('orbit_fast',6,0,.7),('orbit_fast_far',6,.6,.65),('edge_near',2,-1,.4),('edge_center',2,0,.4),('edge_far',2,1,.4),('diameter_near',0,-1,.0),('diameter_center',0,0,.0),('diameter_far',0,1,.0)]
cases += [('axis15_near',3,-1,.4),('axis15_center',3,0,.4),('axis15_far',3,1,.4)]
rows=[]
for label,radius,offset,speed in cases:
    if args.cases!='all' and label not in args.cases.split(','):continue
    name=f'causal_{label}_n{args.n}'+('_halfdt' if args.dt else '')
    dest=HERE/'results'/name
    if not (dest/'summary.json').exists():
        cmd=[sys.executable,'-u','run.py','--gpu','--law','causal','--mu','.18','--lam','0','--muv','.1','--n',str(args.n),'--end',str(args.end),'--settle','0','--sample',str(args.sample),'--diagnostic-dt','.4','--radius',str(radius),'--offset',str(offset),'--speed',str(speed),'--spin','.2','--start',str(-6 if radius in [2,3] else -3),'--name',name]
        if args.dt:cmd+=['--dt',str(args.dt)]
        dest.mkdir(parents=True,exist_ok=True)
        print('BEGIN '+name,flush=True)
        with (dest/'run.log').open('w') as log:r=subprocess.run(cmd,cwd=HERE,stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:print('FAILED '+name+' '+(dest/'run.log').read_text()[-1800:],flush=True);continue
    row=dict(name=name,**json.loads((dest/'summary.json').read_text()));rows.append(row)
    print(json.dumps({k:row[k] for k in ['name','t','center_velocity','omega_rest_chart','nonrigid_v_rms','max_energy_relative_error','wall_seconds']}),flush=True)
(HERE/'results'/f'causal_batch_n{args.n}.json').write_text(json.dumps(rows,indent=2))
