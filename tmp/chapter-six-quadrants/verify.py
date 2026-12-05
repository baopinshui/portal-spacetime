from pathlib import Path
import json
import gzip
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from encode import root,w,start
base=w.parent/'chapter-six-intuition'
# The live editor writes its own caption payloads. Reuse the previous sequence reader.
src=(base/'verify.py').read_text('utf-8-sig')
exec(src[src.index('def track_rows'):src.index('before=w/')])
import sys
sys.path.insert(0,str(base))
from captions import captions
offsets=[-1,0,58,86,110,138,156,181,215,234,245,260,275,302,365,392,393]
if '--prepare' in sys.argv:
    s=(base/'proof.jsx').read_text('utf8').replace(base.name,w.name)
    i=s.index('var frames=');j=s.index(';',i)
    (w/'proof.jsx').write_text(s[:i]+'var frames='+str([start+k for k in offsets])+s[j:],'utf8')
else:
    after=root/'剪辑/传送门.prproj'
    assert track_rows(w/'before.prproj')==track_rows(after)
    assert captions(w/'before.prproj')==captions(after)
    audit=json.loads((w/'delivery/scene.json').read_text('utf8'))
    assert np.linalg.norm(np.array(audit['crossing'])-[960,540])<1e-7
    assert audit['slowFrames']==60
    diff=[]
    for k in offsets:
        f=w/f'pr-{start+k}.png'
        exp=(base/f'pr-{start+k}.png') if k in (-1,393) else w/'delivery'/f'f{k:04d}.jpg'
        d=abs(rgb(f)-rgb(exp)).mean()
        assert d<5,(k,d)
        diff.append(d)
    a=Image.open(w/f'pr-{start+181}.png').convert('RGB')
    a.thumbnail((1200,675),Image.Resampling.LANCZOS)
    a.save(w/'第六节_标题与共转拖线.jpg',quality=94)
    print('Console projection',audit['crossing'],'Premiere frames',len(offsets),'worst mean RGB difference',round(max(diff),3))
