from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties

wd=Path(__file__).resolve().parent
film=wd.parent/'chapter-eight-soft-turn'
asset=wd/'layout.png'
w,h=1920,1080
layer=Image.new('RGBA',(w,h),(0,0,0,176))
parser=MathTextParser('agg')
ink=(251,250,246);accent=(217,235,229)
def paint(mask,x,y,center,color):
    # The visible box, including optical ascenders and subscripts, is centered vertically.
    x=round(x-mask.width/2) if center else round(x)
    y=round(y-mask.height/2)
    assert x>=52 and y>=22 and x+mask.width<=w-54 and y+mask.height<976,(x,y,mask.size)
    print(round(y+mask.height/2),x,x+mask.width,y,y+mask.height)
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

# Follow the section-five layout. The video uses +A for length transport.
math(960,73,r'g_{\mathrm{in}}=f^2\!\left[-N^2\,\mathrm{d}\tau^2+\gamma_{ij}\!\left(\mathrm{d}q^i+\beta^i\,\mathrm{d}\tau\right)\!\left(\mathrm{d}q^j+\beta^j\,\mathrm{d}\tau\right)\right]',72,True,1640)
math(960,157,r'A=(\partial_s\ln f)\,\mathrm{d}s,\qquad\widetilde{\Gamma}^{\rho}_{\mu\nu}=\Gamma^{\rho}_{\mu\nu}(g)-\delta^\rho_\mu A_\nu-\delta^\rho_\nu A_\mu+g_{\mu\nu}A^\rho',48,True,1250)
math(960,228,r'N=1+\boldsymbol{\alpha}\cdot\boldsymbol{\rho}>0,\qquad \beta^i=\gamma^{ij}\,(\boldsymbol{\Omega}\times\boldsymbol{\rho}+H\boldsymbol{\rho})\cdot\boldsymbol{\zeta}_j,\qquad \boldsymbol{\zeta}=\boldsymbol{\zeta}_i\,\mathrm{d}q^i',48,True,1240)
math(960,308,r'(\boldsymbol{\alpha},\boldsymbol{\Omega})=\sum_{\sigma=\pm1}w_\sigma\lambda_\sigma\left(J_\sigma\mathbf{a}_\sigma(\tau_\sigma),\;\det(J_\sigma)\,J_\sigma\,\boldsymbol{\omega}_\sigma(\tau_\sigma)\right)',49,True,1250)
math(960,395,r'\ln f=\sum_\sigma w_\sigma\ln\lambda_\sigma,\quad H=\partial_\tau\ln f,\quad \mathrm{d}\tau_\sigma=\lambda_\sigma\,\mathrm{d}\tau,\quad \lambda_\sigma(\tau)>0',48,True,1250)
math(960,483,r'w_\sigma=\frac{8+\sigma(15x-10x^3+3x^5)}{16},\qquad x=s/L,\qquad |s|\leq L=a=\pi h/2',46,True,1410)
left,right=145,975
label(left,561,'门面')
math(left+102,561,r'q=(u,v,s),\quad u^2+v^2\leq R^2',44)
label(right,561,'门框')
math(right+102,561,r'q=(s,\theta,\phi),\quad |\theta|\leq\pi/2',44)
math(left,621,r'\gamma=\mathrm{d}u^2+\mathrm{d}v^2+\mathrm{d}s^2',46)
math(right,621,r'\gamma=\mathrm{d}s^2+b^2\,\mathrm{d}\theta^2+r^2\,\mathrm{d}\phi^2',46)
math(left,679,r'\boldsymbol{\rho}=(u,v,\varepsilon s),\quad \varepsilon=\pm1',46)
math(right,679,r'\boldsymbol{\rho}=r\,\mathbf{e}_r+s\sin\theta\,\mathbf{e}_z',46)
math(left,737,r'\boldsymbol{\zeta}=\mathrm{d}\boldsymbol{\rho}',46)
math(right,737,r"\boldsymbol{\zeta}=\mathrm{d}\boldsymbol{\rho}+(bb'-s)\cos\theta\,\mathbf{e}_z\,\mathrm{d}\theta",46)
math(left,795,r'(R_\sigma,a_\sigma,h_\sigma)=\lambda_\sigma(R,a,h)',44)
math(right,795,r'b=a-h\cos(s/h),\quad r=R+b\cos\theta',44)
label(left,858,'门外')
math(left+102,858,r'g_{\mathrm{ext}}=-\mathrm{d}T^2+\mathrm{d}\mathbf{X}^2,\quad A_{\mathrm{ext}}=0\quad(c=1)',42,False,697)
math(right,858,r'X_\sigma=Z_\sigma(\tau_\sigma)+\lambda_\sigma E_{\sigma}(\tau_\sigma)J_\sigma^{-1}\boldsymbol{\rho}\quad(s=\sigma L)',42,False,876)
math(960,926,r'\widetilde{\nabla}_{\dot{x}}\dot{x}=0,\qquad P_C=S_C\Lambda_C,\qquad S_C=\exp\!\left(\oint_C A\right),\qquad \Lambda_C\in\mathrm{O}(1,3)',43,True)
ImageDraw.Draw(layer).rectangle((7,7,w-8,h-8),outline=(252,252,251,255),width=5)
layer.save(asset)
with Image.open(film/'sample120.png') as im:
    base=im.convert('RGBA')
    for alpha,name in [(176,'full'),(108,'bright')]:
        png=layer.copy(); a=np.array(png.getchannel('A')).astype('float32')
        a=alpha+(a-176)*(255-alpha)/(255-176)
        png.putalpha(Image.fromarray(a.round().astype('uint8')))
        p=Image.alpha_composite(base,png).convert('RGB')
        p.thumbnail((1280,720));p.save(wd/(name+'.jpg'),quality=96)
