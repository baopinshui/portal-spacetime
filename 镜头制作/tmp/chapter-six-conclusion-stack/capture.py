import os
import re
import subprocess
import time
from build import w,quote,stack
from PIL import Image

frames=list(range(49621,49621+stack-quote))
runner=os.path.join(os.environ['TEMP'],'portal_glitch_2406','runner.cjs')
template=(w/'select.jsx').read_text('utf-8-sig')
def ready(n):
    try:
        with Image.open(w/'source'/f'pr-{n}.png') as photo:
            photo.verify()
            return photo.size==(1920,1080)
    except (OSError,SyntaxError):
        return False
pending=[f for f in frames if not ready(f)]
for i in range(0,len(pending),26):
    group=pending[i:i+26]
    file=w/'capture.jsx'
    file.write_text(re.sub(r'var frames=\[.*?\]','var frames='+str(group),template),'utf-8-sig')
    r=subprocess.run(['node',runner,str(file)],capture_output=True,check=True)
    assert b'Frames exported' in r.stdout,r.stdout
    deadline=time.monotonic()+30
    while not all(ready(n) for n in group):
        if time.monotonic()>deadline:raise TimeoutError(group)
        time.sleep(.25)
    print(i+len(group),flush=True)
