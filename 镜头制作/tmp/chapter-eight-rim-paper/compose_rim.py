from pathlib import Path
import sys,os,json,re,math,shutil,io
import subprocess as sp
from functools import lru_cache
w=Path(__file__).resolve().parent
prior=w.parent/'chapter-eight-hold-distance'
sys.path.insert(0,str(prior))
import finish as prev
from finish import e,Image,paste,ff,media,encoder,proof,np,cv2,draw_divider
from PIL import ImageDraw,ImageFilter
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
from matplotlib import rcParams
rcParams['mathtext.fontset']='stix'
rcParams['font.family']='STIXGeneral'
start=135076
rows=[[start,135238,'第八节_桌面右推与嵌入门框.mp4','',1],[135238,135477,'第八节_贴面跟拍方块入门框.mp4','',0],[135477,135820,'第八节_门框潮汐力与分布.mp4','',0]]
ink=(24,46,59)
stops=np.array([[29,54,139],[14,139,212],[30,200,190],[248,224,87],[255,136,48],[227,31,36]])
a=.3;h=2*a/math.pi
coeff=9/(h*(a-h))
assert abs(coeff-432.27347)<1.e-5
@lru_cache(None)
def tex(s,size,color=ink):
    out=io.BytesIO()
    math_to_image('$'+s+'$',out,prop=FontProperties(size=size,family='STIXGeneral'),dpi=216,format='png',color='black')
    out.seek(0)
    mask=Image.open(out).convert('L').point(lambda a:255-a)
    box=mask.getbbox();mask=mask.crop(box)
    im=Image.new('RGBA',mask.size,color+(255,));im.putalpha(mask)
    return im.resize(tuple(round(n/3) for n in im.size),Image.Resampling.LANCZOS)
def stamp(im,s,x,y,size,alpha=1,col=ink):
    if alpha<=0:return
    t=tex(s,size,col)
    paste(im,t,(x-t.width//2,y-t.height//2),alpha)
@lru_cache(1)
def bar():
    arr=np.stack([np.interp(np.linspace(0,5,449),np.arange(6),channel) for channel in stops.T],axis=1)
    im=Image.new('RGBA',(574,156))
    im.paste(Image.fromarray(np.repeat(np.uint8(arr+.5)[None,:,:],26,axis=0)),(62,59))
    draw=ImageDraw.Draw(im)
    draw.rectangle((61,58,511,85),outline=ink,width=2)
    stamp(im,r'\left|F_{\perp}\right|/m\quad(\mathrm{N/kg})',287,22,36)
    for x,value in zip((62,174,286,398,510),np.linspace(0,coeff*.054,5)):
        draw.line((x,85,x,94),fill=ink,width=2)
        stamp(im,'0' if not value else f'{value:.2f}',x,119,32)
    return im
@lru_cache(3)
def desk(k):
    folder='delivery' if k<508 else 'field'
    return Image.open(w/folder/f'{k}.jpg').convert('RGB')
def frame(k):
    im=desk(min(575,k)).copy()
    if k<62:
        # Move the original full scene, including its parameter overlay, out to the left.
        x=round(1920*e(k,0,62))
        base=prev.frame(k+start-prev.start)
        base.paste(base.crop((x,0,1920,1080)),(0,0))
        base.paste(im,(1920-x,0))
        draw_divider(base,1920-x,k,exit_frame=62)
        return base
    if k>=438:
        x=1452
        stamp(im,r'\frac{F_{\perp}}{m}\simeq\frac{v^2\,\xi}{h(a-h)}\;\;(s=0)',x,297,62,e(k,438,477))
        stamp(im,r'v=3\,\mathrm{m/s},\quad \xi=\pm1\,\mathrm{cm}',x,440,45,e(k,477,507))
        stamp(im,r'F_{\perp}/m\simeq\pm4.32\,\mathrm{N/kg}',x,530,50,e(k,507,541),(1,74,110))
        paste(im,bar(),(x-287,618),e(k,507,545))
    return im
def check():
    keys=[19,50,92,160,220,275,330,365,401,485,545,690]
    out=Image.new('RGB',(1440,1080))
    for j,k in enumerate(keys):
        im=frame(k)
        out.paste(im.resize((480,270)),(480*(j%3),270*(j//3)))
    out.save(w/'art.jpg',quality=97,subsampling=0)
    frame(610).save(w/'end.jpg',quality=96,subsampling=0)
def encode():
    for lo,hi,name,_,v in rows:
        dst=w/name
        if not dst.exists():
            with encoder(dst,hi-lo,crf=13) as pipe:
                for k in range(lo-start,hi-start):
                    pipe.write(frame(k).tobytes())
        proof(dst,hi-lo,(1920,1080))
    j=w/'join.txt';j.write_text(''.join("file '"+r[2]+"'\n" for r in rows),'utf8')
    out=w/'纸面跟拍与门框潮汐力.mp4'
    if not out.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',out],check=True)
    proof(out,744,(1920,1080))
if __name__=='__main__':
    if 'encode' in sys.argv:encode()
    else:check()
