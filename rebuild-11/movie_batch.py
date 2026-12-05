"""Resumable capture and original full-geodesic rendering of the saved edit."""
from pathlib import Path
import sys,json,subprocess,time,hashlib
O=Path(__file__).resolve().parent;R=O.parent;E=R/'elastic-view';D=R/'视频输出/新度规高精度'
NODE=Path(sys.executable).parents[1]/'node/bin/node.exe'
manifest=json.loads((D/'manifest.json').read_text(encoding='utf8'));mode=sys.argv[1];selected=sys.argv[2:]
force='--force' in selected;selected=[s for s in selected if s!='--force']
def run(cmd,log):
    with log.open('w',encoding='utf8') as f:r=subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,cwd=R)
    if r.returncode:raise RuntimeError(str(log))
for shot in manifest['shots']:
    name=shot['id']
    if selected and name not in selected:continue
    cap=E/shot['capture'];target=D/(name+('_preview' if mode=='preview' else '')+'.mp4')
    state=dict(status='running',mode=mode,shot=name)
    (D/(mode+'-status.json')).write_text(json.dumps(state))
    if mode=='capture':
        if (cap/'frames.json').exists():continue
        run([NODE,'--max-old-space-size=8192',E/'capture_extended.cjs',shot['name'],'0','--scene='+shot['scene'],'--movie=full','--outdir='+shot['capture'],'--cut','--axis=1','--color='+str(2 if shot['name'].startswith('dust') else 1),'--width=1920','--height=1080','--no-micro'],D/(name+'.capture.log'))
        info=json.loads((cap/'render.json').read_text());assert abs(info['geometry']['radius']-(2 if 'edge' in shot['name'] else 3))<1e-10
    else:
        if target.with_suffix('.render.json').exists() and not force:continue
        lock=target.with_suffix('.render.lock')
        while True:
            try:
                with lock.open('x') as f:f.write(name)
                break
            except FileExistsError:time.sleep(2)
        if target.with_suffix('.render.json').exists() and not force:
            lock.unlink();continue
        cmd=[sys.executable,E/'render_extended.py',target,'--capture='+shot['capture']]
        if mode=='preview':cmd+=['--preview','--audit-status']
        try:run(cmd,D/(name+'.'+mode+'.log'))
        finally:lock.unlink(missing_ok=True)
    print('DONE',mode,name,flush=True)
(D/(mode+'-status.json')).write_text(json.dumps(dict(status='complete',mode=mode,selected=selected)))
