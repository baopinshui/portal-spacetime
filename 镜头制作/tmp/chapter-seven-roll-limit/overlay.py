from functools import lru_cache
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import math,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
from prepare import w,prev,push,total,cross,camcross,base,thickness,material,field,ease,camera,read

sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from make import line_image,ff
spec=spec_from_file_location('prior_hud',prev/'compose.py')
prior=module_from_spec(spec);spec.loader.exec_module(prior)
split=prior.hud()
panels=[split.crop((640*i,0,640*i+640,1080)) for i in range(3)]
last=read(prev/'si_soft_roll/frames.json')[-1];epoch=last['uniforms']['uEpochSeconds']['args'][0]
white=(255,255,255);orange=(255,157,57)
parser=MathTextParser('agg')
size=(1920,1080)
def over(im,tile,xy,alpha=1):
    if alpha<=0:return
    if alpha<1:
        tile=tile.copy();tile.putalpha(tile.getchannel('A').point(lambda v:round(v*alpha)))
    im.alpha_composite(tile,xy)
def weight(k,a,b,c,d):return ease(k,a,b)*(1-ease(k,c,d))
@lru_cache(128)
def formula(expr,pts,maxw=1170):
    pix=parser.parse('$'+expr+'$',dpi=216,prop=FontProperties(size=pts*1.23,math_fontfamily='stix'))
    ink=Image.fromarray(np.array(pix.image));ink=ink.crop(ink.getbbox())
    scale=min(1/3,maxw/ink.width)
    ink=ink.resize((round(ink.width*scale),round(ink.height*scale)),Image.Resampling.LANCZOS)
    mask=Image.new('L',(ink.width+10,ink.height+10));mask.paste(ink,(5,5))
    layer=Image.new('RGBA',mask.size,(11,15,20))
    layer.putalpha(mask.filter(ImageFilter.MaxFilter(5)).point(lambda x:round(x*.9)))
    fg=Image.new('RGBA',mask.size,(255,253,248));fg.putalpha(mask);layer.alpha_composite(fg)
    return layer
def eq(im,k,expr,pts,x,y,window,maxw=1170):
    v=weight(k,*window)
    if v<.001:return
    sp=formula(expr,pts,maxw);over(im,sp,(round(x-sp.width/2),round(y-sp.height/2)),v)
def spread(k):return round(640*ease(k,0,push-1))
def project(p,k):
    eye,fr=camera(k,last,epoch)
    x,y,z=fr@(np.array(p)-eye);focal=960/(.705-.045*ease(k,610,800))
    return (round(960+focal*x/z),round(540-focal*y/z))
def mark(im,k,p,label,color,dx,dy,opacity):
    if opacity<.003:return
    x,y=project(p,k);x1=x+dx;y1=y+dy
    layer=Image.new('RGBA',size);d=ImageDraw.Draw(layer);off=48 if dx>0 else -48
    points=[(x,y),(x1,y1),(x1+off,y1)]
    d.line(points,fill=(15,20,23),width=6);d.line(points,fill=color,width=3)
    d.ellipse((x-4,y-4,x+4,y+4),fill=color,outline=(22,20,20))
    s=line_image(label,white)
    layer.alpha_composite(s,(x1 if dx>0 else x1-s.width,y1-37))
    over(im,layer,(0,0),opacity)
@lru_cache(1)
def legend():
    im=Image.new('RGBA',(390,105));d=ImageDraw.Draw(im)
    im.alpha_composite(line_image('绝对曲率 / 各区初始峰值',white),(10,0))
    x0,x1=22,303
    d.rectangle((x0-1,41,x1+1,56),outline='black',fill='white')
    for x in range(x0,x1):
        v=(x-x0)/(x1-x0-1);rgb=np.clip(1.5-np.abs(4*v-np.array([3,2,1])),0,1)
        d.line((x,43,x,54),fill=tuple(np.rint(rgb*255).astype(int)))
    for v,lab in [(0,'0'),(1,'1'),(10,'10'),(100,'100'),(1000,'≥1000')]:
        xp=round(x0+(x1-x0)*math.log1p(120*v)/math.log(120001))
        d.line((xp,55,xp,60),fill='white',width=2)
        tile=line_image(lab,white);im.alpha_composite(tile,(xp-tile.width//2,59))
    return im
def display_h(k):
    a=thickness(k);h=2*a/math.pi
    def f(x):return f'{x:.5f}'.rstrip('0').rstrip('.') if x else '0'
    return f'a={f(a)} m  h'+('≈' if a else '=')+f'{f(h)} m'
def hud(k):
    im=Image.new('RGBA',size);d=spread(k);left=640-d
    if k<push:
        im.paste(panels[0],(-d,0));im.paste(panels[2],(1280+d,0))
    mid=1-ease(k,27,61)
    if mid:over(im,panels[1],(left,0),mid)
    fresh=ease(k,28,62)
    if fresh:
        groups=[(['光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线'],1.),
                (['门对：R=2 m',display_h(k)],1.)]
        if k<102:
            groups.append((['方块：连续介质（软）','密度 ρ：1000 kg/m³','剪切模量 μ：180 Pa','弛豫支路模量 μᵥ：100 Pa'],material(k)))
        if k>=582: groups.append((['方块：示踪质点'],ease(k,582,637)))
        y=165
        for strings,alpha in groups:
            for label in strings:
                pulse=weight(k,296,310,623,659) if label.startswith('a=') else 0
                color=tuple(round(a+(b-a)*pulse) for a,b in zip(white,orange))
                over(im,line_image(label,color),(left+13,y),alpha*fresh);y+=32
            y+=8
        y=round(373+136*(1-ease(k,60,107))+40*ease(k,581,637))
        for row in ('B 门绕门面法向滚转','ω ≈ 0.25 rad/s'):
            over(im,line_image(row,white),(left+13,y),fresh);y+=32
        if k<100:over(im,panels[1].crop((0,0,332,109)),(left,0),fresh*material(k))
    vis=weight(k,102,145,573,619)
    if vis:over(im,legend(),(13,15),vis)
    vis=weight(k,126,160,382,427)
    a=thickness(k)
    mark(im,k,[-3+.95,.28,a],'门面',(115,221,246),112,75,vis)
    mark(im,k,[-3-2-a*.48,-.02,0.],'门框',(255,186,91),-60,-70,vis)
    x=1320
    eq(im,k,r'K_{\hat s\hat\phi}=\frac{r}{2c}\,\partial_s\Omega,\qquad \mathrm{tr}\,K=0',45,x,72,(110,144,311,343))
    eq(im,k,r'\frac{8\pi G}{c^4}T_{\hat0\hat0}=R_{\hat s\hat\phi\hat s\hat\phi}=-K_{\hat s\hat\phi}^{\,2}',48,x,185,(178,207,422,450))
    eq(im,k,r'a=\frac{\pi h}{2},\qquad \partial_s\Omega\ \propto\ h^{-1}',48,x,76,(322,351,568,602))
    eq(im,k,r'\max_s |T_{\hat0\hat0}|\ \propto\ h^{-2}\ \longrightarrow\ \infty\qquad(r>0)',48,x,184,(433,457,580,614))
    eq(im,k,r'\ell=2a=\pi h\ \longrightarrow\ 0',52,x,78,(579,610,710,744))
    eq(im,k,r'\Delta\tau(h)=\frac{2a}{|u^s|},\qquad u^s=\frac{\mathrm{d}s}{\mathrm{d}\tau}',48,x,157,(680,713,813,841))
    eq(im,k,r'h=0,\qquad \Delta\tau=0',62,x,90,(823,839,947,974))
    eq(im,k,r'I(h)=\int_{-a}^{a}|R_{\hat s\hat\phi\hat s\hat\phi}|\,\mathrm{d}s=\frac{5r^2(\Delta\Omega)^2}{28a\,c^2}',44,x,177,(920,953,1216,1217))
    eq(im,k,r'\lim_{h\to0^+}\Delta\tau(h)\,I(h)=\frac{5r^2(\Delta\Omega)^2}{14c^2|u^s|}',52,x,78,(962,1008,1216,1217))
    return im
