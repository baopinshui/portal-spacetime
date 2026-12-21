import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
from PIL import Image, ImageDraw

w=Path(__file__).resolve().parent
source=w.parent/'chapter-six-embedded-return'
sys.path.insert(0,str(source))
from film import start,cuts,project,ease

c=Path(os.environ['TEMP'])/'portal-ch6-close-hole'
old=c.parent/'portal-ch6-embedded-return'
checks=[0,52,75,100,134,170,193,260,320,422,505,581,625,669]
names=[name+'_孔边跟拍.mp4' for _,_,name in cuts]

def setup():
    c.mkdir(exist_ok=True)
    (c/'program').mkdir(exist_ok=True)
    r=(source/'desk.cjs').read_text('utf8')
    r=r.replace("path.join(cache,'desk.html')","path.join("+json.dumps(str(old))+",'desk.html')")
    r=r.replace("path.join(cache,'route.json')","path.join("+json.dumps(str(old))+",'route.json')")
    r=r.replace("path.join(dir,'right.js')","path.resolve(dir,'../chapter-six-embedded-return/right.js')")
    r=r.replace("'portal-ch6-embedded-return'","'portal-ch6-close-hole'")
    r=re.sub(r'scout\?\[.*?\]:Array.from\(\{length:670\},\(_,i\)=>i\)', 'scout?'+str([k for k in checks if k>56])+':Array.from({length:613},(_,i)=>i+57)',r)
    (w/'desk.cjs').write_text(r,'utf8')
    s=(w.parent/'chapter-six-question-glyph/relink.jsx').read_text('utf-8-sig').replace('chapter-six-question-glyph',w.name)
    (w/'relink.jsx').write_text(s,'utf-8-sig')
    (w/'edits.json').write_text(json.dumps([[a,b,n+'.mp4',new] for (a,b,n),new in zip(cuts,names)],ensure_ascii=False),'utf8')
    proof=(source/'proof.jsx').read_text('utf-8-sig').replace(old.name,c.name)
    proof=re.sub(r'var frames=\[.*?\]', 'var frames='+json.dumps([start+k for k in checks]),proof)
    (w/'proof.jsx').write_text(proof,'utf-8-sig')

def material():
    out=c/'composite';out.mkdir(exist_ok=True)
    for k in range(670):
        f=f'f{k:04}.jpg'
        dst=out/f
        if dst.exists():continue
        if k<=56:
            os.link(old/'composite'/f,dst)
            continue
        x=round(960*ease(k,0,75))
        half=old/'cache'/('full-tail' if k>581 else 'full')/f
        with Image.open(half) as left, Image.open(c/'desk'/f) as right:
            frame=Image.new('RGB',(1920,1080))
            r=(right.width-(1920-x))//2
            frame.paste(right.crop((r,0,r+1920-x,1080)),(x,0))
            frame.paste(left.crop((960-x,0,960,1080)),(0,0))
            ImageDraw.Draw(frame).rectangle((x-2,0,x+1,1079),fill='#f5f5f0')
            frame.save(dst,quality=98,subsampling=0)
    for (a,b,_),n in zip(cuts,names):
        target=project/'视频'/n
        assert not target.exists()
        stage=c/n
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-framerate','60','-start_number',str(a-start),'-i',str(out/'f%04d.jpg'),'-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(stage)],check=True)
        v=cv2.VideoCapture(str(stage));assert [v.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60];v.release()
        shutil.copyfile(stage,target)

def scout():
    sheet=Image.new('RGB',(1050,788))
    for i,k in enumerate([100,170,193,422,581,669]):
        with Image.open(c/'desk-scout'/f'f{k:04}.jpg') as im:
            sheet.paste(im.resize((350,394),Image.Resampling.LANCZOS),(i%3*350,i//3*394))
    sheet.save(c/'scout.jpg',quality=96)

def preview():
    playlist=c/'preview.ffconcat'
    playlist.write_text('ffconcat version 1.0\n'+''.join("file '"+n+"'\n" for n in names),'utf8')
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','concat','-safe','0','-i',str(playlist),'-vf','scale=1280:720','-c:v','libx264','-threads','6','-crf','19','-preset','fast','-movflags','+faststart',str(w/'孔边跟拍.mp4')],check=True)

if __name__=='__main__':
    {'setup':setup,'material':material,'scout':scout,'preview':preview}[sys.argv[1]]()
