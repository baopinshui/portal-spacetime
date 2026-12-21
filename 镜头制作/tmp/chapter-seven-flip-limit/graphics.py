from functools import lru_cache
import math,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
import film
from film import e,w,old,base,total,push,thickness,field
sys.path.insert(0,str(old))
import overlay as previous
from overlay import over,line_image,ff,panels
parser=MathTextParser('agg')
CREAM=(255,244,216);GOLD=(255,211,120);BLUE=(175,230,237);WHITE=(255,255,255);ORANGE=(255,157,57)
size=(1920,1080)
def win(k,a,b,c,d):return e(k,a,b)*(1-e(k,c,d))
@lru_cache(100)
def mathart(expr,px,color):
    ink=parser.parse('$'+expr+'$',dpi=180,prop=FontProperties(size=px*72/90,math_fontfamily='stix'))
    a=Image.fromarray(np.asarray(ink.image));a=a.crop(a.getbbox());a=a.resize((round(a.width/2),round(a.height/2)),Image.Resampling.LANCZOS)
    mask=Image.new('L',(a.width+12,a.height+12));mask.paste(a,(6,6))
    im=Image.new('RGBA',mask.size,(20,27,35));im.putalpha(mask.filter(ImageFilter.MaxFilter(5)))
    fg=Image.new('RGBA',mask.size,color);fg.putalpha(mask);im.alpha_composite(fg);return im
@lru_cache(120)
def chinese(s,px,color):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',px*2)
    box=font.getbbox(s,stroke_width=3);im=Image.new('RGBA',(box[2]-box[0]+10,box[3]-box[1]+10))
    ImageDraw.Draw(im).text((5-box[0],5-box[1]),s,font=font,fill=color,stroke_width=3,stroke_fill=(20,27,35))
    return im.resize((im.width//2,im.height//2),Image.Resampling.LANCZOS)
def place(im,pic,x,y,alpha=1,scale=1,anchor='center'):
    if alpha<.002:return
    if scale!=1:pic=pic.resize((max(1,round(pic.width*scale)),max(1,round(pic.height*scale))),Image.Resampling.LANCZOS)
    over(im,pic,(round(x-pic.width/2 if anchor=='center' else x),round(y-pic.height/2)),alpha)
def mathline(im,s,x,y,px,color,alpha=1,scale=1,anchor='center'):
    if alpha>.002:place(im,mathart(s,px,color),x,y,alpha,scale,anchor)
def band(k):
    large=win(k,104,148,384,439)*.71+win(k,928,976,1132,1190)*.68
    top=win(k,360,423,1202,1250)*.78
    v=np.linspace(0,1,1080)
    t=np.clip((v-.12)/.28,0,1)
    a=1.-(1.-large)*(1.-top*(1.-t*t*(3.-2.*t)))
    im=Image.new('RGBA',size)
    if a.max()>.001:
        ch=Image.fromarray(np.uint8(255*a).reshape(1080,1)).resize(size)
        im.putalpha(ch)
    return im
@lru_cache(1)
def legend():
    im=Image.new('RGBA',(438,150))
    place(im,chinese('曲率绝对值',32,GOLD),219,20)
    place(im,chinese('门框、门面各除以本区初始峰值',21,CREAM),219,55)
    x0,x1=34,402
    d=ImageDraw.Draw(im);d.rectangle([x0-1,80,x1+1,96],outline=CREAM)
    for x in range(x0,x1):
        q=(x-x0)/(x1-x0-1);rgb=np.clip(1.5-np.abs(4*q-np.array([3.,2.,1.])),0,1)
        d.line((x,82,x,94),fill=tuple(np.rint(rgb*255).astype(int)))
    for v,s in [(0,'0'),(1,'1'),(10,'10'),(100,r'\geq 100')]:
        x=x0+(x1-x0)*math.log1p(30*v)/math.log(3001)
        d.line((round(x),96,round(x),103),fill=CREAM,width=2)
        place(im,mathart(s,25,CREAM),x,121)
    return im
def projection(p,k):
    eye,ax=film.camera(k);x,y,z=ax@(np.array(p)-eye);f=960/(.705-.045*e(k,610,800));return 960+f*x/z,540-f*y/z
def leader(im,p,k,s,dx,dy,color,alpha):
    if alpha<.001:return
    x,y=projection(p,k);ex,ey=x+dx,y+dy
    layer=Image.new('RGBA',size);d=ImageDraw.Draw(layer)
    d.line([(x,y),(ex,ey),(ex+(42 if dx>0 else -42),ey)],fill=color,width=3)
    d.ellipse([x-3,y-3,x+3,y+3],fill=color)
    place(layer,mathart(s,32,color),ex+(23 if dx>0 else -23),ey-23)
    over(im,layer,(0,0),alpha)
def hud(k):
    if k<56:return previous.hud(k)
    im=band(k)
    left=640-previous.spread(k)
    summary=e(k,365,432)*(1-e(k,570,618))
    y=165+round(57*summary)
    def row(s,alpha=1,col=WHITE):
        nonlocal y
        if alpha>.001:over(im,line_image(s,col),(left+13,y),alpha)
        y+=32
    for text in ['光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线']:row(text)
    y+=8;row('门对：R=2 m')
    h=k>=298 and k<650
    row(previous.display_h(k),1,ORANGE if h else WHITE);y+=8
    if k<108:
        keep=film.prior.material(k)
        ym=y
        for s in ['方块：连续介质（软）','密度 ρ：1000 kg/m³','剪切模量 μ：180 Pa','弛豫支路模量 μᵥ：100 Pa']:row(s,keep)
        y=ym+round(136*(1-e(k,60,107)))
    if k>=582:
        ym=y;row('方块：示踪质点',e(k,582,637));y=ym+round(40*e(k,582,637))
    rate1=.25*(1-e(k,56,149));rate2=film.omega*e(k,60,154)
    blend=e(k,58,80);end=e(k,141,167);y0=y
    if blend<1:
        row('B 门绕门面法向滚转',1-blend);row(f'ω ≈ {rate1:.3f} rad/s' if k>58 else 'ω ≈ 0.25 rad/s',1-blend,ORANGE if k>58 else WHITE)
    y=y0
    if blend:
        row('B 门绕距门心 3 m 的轴翻转',blend)
        hold=y
        if end<1:row('同时绕门面法向滚转',blend*(1-end))
        y=hold+round(32*(1-end))
        row((f'ω翻 ≈ {rate2:.3f} rad/s' if end<1 else 'ω ≈ 0.133 rad/s'),blend,ORANGE if k<183 else WHITE)
        if end<1:row(f'ω滚 ≈ {rate1:.3f} rad/s',blend*(1-end),ORANGE)
    if k<100:over(im,panels[1].crop((0,0,332,109)),(13,0),film.prior.material(k))
    # Center the derivation on a continuous dark field, then carry its result to the upper margin.
    phase1=win(k,147,166,263,302)
    place(im,chinese('翻转门面的切向压强',38,GOLD),960,331,win(k,101,136,375,414))
    mathline(im,r'\frac{8\pi G}{c^4}\,p_{\parallel}\;\simeq\; R_{\hat 0\hat s\hat 0\hat s}\;\simeq\;\frac{1}{c^2}\,\frac{\partial^2\Phi}{\partial s^2}',960,465,73,CREAM,phase1)
    place(im,chinese('低速薄层近似　Φ 为有效势，s 为门面法向距离',28,BLUE),960,590,phase1)
    phase2=win(k,254,291,366,409)
    mathline(im,r'u=\frac{s}{a},\qquad \frac{\partial^2\Phi}{\partial s^2}=\frac{1}{a^2}\,\frac{\partial^2\Phi}{\partial u^2}',960,439,65,CREAM,phase2)
    result=r'a=\frac{\pi h}{2}\quad\Longrightarrow\quad \max_s|p_{\parallel}|\,\propto\,h^{-2}\quad(x\ne 0)'
    move=e(k,366,432);tile=mathart(result,59,GOLD);scale=1-.30*move
    place(im,tile,(1-move)*960+move*(30+tile.width*.7/2),(1-move)*563+move*96,win(k,289,328,573,616),scale)
    vis=win(k,375,432,554,606)
    over(im,legend(),(1452,21),field(k)*(.52+.48*e(k,375,432)))
    leader(im,[-3-2-thickness(k)*.55,-.1,0],k,r'K_{s\beta}',-61,67,(255,205,122),vis)
    leader(im,[-2.34,.16,thickness(k)],k,r'R_{\hat0\hat s\hat0\hat s}',86,-60,BLUE,vis)
    mathline(im,r'\ell=2a=\pi h\;\longrightarrow\;0',960,78,52,CREAM,win(k,583,622,714,752))
    mathline(im,r'\Delta\tau(h)=\int_{-a}^{a}\frac{\mathrm{d}s}{|u^s|}\;\propto\;h',960,87,47,CREAM,win(k,707,747,813,833))
    mathline(im,r'\Delta\tau=0',960,91,66,GOLD,win(k,822,830,935,968))
    # Show the integral and then its product. Keep a readable result above the moving gate at the cut.
    endmove=e(k,1134,1194)
    place(im,chinese('沿门面法向的曲率积分',36,GOLD),960,326,win(k,935,968,1120,1155))
    mathline(im,r'I(h)=\int_{-a}^{a}\!\left|R_{\hat0\hat s\hat0\hat s}\right|\,\mathrm{d}s\;\propto\;h^{-1}',960,445,55,CREAM,win(k,940,978,1128,1168))
    tile=mathart(r'\lim_{h\to0^+}\,\Delta\tau(h)\,I(h)=C(x,v_{\mathrm{in}})',62,GOLD)
    place(im,tile,960,573*(1-endmove)+87*endmove,e(k,992,1029),1-.16*endmove)
    return im
