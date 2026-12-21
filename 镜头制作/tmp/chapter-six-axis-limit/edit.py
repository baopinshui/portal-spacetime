from pathlib import Path
from functools import lru_cache
import gzip
import json
import math
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

import cv2
import matplotlib as mpl
import numpy as np
from matplotlib import patheffects
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image, ImageDraw, ImageFont

w=Path(__file__).resolve().parent
root=w.parents[1]
sys.path.insert(0,str(w.parent/'chapter-six-multiple'))
import media
start=87584
cuts=[(87584,87771,'第六节_平动门的转轴.mp4'),
      (87771,88075,'第六节_把转轴推至无穷远.mp4'),
      (88075,88444,'第六节_方块相对转轴静止.mp4')]
checks=[0,55,145,186,187,238,312,405,464,484,490,491,587,680,859]
prior=w.parent/'chapter-six-quoted-rule/frames/f0316.jpg'
states=json.loads((w/'states.json').read_text('utf8'))
plates=json.loads((w/'plates.json').read_text('utf8'))
mpl.rcParams['mathtext.fontset']='cm'
ivory='#fffaf0'
outline='#233532'
fig=Figure(figsize=(11,2.2),dpi=120,facecolor='none')
canvas=FigureCanvasAgg(fig)

def ease(k,a,b):
    t=min(1,max(0,(k-a)/(b-a)))
    return t**3*(10+t*(-15+6*t))

@lru_cache(maxsize=480)
def math_sprite(expr,size=31):
    t=fig.text(.018,.42,'$'+expr+'$',fontsize=size,color=ivory,
               path_effects=[patheffects.withStroke(linewidth=2.5,foreground=outline)])
    canvas.draw()
    im=Image.frombytes('RGBA',canvas.get_width_height(),canvas.buffer_rgba().tobytes())
    t.remove()
    bbox=im.getbbox()
    return im.crop(bbox),int(im.height*(1-.42))-bbox[1]

def velocity_sprite():
    sub_font=ImageFont.truetype('C:/Windows/Fonts/simsun.ttc',31)
    left,base=math_sprite('v',34)
    right,rbase=math_sprite('=0',34)
    text='方块相对转轴'
    advance=math.ceil(sub_font.getlength(text))
    image=Image.new('RGBA',(left.width+advance+right.width+21,89))
    image.alpha_composite(left,(0,47-base))
    ImageDraw.Draw(image).text((left.width+1,62),text,anchor='ls',font=sub_font,
                               fill=ivory,stroke_width=2,stroke_fill=outline)
    image.alpha_composite(right,(left.width+advance+15,47-rbase))
    return image.crop(image.getbbox())

def alpha_paste(image,layer,x,y,opacity):
    if opacity<=0:return
    mask=layer.getchannel('A')
    if opacity<1:mask=mask.point(lambda v: round(v*opacity))
    image.paste(layer,(round(x),round(y)),mask)

def number(value):
    if value>=1000:
        power=int(math.floor(math.log10(value)))
        return f'{value/(10**power):.1f}'+r'\!\times\!10^{'+str(power)+'}'
    if value>=100:return f'{value:.0f}'
    if value>=10:return f'{value:.1f}'
    return f'{value:.2f}'

def numeric_tail(state):
    omega=state['omega']
    if omega>=0.0005:omega_text=f'{omega:.3f}'
    else:
        power=math.floor(math.log10(omega))
        omega_text=f'{omega/10**power:.1f}'+r'\!\times\!10^{'+str(power)+'}'
    r=number(state['axis']['radius'])
    return omega_text+r'\,\mathrm{rad/s}=\frac{v}{'+r+r'\,\mathrm{m}}'

block_label=velocity_sprite()
def compose(k,folder):
    state=states[k]
    image=media.image(folder/f'f{plates[k]:04d}.jpg')
    x,y=state['gateTop']
    base_y=y-9
    appear=ease(k,52,79)
    generic=appear*(1-ease(k,128,140))
    finite=ease(k,140,152)*(1-ease(k,464,482))
    limit=ease(k,482,494)
    common,cbase=math_sprite(r'\omega=',32)
    simple,_=math_sprite(r'\frac{v}{r}',32)
    last,_=math_sprite(r'0=\frac{v}{\infty}',32)
    field,_=math_sprite(r'0.150\,\mathrm{rad/s}=\frac{v}{39.00\,\mathrm{m}}',29)
    enter=ease(k,128,152)
    leave=ease(k,464,494)
    width=(1-leave)*((1-enter)*simple.width+enter*field.width)+leave*last.width
    left=max(42,x-48-width-common.width-10)
    alpha_paste(image,common,left,base_y-cbase,appear)
    def tail(expr,opacity,size):
        if opacity<=0:return
        sprite,base=math_sprite(expr,size)
        alpha_paste(image,sprite,left+common.width+10,base_y-base,opacity)
    tail(r'\frac{v}{r}',generic,32)
    if finite>0:
        tail(numeric_tail(state),finite,29)
        sprite,base=math_sprite(r'v=0.39\,\mathrm{m/s}',22)
        alpha_paste(image,sprite,x-53-sprite.width,base_y+68-base,finite)
    tail(r'0=\frac{v}{\infty}',limit,32)
    x,y=state['blockBase']
    alpha_paste(image,block_label,x+100,y-38,ease(k,553,585))
    return image

def scout():
    sample=[80,145,229,285,400,859]
    grid=Image.new('RGB',(1440,540))
    for i,k in enumerate(sample):
        # Holds in the scouting grid use their identical geometry frames.
        im=compose(k,w/'scout')
        grid.paste(im.resize((480,270),Image.Resampling.LANCZOS),((i%3)*480,(i//3)*270))
    grid.save(w/'构图.jpg',quality=95)

def render():
    dest=w/'delivery'
    dest.mkdir(exist_ok=True)
    seen={}
    for k in range(860):
        out=dest/f'f{k:04d}.jpg'
        if out.exists():continue
        if k==0:shutil.copyfile(prior,out)
        else:
            # Share a plate for a pause only if *all* visible elements also hold.
            key=(plates[k],ease(k,52,79),ease(k,128,152),ease(k,464,494),ease(k,553,585))
            if key in seen:os.link(seen[key],out)
            else:
                compose(k,w/'frames').save(out,quality=98,subsampling=0)
                seen[key]=out
    for a,b,name in cuts:
        output=root/'剪辑/视频'/name
        assert not output.exists(),output
        stage=w/name
        media.ff('-framerate',60,'-start_number',a-start,'-i',dest/'f%04d.jpg','-frames:v',b-a,
                 '-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
                 '-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p',
                 '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                 '-g',120,'-movflags','+faststart',stage)
        cap=cv2.VideoCapture(str(stage))
        assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
        cap.release()
        stage.replace(output)

def scripts():
    s=(w.parent/'chapter-six-thought-sweep/install.jsx').read_text('utf-8-sig')
    s=s.replace('chapter-six-thought-sweep',w.name).replace('第六节_提高光速与反射消失_频移.mp4','第六节_引用时的虚化桌面.mp4')
    s=s.replace('a===86486&&b===86777','a===87094&&b===87584').replace('a<87094&&b>86777','a<88444&&b>87584')
    s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',s)
    (w/'install.jsx').write_text(s,'utf-8-sig')
    (w/'program').mkdir(exist_ok=True)
    s=(w.parent/'chapter-six-thought-sweep/proof.jsx').read_text('utf-8-sig').replace('chapter-six-thought-sweep',w.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+str([start-1]+[start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def verify():
    ns=dict(E=ET,gzip=gzip,Image=Image,np=np)
    s=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    exec(s[s.index('def track_rows'):s.index('before=w/')],ns)
    before=w/'before.prproj'
    project=root/'剪辑/传送门.prproj'
    rows=ns['track_rows'](project)
    for a,b,_ in cuts:
        rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
    assert rows==ns['track_rows'](before)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    cap=captions(project)
    assert cap==captions(before)
    assert [(a,b) for a,b,_ in cap if start<=a<88444]==[(a,b) for a,b,_ in cuts]
    errs=[]
    for k in [-1]+checks:
        ref=prior if k<0 else w/'delivery'/f'f{k:04d}.jpg'
        diff=np.abs(ns['rgb'](w/'program'/f'pr-{start+k}.png')-ns['rgb'](ref)).mean()
        assert diff<5,(k,diff)
        errs.append(diff)
    print('Verified 3 added V1 clips on caption boundaries, 16 Premiere exports. Max mean RGB difference',max(errs))

if __name__=='__main__':globals()[sys.argv[1]]()
