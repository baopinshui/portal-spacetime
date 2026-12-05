import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

w=Path(__file__).resolve().parent
scene=w.parent/'chapter-six-paper-question'
cache=Path(os.environ['TEMP'])/'portal-ch6-blue-mosaic'
project=w.parents[1]/'剪辑'
old_emb=cache.parent/'portal-ch6-embedded-return'
latest_emb=cache.parent/'portal-ch6-surface-camera'
start=83367
cuts=[(83367,83658,'第六节_黄门追上后退的相机_后退速度','第六节_后退相机与蓝门渐粗马赛克'),
      (83658,83923,'第六节_蓝门出口的问号_白字描边','第六节_蓝门粗像素与问号'),
      (83923,84057,'第六节_俯视纸面转为旋转嵌入孔_贴面相机','第六节_由蓝门粗像素转入嵌入孔')]
checks=[0,156,183,196,210,225,241,257,271,290,291,299,316,420,555,556,565,583,599,608,650,689]

def setup():
    (cache/'desk').mkdir(parents=True,exist_ok=True)
    (cache/'program').mkdir(exist_ok=True)
    for k in range(184):
        name=f'f{k:04}.jpg'; target=cache/'desk'/name
        if not target.exists():os.link(cache.parent/'portal-ch6-retreat-speed/desk'/name,target)
    old=w.parent/'chapter-six-question-glyph'
    runner=(old/'desk.cjs').read_text('utf8').replace('portal-ch6-question-glyph',cache.name)
    runner=re.sub(r'const frames=scout\?\[.*?\]:Array.from\(\{length:556\},\(_,i\)=>i\);',
        'const frames=scout?'+str([183,196,210,225,241,257,271,290,299,316,420])+':Array.from({length:608},(_,i)=>i);',runner)
    (w/'desk.cjs').write_text(runner,'utf8')
    (w/'relink.jsx').write_text((old/'relink.jsx').read_text('utf-8-sig').replace(old.name,w.name),'utf-8-sig')
    (w/'edits.json').write_text(json.dumps([[a,b,prev+'.mp4',new+'.mp4'] for a,b,prev,new in cuts],ensure_ascii=False),'utf8')
    s=(scene/'proof.jsx').read_text('utf-8-sig').replace('portal-ch6-paper-question',cache.name)
    s=re.sub(r'var frames=\[.*?\]', 'var frames='+json.dumps([start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def bridge():
    out=cache/'bridge/desk';out.mkdir(parents=True,exist_ok=True)
    for k in range(134):
        f=f'f{k:04}.jpg';target=out/f
        if target.exists():continue
        if k>=52:
            os.link(latest_emb/'composite'/f,target)
            continue
        flat=cache/'desk'/f'f{555+k:04}.jpg'
        if k==0:
            Image.open(flat).save(target,quality=98,subsampling=0)
            continue
        native=cv2.imread(str(old_emb/'desk'/f))
        corners=json.loads((old_emb/'desk'/(f+'.json')).read_text())['warp']
        matrix=cv2.getPerspectiveTransform(np.float32([[0,0],[1920,0],[1920,1080],[0,1080]]),np.float32(corners))
        flatim=cv2.warpPerspective(cv2.imread(str(flat)),matrix,(1920,1080),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        def ease(t):return t**3*(10+t*(-15+6*t))
        a=ease(max(0,min(1,(k-10)/42)))
        desk=cv2.addWeighted(flatim,1-a,native,a,0)
        x=round(960*ease(k/75));r=x//2
        frame=Image.new('RGB',(1920,1080))
        frame.paste(Image.fromarray(cv2.cvtColor(desk[:,r:r+1920-x],cv2.COLOR_BGR2RGB)),(x,0))
        if x:
            with Image.open(old_emb/'cache/full'/f) as im:frame.paste(im.crop((960-x,0,960,1080)),(0,0))
            ImageDraw.Draw(frame).rectangle((x-2,0,x+1,1079),fill='#f5f5f0')
        frame.save(target,quality=98,subsampling=0)

def media():
    bridge()
    sys.path.insert(0,str(scene))
    import film
    for i,(a,b,_,name) in enumerate(cuts):
        target=project/'视频'/(name+'.mp4')
        assert not target.exists(), target
        stage=cache/target.name
        film.cache=cache if i<2 else cache/'bridge'
        film.encode(a-start if i<2 else 0,b-a,stage)
        video=cv2.VideoCapture(str(stage));assert [video.get(j) for j in (7,3,4,5)]==[b-a,1920,1080,60];video.release()
        shutil.copyfile(stage,target)

def preview():
    # Show the native sequence crop at 60fps, from the clear gate through the question hold.
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-framerate','60','-start_number','155','-i',str(cache/'desk/f%04d.jpg'),'-frames:v','233','-vf','crop=530:560:730:422,scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-pix_fmt','yuv420p','-colorspace','bt709','-crf','16','-preset','fast','-movflags','+faststart',str(w/'蓝门马赛克.mp4')],check=True)

if __name__=='__main__':
    {'setup':setup,'media':media,'preview':preview}[sys.argv[1]]()
