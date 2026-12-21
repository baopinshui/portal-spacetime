"""Chapter 8. Material rows are indexed once, including both highlighted cells."""
from pathlib import Path
import os,sys,json,math,io
import numpy as np,cv2 as cv
from functools import lru_cache
from PIL import Image
p=Path(__file__).resolve().parent
root=p.parents[1]
frames=Path((p/'scratch.txt').read_text('utf8'))/'desk'
def ease(k,l,r):
    t=min(1,max(0,(k-l)/(r-l)))
    return t**3*(10+t*(6*t-15))
def mix(a,b,t):return a+(b-a)*t
def rgb(a,b,t):return tuple(round(mix(x,y,t)) for x,y in zip(a,b))
teal=(0,112,146);gold=(209,129,4);blue=(0,135,191);ink=(29,44,50)
paper=np.asarray(Image.open(p.parent/'chapter-eight-comoving-desk/desk/222.png').convert('RGB'))
# Incoming cell spacing is fixed. Let u grow towards the front. At the crossing
# A=A_min(1+beta*u), so the local scale B/A is inversely proportional to u+1/beta.
# Integrate that factor along the centre line to place the outgoing columns.
N=9
side=342.;amin=184.;amax=397.;B=276.
beta=amax/amin-1
size=side*B/amin
mid=539.
def ramp(x,n):
    if x<0:return 0.
    if x>=n:return x-n*.5
    t=x/n
    return n*t**4*(2.5-3*t+t*t)
def coord(k):
    # Starts at rest. Motion and the contraction are uniform while the grid crosses.
    r=ramp(k-51,38)-ramp(k-245,36)
    return 1+(27-r)/148
def where(k):
    a=851-183*ease(k,121,281)
    return a,a+183
def thick(k):
    u=coord(k)
    return amin+(amax-amin)*min(1,max(0,u))
def display(k):
    u=coord(k)
    ax,bx=where(k)
    def pos(t,v,sideB):
        if not sideB:return ax+side*(t-u),mid+v*side
        dx=size/beta*math.log((1+beta*t)/(1+beta*max(0,u)))
        gap=-size*min(0,u)
        return bx+gap+dx,mid+v*size/(1+beta*t)
    return pos

# Draw with a subpixel grid. The input and output charts meet at the same
# material coordinate, so a highlighted cell can straddle the two mouths.
s=2
left=316;top=72
def pts(xy):
    return np.rint((np.array(xy)-[left,top])*(s*16)).astype('int32')
def path(dst,xy,c,width,closed=False):
    cv.polylines(dst,[pts(xy)],closed,c,max(1,round(width*s)),cv.LINE_AA,4)
def shade(dst,xy,c,a):
    if not a:return
    b=pts(xy);x,y=np.floor(b.min(0)/16-2).astype(int);r,h=np.ceil(b.max(0)/16+2).astype(int)
    assert x>=0 and y>=0 and r<dst.shape[1] and h<dst.shape[0],(x,y,r,h)
    roi=dst[y:h,x:r];over=roi.copy()
    cv.fillPoly(over,[b-np.int32([x*16,y*16])],c,cv.LINE_AA,4)
    cv.addWeighted(over,a,roi,1-a,0,dst=roi)
def arrow(img,a,b,c,width=3,head=13):
    x,y=np.array(a),np.array(b);u=(y-x)/np.linalg.norm(y-x)
    normal=np.array([-u[1],u[0]])*.48
    path(img,[x,y],c,width)
    path(img,[y-head*u+normal*head,y,y-head*u-normal*head],c,width)

def lattice(im,k,exit):
    start=coord(k)
    low,high=(max(start,0),1.) if exit else (0.,min(1.,start))
    if high<=low:return
    pos=display(k)
    strength=ease(k,345,413)
    accent=(1-strength)*ease(k,20,51)
    # Two measured pulses, on the word 双曲空间. Return to the original teal.
    glow=sum(ease(k,j,j+14)*(1-ease(k,j+22,j+41)) for j in (773,824))
    col=rgb(teal,(224,130,0),glow)
    def grid(a,b,c,d):
        f=np.linspace(a,b,25 if exit else 2)
        return [pos(t,c,exit) for t in f]+[pos(t,d,exit) for t in reversed(f)]
    border=grid(low,high,-.5,.5)
    shade(im,border,col,.035+.052*strength+.09*glow)
    text=im.copy() if strength<1 else im
    for i in range(1,N):
        t=i/N
        if low<t<high:path(text,[pos(t,-.5,exit),pos(t,.5,exit)],col,2.35+.6*glow)
        path(text,[pos(a,t-.5,exit) for a in np.linspace(low,high,37 if exit else 2)],col,2.3+.55*glow)
    path(text,border,col,3.45+glow,True)
    if strength<1:
        alpha=.36+.64*strength
        cv.addWeighted(text,alpha,im,1-alpha,0,dst=im)
    if accent:
        for j in (1,N-2):
            a,b=max(j/N,low),min((j+1)/N,high)
            if b-a<=.0001:continue
            cell=grid(a,b,-.5/N,.5/N)
            shade(im,cell,(255,184,9),.53*accent)
            if accent<1:temp=im.copy()
            path(im,cell,(187,100,0),5.1,True)
            path(im,cell,(255,188,1),2.85,True)
            if accent<1:cv.addWeighted(im,accent,temp,1-accent,0,dst=im)

@lru_cache(None)
def formula():
    from matplotlib import mathtext,rcParams
    from matplotlib.font_manager import FontProperties
    q=r'\mathrm{d}\ell^2=L^2\,\frac{\mathrm{d}x^2+\mathrm{d}y^2}{y^2},\qquad y>0'
    prop=FontProperties(size=57,math_fontfamily='cm')
    m=mathtext.MathTextParser('agg').parse('$'+q+'$',dpi=288,prop=prop)
    mask=Image.fromarray(np.array(m.image));mask=mask.crop(mask.getbbox())
    return np.asarray(mask.resize((mask.width//2,mask.height//2),Image.Resampling.LANCZOS)).astype('f')[:,:,None]/255
@lru_cache(maxsize=3)
def fixed(k):
    im=cv.resize(paper[72:1008,316:1604],(2576,1872),interpolation=cv.INTER_CUBIC)
    ax,bx=where(k);A=thick(k)
    lattice(im,k,False);lattice(im,k,True)
    for x,hw,colour in [(ax,A,blue),(bx,B,gold)]:
        path(im,[(x,mid-hw),(x,mid+hw)],colour,7)
    if k<106:
        o=im.copy()
        center=ax-side*(coord(k)-.5)
        arrow(im,(center-95,mid-258),(center+85,mid-258),ink,4.4,23)
        alpha=ease(k,17,39)*(1-ease(k,72,106))
        cv.addWeighted(im,alpha,o,1-alpha,0,dst=im)
    if 63<k<272:
        cp=im.copy()
        for sign in (-1,1):
            edge=mid+sign*A
            arrow(im,(ax+35,edge),(ax+35,edge-65*sign),blue,4.,17.)
        v=ease(k,63,95)*(1-ease(k,238,272))
        cv.addWeighted(im,v,cp,1-v,0,dst=im)
    a=ease(k,506,573)
    if a:
        m=formula()*a
        h,w=m.shape[:2]
        x=(im.shape[1]-w)//2;y=(177-top)*s-h//2
        roi=im[y:y+h,x:x+w]
        roi[:]=np.rint(roi*(1-m)+m*ink).astype('u1')
    out=paper.copy()
    out[72:1008,316:1604]=cv.resize(im,(1288,936),interpolation=cv.INTER_AREA)
    return out
def page(k):
    if k<17:k=0
    if 306<=k<=345:k=306
    if 413<=k<=506:k=413
    if 573<=k<=773 or k>=865:k=573
    return fixed(k)

def raw(i):
    return cv.cvtColor(cv.imread(str(frames/(str(i)+'.png'))),cv.COLOR_BGR2RGB)
def pullback(k):
    bg=raw(k)
    if k==0:return page(924)
    if k>=74:return bg
    # Reproject the actual marked sheet, including the perspective from the new camera.
    corners=np.float32(json.loads((frames/(str(k)+'.png.json')).read_text('utf8')))
    H=cv.getPerspectiveTransform(np.float32([[0,0],[1288,0],[1288,936],[0,936]]),corners)
    src=page(924)[72:1008,316:1604]
    fg=cv.warpPerspective(src,H,(1920,1080),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    m=cv.warpPerspective(np.full((936,1288),255,np.uint8),H,(1920,1080)).astype(np.float32)*(1-ease(k,3,74))/255
    dst=bg.copy();cv.blendLinear(fg,bg,m,1.-m,dst=dst)
    return dst
