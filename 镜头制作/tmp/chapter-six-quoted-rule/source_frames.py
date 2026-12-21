import json
import os
import subprocess
import time
from pathlib import Path
from PIL import Image

w=Path(__file__).resolve().parent
out=w/'source'
out.mkdir(exist_ok=True)
runner=Path(os.environ['TEMP'])/'portal_glitch_2406/runner.cjs'
source=json.loads((w/'source.json').read_text())
def ready(k):
    try:
        with Image.open(out/f'pr-{k}.png') as im:
            im.verify()
        return True
    except (OSError,SyntaxError):return False

pending=[k for k in source if not ready(k)]
for i in range(0,len(pending),22):
    batch=pending[i:i+22]
    script=(w.parent/'line-sync-1206/proof.jsx').read_text('utf-8-sig')
    a=script.index('var frames=')
    b=script.index(';',a)
    script=script[:a]+'var frames='+str(batch)+script[b:]
    script=script.replace('tmp/line-sync-1206/','tmp/chapter-six-quoted-rule/source/')
    path=w/'export.jsx'
    path.write_text(script,'utf-8-sig')
    r=subprocess.run(['node',str(runner),str(path)],capture_output=True,check=True)
    if b'Frames exported' not in r.stdout:raise RuntimeError(r.stdout)
    for _ in range(120):
        if ready(batch[-1]) and all(ready(k) for k in batch):break
        time.sleep(.25)
    else:raise RuntimeError(('Incomplete Premiere frames',batch))
    if i%110==0:print('Exported',i+len(batch),flush=True)
