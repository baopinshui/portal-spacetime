import gzip
import json
import sys
import xml.etree.ElementTree as ET
from importlib.util import spec_from_file_location, module_from_spec

import numpy as np
from PIL import Image, ImageDraw
from build import start,end,cuts,checks,root,w

previous=w.parent/'chapter-six-question-orbit'
spec=spec_from_file_location('previous_edit',previous/'finish.py')
codec=module_from_spec(spec)
spec.loader.exec_module(codec)

def rgb(file):
    with Image.open(file) as im:
        return np.asarray(im.convert('RGB').crop((0,0,1920,925)).resize((480,231)),dtype=float)

def verify():
    ref=w.parent/'chapter-six-intuition'
    module=(ref/'verify.py').read_text('utf8')
    ns=dict(E=ET,gzip=gzip)
    exec(module[module.index('def track_rows'):module.index('def rgb(')],ns)
    backup=w/'before.prproj'
    project=root/'剪辑/传送门.prproj'
    rows=ns['track_rows'](project)
    def interval(a,b):
        return ('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000)
    for a,b,_ in cuts:
        rows.remove(interval(a,b))
    rows.remove(interval(91170,start));rows.append(interval(91170,91778))
    assert sorted(rows)==ns['track_rows'](backup)
    sys.path.insert(0,str(ref))
    from captions import captions
    assert captions(project)==captions(backup)
    assert any(b==end for _,b,_ in captions(project))
    errors=[]
    for k in checks:
        expected=(previous/'delivery/f0861.jpg' if k<0 else w/'delivery'/f'f{k:04d}.jpg')
        actual=w/'program'/f'pr-{start+k}.png'
        errors.append(abs(rgb(expected)-rgb(actual)).mean())
    assert max(errors)<5,errors
    assert abs(rgb(w/'delivery/f0000.jpg')-rgb(previous/'delivery/f0862.jpg')).mean()<1
    # Within the left image, verify texture, recording time and the pause mark all stay held.
    def sample(k):
        return rgb(w/'program'/f'pr-{start+k}.png')
    frozen=sample(667)
    assert all(abs(sample(k)[:,:238]-frozen[:,:238]).mean()<1.4 for k in (730,960,1060,1258))
    assert abs(sample(1258)[:,242:]-sample(960)[:,242:]).mean()>8
    route=json.loads((w/'route.json').read_text('utf8'))
    l,r=route['audit']
    assert l['drift']<.07 and 1.98<r['events'][1]['speed']/r['events'][0]['speed']<2.02
    picks=[0,137,379,440,658,812,1060,1258]
    out=Image.new('RGB',(1280,1504),'#181b20');pen=ImageDraw.Draw(out)
    for i,k in enumerate(picks):
        n=start+k;x=i%2*640;y=i//2*376
        with Image.open(w/'program'/f'pr-{n}.png') as im:
            out.paste(im.convert('RGB').resize((640,360),Image.Resampling.LANCZOS),(x,y))
        pen.text((x+6,y+360),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}',fill='white')
    out.save(w/'B门双侧入射与出门实帧.jpg',quality=94)
    print(f'{len(errors)} PR frames verified, max RGB error {max(errors):.3f}; left drift {l["drift"]:.3f}; B entry 0.1, exit speeds {l["events"][1]["speed"]:.5f}, {r["events"][1]["speed"]:.5f}')

if __name__=='__main__':
    {'encode':codec.encode,'verify':verify}[sys.argv[1]]()
