from pathlib import Path
import sys,json,time,subprocess
O=Path(__file__).resolve().parent;R=O.parent;D=R/'视频输出/新度规高精度';E=R/'elastic-view'
shots=json.loads((D/'manifest.json').read_text(encoding='utf8'))['shots']
def run(args):subprocess.run([sys.executable,*map(str,args)],check=True)
for shot in shots:
    name=shot['name'];metadata=R/'examples/extended-results'/(name+'.metadata.json')
    (D/'prepare-status.json').write_text(json.dumps(dict(status='running',shot=shot['id'],stage='waiting_for_export')))
    while True:
        if metadata.exists():
            try:
                if json.loads(metadata.read_text(encoding='utf8')).get('metric')=='common-motion-flat':break
            except ValueError:pass
        time.sleep(5)
    lod=metadata.with_name(name+'.lod.gz')
    if not lod.exists():run([O/'movie_lod.py',name])
    (D/'prepare-status.json').write_text(json.dumps(dict(status='running',shot=shot['id'],stage='capture_and_preview')))
    run([O/'movie_batch.py','capture',shot['id']]);run([O/'movie_batch.py','preview',shot['id']])
    print('READY',shot['id'],flush=True)
(D/'prepare-status.json').write_text(json.dumps(dict(status='complete')))
