import gzip
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from build import checks, cuts, end, root, start, w
sys.path.insert(0,str(w.parent/'chapter-six-multiple'))
from media import ff

def encode():
    frames=w/'delivery'
    for a,b,name in cuts:
        if len(sys.argv)>2 and a!=int(sys.argv[2]):
            continue
        dest=root/'剪辑/视频'/name
        assert not dest.exists(),dest
        assert all((frames/f'f{k:04d}.jpg').is_file() for k in range(a-start,b-start))
        stage=w/name
        ff('-framerate',60,'-start_number',a-start,'-i',frames/'f%04d.jpg','-frames:v',b-a,'-an',
           '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
           '-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p',
           '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
           '-g',120,'-movflags','+faststart',stage)
        cap=cv2.VideoCapture(str(stage))
        assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
        cap.release()
        stage.replace(dest)
        print(name,b-a,flush=True)

def verify():
    ref=w.parent/'chapter-six-intuition'
    src=(ref/'verify.py').read_text('utf8')
    ns=dict(E=ET,gzip=gzip,Image=Image,np=np)
    exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    backup=w/'before.prproj'
    project=root/'剪辑/传送门.prproj'
    rows=ns['track_rows'](project)
    for a,b,name in cuts:
        rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
    assert rows==ns['track_rows'](backup)
    sys.path.insert(0,str(ref))
    from captions import captions
    current=captions(project)
    assert current==captions(backup)
    assert [(a,b) for a,b,_ in current if start<=a<end]==[(90840,91170),(91170,91448),(91448,91778)]
    errors=[]
    for k in checks:
        prev=w.parent/'chapter-six-center-speed/delivery/f0557.jpg'
        plate=prev if k<0 else w/'delivery'/f'f{k:04d}.jpg'
        actual=w/'program'/f'pr-{start+k}.png'
        errors.append(abs(ns['rgb'](plate)-ns['rgb'](actual)).mean())
    assert max(errors)<5,errors
    for k in [0,1]:
        photo=w/'delivery'/f'f{k:04d}.jpg'
        assert abs(ns['rgb'](photo)-ns['rgb'](prev)).mean()<1
    picks=[33,123,192,220,329,579,716,937]
    proof=Image.new('RGB',(1280,4*376),'#181b20')
    pen=ImageDraw.Draw(proof)
    for i,k in enumerate(picks):
        frame=start+k
        x,y=i%2*640,i//2*376
        with Image.open(w/'program'/f'pr-{frame}.png') as orig:
            proof.paste(orig.convert('RGB').resize((640,360),Image.Resampling.LANCZOS),(x,y))
        pen.text((x+7,y+360),f'{frame//216000:02}:{frame//3600%60:02}:{frame//60%60:02}:{frame%60:02}',fill='white')
    proof.save(w/'问号转场与B门环绕实帧.jpg',quality=94)
    print(len(errors),'Premiere frames; maximum RGB difference',round(max(errors),3))

if __name__=='__main__':
    {'encode':encode,'verify':verify}[sys.argv[1]]()
