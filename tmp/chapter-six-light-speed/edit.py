import gzip
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import imageio_ffmpeg
import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

w=Path(__file__).resolve().parent
old=w.parent/'chapter-six-multiple'
root=w.parents[1]
start=85930
cuts=[(85930,86195,'第六节_反射分屏展开.mp4'),(86195,86486,'第六节_一米每秒的光速.mp4'),(86486,86777,'第六节_提高光速与反射消失.mp4')]
checks=[-1,0,131,133,166,201,240,264,265,279,288,555,556,588,661,726,754,779,807,846]
speeds=json.loads((w/'speeds.json').read_text())
out=w/'composite'
out.mkdir(exist_ok=True)
program=w/'program'
program.mkdir(exist_ok=True)
last=old/'composite/f0450.jpg'
cache=w/'cache/speed'
fontdir=Path(matplotlib.get_data_path())/'fonts/ttf'
italic=ImageFont.truetype(str(fontdir/'cmmi10.ttf'),66)
roman=ImageFont.truetype(str(fontdir/'cmr10.ttf'),64)

def ease(t):
    u=min(1,max(0,t))
    return u**3*(10+u*(-15+6*u))

def label(c):
    if c==1:return '1'
    if c<10:return f'{c:.2f}'
    if c<100:return f'{c:.1f}'
    return f'{c:,.0f}'

def text_layer(c):
    number=label(c)
    parts=[('c',italic,0),('=',roman,17)]
    for i,group in enumerate(number.split(',')):
        parts.append((group,roman,17 if i==0 else 9))
    parts.append(('m/s',roman,12))
    width=round(sum(font.getlength(s)+pad for s,font,pad in parts))+12
    im=Image.new('RGBA',(width,96))
    draw=ImageDraw.Draw(im)
    x=6
    for s,font,pad in parts:
        x+=pad
        draw.text((x,71),s,font=font,anchor='ls',fill='#fffaf0',stroke_width=2,stroke_fill='#233532')
        x+=font.getlength(s)
    return im

def compose():
    # Both renders use the same focal length. The central 960 pixels of
    # the full-width image are exactly the old half-screen camera.
    full=Image.open(cache/'f0000.jpg').convert('RGB')
    with Image.open(last) as hold:
        paper=hold.crop((960,0,1920,1080))
    fixed=text_layer(1)
    for k in range(cuts[-1][1]-start):
        path=out/f'f{k:04d}.jpg'
        if k<=132:
            shutil.copyfile(last,path)
            continue
        if k<265:
            u=ease((k-132)/(264-132))
            boundary=960+round(960*u)
            left=(1920-boundary)//2
            im=Image.new('RGB',full.size)
            im.paste(full.crop((left,0,left+boundary,1080)),(0,0))
            im.paste(paper,(boundary,0))
            if boundary<1920:
                ImageDraw.Draw(im).rectangle((boundary-2,0,boundary+1,1079),fill='#f5f5f0')
        else:
            j=k-556
            if j<0:
                im=full.copy()
                tip=fixed
            else:
                with Image.open(cache/f'f{j:04d}.jpg') as shot:im=shot.convert('RGB')
                tip=text_layer(speeds[j])
            opacity=ease((k-264)/18)
            mask=tip.getchannel('A')
            if opacity<1:mask=mask.point(lambda a:round(a*opacity))
            im.paste(tip,((1920-tip.width)//2,53),mask)
        im.save(path,quality=98,subsampling=0)

def ff(*args):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)

def encode():
    for a,b,n in cuts:
        stage=w/n
        ff('-framerate',60,'-start_number',a-start,'-i',out/'f%04d.jpg','-frames:v',b-a,'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g',120,'-movflags','+faststart',stage)
        cap=cv2.VideoCapture(str(stage))
        assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
        cap.release()
        dest=root/'剪辑/视频'/n
        assert not dest.exists(),dest
        stage.replace(dest)
    tip=json.loads((w.parent/'chapter-six-lower-edge-tip/edits.json').read_text('utf8'))[-1][-1]
    s=(old/'install.jsx').read_text('utf-8-sig').replace(old.name,w.name).replace('第六节_棋盘球和门面反射像.mp4',tip)
    s=s.replace('a===85175&&b===85479','a===85796&&b===85930').replace('a<85930&&b>85479','a<86777&&b>85930')
    s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',s)
    (w/'install.jsx').write_text(s,'utf-8-sig')
    s=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')
    playlist=w/'preview.ffconcat'
    playlist.write_text('ffconcat version 1.0\n'+''.join("file '"+(root/'剪辑/视频'/n).as_posix()+"'\n" for _,_,n in cuts),'utf8')
    ff('-f','concat','-safe',0,'-i',playlist,'-vf','scale=1280:720','-c:v','libx264','-preset','fast','-crf',19,'-threads',6,'-movflags','+faststart',w/'从一米每秒到国际单位制光速.mp4')

def verify():
    ns=dict(gzip=gzip,E=ET,Image=Image,np=np)
    s=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(s[s.index('def track_rows'):s.index('before=w/')],ns)
    project=root/'剪辑/传送门.prproj'
    before=w/'before.prproj'
    rows=ns['track_rows'](project)
    for a,b,n in cuts:rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
    assert rows==ns['track_rows'](before)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    caps=captions(project)
    assert caps==captions(before)
    assert [(a,b) for a,b,_ in caps if start<=a<86777]==[(a,b) for a,b,_ in cuts]
    for k in checks:
        ref=last if k<0 else out/f'f{k:04d}.jpg'
        d=np.abs(ns['rgb'](ref)-ns['rgb'](program/f'pr-{start+k}.png')).mean()
        assert d<4,(k,d)
    print(len(checks),'Premiere frames, three caption intervals and neighboring edits verified')

if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
