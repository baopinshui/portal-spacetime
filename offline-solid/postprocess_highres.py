"""Immediate dependency chain for this active computation, not a scheduled job."""
import pathlib,sys,subprocess,time,json
HERE=pathlib.Path(__file__).resolve().parent
marker=HERE/'results/production_axis15_far_n48/process_timing.json'
print('Waiting for the third production process to close its output.',flush=True)
while not marker.exists():
    log=HERE/'results/production_axis15_far_n48/run.log'
    if log.exists() and 'Traceback (most recent call last)' in log.read_text(errors='replace'):
        raise RuntimeError('Production failed; postprocessing was not started.')
    time.sleep(2)
steps=[
 ('time_refinement',['batch.py','--n','24','--cases','axis15_near,axis15_center,axis15_far','--dt',str(1/300)]),
 ('validate_and_package',['finish_highres.py']),
 ('preview',['make_highres_preview.py']),
 ('report',['report_highres.py']),
]
for name,args in steps:
    print('BEGIN '+name,flush=True);begin=time.perf_counter()
    with (HERE/('highres_'+name+'.log')).open('w',encoding='utf8') as log:
        code=subprocess.call([sys.executable,'-u',*args],cwd=HERE,stdout=log,stderr=subprocess.STDOUT)
    if code:raise RuntimeError(name+' failed: '+(HERE/('highres_'+name+'.log')).read_text(encoding='utf8',errors='replace')[-3000:])
    print('COMPLETE '+name+' '+str(time.perf_counter()-begin)+' seconds',flush=True)
print('ALL COMPUTATION AND POSTPROCESSING COMPLETE',flush=True)
