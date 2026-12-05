"""Small meshes only: geometry/speed exploration before production."""
import subprocess,sys,json,time
from solid import HERE
cases=[('center_v05',0,.5),('near_v05',-1,.5),('far_v05',1,.5),('center_v065',0,.65),('center_v07',0,.7),('near_v065',-1,.65),('far_v065',1,.65)]
rows=[]
for name,offset,speed in cases:
    name='sweep_'+name;print('BEGIN',name,flush=True)
    cmd=[sys.executable,'-u','run.py','--n','12','--gpu','--pilot','--end','36','--settle','0','--diagnostic-dt','.4','--offset',str(offset),'--speed',str(speed),'--name',name]
    r=subprocess.run(cmd,cwd=HERE,capture_output=True,text=True)
    (HERE/'results'/name/'run.log').write_text(r.stdout+'\n'+r.stderr)
    if r.returncode:row=dict(name=name,offset=offset,speed=speed,failed=r.stdout[-1000:]+r.stderr[-2000:])
    else:
        summary=json.loads((HERE/'results'/name/'summary.json').read_text());row=dict(name=name,offset=offset,speed=speed,**summary)
    rows.append(row);(HERE/'results'/'parameter_sweep.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps(row),flush=True)
