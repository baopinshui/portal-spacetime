from model import *
from plot import page,ft
from functools import lru_cache
from PIL import ImageFont,ImageDraw
sys.path.insert(0,str(tmp/'chapter-eight-curvature-clock'))
import compose_shot as old
from 分割线 import draw_divider
sys.path.insert(0,str(tmp/'chapter-eight-transfer'))
from replay import encoder,proof,stream
cv2.setNumThreads(3)
@lru_cache(2)
def params(accent):
    hud=Image.new('RGBA',(345,395))
    rows=[('光速：5 m/s',0),('相机四速：视作静态观者',32),('频移：开',64),('光路：零测地线',96),
        ('门对：R=2 m',136),('a=0.3 m  h≈0.191 m',168),('双门：静止',208),('方块：尘埃',248),('方块频移：无上限',280)]
    for txt,y in rows:
        col=(255,157,57) if accent and y in (64,280) else (255,255,255)
        hud.alpha_composite(old.prior.line_image(txt,col),(0,y))
    return hud
def paste(im,hud,xy,u=1.):
    if u<=0:return
    alpha=hud.getchannel('A')
    if u<1:alpha=alpha.point(lambda x:round(x*u))
    im.paste(hud,xy,alpha)
@lru_cache(600)
def reading(msec):
    label=f'{msec//100}.{msec%100:02} s'
    img=Image.new('RGBA',(290,100))
    draw=ImageDraw.Draw(img)
    draw.text((145,43),label,font=ft(38),anchor='mm',fill=(255,254,248),stroke_width=4,stroke_fill=(21,36,43))
    return img.resize((145,50),Image.Resampling.LANCZOS)
def frame(k,raw=None):
    dim=width(k)
    if raw is None:
        raw=np.fromfile(w/'camera'/f'{k}.rgb',np.uint8).reshape(1080,dim,3)
    im=Image.new('RGB',(1920,1080))
    im.paste(Image.fromarray(raw),(0,0))
    paste(im,params(k<30),(13,165))
    paste(im,old.hud.crop((0,0,420,140)),(0,0),smooth(k,119,155))
    if k>=232:
        # These are the two mouth clocks at the graph's t, not the delayed picture of the clock cube.
        u=smooth(k,232,264)
        for rate,y in [(B,156),(1.,786)]:
            seconds=max(0.,timing(k))*rate
            dial=old.dial().draw(seconds,156)
            xx=dim//2+343
            paste(im,dial,(xx-dial.width//2,y-dial.height//2),u)
            paste(im,reading(round(seconds*100)),(xx-72,y+84),u)
    if dim<1920:
        im.paste(page(k),(dim,0))
        draw_divider(im,dim,k-split)
    return im
def scout(samples,out):
    sheet=Image.new('RGB',(1536,288*((len(samples)+2)//3)))
    for j,k in enumerate(samples):
        im=frame(k)
        sheet.paste(im.resize((512,288),Image.Resampling.LANCZOS),(512*(j%3),288*(j//3)))
    sheet.save(w/out,quality=95,subsampling=0)
if __name__=='__main__':
    scout([0,146,228,250,282,330,356,367,380],'early.jpg')
