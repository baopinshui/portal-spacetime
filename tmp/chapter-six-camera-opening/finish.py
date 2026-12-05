from pathlib import Path
import os, re, shutil, subprocess, sys
from PIL import Image
from build import old,w,cache,cuts

sys.path.insert(0,str(old))
import compose
delivery=cache/'delivery'
delivery.mkdir(exist_ok=True)
# Same crop, wipe, divider and JPEG settings as the two installed shots.
s=(old/'compose.py').read_text('utf8')
s=s[s.index('def make(k):'):s.index("if __name__")]
s=s.replace("cache/'full'", "old/'cache/full'")
ns=dict(vars(compose),cache=cache,old=old)
exec(s,ns)
for k in range(cuts[-1][1]):
    f=f'f{k:04d}.jpg'
    if k<=100 or k>=534:
        shutil.copyfile(old/'cache/delivery'/f,delivery/f)
    else:
        ns['make'](k)
s=(old/'encode.py').read_text('utf8')
s=s.replace("stage=w/(name+'.mp4')","stage=cache/(name+'.mp4')").replace("w/'cache'/'delivery'",'delivery')
s=s.replace("stage.rename(out)","shutil.copyfile(stage,out)")
s=re.sub(r'^cuts=.*$', 'cuts='+repr([(a,b,n) for a,b,_,n in cuts]),s,flags=re.MULTILINE)
exec(s,dict(__name__='__main__',__file__=str(w/'finish.py'),cache=cache,delivery=delivery,shutil=shutil))
