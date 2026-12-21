from pathlib import Path
import numpy as np, cv2, math, sys, io
from functools import lru_cache
from PIL import Image
from matplotlib import mathtext,rcParams
from numba import njit
from elastic import dust
from scipy.interpolate import PchipInterpolator
rcParams.update({'mathtext.fontset':'cm','font.family':'serif'})
cv2.setNumThreads(2)
w=Path(__file__).resolve().parent
root=w.parents[1]
media=root/'剪辑/视频'
desk=np.array(Image.open(w.parent/'chapter-eight-comoving-desk/desk/222.png').convert('RGB'))
ink=(29,44,50);muted=(83,107,110);teal=(0,112,146);blue=(0,135,191);gold=(209,129,4);red=(184,51,30)
paper=(248,244,228)
def ease(k,a,b):
 x=max(0,min(1,(k-a)/(b-a)))
 return x**3*(10+x*(-15+6*x))
def blend(x,y,u):return x+(y-x)*u
def tint(a,b,t):return tuple(round(blend(x,y,t)) for x,y in zip(a,b))
def pt(p):return (round(16*p[0]),round(16*p[1]))
def path(im,pts,col,n=3,closed=False):
 cv2.polylines(im,[np.int32(np.round(np.asarray(pts)*16))],closed,col,n,cv2.LINE_AA,4)
def line(im,p,q,col,n=3):
 cv2.line(im,pt(p),pt(q),col,n,cv2.LINE_AA,4)
def circle(im,p,r,col):
 cv2.circle(im,pt(p),round(16*r),col,-1,cv2.LINE_AA,4)
def arrow(im,p,q,col,n=3,tip=13):
 p,q=np.array(p),np.array(q)
 r=np.linalg.norm(q-p)
 if r<1:return
 v=(q-p)/r
 v*=min(tip,r*.35)
 h=np.array([-v[1],v[0]])*.46
 line(im,p,q,col,n)
 path(im,[q-v+h,q,q-v-h],col,n)
@lru_cache(240)
def glyph(tex,size):
 stream=io.BytesIO()
 mathtext.math_to_image('$'+tex+'$',stream,dpi=216,format='png',prop=__import__('matplotlib.font_manager',fromlist=['FontProperties']).FontProperties(size=size))
 m=np.array(Image.open(stream).convert('L'))
 m=255-m
 return m
def label(im,t,x,y,size=46,c=ink,opacity=1,scale=1,anchor=0):
 if opacity<=0 or scale<=0:return
 mask=glyph(t,size)
 mask=cv2.resize(mask,None,fx=scale/3,fy=scale/3,interpolation=cv2.INTER_AREA)
 h,b=mask.shape
 i=round(x-b*(1-anchor)/2);j=round(y-h/2)
 area=im[j:j+h,i:i+b]
 assert area.shape[:2]==mask.shape,(t,i,j,b,h)
 f=mask[:,:,None].astype('f')*(opacity/255.)
 area[:]=np.uint8(area*(1-f)+f*c+.5)
def fade(im,pre,u):
 if u<1:cv2.addWeighted(im,u,pre,1-u,0,dst=im)
def gate(im,x,y,span,c):
 if span<1:return
 line(im,(x-span,y),(x+span,y),c,7)
def portals(im,x,top,bot,half):
 gate(im,x,top,half,blue);gate(im,x,bot,half,gold)
# Dust coordinates in the unwrapped normal direction.
rand=np.random.default_rng(19)
cloud=np.stack(np.meshgrid(*[np.linspace(-.448,.448,11)]*2),-1).reshape(-1,2)+rand.uniform(-.014,.014,(121,2))
mid=516;S=200;top=406;bot=626
def footprint(im,pts,col,alpha=.09,width=4):
 pts=np.array(pts)
 if len(pts)<3:return
 a,b=np.floor(pts.min(0)-6).astype(int)
 c,d=np.ceil(pts.max(0)+6).astype(int)
 roi=im[b:d,a:c]
 overlay=roi.copy()
 cv2.fillPoly(overlay,[np.int32(np.rint(16*(pts-[a,b])))],col,cv2.LINE_AA,4)
 cv2.addWeighted(overlay,alpha,roi,1-alpha,0,dst=roi)
 path(im,pts,col,width,True)
def channel(im,x,span,opacity=1.):
 if span<1 or opacity<=0:return
 left,right=round(x-span),round(x+span)
 region=im[top:bot,left:right]
 cv2.addWeighted(region,1-.075*opacity,np.full_like(region,blue),.075*opacity,0,dst=region)
def dustblock(im,t,x):
 u=t+np.linspace(-.5,.5,121)
 r,y=dust(u)
 pts=np.stack([np.r_[x-S*.5*r,x+S*.5*r[::-1]],mid-S*np.r_[y,y[::-1]]],1)
 footprint(im,pts,teal,.065,3)
 W,Y=dust(cloud[:,1]+t)
 for xx,yy in zip(cloud[:,0]*W,Y):
    circle(im,(x+xx*S,mid-yy*S),3.5,teal)
def zoom(im,k,x):
 # Velocity arrows track streamlines through both faces of the slab.
 pre=im.copy()
 X,Y=1368,313
 A=245
 y0=Y+A*.55;y1=Y-A*.55
 u=np.linspace(-.55,.55,100)
 f,h=dust(u)
 p=np.stack([np.r_[X-A*f/2,X+A*f[::-1]/2],Y-A*np.r_[h,h[::-1]]],1)
 footprint(im,p,blue,.075,2)
 q=(x+66,mid)
 line(im,(X-146,y0-22),q,muted,2)
 circle(im,q,4,muted)
 for i in [-.39,-.195,0,.195,.39]:
    for j,end in [(-.49,-.21),(-.155,.17),(.23,.50),(.57,.79)]:
        u=np.linspace(j,end,26)
        f,h=dust(u)
        pts=np.stack([X+i*A*f,Y-A*h],1)
        path(im,pts,teal,3)
        arrow(im,pts[-14],pts[-1],teal,3,10)
 gate(im,X,y0,149,gold);gate(im,X,y1,149,blue)
 label(im,r'\vec v',X+160,265,43,teal)
 fade(im,pre,ease(k,244,281)*(1-ease(k,435,493)))
def measure(im,x,y,width,s,alpha):
 if alpha<=0:return
 pre=im.copy();a=x-width/2;b=x+width/2
 line(im,(a,y),(b,y),muted,2)
 for i in [a,b]:line(im,(i,y-7),(i,y+7),muted,2)
 label(im,s,x,y-34,38,ink)
 fade(im,pre,alpha)
def intro(im,k):
 c=ease(k,625,778)
 x=blend(881,1210,c)
 L=blend(293,228,c)*ease(k,7,88)
 channel(im,x,L,1-c)
 if 88<k<625:
    f=ease(k,88,127)*(1-ease(k,571,625))
    pre=im.copy() if f<1 else None
    t=float(dustTime(k))
    dustblock(im,t,881)
    if k<244:
        u=ease(k,115,146)*(1-ease(k,184,239))
        measure(im,881,mid-(t+.5)*S-25,S,r'\ell_0',u)
        if u>0:
            cp=im.copy();arrow(im,(1042,mid-t*S+45),(1042,mid-t*S-54),teal,4,18);fade(im,cp,u)
    if 244<k<493:zoom(im,k,881)
    if k>446:measure(im,881,mid-(t+.5)*S-17,S*.6,r'0.60\,\ell_0',ease(k,446,491))
    if f<1:fade(im,pre,f)
 portals(im,x,blend(top,425,c),blend(bot,593,c),L)
dustTime=PchipInterpolator([0,128,202,268,337,413,513,565,626],[-1.43,-1.42,-1.30,-.8,-.07,.71,1.27,1.33,1.33])
def square(im,x,y,s,c=teal):
 r=s/2
 footprint(im,[(x-r,y-r),(x+r,y-r),(x+r,y+r),(x-r,y+r)],c,.09,4)
def eq(im,x,y,angle,progress,width=72,gap=20,col=ink):
 if progress<=0:return
 D=np.array([math.cos(angle),math.sin(angle)])
 R=np.array([-D[1],D[0]])
 for a in [-1,1]:
    p=np.array([x,y])+gap/2*D*a
    d=R*width/2
    line(im,p+d,p+d-2*d*progress,col,5)
def chain(im,k):
 # One history remains local. The other goes diagonally to the lower
 # mouth, emerges above, then closes the comparison on the top row.
 pi=math.pi
 x1,x2=658,958
 y0,y1=786,237
 dim=157
 portals(im,1210,425,593,228)
 if k<=804:return
 for xx,start in [(x1,805),(x2,854)]:
    v=ease(k,start,start+44)
    if v:
        pre=im.copy() if v<1 else None
        square(im,xx,y0,dim)
        if v<1:fade(im,pre,v)
 eq(im,808,y0,pi/2,ease(k,915,959))
 if k>=1007:
    p=ease(k,1007,1280)
    X=blend(x2,1210,1-max(0,1-2*p)**2)
    Y=blend(y0,y1+168,p)
    size=dim*(1-.4*ease(k,1670,1800))
    if Y>593-size/2:
        cp=im.copy();square(cp,X,Y,size);im[593:]=cp[593:]
    if Y<593+size/2:
        cp=im.copy();square(cp,X,Y-168,size);im[:425]=cp[:425]
    eq(im,1104,683,math.atan2(146,103),ease(k,1159,1222),86,22)
    eq(im,1210,365,0,ease(k,1244,1310),63)
    portals(im,1210,425,593,228)
 if k>=1337:
    sy=blend(y0,y1,ease(k,1337,1510))
    square(im,x1,sy,dim)
    eq(im,x1,511,0,ease(k,1418,1546),281,23)
 if k>=1602:
    q=ease(k,1602,1652)
    eq(im,934,y1,pi/2,q,121,35,ink)
    v=ease(k,1750,1780)
    if v:line(im,(885,y1+65),(885+98*v,y1+65-130*v),red,8)
