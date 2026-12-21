import json
import re
import sys
from pathlib import Path

w=Path(__file__).resolve().parent
previous=w.parent/'chapter-six-close-hole'
sys.path.insert(0,str(previous))
import revision as r

oldnames=r.names
oldcache=r.c
c=oldcache.parent/'portal-ch6-surface-camera'
r.c=c
r.w=w
r.names=[name+'_贴面相机.mp4' for _,_,name in r.cuts]
checks=[0,75,100,134,169,185,192,193,194,220,320,422,506,570,580,581,582,610,625,669]
r.checks=checks

def setup():
    r.setup()
    runner=(w/'desk.cjs').read_text('utf8').replace('portal-ch6-close-hole',c.name)
    (w/'desk.cjs').write_text(runner,'utf8')
    edits=[[a,b,old,new] for (a,b,_),old,new in zip(r.cuts,oldnames,r.names)]
    (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')

if __name__=='__main__':
    {'setup':setup,'material':r.material,'preview':r.preview}[sys.argv[1]]()
