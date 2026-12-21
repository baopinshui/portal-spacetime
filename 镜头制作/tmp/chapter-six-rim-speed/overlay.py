# coding: utf-8
from functools import lru_cache
from pathlib import Path
import json, os, subprocess, sys
import numpy as np
from PIL import Image,ImageDraw
import cv2,imageio_ffmpeg
from course import w,root,start,end

folder=root/'剪辑/视频'
bg='第六节_A门平滑加速至每秒1.16弧度.mp4'
marks='第六节_A门角速度矢量与圆盘边缘弧箭头.mov'
layout=json.loads((w/'axial/master/scene.json').read_text('utf8'))['frames']
style={'__file__':str(w/'symbols.py')}
code=(w.parent/'chapter-five-full-metric/make.py').read_text('utf8')
exec(code[:code.index('math(960,95,')],style)

@lru_cache(maxsize=270)
def label(kind,v):
    im=Image.new('RGBA',(1920,1080));style['layer']=im
    s=(r'\omega='+v+r'\,\mathrm{rad/s}' if kind=='axis' else r'v_R='+v+r'\,c')
    style['math'](960,450,s,57,True)
    return im.crop(im.getbbox())
def ease(v):
    u=min(1,max(0,v));return u*u*u*(10+u*(-15+6*u))
def arrow(canvas,raw,col,opacity,base_dot):
    p=np.asarray(raw,float);start=p[0];endpt=p[-1]
    seg=p[-1]-p[-2];seg/=np.linalg.norm(seg)
    perp=np.array([-seg[1],seg[0]]);neck=endpt-seg*24
    head=np.array([endpt,neck+perp*11.3,neck-perp*11.3])
    # Terminate the shaft within the arrowhead instead of leaving a round cap past the tip.
    leng=np.linalg.norm(np.diff(p,axis=0),axis=1);acc=np.r_[0,np.cumsum(leng)]
    tail=acc[-1]-14;j=max(0,np.searchsorted(acc,tail)-1)
    p=np.vstack((p[:j+1],p[j]+(p[j+1]-p[j])*(tail-acc[j])/leng[j]))
    bounds=np.vstack((p,head));origin=np.floor(bounds.min(axis=0)-13).astype(int)
    dim=np.ceil(bounds.max(axis=0)-origin+13).astype(int);scale=3
    pic=Image.new('RGBA',tuple(dim*scale));d=ImageDraw.Draw(pic)
    def verts(pts):return [tuple(t) for t in np.rint((pts-origin)*scale).astype(int)]
    def disk(pt,r,c):
        x,y=verts(np.array([pt]))[0];rad=round(r*scale)
        d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=c)
    for stroke,extra,dot in [('#152026',4,7.3),('#fffbea',1.7,5.7),(col,0,4.5)]:
        d.line(verts(p),fill=stroke,width=round((5+2*extra)*scale),joint='curve')
        if base_dot:disk(start,dot,stroke)
        shape=verts(head);d.polygon(shape,fill=stroke)
        if extra:d.line(shape+[shape[0]],fill=stroke,width=round(extra*2*scale),joint='curve')
    pic=pic.resize(tuple(dim),Image.Resampling.LANCZOS)
    if opacity<1:pic.putalpha(pic.getchannel('A').point(lambda x:round(opacity*x)))
    canvas.alpha_composite(pic,tuple(origin))
def write_label(canvas,im,x,y,a):
    if a<1:im=im.copy();im.putalpha(im.getchannel('A').point(lambda x:round(x*a)))
    canvas.alpha_composite(im,(round(x),round(y-im.height/2)))
def paint(k):
    m=layout[k+1];surface=Image.new('RGBA',(1920,1080));p=ease(k/25);q=ease((k-12)/30)
    if p:
        a=np.array(m['axis']);arrow(surface,a,'#67dce9',p,True);sp=label('axis',f"{m['actual']:.2f}")
        write_label(surface,sp,a[-1,0]-25-sp.width,a[-1,1]+5,p)
    if q:
        arc=np.array(m['arc']);arrow(surface,arc,'#f0af35',q,True);sp=label('speed',f"{m['speed']:.2f}")
        write_label(surface,sp,max(arc[:,0])+24,arc[-1,1]+5,q)
    return surface
def inspect():
    ks=[25,80,170,260,343,385,446,478,549]
    sheet=Image.new('RGB',(1440,3*294),'#191d20');draw=ImageDraw.Draw(sheet)
    for i,k in enumerate(ks):
        raw=Image.open(w/'matched'/f'f{k:04}.jpg').convert('RGBA').resize((1920,1080))
        combined=Image.alpha_composite(raw,paint(k));x=i%3*480;y=i//3*294
        sheet.paste(combined.resize((480,270),Image.Resampling.LANCZOS),(x,y));draw.text((x+5,y+274),str(k))
    sheet.save(w/'标注预览.jpg',quality=94)
def validate(name):
    cap=cv2.VideoCapture(str(w/name))
    assert [cap.get(i) for i in (7,3,4,5)]==[end-start,1920,1080,60]
    cap.release();assert not (folder/name).exists();(w/name).replace(folder/name)
def produce_marks():
    with subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','rgba','-r','60','-i','pipe:0','-an','-vf','format=argb','-c:v','qtrle','-g','120',str(w/marks)],stdin=subprocess.PIPE) as p:
        for i in range(end-start):p.stdin.write(paint(i).tobytes())
        p.stdin.close();assert p.wait()==0
    validate(marks)
def produce_bg():
    assert all((w/'axial/master'/f'f{i:04d}.jpg').exists() for i in range(end-start))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-i',str(w/'axial/master/f%04d.jpg'),'-frames:v',str(end-start),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-preset','fast','-threads','8','-crf','16','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/bg)],check=True)
    validate(bg)
if __name__=='__main__':
    {'scout':inspect,'labels':produce_marks,'background':produce_bg}[sys.argv[1]]()

