from functools import lru_cache
from pathlib import Path
import subprocess
import sys
import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from build import start, end, lead, w, root, old, names

video=root/'剪辑/视频'
size=(1920,1080)
code=(w.parent/'chapter-five-full-metric/make.py').read_text('utf8')
style={'__file__':str(w/'media.py')}
exec(code[:code.index('math(960,95,')],style)

def symbol(expr,pt):
    style['layer']=Image.new('RGBA',size)
    style['math'](960,480,expr,pt,True)
    layer=style['layer'];return layer.crop(layer.getbbox())

def caption(text):
    style['layer']=Image.new('RGBA',size)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',84)
    mask=Image.new('L',(2000,180));ImageDraw.Draw(mask).text((4,4),text,font=font,fill='white')
    mask=mask.crop(mask.getbbox()).resize(tuple(round(x/2) for x in mask.crop(mask.getbbox()).size),Image.Resampling.LANCZOS)
    style['paint'](mask,960,480,True,style['accent'])
    layer=style['layer'];return layer.crop(layer.getbbox())

original=[
    (254,79,r'\lim_{h\to 0}\!\left(\boldsymbol{p}_{\parallel,\,\mathrm{out}}-\boldsymbol{p}_{\parallel,\,\mathrm{in}}\right)=\boldsymbol{0}'),
    (586,83,r'\mathcal{E}_{\mathrm{out}}=\mathcal{E}_{\mathrm{in}}'),
    (692,67,r'\mathcal{E}=-p_\tau=(1+\boldsymbol{\alpha}\cdot\boldsymbol{\rho})\,E-\boldsymbol{\Omega}\cdot(\boldsymbol{\rho}\times\boldsymbol{p})\qquad(c=1)')]
rows=[(64,.59),(140,.63),(211,.68)]
sprites=[symbol(expr,pt) for _,pt,expr in original]
card=Image.open(video/'第六节_切向动量与有效势守恒.png').convert('RGBA')
base=card.copy();draw=ImageDraw.Draw(base)
for (y,_,_),sp in zip(original,sprites):
    draw.rectangle((950-sp.width//2,y-sp.height//2-6,970+sp.width//2,y+sp.height//2+6),fill=(0,0,0,176))
grad=Image.new('RGBA',size)
t=np.clip((np.arange(1080)-84)/238,0,1)
dark=np.rint(227*(1-t*t*(3-2*t))).astype('uint8')
grad.putalpha(Image.fromarray(np.broadcast_to(dark[:,None],size[::-1]).copy()))

zero=r'\boldsymbol{0}'
pin=r'\boldsymbol{p}_{\parallel,\,\mathrm{in}}'
pout=r'\boldsymbol{p}_{\parallel,\,\mathrm{out}}'
normlaw=symbol(r'\frac{\mathrm{d}}{\mathrm{d}\lambda}|\boldsymbol{p}_\parallel|^2=0\quad\Longrightarrow\quad|'+pout+'|=|'+pin+'|',57)
incidence=symbol(pin+'='+zero+r'\quad\Longrightarrow\quad'+pout+'='+zero,61)
rot=symbol(r'\boldsymbol{\alpha}=\boldsymbol{0},\quad\boldsymbol{\Omega}=\omega\,\hat{\boldsymbol{n}}\quad\Longrightarrow\quad\mathcal{E}=E-\omega L_n',55)
no_angular=symbol(r'L_n=(\boldsymbol{\rho}\times\boldsymbol{p})\!\cdot\!\hat{\boldsymbol{n}}=0\quad\Longrightarrow\quad E_{\mathrm{out}}=E_{\mathrm{in}}',55)
normal=symbol(r'E_{\mathrm{out}}=E_{\mathrm{in}},\qquad |p_{n,\mathrm{out}}|=|p_{n,\mathrm{in}}|',57)
result=caption('实验室系中，法向入射就沿出口法向出射。')

def ease(k,a,b):
    u=min(1,max(0,(k-a)/(b-a)))
    return u**3*(10+u*(-15+6*u))

def at(dst,sp,y,opacity=1,scale=1):
    if opacity<=0:return
    if scale!=1:sp=sp.resize(tuple(round(i*scale) for i in sp.size),Image.Resampling.LANCZOS)
    if opacity<1:
        sp=sp.copy();sp.putalpha(sp.getchannel('A').point(lambda a:round(a*opacity)))
    dst.alpha_composite(sp,(round(960-sp.width/2),round(y-sp.height/2)))

@lru_cache(14)
def sheet(k):
    if k==-lead:return card
    travel=ease(k,-lead,54)
    if travel<1:
        sheet=Image.blend(base,grad,travel)
        for sp,(orig,_,_),(y,s) in zip(sprites,original,rows):
            at(sheet,sp,orig+(y-orig)*travel,scale=1+(s-1)*travel)
        return sheet
    sheet=grad.copy()
    t1=ease(k,217,249);t2=ease(k,327,361);t3=ease(k,125,169)
    t4=ease(k,357,396);t5=ease(k,498,540)
    at(sheet,sprites[0],64,1-t1,rows[0][1])
    at(sheet,normlaw,64,t1*(1-t2));at(sheet,incidence,64,t2)
    at(sheet,sprites[1],140,1-t5,rows[1][1]);at(sheet,normal,140,t5)
    at(sheet,sprites[2],211,1-t3,rows[2][1]);at(sheet,rot,211,t3*(1-t4))
    at(sheet,no_angular,211,t4*(1-t5));at(sheet,result,211,t5)
    return sheet

def overlay():
    path=w/names[1]
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
         '-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-c:v','qtrle','-pix_fmt','argb','-g','120',str(path)]
    holds=[(54,125),(169,217),(249,327),(396,498),(540,end-start)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        lastkey=None
        for k in range(-lead,end-start):
            key=next((a for a,b in holds if a<=k<=b),k)
            if key!=lastkey:
                frame=sheet(key).tobytes()
                lastkey=key
            proc.stdin.write(frame)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Overlay encoding failed')
    deliver(path,end-start+lead)

def deliver(path,frames):
    cap=cv2.VideoCapture(str(path));props=[cap.get(i) for i in (7,3,4,5)];cap.release()
    assert props==[frames,1920,1080,60],props
    dest=video/path.name
    assert not dest.exists()
    path.replace(dest)

def background():
    path=w/names[0]
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60',
         '-i',str(w/'delivery/f%04d.jpg'),'-frames:v',str(end-start),'-an','-vf',
         'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264',
         '-threads','8','-preset','fast','-crf','16','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709',
         '-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(path)]
    subprocess.run(cmd,check=True);deliver(path,end-start)

if __name__=='__main__':
    {'overlay':overlay,'background':background}[sys.argv[1]]()
