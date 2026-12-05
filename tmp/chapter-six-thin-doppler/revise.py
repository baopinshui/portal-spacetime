from pathlib import Path
import gzip
import json
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
multiple=w.parent/'chapter-six-multiple'
speed=w.parent/'chapter-six-light-speed'
tip=w.parent/'chapter-six-lower-edge-tip'
sys.path[:0]=[str(multiple),str(speed)]
import media
import edit

old=[(a,b,n) for a,b,_,n in json.loads((tip/'edits.json').read_text('utf8'))]+edit.cuts
rows=[[a,b,n,n[:-4]+'_频移.mp4'] for a,b,n in old]
fresh=[(a,b,n) for a,b,_,n in rows]
checks=[85478,85479,85510,85573,85597,85697,85795,85796,85929,85930,
        86062,86132,86194,86195,86220,86485,86486,86551,86656,86737,86776]

def encode_thin():
    media.cuts=fresh[:2]
    media.media()
    media.preview()

def encode_speed():
    edit.cuts=fresh[2:]
    edit.compose()
    edit.encode()
    playlist=w/'preview.ffconcat'
    previews=[multiple/'薄门一至六次反射.mp4',speed/'从一米每秒到国际单位制光速.mp4']
    playlist.write_text('ffconcat version 1.0\n'+''.join("file '"+p.as_posix()+"'\n" for p in previews),'utf8')
    media.ff('-f','concat','-safe',0,'-i',playlist,'-c','copy','-movflags','+faststart',w/'薄门反射与光速_频移.mp4')

def surgery():
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    (w/'program').mkdir(exist_ok=True)
    (w/'relink.jsx').write_text((tip/'relink.jsx').read_text('utf-8-sig').replace(tip.name,w.name),'utf-8-sig')
    proof=(tip/'proof.jsx').read_text('utf-8-sig').replace(tip.name,w.name)
    (w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]','var frames='+str(checks),proof),'utf-8-sig')

def verify():
    ns=dict(gzip=gzip,E=ET,Image=Image,np=np)
    s=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(s[s.index('def track_rows'):s.index('before=w/')],ns)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    project=w.parents[1]/'剪辑/传送门.prproj'
    before=w/'before.prproj'
    assert ns['track_rows'](project)==ns['track_rows'](before)
    assert captions(project)==captions(before)
    for k in checks:
        if k<rows[0][0]:ref=media.prev
        elif k<edit.start:ref=multiple/'composite'/f'f{k-media.start:04d}.jpg'
        else:ref=speed/'composite'/f'f{k-edit.start:04d}.jpg'
        delta=np.abs(ns['rgb'](ref)-ns['rgb'](w/'program'/f'pr-{k}.png')).mean()
        assert delta<4,(k,delta)
    print(len(checks),'Premiere program frames match the revised renders. All edit intervals and captions verified.')

if __name__=='__main__':
    for command in sys.argv[1:]:globals()[command]()
