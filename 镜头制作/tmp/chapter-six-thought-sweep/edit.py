import gzip
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
root=w.parents[1]
sys.path.insert(0,str(w.parent/'chapter-six-multiple'))
import media

start,end=86777,87094
name='第六节_桌面平动门扫过静止方块.mp4'
checks=[-1,0,19,39,75,133,142,169,197,235,286,316]
frames=w/'frames'
delivery=w/'delivery'
program=w/'program'
previous=w.parent/'chapter-six-light-speed/composite/f0846.jpg'

def prepare():
    delivery.mkdir(exist_ok=True)
    program.mkdir(exist_ok=True)
    with Image.open(previous) as image:
        outgoing=image.convert('RGB')
    for k in range(end-start):
        f=f'f{k:04d}.jpg'
        if k==0:
            shutil.copyfile(previous,delivery/f)
        elif k>=39:
            shutil.copyfile(frames/f,delivery/f)
        else:
            # Push the final optical frame out as the tabletop enters from the right.
            t=k/39
            slide=round(1920*t**3*(10-15*t+6*t*t))
            shot=Image.new('RGB',(1920,1080))
            shot.paste(outgoing,(-slide,0))
            with Image.open(frames/f) as desk:shot.paste(desk,(1920-slide,0))
            shot.save(delivery/f,quality=98,subsampling=0)
    stage=w/name
    media.ff('-framerate',60,'-i',delivery/'f%04d.jpg','-frames:v',end-start,'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g',120,'-movflags','+faststart',stage)
    cap=cv2.VideoCapture(str(stage))
    assert [cap.get(i) for i in (7,3,4,5)]==[end-start,1920,1080,60]
    cap.release()
    target=root/'剪辑/视频'/name
    assert not target.exists()
    stage.replace(target)
    prev_name=json.loads((w.parent/'chapter-six-thin-doppler/edits.json').read_text('utf8'))[-1][-1]
    s=(w.parent/'chapter-six-multiple/install.jsx').read_text('utf-8-sig')
    s=s.replace('chapter-six-multiple',w.name).replace('第六节_棋盘球和门面反射像.mp4',prev_name)
    s=s.replace('a===85175&&b===85479','a===86486&&b===86777').replace('a<85930&&b>85479','a<87094&&b>86777')
    s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps([[start,end,name]],ensure_ascii=False)+';',s)
    (w/'install.jsx').write_text(s,'utf-8-sig')
    s=(w.parent/'chapter-six-thin-doppler/proof.jsx').read_text('utf-8-sig').replace('chapter-six-thin-doppler',w.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def verify():
    ns=dict(E=ET,gzip=gzip,Image=Image,np=np)
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    project=root/'剪辑/传送门.prproj'
    before=w/'before.prproj'
    actual=ns['track_rows'](project)
    actual.remove(('传送门','VideoClipTrack','0','ClipItems',start*4233600000,end*4233600000))
    assert actual==ns['track_rows'](before)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    c=captions(project)
    assert c==captions(before) and any(a==start and b==end for a,b,_ in c)
    for k in checks:
        ref=previous if k<0 else delivery/f'f{k:04d}.jpg'
        actual=ns['rgb'](program/f'pr-{start+k}.png')
        error=np.abs(actual-ns['rgb'](ref)).mean()
        assert error<4,(k,error)
    print('Verified 317 frames, one added V1 clip, unchanged captions and 12 Premiere frame exports.')

if __name__=='__main__':{'prepare':prepare,'verify':verify}[sys.argv[1]]()
