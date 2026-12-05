from pathlib import Path
import math,sys,subprocess
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
D=Path(__file__).parent
S=(1920,1080); V=Path('剪辑/视频'); base=Path('tmp/desk-gates-approach/slow-frames')
T=751; FIRST=47089
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
def smooth(x): 
 u=np.clip(x,0,1);return float(u*u*(3-2*u))
def on(f,a,b,r=6):return smooth((f-a)/r)*(1-smooth((f-b)/r))
def unit(v):return np.array(v)/np.linalg.norm(v)
NA=unit([-.17,-.985,0]);NB=unit([.22,-.976,0]);Z=np.array([0.,0.,1.])
UA=np.array([-NA[1],NA[0],0]);UB=np.array([-NB[1],NB[0],0])
cube=np.array([-4.5,-.32,.70]);B=np.array([-1.35,.85,1.278])
ang=math.radians(21);start=np.array([-4.5*math.cos(ang)+12.3*math.sin(ang),-4.5*math.sin(ang)-12.3*math.cos(ang),8.8])
def geom(f):
 k=max(0,f-5);u=min(1,k/189);u=u**3*(10-15*u+6*u*u);w=4*u*(1-u)
 eye=(1-u)*start+u*np.array([-3.70,-9.5,3.05])+w*np.array([.24,-.22,.16])
 aim=(1-u)*np.array([-.18,.38,2.54])+u*np.array([-3.27,-.9,1.25])+w*np.array([0,0,.06])
 forward=unit(aim-eye);right=unit(np.cross(forward,Z));up=np.cross(right,forward)
 def proj(p):
  d=p-eye;return np.array([960,540])+540/math.tan(math.radians(16))/(forward@d)*np.array([right@d,-up@d])
 x=min(k/36,1);j=382+.028*k+.972*36*(x-x**3+.5*x**4)
 A=np.array([-4.5,-.32,1.278])+NA*(-2.03+.0165*(j-123))
 def portal(p):
  q=p-A;return B+q[2]*Z-(q@UA)*UB-(q@NA)*NB
 corners=[cube+.46*(h*UA+k*NA+l*Z) for h in [-1,1] for k in [-1,1] for l in [-1,1]]
 def hull(points):
  pts=sorted(map(tuple,points))
  def chain(ps):
   acc=[]
   for p in ps:
    while len(acc)>=2:
     a,b=acc[-2:];cross=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
     if cross>0:break
     acc.pop()
    acc.append(p)
   return acc
  return chain(pts)[:-1]+chain(reversed(pts))[:-1]
 res=[]
 for side in range(2):
  pts=hull([proj(portal(p) if side else p) for p in corners]);lo=np.floor(np.min(pts,axis=0)).astype(int)-6;hi=np.ceil(np.max(pts,axis=0)).astype(int)+7
  def local(poly):return [tuple(np.array(p)-lo) for p in poly]
  mask=Image.new('L',tuple(hi-lo));ImageDraw.Draw(mask).polygon(local(pts),fill=255)
  if not side:
   aperture=Image.new('L',mask.size)
   ImageDraw.Draw(aperture).polygon(local([proj(A+1.174*(math.cos(a)*UA+math.sin(a)*Z)) for a in np.linspace(0,math.tau,100)]),fill=255)
   mask=ImageChops.multiply(mask,aperture)
  ys,xs=np.nonzero(np.asarray(mask))
  y=int(np.quantile(ys,.48));row=xs[ys==y]
  pin=lo+np.array([int(np.quantile(row,.22 if not side else .62)),y])
  res.append((pin,mask,tuple(lo)))
 return res
parser=MathTextParser('agg')
expr=[[r'p=0',r'E_{\mathrm{k}}=0',r't=t_0'],[r'p=\gamma m v',r'E_{\mathrm{k}}=(\gamma-1)mc^2',r't=t_0+\Delta t']]
def ink(form):
 a=parser.parse('$'+form+'$',dpi=144,prop=FontProperties(size=43,math_fontfamily='stix'))
 im=Image.fromarray(np.asarray(a.image)).convert('L')
 return im.resize((int(im.width/2),int(im.height/2)),Image.Resampling.LANCZOS), round((im.height-a.depth)/2)
glyphs=[[ink(s) for s in row] for row in expr]
def color(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
@lru_cache(256)
def sprite(side,row,level):
 mask,asc=glyphs[side][row];pad=6
 m=Image.new('L',(mask.width+2*pad,mask.height+2*pad));m.paste(mask,(pad,pad))
 edge=m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(.55))
 s=Image.new('RGBA',m.size,(15,24,29,0));s.putalpha(edge)
 fg=Image.new('RGBA',m.size,color((245,247,245),(255,213,99) if side==0 else (112,237,255),level/24)+(0,));fg.putalpha(m)
 s.alpha_composite(fg);return s
def scaled_alpha(im,t):
 out=im.copy();out.putalpha(im.getchannel('A').point([round(x*t) for x in range(256)]));return out
title=Image.new('RGBA',S)
td=ImageDraw.Draw(title)
for label,font,size,y,col in [('洛伦兹和乐','STZHONGS.TTF',121,466,(255,251,242)),('Lorentz holonomy','georgiai.ttf',65,589,(243,217,163))]:
 ft=ImageFont.truetype('C:/Windows/Fonts/'+font,size)
 td.text((960,y),label,font=ft,anchor='mm',fill=col,stroke_width=1,stroke_fill=(33,38,40))
def frame(f):
 layer=Image.new('RGBA',S)
 card=on(f,619,733,17)
 labels=smooth((f-1)/12)*(1-smooth((f-610)/15))
 if labels>.0001:
  for side,(pin,mask,origin) in enumerate(geom(f)):
   hue=(255,213,99) if not side else (112,237,255)
   path=on(f,381,427,8) if not side else on(f,429,480,8)
   px,py=map(int,pin)
   # Let the annotation track the corresponding face; leave the centre and subtitle band free.
   x=int(np.clip(px+(-240 if not side else 86),50,1920-60-max(m.width for m,_ in glyphs[side])))
   y=int(np.clip(py-(178 if not side else 225),98,745))
   line_start=(x+(66 if not side else 18),y+124)
   bend=(px+(-86 if not side else 28),py-(6 if not side else 49))
   dr=ImageDraw.Draw(layer)
   if path>.01:
    outline=ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(7)),mask.filter(ImageFilter.MinFilter(3)))
    patch=Image.new('RGBA',mask.size,hue+(0,));patch.putalpha(outline.point(lambda a:round(a*path*.9)));layer.alpha_composite(patch,origin)
   pts=[line_start,bend,(px,py)]
   dr.line(pts,fill=(20,30,36,220),width=8,joint='curve');dr.line(pts,fill=color((233,239,238),hue,path)+(255,),width=4,joint='curve')
   dr.ellipse((px-5,py-5,px+5,py+5),fill=hue if path>.4 else 'white',outline=(31,42,46),width=2)
   for row,events in enumerate([[(52,81),(512,537)],[(90,126),(538,573)],[(25,52),(484,511)]]):
    level=max(path,*[on(f,a,b,5) for a,b in events]);txt=sprite(side,row,round(24*level))
    baseline=y+28+row*43
    if level>.01:
     dr.rounded_rectangle((x-9,baseline-34,x+glyphs[side][row][0].width+9,baseline+9),radius=6,fill=(17,29,37,int(197*level)))
    layer.alpha_composite(txt,(x-6,baseline-glyphs[side][row][1]-6))
    if level>.01:
     dr.rounded_rectangle((x-15,baseline-26,x-10,baseline+2),radius=2,fill=hue+(int(255*level),))
  if labels<1:layer=scaled_alpha(layer,labels)
 if card>.0001:
  with Image.open(base/f'f{f-5:04}.jpg') as im:
   blurred=im.convert('RGB').filter(ImageFilter.GaussianBlur(19))
  bg=Image.blend(blurred,Image.new('RGB',S,(13,20,26)),.55).convert('RGBA')
  bg.alpha_composite(title);layer.alpha_composite(scaled_alpha(bg,card))
 return layer
def preview(frames):
 out=Image.new('RGB',(960,270*((len(frames)+1)//2)))
 for n,f in enumerate(frames):
  with Image.open(base/f'f{f-5:04}.jpg') as bg:
   im=bg.convert('RGBA');im.alpha_composite(frame(f));im.thumbnail((480,270),Image.Resampling.LANCZOS);out.paste(im,(480*(n%2),270*(n//2)))
 out.save(D/'样片.jpg',quality=95)
if '--check' in sys.argv:preview([34,68,102,320,414,465,550,672]);sys.exit()
dest=V/'第四节_双门物理量标记与洛伦兹和乐.mov'
cmd=[ff,'-v','error','-n','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','-','-an','-c:v','qtrle','-pix_fmt','argb','-movflags','+faststart',str(dest)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
 for f in range(T):proc.stdin.write(frame(f).tobytes())
 proc.stdin.close()
 if proc.wait():raise RuntimeError('标注层编码失败')

