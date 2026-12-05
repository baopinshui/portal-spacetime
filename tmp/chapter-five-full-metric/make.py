from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties

wd=Path(__file__).resolve().parent
film=wd.parent/'chapter-five-v33-handoff'
asset=Path('剪辑/视频/第五节_非惯性门完整度规.png')
w,h=1920,1080
layer=Image.new('RGBA',(w,h),(0,0,0,176))
parser=MathTextParser('agg')
ink=(251,250,246);accent=(217,235,229)
def paint(mask,x,y,center,color):
    # The visible box, including optical ascenders and subscripts, is centered vertically.
    x=round(x-mask.width/2) if center else round(x)
    y=round(y-mask.height/2)
    assert x>=54 and y>=22 and x+mask.width<=w-54 and y+mask.height<944,(x,y,mask.size)
    pad=5
    matte=Image.new('L',(mask.width+2*pad,mask.height+2*pad))
    matte.paste(mask,(pad,pad))
    shade=Image.new('RGBA',matte.size,(11,17,21))
    shade.putalpha(matte.filter(ImageFilter.MaxFilter(5)).point(lambda a:round(.80*a)))
    fg=Image.new('RGBA',matte.size,color);fg.putalpha(matte)
    shade.alpha_composite(fg);layer.alpha_composite(shade,(x-pad,y-pad))
    return x+mask.width
def math(x,y,expr,size,center=False,maxw=None):
    m=parser.parse('$'+expr+'$',dpi=216,prop=FontProperties(size=size,math_fontfamily='stix'))
    m=Image.fromarray(np.array(m.image));m=m.crop(m.getbbox())
    shrunk=(round(m.width/3),round(m.height/3))
    if maxw and shrunk[0]>maxw:
        ratio=maxw/shrunk[0];shrunk=(maxw,round(shrunk[1]*ratio))
    paint(m.resize(shrunk,Image.Resampling.LANCZOS),x,y,center,ink)
def label(x,y,text):
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size=66)
    mask=Image.new('L',(400,130));ImageDraw.Draw(mask).text((4,-1),text,fill=255,font=font)
    mask=mask.crop(mask.getbbox());mask=mask.resize((round(mask.width/2),round(mask.height/2)),Image.Resampling.LANCZOS)
    return paint(mask,x,y,False,accent)

math(960,95,r'g_{\mathrm{in}}=-N^2\,\mathrm{d}\tau^2+\gamma_{ij}\!\left(\mathrm{d}q^i+\beta^i\,\mathrm{d}\tau\right)\!\left(\mathrm{d}q^j+\beta^j\,\mathrm{d}\tau\right)',76,True)
math(960,209,r'N=1+\boldsymbol{\alpha}\cdot\boldsymbol{\rho},\qquad \beta^i=\gamma^{ij}\,(\boldsymbol{\Omega}\times\boldsymbol{\rho})\cdot\boldsymbol{\zeta}_j,\qquad \boldsymbol{\zeta}=\boldsymbol{\zeta}_i\,\mathrm{d}q^i',49,True)
math(960,315,r'(\boldsymbol{\alpha},\boldsymbol{\Omega})=\sum_{\sigma=\pm1}w_\sigma\left(J_\sigma\,\mathbf{a}_\sigma(\tau),\;\det(J_\sigma)\,J_\sigma\,\boldsymbol{\omega}_\sigma(\tau)\right)',51,True)
math(960,424,r'w_\sigma=\frac{8+\sigma(15x-10x^3+3x^5)}{16},\qquad x=s/L,\qquad |s|\leq L=a=\pi h/2',47,True)
left,right=145,975
label(left,535,'门面')
math(left+101,535,r'q=(u,v,s),\quad u^2+v^2\leq R^2',43)
label(right,535,'门框')
math(right+101,535,r'q=(s,\theta,\phi),\quad |\theta|\leq\pi/2',43)
math(left,605,r'\gamma=\mathrm{d}u^2+\mathrm{d}v^2+\mathrm{d}s^2',48)
math(left,674,r'\boldsymbol{\rho}=(u,v,\varepsilon s),\quad \varepsilon=\pm1',47)
math(left,743,r'\boldsymbol{\zeta}=\mathrm{d}\boldsymbol{\rho}',47)
math(right,605,r'\gamma=\mathrm{d}s^2+b^2\,\mathrm{d}\theta^2+r^2\,\mathrm{d}\phi^2',48)
math(right,674,r'\boldsymbol{\rho}=r\,\mathbf{e}_r+s\sin\theta\,\mathbf{e}_z',47)
math(right,743,r"\boldsymbol{\zeta}=\mathrm{d}\boldsymbol{\rho}+(bb'-s)\cos\theta\,\mathbf{e}_z\,\mathrm{d}\theta",47)
math(right,812,r'b=a-h\cos(s/h),\quad r=R+b\cos\theta',46)
label(left,903,'门外')
math(left+102,902,r'g_{\mathrm{ext}}=-\mathrm{d}T^2+\mathrm{d}\mathbf{X}^2\quad (c=1)',45)
math(right,902,r'X_\sigma=Z_\sigma+E_{\sigma i}(J_\sigma^{-1}\boldsymbol{\rho})^i\quad(s=\sigma L)',44)
# A single frame at the outer edge belongs to the whole metric shot.
ImageDraw.Draw(layer).rectangle((7,7,w-8,h-8),outline=(252,252,251,255),width=5)
layer.save(asset)
tip=Image.new('RGBA',(w,h))
font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size=72)
def tip_line(text,x,y,italic=False):
    top=Image.new('RGBA',(1750,115))
    ImageDraw.Draw(top).text((8,-3),text,font=font,fill='white',stroke_width=5,stroke_fill=(10,14,16,255))
    if italic:
        top=top.transform(top.size,Image.Transform.AFFINE,(1,.13,-13,0,1,0),resample=Image.Resampling.BICUBIC)
    top=top.crop(top.getbbox());top=top.resize((round(top.width/2),round(top.height/2)),Image.Resampling.LANCZOS)
    assert x+top.width<right-40 and y+top.height<870,(x,y,top.size)
    tip.alpha_composite(top,(x,y))
tip_line('*这使得测地线方程显含门急动度和角加速度，',left,780)
tip_line('但这并不违背通常动力学方程至多二阶的特点',left+18,827,True)
tip.save(asset.with_name('第五节_门急动度与角加速度提示.png'))

with Image.open(film/'delivery/f1446.jpg') as im:
    preview=Image.alpha_composite(im.convert('RGBA'),layer).convert('RGB')
    preview=Image.alpha_composite(preview.convert('RGBA'),tip).convert('RGB')
    preview.thumbnail((1000,563));preview.save(wd/'layout.jpg',quality=93)
print(asset)
