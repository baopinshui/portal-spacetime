from pathlib import Path
import subprocess,sys,json,time
O=Path(__file__).resolve().parent;H=O/'highres';done=[]
jobs=[]
for p,hz in [(8,120),(12,120),(16,120),(16,240)]:jobs.append(('hardflip',f'p{p}_{hz}',[sys.executable,'-u','hard_elastic.py','--p',str(p),'--dt',str(1/hz),'--cases','center']))
jobs.append(('hardflip','audit',[sys.executable,'-u','audit_hard.py']))
for p,hz in [(8,240),(10,240),(12,240),(12,480),(16,480)]:jobs.append(('hardroll',f'p{p}_{hz}',[sys.executable,'-u','hard.py','--p',str(p),'--dt',str(1/hz),'--end','60']))
jobs.append(('hardroll','audit',[sys.executable,'-u','audit_hard.py','--p','16']))
for kind,label,cmd in jobs:
 d=H/kind;record=dict(status='running',active=[kind,label],completed=done,total=len(jobs));(H/'modal-status.json').write_text(json.dumps(record,indent=2))
 with (d/(label+'.log')).open('w',encoding='utf8') as f:r=subprocess.run(cmd,cwd=d,stdout=f,stderr=subprocess.STDOUT)
 if r.returncode:
  record['status']='failed';(H/'modal-status.json').write_text(json.dumps(record,indent=2));raise RuntimeError(str(d/(label+'.log')))
 done.append([kind,label]);print('COMPLETE',kind,label,flush=True)
(H/'modal-status.json').write_text(json.dumps(dict(status='complete',completed=done,total=len(jobs)),indent=2))
