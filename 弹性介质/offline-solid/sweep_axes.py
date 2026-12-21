import subprocess,sys,json
from solid import HERE
rows=[]
for radius in [2,0]:
    for offset in [-1,0,1]:
        name=f'sweep_axis{radius}_offset{offset}'
        cmd=[sys.executable,'-u','run.py','--n','12','--gpu','--pilot','--end','44','--settle','0','--diagnostic-dt','.2','--offset',str(offset),'--radius',str(radius),'--speed','.4','--spin','.2','--start',str(-6 if radius else -3),'--name',name]
        print('BEGIN',name,flush=True);r=subprocess.run(cmd,cwd=HERE,capture_output=True,text=True)
        (HERE/'results'/name/'run.log').write_text(r.stdout+'\n'+r.stderr)
        if r.returncode:row=dict(name=name,axis_distance=radius,offset=offset,failed=r.stdout[-1000:]+r.stderr[-1800:])
        else:row=dict(name=name,axis_distance=radius,offset=offset,**json.loads((HERE/'results'/name/'summary.json').read_text()))
        rows.append(row);(HERE/'results'/'axis_sweep.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
