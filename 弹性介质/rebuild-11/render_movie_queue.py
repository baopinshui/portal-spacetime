from pathlib import Path
import json,subprocess,time,sys
O=Path(__file__).resolve().parent;R=O.parent;D=R/'视频输出/新度规高精度'
shots=json.loads((D/'manifest.json').read_text(encoding='utf8'))['shots']
# Each shot waits for its own checked preview, including the opening shots.
for shot in shots:
    name=shot['id'];done=D/(name+'.render.json');preview=D/(name+'_preview.render.json')
    if done.exists():continue
    (D/'render-queue-status.json').write_text(json.dumps(dict(status='running',shot=name,stage='waiting_for_preview')))
    while not preview.exists():time.sleep(5)
    audit=json.loads(preview.read_text())['statusAudit']
    assert len(audit)==4 and all(set(x['counts'])=={'0'} for x in audit),(name,audit)
    (D/'render-queue-status.json').write_text(json.dumps(dict(status='running',shot=name,stage='rendering')))
    subprocess.run([sys.executable,str(O/'movie_batch.py'),'render',name],check=True)
    print('COMPLETE',name,flush=True)
(D/'render-queue-status.json').write_text(json.dumps(dict(status='assembling')))
subprocess.run([sys.executable,str(O/'assemble_movies.py')],check=True)
(D/'render-queue-status.json').write_text(json.dumps(dict(status='complete')))
