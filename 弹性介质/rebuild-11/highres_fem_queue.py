from pathlib import Path
import subprocess,sys,json,time
O=Path(__file__).resolve().parent;out=O/'highres';out.mkdir(exist_ok=True)
names=['rel_center','soft_center','rel_roll','si_soft_roll','rel_flip_edge_far'];jobs=[]
for name in names:
 for tag,n,dt,end in [('production',48,1/300,None),('space24',24,1/300,None),('time24',24,1/600,8)]:
  jobs.append(dict(name=name,tag=tag,n=n,dt=dt,end=end))
done=[]
for j in jobs:
 path=out/j['tag']/j['name'];path.mkdir(parents=True,exist_ok=True)
 if (path/'summary.json').exists() and json.loads((path/'summary.json').read_text()).get('complete'):done.append(j);continue
 record=dict(status='running',active=j,completed=done,total=len(jobs));(out/'fem-status.json').write_text(json.dumps(record,indent=2))
 cmd=[sys.executable,'-u',str(O/'highres_fem.py'),j['name'],'--n',str(j['n']),'--dt',str(j['dt']),'--tag',j['tag']]
 if j['end'] is not None:cmd+=['--end',str(j['end'])]
 with (path/'run.log').open('w',encoding='utf8') as log:
  result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
 if result.returncode:
  record['status']='failed';(out/'fem-status.json').write_text(json.dumps(record,indent=2));raise RuntimeError(str(path/'run.log'))
 done.append(j);print('COMPLETE',j,flush=True)
(out/'fem-status.json').write_text(json.dumps(dict(status='complete',completed=done,total=len(jobs)),indent=2))
