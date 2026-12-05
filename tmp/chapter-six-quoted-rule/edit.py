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

start,quote,end=86777,87094,87584
names=['第六节_平动门缓慢接近静止方块.mp4','第六节_引用时的虚化桌面.mp4','第六节_原镜头回放_貌似的结论.mp4']
source=json.loads((w/'source.json').read_text())
checks=[86776,86777,86816,87078,87093,87094,87100,87118,87227,87228,87440,87562,87583]
pos=(960,540)
size=(round(1920*866/1080),866)
def smooth(t):
    t=min(1,max(0,t))
    return t**3*(10+t*(-15+6*t))
def encode(args,n,frames):
    path=root/'剪辑/视频'/n
    assert not path.exists(),path
    temp=w/n
    media.ff(*args,'-frames:v',frames,'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g',120,'-movflags','+faststart',temp)
    cap=cv2.VideoCapture(str(temp))
    assert [cap.get(i) for i in (7,3,4,5)]==[frames,1920,1080,60]
    cap.release()
    temp.replace(path)

def foreground():
    from os import link
    folder=w/'foreground';folder.mkdir(exist_ok=True)
    for k,i in enumerate(source):
        dst=folder/f'f{k:04d}.png'
        if not dst.exists():link(w/'source'/f'pr-{i}.png',dst)
    # Premiere PNGs already carry display RGB. Use the matching RGB-to-709 matrix.
    encode(['-framerate',60,'-i',folder/'f%04d.png'],names[2],490)

def desk():
    delivered=w/'desk';delivered.mkdir(exist_ok=True)
    old=w.parent/'chapter-six-light-speed/composite/f0846.jpg'
    outgoing=media.image(old)
    for k in range(317):
        file=f'f{k:04d}.jpg';dest=delivered/file
        if k==0:shutil.copyfile(old,dest)
        elif k>=39:shutil.copyfile(w/'frames'/file,dest)
        else:
            shift=round(1920*smooth(k/39))
            im=Image.new('RGB',outgoing.size)
            im.paste(outgoing,(-shift,0));im.paste(media.image(w/'frames'/file),(1920-shift,0))
            im.save(dest,quality=98,subsampling=0)
    encode(['-framerate',60,'-i',delivered/'f%04d.jpg'],names[0],317)
    # Apply the reference clip's Gaussian Blur to this clean plate inside Premiere.
    encode(['-loop',1,'-framerate',60,'-i',w/'frames/f0316.jpg'],names[1],490)
    (w/'program').mkdir(exist_ok=True)
    s=(w.parent/'chapter-six-thought-sweep/proof.jsx').read_text('utf-8-sig').replace('chapter-six-thought-sweep',w.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+str(checks),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def verify():
    ns=dict(E=ET,gzip=gzip,Image=Image,np=np)
    script=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(script[script.index('def track_rows'):script.index('before=w/')],ns)
    project=root/'剪辑/传送门.prproj';before=w/'before.prproj'
    rows=ns['track_rows'](project)
    for i in (0,1):rows.remove(('传送门','VideoClipTrack',str(i),'ClipItems',quote*4233600000,end*4233600000))
    assert rows==ns['track_rows'](before)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    assert captions(project)==captions(before)
    def compare(im):return np.asarray(im.crop((0,0,1920,925)).resize((480,231)),float)
    for n in checks:
        if n<start:im=media.image(w.parent/'chapter-six-light-speed/composite/f0846.jpg')
        elif n<quote:im=media.image(w/'desk'/f'f{n-start:04d}.jpg')
        else:
            k=n-quote;im=media.image(w/'frames/f0316.jpg')
            fg=media.image(w/'source'/f'pr-{source[k]}.png').resize(size,Image.Resampling.LANCZOS)
            overlay=im.copy();overlay.paste(fg,(pos[0]-size[0]//2,pos[1]-size[1]//2))
            keys=[[0,0],[6,.07],[26,.93],[32,1],[447,1],[454,.94],[482,.06],[489,0]]
            alpha=np.interp(k,*zip(*keys));im=Image.blend(im,overlay,alpha)
        actual=media.image(w/'program'/f'pr-{n}.png')
        if n>=quote:
            if 32<=k<=447:
                area=(325,125,1595,925)
                err=np.abs(np.array(im.crop(area).resize((500,235)),float)-np.array(actual.crop(area).resize((500,235)),float)).mean()
            elif k in (0,489):
                err=np.abs(compare(im)-compare(actual)).mean()
            else:continue
        else:err=np.abs(compare(im)-compare(actual)).mean()
        assert err<5.5,(n,err)
    print('Both native tracks, preserved captions and 13 Premiere frames verified.')

if __name__=='__main__':globals()[sys.argv[1]]()
