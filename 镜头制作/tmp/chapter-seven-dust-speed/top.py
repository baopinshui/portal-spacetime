import subprocess,json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2,imageio_ffmpeg
from build import w,start,end,bg,overlay
from functools import lru_cache
src=(w.parent/'chapter-six-normal-roll/media.py').read_text('utf8')
exec(src[src.index('size=(1920,1080)'):src.index('def caption(')])
from pathlib import Path
# Cards are cropped to the same transparent top band as the chapter-six derivations.
height=252;n=end-start
def fx(s,pt=55):
    pic=symbol(s,pt)
    assert pic.width<1810 and pic.height<114,(s,pic.size)
    return pic
initial=fx(r'E=\gamma_A mc^2,\qquad p_x=p_y=0,\qquad p_s=-\gamma_A m v_A')
cancel=fx(r'p_s+v_A E/c^2=0')
coupling=fx(r'\alpha_x(s)=v_A\Omega_y(s),\qquad p_x=p_y=0',51)
H=fx(r'\mathcal{E}=-p_\tau=E+x\,\Omega_y(s)\!\left(p_s+v_A E/c^2\right)=E',54)
grad=fx(r'\dot{\boldsymbol{p}}=-\nabla_{\boldsymbol{q}}\mathcal{E}=\boldsymbol{0}')
pout=fx(r'E_B=\gamma_A mc^2,\qquad \boldsymbol{p}_{\parallel,B}=\boldsymbol{0},\qquad |p_{n,B}|=\gamma_A m v_A',52)
vout=fx(r'v_{\rm out}=\frac{c^2\,|p_{n,B}|}{E_B}=v_A',56)
scale=fx(r'v_A=\omega R_A,\qquad R_A=3\,\mathrm{m},\qquad v_A=0.40\,c',53)
speed=fx(r'\boldsymbol{v}_{\mathrm{out},i}=v_A\,\hat{\boldsymbol{n}}_B=0.40\,c\,\hat{\boldsymbol{n}}_B',59)
equal=fx(r'\boldsymbol{v}_{\mathrm{out},i}-\boldsymbol{v}_{\mathrm{out},j}=\boldsymbol{0}',53)
keys=[(0,(initial,None)),(65,(initial,cancel)),(171,(coupling,H)),(272,(H,grad)),(391,(pout,None)),(458,(pout,vout)),(762,(scale,vout)),(1066,(speed,equal))]
if n<=464:
 keys=[(0,(initial,cancel)),(118,(H,grad)),(275,(pout,vout))]
keys=[x for x in keys if x[0]<n]
y=np.arange(height);u=np.clip((y-140)/(height-140),0,1);alpha=(239-8*np.minimum(y/140.,1))*(1-u*u*(3-2*u))
gradback=Image.new('RGBA',(1920,height));gradback.putalpha(Image.fromarray(np.broadcast_to(np.rint(alpha).astype(np.uint8)[:,None],(height,1920)).copy()))
def paint(im,sp,y,k):
 if sp is None or k<=0:return
 if k<1:
    sp=sp.copy();sp.putalpha(sp.getchannel('A').point(lambda x:round(k*x)))
 im.alpha_composite(sp,((1920-sp.width)//2,round(y-sp.height/2)))
def smooth(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
def state(k):
 i=max(j for j,(a,v) in enumerate(keys) if a<=k)
 return i,smooth((k-keys[i][0])/17),smooth(k/18)*(1-smooth((k-(n-16))/15))
@lru_cache(3)
def layer(i,t,f):
 im=gradback.copy()
 for a,b,y in zip(keys[i-1 if i else 0][1],keys[i][1],(67,158)):
  if a is b:paint(im,b,y,1)
  else:paint(im,a,y,1-t);paint(im,b,y,t)
 if f<1:im.putalpha(im.getchannel('A').point(lambda x:round(x*f)))
 return im
def composite(k,path):
 im=Image.open(path).convert('RGBA').resize(size);im.alpha_composite(layer(*state(k)));return im.convert('RGB')
if __name__=='__main__':
 if sys.argv[1]=='proof':
    canvas=Image.new('RGB',(1200,((len(keys)+1)//2)*338))
    for j,(k,_) in enumerate(keys):
      k+=24;f=min((w/'scout').glob('f*.png'),key=lambda q:abs(int(q.stem[1:])-k));canvas.paste(composite(k,f).resize((600,338),Image.Resampling.LANCZOS),(600*(j%2),338*(j//2)))
    canvas.save(w/'排版.jpg')
 else:
    video=w.parents[1]/'剪辑/视频';assert not (video/overlay).exists()
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',f'1920x{height}','-r','60','-i','pipe:0','-an','-vf','pad=1920:1080:0:0:color=black@0,format=argb','-c:v','qtrle','-g','120',str(w/overlay)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
      old=None
      for k in range(n):
       key=state(k)
       if key!=old:data=layer(*key).tobytes();old=key
       proc.stdin.write(data)
      proc.stdin.close();assert proc.wait()==0
    cap=cv2.VideoCapture(str(w/overlay));assert cap.get(7)==n and cap.get(5)==60;cap.release();(w/overlay).replace(video/overlay)
