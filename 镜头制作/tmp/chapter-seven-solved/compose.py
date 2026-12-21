from pathlib import Path
from functools import lru_cache
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

here = Path(__file__).resolve().parent
prev = here.parent/'chapter-seven-red-wave'
sys.path.insert(0, str(prev))
from production import ff, root, probe
from opto_motion import PortalExcerpt

assets = root/'剪辑/分镜/非惯性版悖论答案'
W,H = 1920,1080
start,end = 122452,122743
zoom_start=round((end-start)/4)
impact=zoom_start+5
landing = (1530,734)
names = ['第七节_答案_桌面虚焦.mp4','第七节_答案_optozorax原片_白框.mov','第七节_答案_四分之一处落印.mov']
raw = Image.open(assets/'PHYCS解决了 SOLVED复古印章.png').convert('RGBA')
raw = raw.crop(raw.getchannel('A').getbbox())
cv2.setNumThreads(3)


def ease(t):
    t = max(0,min(1,t))
    return t**3*(10-15*t+6*t*t)


def desk(k):
    im = Image.open(here/'desk'/f'f{min(k,59):04}.jpg').convert('RGB')
    focus = ease(k/43)
    return Image.blend(im.filter(ImageFilter.GaussianBlur(19*focus)),
                       Image.new('RGB',im.size),.27*focus)


def prep_stamp():
    width=816
    s=raw.resize((width,round(width*raw.height/raw.width)),Image.Resampling.LANCZOS)
    # A narrow light edge keeps the original grey ink legible on the grey floor.
    pad=24; alpha=Image.new('L',(s.width+2*pad,s.height+2*pad))
    alpha.paste(s.getchannel('A'),(pad,pad))
    shade=Image.new('RGBA',alpha.size,(22,16,12))
    shifted=Image.new('L',alpha.size); shifted.paste(alpha,(2,6))
    shade.putalpha(shifted.filter(ImageFilter.GaussianBlur(4)).point(lambda x:round(x*.52)))
    rim=Image.new('RGBA',alpha.size,(255,244,216))
    rim.putalpha(alpha.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.1)).point(lambda x:round(.78*x)))
    shade.alpha_composite(rim);shade.alpha_composite(s,(pad,pad))
    return shade


stamp=prep_stamp()
pm_stamp=np.array(stamp.convert('RGBa'),np.float32)
settled=stamp.resize((stamp.width//2,round(stamp.height/2)),Image.Resampling.LANCZOS)


def stamp_layer(k):
    image=Image.new('RGBA',(W,H))
    if k<zoom_start:return image
    if k>=impact:
        image.paste(settled,(landing[0]-settled.width//2,landing[1]-settled.height//2))
        return image
    samples=11
    result=np.zeros((H,W,4),np.float32)
    for i in range(samples):
        t=k+((i+.5)/samples-.5)*.76
        if t<zoom_start:continue
        u=(t-zoom_start)/(impact-zoom_start)
        scale=.5*8**(1-u)
        transform=np.float32([[scale,0,landing[0]-scale*stamp.width/2],
                              [0,scale,landing[1]-scale*stamp.height/2]])
        sample=cv2.warpAffine(pm_stamp,transform,(W,H),flags=cv2.INTER_LINEAR)
        result+=sample*(ease((t-zoom_start)/.75)/samples)
    alpha=result[:,:,3:4]
    np.divide(result[:,:,:3]*255,alpha,out=result[:,:,:3],where=alpha>.01)
    return Image.fromarray(np.uint8(np.clip(result+.5,0,255)))


@lru_cache(maxsize=1)
def excerpt():
    return PortalExcerpt(root/'剪辑/视频/Desktop 2026.11.23 - 23.44.48.06.mp4',ff,end-start)


def plate(k):
    appear=ease((k-6)/32)
    photo=excerpt().frame(k).resize((1540,866),Image.Resampling.LANCZOS)
    t=k-impact
    dx=6*math.exp(-t/4.8)*math.sin(1.27*t) if 0<t<25 else 0
    dy=22*math.exp(-t/5.0)*math.sin(1.04*t) if 0<t<25 else 0
    x,y=190+round(dx),107+round(dy)
    if 0 <= t < 16:
        # Short pressure pulse in the picture beneath the stationary impression.
        img=np.asarray(photo)
        xx,yy=np.meshgrid(np.arange(photo.width,dtype=np.float32),np.arange(photo.height,dtype=np.float32))
        q=t/16;px,py=landing
        rx=96+310*q;ry=65+180*q
        strength=(1-q)**2
        dx=(xx+x-px)/rx;dy=(yy+y-py)/ry
        r=np.sqrt(dx**2+dy**2)
        band=np.exp(-((r-1)*ry/6)**2)*strength
        image=cv2.remap(img,xx-6.8*band*dx,yy-8.6*band*dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        photo=Image.fromarray(np.uint8(np.clip(image+(255-image)*(.12*band[:,:,None]),0,255)))
    layer=Image.new('RGBA',(W,H))
    if appear:
        layer.paste(ImageOps.expand(photo,border=3,fill='white'),(x-3,y-3))
        if appear<1:layer.putalpha(layer.getchannel('A').point(lambda a:round(a*appear)))
    return layer


def build(foreground_only=False):
    tasks=[(desk,0,60,end-start-60),(plate,0,end-start,0),
           (stamp_layer,zoom_start,impact+1,end-start-impact-1)]
    for index,(make,first,until,hold) in enumerate(tasks):
        if foreground_only and index==0:continue
        dest=here/names[index]
        if (root/'剪辑/视频'/names[index]).exists():raise FileExistsError(names[index])
        filters=[f'tpad=stop_mode=clone:stop={hold}','setsar=1']
        if index==0:
            filters.insert(0,'scale=in_range=pc:out_range=tv:out_color_matrix=bt709')
            codec=['-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p',
                   '-colorspace','bt709','-color_range','tv','-color_primaries','bt709','-color_trc','bt709']
        else:
            codec=['-c:v','qtrle','-pix_fmt','argb','-g','120']
        args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgba' if index else 'rgb24',
              '-s','1920x1080','-framerate','60','-i','pipe:0','-an','-vf',','.join(filters),
              *codec,'-threads','4','-movflags','+faststart',dest]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as process:
            for k in range(first,until):
                process.stdin.write(make(k).tobytes())
            process.stdin.close()
            if process.wait():raise RuntimeError(dest)
        probe(dest,end-start-first)


def install_files():
    rows=[]
    for i,name in enumerate(names):
        p=root/'剪辑/视频'/name
        if not p.exists():os.link(here/name,p)
        assert os.path.samefile(here/name,p)
        rows.append([start+(zoom_start if i==2 else 0),end,name,'',i])
    (here/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    jsx=(prev/'append.jsx').read_text('utf-8-sig').replace(prev.name,here.name)
    jsx=jsx.replace('第七节_气凝胶分为黏液块与红砂岩.mp4','第七节_凝胶回弹与红砂岩碎裂_修订_粒子.mp4')
    (here/'insert.jsx').write_text(jsx,'utf-8-sig')
    jsx=(prev/'preview-particles.jsx').read_text('utf-8-sig').replace(prev.name,here.name)
    jsx=jsx.replace('122452',str(end)).replace('121682',str(start)).replace('premiere-particles-review.mp4','review-opto.mp4')
    (here/'preview.jsx').write_text(jsx,'utf-8-sig')


if __name__=='__main__':
    if '--install-files' in sys.argv:install_files()
    else:build('--foreground-only' in sys.argv)
