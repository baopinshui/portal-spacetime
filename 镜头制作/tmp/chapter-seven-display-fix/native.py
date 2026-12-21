import sys,json,subprocess as sp
from pathlib import Path
w=Path(__file__).resolve().parent
root=w.parents[1]
driver=w.parent/'chapter-seven-center-pull/render_shot.py'
# The color-managed encoder used for the original full-resolution film captures.
for label,case,frames in [('pull','center-pull',range(55)),('volume','flip-limit',range(155,611))]:
    cap=w.parent/('chapter-seven-'+case)/'capture'
    args=[sys.executable,'-X','utf8',str(driver),str(w/(label+'.mp4')),'--capture='+str(cap),'--frames='+','.join(map(str,frames))]
    with (w/(label+'.log')).open('w',encoding='utf8') as log:
        sp.run(args,check=True,stdout=log,stderr=sp.STDOUT)
