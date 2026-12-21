from pathlib import Path
import io
import json
import os
import subprocess
import sys
import tempfile

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw

w=Path(__file__).resolve().parent
root=w.parents[1]
start=74965
cuts=[74965,75204,75521,75811,76024,76302,76684,76897,77201,77518,77821]
names=['门侧近景与厚度深度','半厚度与固有深度关系','双门同步平动与回撤','双门相同的非惯性运动','门面平直接续','双门同相往复与环绕','桌面双门靠拢','贴合的普通门框','一侧偏离重新分开','从桌面返回非惯性门']
edits=[[a,b,'第五节_'+s+'.mp4'] for a,b,s in zip(cuts,cuts[1:],names)]

def ease(k,a,b):
    u=max(0,min(1,(k-a)/(b-a)))
    return u**3*(10-15*u+6*u*u)

def raw(mode,k):
    return (w/mode/f'f{k:04d}.jpg').read_bytes()

def image(mode,k):
    return Image.open(io.BytesIO(raw(mode,k))).convert('RGB')

def jpeg(im):
    stream=io.BytesIO()
    im.save(stream,format='JPEG',quality=98,subsampling=0)
    return stream.getvalue()

def push(k,a,old,new,from_right):
    width=1920
    d=round(width*ease(k,a,a+44))
    if d==0:return raw(old,k)
    if d==width:return raw(new,k)
    plate=Image.new('RGB',(width,1080))
    if from_right:
        edge=width-d
        plate.paste(image(old,k),(-d,0));plate.paste(image(new,k),(edge,0))
    else:
        edge=d
        plate.paste(image(old,k),(d,0));plate.paste(image(new,k),(d-width,0))
    shade=round(255*ease(d,0,55)*ease(width-d,0,55))
    ImageDraw.Draw(plate,'RGBA').rectangle((edge-2,0,edge+1,1079), fill=(255,255,255,shade))
    return jpeg(plate)

def film(k):
    if k<524:return raw('old',k)
    if k<556:return jpeg(Image.blend(image('old',k),image('sync',k),ease(k,524,555)))
    if k<1719:return raw('sync',k)
    if k<1764:return push(k,1719,'sync','desk',True)
    if k<2553:return raw('desk',k)
    if k<2598:return push(k,2553,'desk','old',False)
    return raw('old',k)

def encode(a,b,name):
    dst=root/'剪辑/视频'/name
    stage=w/(dst.stem+'.staged.mp4')
    if dst.exists():
        raise FileExistsError(dst)
    args=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','60',
          '-c:v','mjpeg','-i','pipe:0','-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
          '-c:v','libx264','-threads','6','-preset','fast','-crf','16','-pix_fmt','yuv420p','-color_range','tv',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(stage)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for frame in range(a,b):proc.stdin.write(film(frame-start))
        proc.stdin.close()
        if proc.wait():raise RuntimeError('无法编码 '+name)
    vid=cv2.VideoCapture(str(stage))
    result=[round(vid.get(p)) for p in (cv2.CAP_PROP_FRAME_COUNT,cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS)]
    vid.release()
    assert result==[b-a,1920,1080,60],(name,result)
    os.replace(stage,dst)
    print(name,result,flush=True)

def scripts():
    source=w.parent/'chapter-five-embedding-alternative'
    s=(source/'install.jsx').read_text('utf8').replace(source.name,w.name)
    s=s.replace('第五节_双门平视与四圈解缠绕','第五节_非惯性双门升格续至物理图像句末')
    s=s.replace('a===69048&&b===69855','a===74529&&b===74965').replace('a<71188&&b>69855','a<77821&&b>74965')
    s=s.replace('pos/T>=69855&&pos/T<71188?pos:String(69855*T)','pos')
    left=s.index('var edits=');right=s.index(';',left)
    (w/'install.jsx').write_text(s[:left]+'var edits='+json.dumps(edits,ensure_ascii=False)+s[right:],'utf8')
    proof=(w.parent/'chapter-five-cut-asides/proof.jsx').read_text('utf-8-sig').replace('chapter-five-cut-asides',w.name)
    proof=proof.replace('74528,74529,74660,74764,74765,74860,74964,74965',','.join(str(start+k) for k in [-1,0,191,337,715,911,1190,1650,1741,1825,1931,2050,2251,2420,2575,2765,2855]))
    (w/'proof.jsx').write_text(proof,'utf8')

if __name__=='__main__':
    scripts()
    for a,b,name in edits:
        if len(sys.argv)==1 or name in sys.argv[1:] or str(a) in sys.argv[1:]:
            encode(a,b,name)
