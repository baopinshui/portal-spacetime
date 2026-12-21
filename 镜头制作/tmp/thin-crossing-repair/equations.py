from functools import lru_cache
import subprocess
import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
w=Path(__file__).resolve().parent
root=w.parents[1]
start,end=97354,99299
overlay='第六节_同步翻转与法向加速推导_上移.mov'

prior=(w.parent/'chapter-six-normal-roll/media.py').read_text('utf8')
helper=prior[prior.index('size=(1920,1080)'):prior.index('original=[')]
exec(helper)
height=260
grad=Image.new('RGBA',(1920,height))
yp=np.arange(height)
y=np.clip((yp-154)/(height-154),0,1)
strength=244-5*np.minimum(yp/154,1)
grad.putalpha(Image.fromarray(np.broadcast_to(np.rint(strength*(1-y*y*(3-2*y))).astype(np.uint8)[:,None],(height,1920)).copy()))

def head(txt):
    im=caption(txt)
    return im.resize(tuple(round(i*.86) for i in im.size),Image.Resampling.LANCZOS)

titles=[
    head('共同展开标架'),
    head('换回惯性坐标'),
    head('实验室系'),
    head('薄门极限'),
    head('沿共同法向计算快度'),
    head('A 门静止，B 门沿出射光的方向加速或减速')
]
def eq(s,pt=58):return symbol(s,pt)
form=[
 eq(r'\boldsymbol{\Omega}_A(\tau)=\boldsymbol{\Omega}_B(\tau)=\boldsymbol{\Omega}(\tau),\qquad\boldsymbol{\alpha}_A=\boldsymbol{\alpha}_B=\boldsymbol{0}'),
 eq(r'w_A+w_B=1\quad\Longrightarrow\quad w_A\boldsymbol{\Omega}_A+w_B\boldsymbol{\Omega}_B=\boldsymbol{\Omega}(\tau)'),
 eq(r'\mathrm{d}s^2=-\mathrm{d}\tau^2+\left|\mathrm{d}\boldsymbol{\rho}+(\boldsymbol{\Omega}\times\boldsymbol{\rho})\,\mathrm{d}\tau\right|^2'),
 eq(r'\boldsymbol{X}=Q(\tau)\boldsymbol{\rho},\qquad\dot Q\boldsymbol{\rho}=Q(\boldsymbol{\Omega}\times\boldsymbol{\rho})',55),
 eq(r'\mathrm{d}s^2=-\mathrm{d}\tau^2+|\mathrm{d}\boldsymbol{X}|^2\quad\Longrightarrow\quad R^{\mu}{}_{\nu\alpha\beta}=0'),
 eq(r'k^0_{\mathrm{out}}=k^0_{\mathrm{in}},\qquad\boldsymbol{k}_{\mathrm{out}}=\mathsf{R}\,\boldsymbol{k}_{\mathrm{in}},\quad\mathsf{R}^{T}\mathsf{R}=I'),
 eq(r'\nu_{\mathrm{out}}=\nu_{\mathrm{in}},\qquad\Delta\theta_{\mathrm{out}}=\Delta\theta_{\mathrm{in}}'),
 eq(r'\mathcal{E}=(1+\boldsymbol{\alpha}\cdot\boldsymbol{\rho})E-(\boldsymbol{\Omega}\times\boldsymbol{\rho})\cdot\boldsymbol{p}'),
 eq(r'\boldsymbol{\Omega}=\boldsymbol{0},\quad\boldsymbol{\alpha}\parallel\hat{\boldsymbol{n}},\quad\boldsymbol{\rho}\perp\hat{\boldsymbol{n}}\quad\Longrightarrow\quad\mathcal{E}=E'),
 eq(r'E^{\prime}_{B}=E^{\prime}_{A},\qquad |p^{\prime}_{n,B}|=|p^{\prime}_{n,A}|'),
 eq(r'\eta_{\mathrm{out}}=\eta_{\mathrm{in}}-\eta_A+\eta_B,\qquad\eta=\operatorname{artanh}(v/c)'),
 eq(r'\nu^{\prime}_{B}=\nu^{\prime}_{A}=\nu_{\mathrm{in}},\qquad \nu_{\mathrm{out}}=\gamma_B(1+\beta_B)\,\nu^{\prime}_B',55),
 eq(r'\frac{\nu_{\mathrm{out}}}{\nu_{\mathrm{in}}}=\sqrt{\frac{1+\beta_B}{1-\beta_B}},\qquad\beta_B=v_B/c',58)
]
# Each row changes at its spoken cue. A row shared by two successive steps stays solid.
keys=[
 (65,(titles[0],form[0],None)),(188,(titles[0],form[0],form[1])),
 (358,(titles[1],form[2],None)),(474,(titles[1],form[2],form[3])),
 (627,(titles[1],form[2],form[4])),(920,(titles[2],form[5],form[6])),
 (1138,(titles[3],form[7],None)),(1220,(titles[3],form[7],form[8])),
 (1365,(titles[4],form[9],None)),(1450,(titles[4],form[9],form[10])),
 (1720,(titles[5],form[11],None)),(1786,(titles[5],form[11],form[12]))]

def ease(k,first,last):
    u=min(1,max(0,(k-first)/(last-first)))
    return u**3*(10+u*(-15+6*u))
def paint_row(canvas,sprite,y,f,left=False):
    if sprite is None or f==0:return
    assert sprite.width<1770 and sprite.height<=112,sprite.size
    if f<1:
        sprite=sprite.copy();sprite.putalpha(sprite.getchannel('A').point(lambda x:round(f*x)))
    canvas.alpha_composite(sprite,((56 if left else round(960-sprite.width/2)),round(y-sprite.height/2)))

def state(k):
    i=max((j for j,(a,_) in enumerate(keys) if a<=k),default=-1)
    if i<0:return i,0,0
    a=keys[i][0]
    return i,ease(k,a,a+24),ease(k,65,89)*(1-ease(k,1924,1944))
@lru_cache(4)
def frame(i,progress,opacity):
    if not opacity:return Image.new('RGBA',grad.size)
    im=grad.copy();current=keys[i][1]
    last=keys[i-1][1] if i>0 else current
    for p,n,y in zip(last,current,(35,83,168)):
        left=y==35
        if p is n:paint_row(im,n,y,1,left)
        else:paint_row(im,p,y,1-progress,left);paint_row(im,n,y,progress,left)
    if opacity<1:im.putalpha(im.getchannel('A').point(lambda a:round(a*opacity)))
    return im

if __name__=='__main__':
    out=w/overlay
    dest=root/'剪辑/视频'/overlay
    assert not dest.exists()
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'1920x{height}',
         '-r','60','-i','pipe:0','-an','-vf','pad=1920:1080:0:0:color=black@0,format=argb','-c:v','qtrle','-g','120',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        prev=None
        for k in range(end-start):
            key=state(k)
            if key!=prev:
                data=frame(*key).tobytes()
                prev=key
            proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('推导编码失败')
    cap=cv2.VideoCapture(str(out))
    assert [cap.get(i) for i in (7,3,4,5)]==[end-start,1920,1080,60]
    cap.release();out.replace(dest)
