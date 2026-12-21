# coding: utf-8
from functools import lru_cache
import math,sys,subprocess
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import cv2,imageio_ffmpeg
from media import w,folder,marks,mathclip,desk

def ease(t,a,b):
    x=max(0,min(1,(t-a)/(b-a)));return x*x*x*(10+x*(-15+6*x))

def opacity(im,p):
    if p>=1:return im
    out=im.copy();out.putalpha(im.getchannel('A').point(lambda v:round(v*p)));return out
def overlay(pic,sp,x,y,a=1):
    if a>0:pic.alpha_composite(opacity(sp,a),(round(x-sp.width/2),round(y-sp.height/2)))
def textmask(label,size,color='white',line=2):
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size*2)
    box=font.getbbox(label,stroke_width=2*line)
    im=Image.new('RGBA',(box[2]-box[0]+4,box[3]-box[1]+4))
    ImageDraw.Draw(im).text((2-box[0],2-box[1]),label,font=font,fill=color,stroke_width=2*line,stroke_fill='#182029')
    return im.resize(tuple(max(1,round(v/2)) for v in im.size),Image.Resampling.LANCZOS)

@lru_cache(maxsize=80)
def verdict(yes,progress):
    # Same three-stroke palette, sizes and path as the earlier clock-path comparison.
    picture=Image.new('RGBA',(404,330))
    if not progress:return picture.resize((202,165))
    paths=[[(-83,0),(-27,54),(92,-67)]] if yes else [[(-55,-55),(55,55)],[(55,-55),(-55,55)]]
    d=ImageDraw.Draw(picture)
    for col,weight in [('#192028',32),('#fffdf6',25),('#20b76c' if yes else '#e34448',16)]:
        for j,p in enumerate(paths):
            v=min(1,max(0,progress*len(paths)-j))
            if not v:continue
            lengths=[math.dist(a,b) for a,b in zip(p,p[1:])];rem=sum(lengths)*v;points=[p[0]]
            for a,b,h in zip(p,p[1:],lengths):
                if rem<=0:break
                q=min(1,rem/h);points.append(tuple(x+(y-x)*q for x,y in zip(a,b)));rem-=h
            xy=[(202+1.55*x,165+1.55*y) for x,y in points];r=weight*.775
            d.line(xy,fill=col,width=round(2*r),joint='curve')
            for x,y in xy:d.ellipse((x-r,y-r,x+r,y+r),fill=col)
    return picture.resize((202,165),Image.Resampling.LANCZOS)
question=Image.new('RGBA',(180,180));pen=ImageDraw.Draw(question)
pen.text((90,86),'?',anchor='mm',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',152),fill='white',stroke_width=3,stroke_fill='#182029')
def marks_key(k):
    return tuple(round(x,3) for x in (ease(k,435,459),ease(k,743,760)*(1-ease(k,955,973)) + ease(k,2098,2120),
                  ease(k,968,992)*(1-ease(k,2087,2103)),ease(k,777,800)*(1-ease(k,2085,2105))))
def marks_frame(key):
    a,b,c,q=key;im=Image.new('RGBA',(1920,1080))
    overlay(im,verdict(True,a),487,751)
    if b:overlay(im,verdict(False,b),1433,751)
    if c:overlay(im,verdict(True,c),1433,751)
    overlay(im,question,960,520,q);return im

code=(w.parent/'chapter-five-full-metric/make.py').read_text('utf8')
sty={'__file__':str(w/'elements.py')};exec(code[:code.index('math(960,95,')],sty)
def equation(expr,pt):
    sty['layer']=Image.new('RGBA',(1920,1080));sty['math'](960,480,expr,pt,True,1660)
    out=sty['layer'];return out.crop(out.getbbox())
def metric_layers():
    # On u=v=0 the Levi-Civita normal connection has Γᵘᵢᵤ=Aᵢ and Γᵛᵢᵥ=-Aᵢ.
    # Hence parallel transport gives opposite scalings e^(±∮A), a Lorentz boost.
    # The noncontractible reference cycle has rapidity eta0; a local face loop has kappa times its oriented area.
    one=Image.new('RGBA',(1920,1080),(9,14,19,163))
    overlay(one,textmask('完全局域的一种度规',42,'#e1ece9'),960,153)
    overlay(one,equation(r'\mathrm{d}s^2=\mathrm{d}x^2+\mathrm{d}y^2-(\mathrm{d}u+uA)(\mathrm{d}v-vA)',76),960,272)
    overlay(one,equation(r'A=\left(\eta_0/L-\kappa y\right)\mathrm{d}x,\qquad x\sim x+L',58),960,385)
    overlay(one,equation(r'u=ct-z,\quad v=ct+z',48),548,474)
    overlay(one,textmask('在 u = v = 0 处比较时钟的快度',35,'#e1ece9'),1270,474)
    two=Image.new('RGBA',one.size)
    overlay(two,textmask('沿 y = 0 穿门绕回',37,'#ffdc99'),552,576)
    overlay(two,textmask('在门面上围出面积 S',37,'#aae7f2'),1368,576)
    overlay(two,equation(r'\Delta\eta=\oint A=\eta_0',64),552,665)
    overlay(two,equation(r'\Delta\eta=\oint A=\kappa S',64),1368,665)
    three=Image.new('RGBA',one.size)
    overlay(three,textmask('平移门面坐标，变换局部光锥标架，度规同形',35,'#e1ece9'),960,775)
    overlay(three,equation(r"y'=y-b,\quad u'=e^{-\kappa bx}u,\quad v'=e^{\kappa bx}v",50),960,861)
    return one,two,three
def math_key(k):return (round(ease(k,24,59),3),round(ease(k,367,409),3))
@lru_cache(maxsize=1)
def layers():return metric_layers()
def math_frame(key):
    base,two,three=layers();im=base.copy()
    if key[0]:im.alpha_composite(opacity(two,key[0]))
    if key[1]:im.alpha_composite(opacity(three,key[1]))
    return im

tip=[textmask(x,37,'white',2) for x in ['*通过动态嵌入构造的传送门','时空必然时间全局唯一']]
def desk_frame(k):
    im=Image.new('RGBA',(1920,1080),(8,12,18,75));box=(82,178,1304,868)
    ImageDraw.Draw(im).rectangle(box,fill='white')
    with Image.open(w/'paper'/f'f{k:04d}.jpg') as pic:
        im.paste(pic.resize((1217,684),Image.Resampling.LANCZOS),(85,181))
    a=ease(k,11,40)
    for n,t in enumerate(tip):im.alpha_composite(opacity(t,a),(1342+(0 if n==0 else 21),476+55*n))
    return im

def encode(name,count,key,draw):
    out=w/name
    with subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','format=argb','-c:v','qtrle','-g','120',str(out)],stdin=subprocess.PIPE) as p:
        old=None
        for k in range(count):
            val=key(k)
            if val!=old:data=draw(val).tobytes();old=val
            p.stdin.write(data)
        p.stdin.close()
        if p.wait():raise RuntimeError(name)
    cap=cv2.VideoCapture(str(out));assert [cap.get(i) for i in (7,3,4,5)]==[count,1920,1080,60];cap.release()
    assert not (folder/name).exists();out.replace(folder/name)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='marks':encode(marks,2738-435,lambda k:marks_key(k+435),marks_frame)
    elif mode=='math':encode(mathclip,660,math_key,math_frame)
    elif mode=='desk':encode(desk,369,lambda k:k,desk_frame)
    else:
        math_frame((1,1)).save(w/'math-scout.png');desk_frame(130).save(w/'desk-scout.png')

