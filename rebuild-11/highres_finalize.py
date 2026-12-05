from pathlib import Path
import subprocess,sys,time,json
O=Path(__file__).resolve().parent;H=O/'highres'
def status(stage,state='running'):(H/'finalize-status.json').write_text(json.dumps(dict(stage=stage,status=state),indent=2))
status('waiting_for_full_FEM_and_modal_results')
while True:
 try:states=[json.loads((H/p).read_text())['status'] for p in ['fem-status.json','modal-status.json']]
 except (ValueError,FileNotFoundError):time.sleep(5);continue
 if 'failed' in states:status('upstream_compute_failed','failed');raise RuntimeError(states)
 if all(x=='complete' for x in states):break
 time.sleep(30)
jobs=[('space_time_comparison',[sys.executable,str(O/'highres_compare_fem.py')]),('full_report',[sys.executable,str(O/'highres_report.py')]),('preview_sampling',[sys.executable,str(O/'highres_export_preview.py')]),('preview_rendering',[sys.executable,str(H/'make_preview.py')]),('browser_check',[str(Path(sys.executable).parents[1]/'node/bin/node.exe'),str(H/'verify_preview.cjs')])]
for label,cmd in jobs:
 status(label)
 with (H/(label+'.log')).open('w',encoding='utf8') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 if r.returncode:status(label,'failed');raise RuntimeError(label)
 print('COMPLETE',label,flush=True)
status('complete','complete')
