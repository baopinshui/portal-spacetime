from refs import *
from lens import C,G,H,rate,color
from dial import Dial
sys.path.insert(0,str(root/'剪辑/场景模板/分屏'))
from 分割线 import draw_divider
from functools import lru_cache
from PIL import ImageFont, ImageDraw,ImageFilter
sys.path.insert(0,str(tmp/'chapter-seven-gravity-compare'))
import compose as prior
cv2.setNumThreads(4)
start,cut,end=129744,129768,130033
clock=133
slide=24
clockrate=6.
rows=[[start,cut,'第八节_等距描线接双门左推.mp4','',1],[cut,end,'第八节_门内曲率与双门走时.mp4','',0]]
white=(255,255,255)
clear=Image.open(work/'clear.png').convert('RGB')
shaded=Image.open(work/'shaded.png').convert('RGB')
right=Image.fromarray(fig.frame(fig.n-1))
def mix(a,b,t):
    t=min(max((t-a)/(b-a),0.),1.)
    return t*t*t*(10-15*t+6*t*t)
def centered(im,img,x,y):
    im.alpha_composite(img,(round(x-img.width*.5),round(y-img.height*.5)))
def mark():
    im=Image.new('RGBA',(960,1080))
    text=prior.group([('光速：5 m/s',0),('相机四速：视作静态观者',32),('频移：关',64),('光路：零测地线',96),
                      ('门对：R=2 m',136),('a=0.3 m  h≈0.191 m',168),('双门：静止',208)])
    im.alpha_composite(text,(13,165))
    label=prior.math_sprite(r'$g=2.45\,\mathrm{m/s^2}$',40)
    pen=ImageDraw.Draw(im)
    for col,shaft,edge in [((24,27,33,255),8,2),('white',4,0)]:
        pen.line((40,61,40,109),fill=col,width=shaft)
        pen.polygon([(40,119+edge),(31-edge,102-edge),(49+edge,102-edge)],fill=col)
    im.alpha_composite(label,(61,66))
    return im
def legend():
    im=Image.new('RGBA',(960,1080))
    d=ImageDraw.Draw(im)
    ft=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',31)
    d.text((476,420),'曲率绝对值',font=ft,anchor='mm',fill=(255,211,120),stroke_width=2,stroke_fill=(21,27,36))
    x0,x1=283,669
    d.rectangle((x0-2,464,x1+2,484),outline=(255,247,220),width=2)
    cols=color(np.linspace(0,1,x1-x0+1)[None,:])[0]
    for x,col in enumerate(cols):d.line((x0+x,466,x0+x,482),fill=tuple(col.tolist()))
    for v,s in enumerate(('0','0.09','0.18','0.27')):
        x=x0+round((x1-x0)*v/3)
        d.line((x,484,x,491),fill=(255,247,220),width=2)
        centered(im,prior.math_sprite('$'+s+'$',21),x,514)
    centered(im,prior.math_sprite(r'$\mathrm{m}^{-2}$',26),718,470)
    return im
hud=mark()
bar=legend()
def arrival(k):return mix(-slide,slide,k)
@lru_cache(maxsize=1)
def dial():return Dial()
def left(k):
    dark=mix(slide,slide+30,k)
    support=Image.blend(clear,shaded,dark)
    img=support.convert('RGBA')
    img.alpha_composite(prior.opacity(hud,1.-.36*dark))
    a=mix(slide+1,slide+26,k)
    if a>0:img.alpha_composite(prior.opacity(bar,a))
    reveal=mix(clock-1,clock+14,k)
    if reveal>0:
        seconds=(k-clock)*clockrate/60
        for factor,y in [(rate,150),(1.,813)]:
            d=dial().draw(seconds*factor,round(186*(.88+.12*reveal)))
            centered(img,prior.opacity(d,reveal),809,y)
    return img.convert('RGB')
def frame(k):
    r=arrival(k)
    edge=round(960*r)
    offset=round(336*r)
    if edge==0:return right.copy()
    img=Image.new('RGB',(1920,1080))
    img.paste(right,(offset,0))
    img.paste(left(k),(edge-960,0))
    draw_divider(img,edge,k+slide)
    return img
def scout():
    imgs=[]
    for k in [-24,-10,0,12,24,41,90,148,254]:
        im=frame(k)
        d=ImageDraw.Draw(im)
        ft=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',41)
        d.text((960,1010),('重力下静止的两门会具有不同的固有加速度，' if k<0 else '此时门内会产生曲率，其走时也会产生差异。'),font=ft,fill='white',anchor='mm',stroke_width=3,stroke_fill='black')
        if k==254:im.crop((0,0,960,1080)).save('detail.jpg',quality=97,subsampling=0)
        imgs.append(np.asarray(im.resize((576,324),Image.Resampling.LANCZOS)))
    Image.fromarray(np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,9,3)])).save('scout.jpg',quality=95,subsampling=0)
if __name__=='__main__':scout()
