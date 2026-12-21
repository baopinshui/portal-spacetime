from list import clips,p
import math,json
from bisect import bisect_right
from functools import lru_cache
import numpy as np
w=p.parent
def load(path):return json.loads((w/path).read_text('utf-8-sig'))
def ease(k,a,b):
 u=min(1,max(0,(k-a)/(b-a)))
 return u**3*(10+u*(-15+6*u))
def cubic(k,a,b):
 u=min(1,max(0,(k-a)/(b-a)))
 return u*u*(3-2*u)
def number(x,n=3):
 if abs(x-round(x))<.5*10**-n:return str(round(x))
 return f'{x:.{n}f}'.rstrip('0').rstrip('.')
def speed(c):
 return number(c,3) if c<100 else number(c,0)
def dim(s,v):
 return s+('≈' if abs(round(v,3)-v)>1e-7 else '=')+number(v)+' m'
def grouped_lines(*groups):
 lines=[];dy=0
 for group in groups:
  if not group:continue
  if lines:dy+=8
  for key,label in group:
   lines.append((key,dy,label))
   dy+=32
 return tuple(lines)
shapes=[load('rim-limit/shape.json'),load('rim-si/shape.json')]
multiple=load('chapter-six-multiple/route.json')['frames']
speeds=load('chapter-six-light-speed/speeds.json')
orbit=load('chapter-seven-half-orbit/states.json')
lattice=load('chapter-seven-dust-right/lattice.json')
knots=[[0,0],[60,60],[169,119],[266,176],[352,235],[400,252],[530,344],[693,455],[1112,742]]
ss=[(z-y)/(b-a) for (a,y),(b,z) in zip(knots,knots[1:])]
ds=[ss[0]]+[2/(1/a+1/b) for a,b in zip(ss,ss[1:])]+[ss[-1]]
def source_time(k):
 i=max(0,min(len(ss)-1,bisect_right([a for a,b in knots],k)-1))
 x,y=knots[i];x1,y1=knots[i+1];dx=x1-x;t=(k-x)/dx;u=1-t
 return u*u*(1+2*t)*y+t*t*(3-2*t)*y1+dx*t*u*(u*ds[i]-t*ds[i+1])
S='视作静态观者';F='跟随实际位移'
null='零测地线';space='纯类空测地线'
active={*range(74,90),*range(92,108),*range(109,115),*range(119,137),138,139,*range(172,182),184,*range(186,194),*range(195,204),*range(208,220),*range(235,255),*range(259,266)}
def foreground_clearance(i,f):
 # Frame numbers refer to the edited sequence; the HUD moves in scene space
 # so the subsequent portrait rotation carries the adjusted position with it.
 if 92<=i<=97:
  return round(236*(ease(f,29686,29712)-ease(f,33086,33111)))
 if 109<=i<=111:
  return round(112*(ease(f,41243,41268)-ease(f,43179,43204)))
 if i in (112,113):
  return round(88*ease(f,43846,43868))
 if 126<=i<=128:
  return round(88*(ease(f,53669,53694)-ease(f,56192,56217)))
 return 0
# Every panel describes the native view before its merger with the graphic layers.
# (translation, source clip bounds, opacity, mask, in-panel lines)
def state(i,k):
 if i not in active:return []
 c=1.;a=.3;h=.12;r=2.;mode=S;freq=i>=92;ray=null;mat=None;motion=omega=None
 x=y=0;lo=0;hi=1920;opacity=255;mask=None;extra=None
 f=clips[i]['a']+k
 if i==74:
  weights=[0,.04,.24,.48,.30,.09,.05,.17,.50,.81,.91,.75,.43,.33,.52,.74,.91,.95,.89,.95,.98,1,1]
  opacity=round(255*weights[max(0,min(22,k-348))])
 if i==86:s=ease(k,0,205);a=.3*(1+s);h=.12*(1-s)
 if i==87:s=ease(k,0,204);a=.6*(1-s);h=.6*s
 if i in (88,89):
  n=source_time(k+(400 if i==89 else 0));b=n-252
  a=.36*ease(n,13,69);h=.6+1.68*ease(b,35,80)
  hi=round(960*(1-ease(n,0,49)+ease(b,165,230)));x=round((hi-960)/2)
 if i==92 and k<98:return []
 if i in (95,96):
  geom=shapes[i-95][k];r,a,h=[geom[s] for s in ('R','a','h')]
 if i==97:a=.3*ease(k,0,90);h=.12*ease(k,0,90)
 if i==98:
  hi=round(960*(1-ease(k,0,66)));x=round((hi-960)/2)
 if i==99:
  hi=round(960*(ease(k,0,88)+ease(k,104,188)));x=min(0,round((hi-960)/2))
 if i==102:mode=F
 if i==103:mode=S
 if i==105 and 0<k<214:return []
 if i==110 and 0<k<975:return []
 if i==113:mask=('spin',k)
 if i==114:opacity=round(255*min(1,k/24))
 if i==119 and k<489:return []
 if i==120:
  if k>0:
   mode=F;extra=(0,540,'cam',S)
  if k>=121:freq=False
 if i==121:
  freq=k>121
  top=round(540*(1-ease(k,0,90)))
  if top>0:
   extra=(0,top-540,'cam',F)
   y=top if top>0 else 0
 if i==126:
  edge=round(960*ease(k,698,784)*(1-ease(k,1358,1450)))
  mode=F if 619<k<1549 or k>=1688 else S
  if edge>0:
   extra=(edge,0,'cam',F);mode=S
 if i==127:mode=F
 if i==128:
  mode=F if k<134 or k>=865 else S
  if k>397:ray=space if k>=428 else '零测地线 → 纯类空测地线'
 if 129<=i<=139:
  ray=space;freq=False
  if i in (129,130,131):mode=F
  if i==129 and 24<=k<=414:mode=S
 if i==139:
  hi=round(960*(1-ease(k,0,48)));x=hi-960
 if 172<=i<=184:
  a=.27;h=2*a/math.pi
  j=f-72404
  if i==172 and k<19:return []
  if j<252:
   mode=F;ray=space if j<=160 else '纯类空测地线 → 零测地线';freq=j>160
  j=f-74965
  if i==181:x=-round(1920*ease(j,1719,1763));hi=1920+x
  if i==184:x=round(1920*(ease(j,2553,2597)-1));hi=1920+x
 if 186<=i<=254:
  h=2*a/math.pi
  if i==193:hi=round(1920*(1-ease(k,0,42)))
  if i==195 or i==208:
   edge=round(960*ease(k,0,71 if i==195 else 75));x=edge-960;hi=edge
  if 195<=i<=210:mode=F
  if i==201 and k<124:mode=S
  if i==203:x=-round(1920*ease(k,0,41));hi=1920+x
  if i==211:
   a-=.26*ease(k,35,170);h=2*a/math.pi
   if k<55:mode=F
  if i in (212,213):a=.04;h=2*a/math.pi
  if i in (214,215):a=multiple[f-85479]['a'];h=2*a/math.pi
  if 216<=i<=219:a=h=0
  if i==218:c=speeds[k]
  if i==219:c=299792458;x=-round(1920*ease(k,0,39));hi=1920+x
  if i==235:
   if k<=60:return []
   if k<282:mask=('question',k)
  if 237<=i<=239:mode=F
  if i==240:
   if k>356:return []
   edge=round(960*(1-ease(k,0,84)))
   if edge>0:
    x=edge-960;hi=edge;mode=F
    if k>=72:extra=(edge,0,'cam',S)
   else:mode=S
  if i==241:
   if k<38:return []
   a-=.278*(ease(k,107,165)-ease(k,220,290));h=2*a/math.pi
  if i==243 and k>=98 or 244<=i<=246:mode=F
  if i in (245,246):a=.3*(1-ease(f-97354,1140,1208));h=2*a/math.pi
  if i==247:a=.3*ease(k,1,62);h=2*a/math.pi
  if i==248 and 0<k<2738:return []
  if i==251:
   mode=F
   edge=round(960*(1-ease(k+1,0,70)))
   if edge>0:
    extra=(edge,0,'cam',F);mode=S;x=edge-960;hi=edge
  if i==252:
   if 171<k<540:return []
   mode=F
  if i in (240,251) and 0<edge<680:
   # Once the shared list has left with the outgoing view, inherit it on the
   # opening pane and let it travel to its full-screen position.
   x=edge;lo=edge;hi=1920;mode=F if i==251 or k<72 else S
   opacity=round(255*(1-ease(edge,430,680)));extra=None
  if i==253:
   if k>=1302:return []
   mode=F
  if i==254:return []
 if i>=259:
  if i==259:
   d=orbit[k];c=d['settings']['lightSpeed'];a=d['params']['a'];h=d['params']['h']
  else:h=2*a/math.pi;mat='尘埃'
  if i==260 and lattice[k]['dust'][1]==0:mat=None
  motion='门：静止';omega='ω = 0 rad/s'
  if i==261 and k>=1246:
   motion='门绕距门心 3 m 的轴翻转';omega='ω ≈ 0.133 rad/s'
  if i>=262:
   mode=F;motion='门绕距门心 3 m 的轴翻转';omega='ω ≈ 0.133 rad/s'
  if i==263 and k>=43:
   s=ease((k-43)*53/32,0,53);mode=F
   motion=('门绕距门心 3 m 的轴翻转，','同时绕门面法向滚转')
   omega=('ω翻 ≈ '+number(.4/3*(1-s))+' rad/s','ω滚 ≈ '+number(.25*s)+' rad/s')
  if i>=264:
   motion='门绕门面法向滚转';omega='ω = 0.25 rad/s'
  if i==265:return []
 if ray==space:freq=False
 basic=[('c','光速：'+speed(c)+' m/s'),('cam','相机四速：'+mode),('freq','频移：'+('开' if freq else '关')),('ray','光路：'+ray)]
 geometry=[('radius','门对：'+dim('R',r)),('throat',dim('a',a)+'  '+dim('h',h))]
 material=[('mat','方块：'+mat)] if mat else []
 movement=[]
 if isinstance(motion,tuple):
  movement=list(zip(('motion','roll','omega','omegaRoll'),(*motion,*omega)))
 elif motion:
  movement=[('motion',motion),('omega',omega)]
 lines=grouped_lines(basic,geometry,material,movement)
 panels=[]
 y+=foreground_clearance(i,f)
 if opacity and hi>lo and x+600>lo and x<hi:panels.append(('main',x,y,lo,hi,opacity,mask,lines))
 if extra:
  xx,yy,_,m=extra
  if yy+165>0:
   panels.append(('diff',xx,yy,max(0,xx),1920,255,None,(('cam',32,'相机四速：'+m),)))
 return panels


