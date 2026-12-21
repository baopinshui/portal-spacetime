from pathlib import Path
from functools import lru_cache
import cv2 as cv, numpy as np, json,sys
from tex import root,d
cv.setNumThreads(3)
W,H=1920,1080
layout=json.loads((root/'layout.json').read_text('utf8'))
white=(254,253,251)
red=(255,75,68)
mint=(118,239,248)
ink=(12,15,23)
def ease(k,l,h):
    t=max(0.,min(1.,(k-l)/(h-l)))
    return t*t*t*(10+t*(6*t-15))
def mix(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
@lru_cache(None)
def glyph(name,size):
    meta=layout[name]
    alpha=cv.imread(str(root/meta['name']),-1)[:,:,3]
    sc=size/249.065
    mask=cv.resize(alpha,(round(meta['width']*sc),round(alpha.shape[0]*sc)),interpolation=cv.INTER_AREA)
    pad=14
    face=cv.copyMakeBorder(mask,pad,pad,pad,pad,cv.BORDER_CONSTANT)
    rim=cv.dilate(face,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
    rim=cv.GaussianBlur(rim,(5,5),.78)
    shade=cv.GaussianBlur(np.roll(rim,2,axis=0),(17,17),3.1)
    a=face.astype('f')/255.
    b=np.maximum(.68*rim,.73*shade).astype('f')/255.
    return mask.shape[1],round(sc*meta['height']),a,b*(1-a)
def width(name,size):return glyph(name,size)[0]
def paint(im,key,x,y,size,t=1.,c=white,cut=None):
    if t<=0:return
    w,top,a,b=glyph(key,size)
    x=round(x)-14;y=round(y)-top-14
    h,z=a.shape
    if cut is not None:
        xmin,xmax=cut
        X=np.arange(x,x+z)
        t=t*np.minimum(np.clip((X-xmin+13)/15,0.,1.),np.clip((xmax-X+13)/15,0.,1.)).astype('f')[None,:]
    a=a*t;b=b*t
    patch=im[y:y+h,x:x+z]
    assert patch.shape[:2]==a.shape,(x,y,a.shape,patch.shape,key)
    # Composite against the actual room only within the glyph footprint.
    coef=1-a-b
    for i,f in enumerate(c[::-1]):
        patch[:,:,i]=np.minimum(255.,patch[:,:,i]*coef+a*f+b*ink[2-i]+.5).astype('uint8')
def group(im,keys,space,sz,y,opacity,colors=None,x=960):
    span=sum(width(n,sz) for n in keys)+sum(space)
    anchor=round(x-span/2)
    places=[]
    for j,key in enumerate(keys):
        paint(im,key,anchor,y,sz,opacity,colors[j] if colors else white)
        places.append((anchor,anchor+width(key,sz)))
        anchor+=width(key,sz)+(space[j] if j<len(space) else 0)
    return places
def header(im,k):
    fade=1-ease(k,660,701)
    n=70
    m=width('metric',n)
    s=ease(k,82,123)
    paint(im,'metric',960-m/2,39,n,s*fade,cut=(960-(m/2+18)*s,960+(m/2+18)*s))
    t=ease(k,442,496)
    n=68
    span=width('field',n)+20+(1-t)*width('zero',n)+t*width('values',n)
    x=960-.5*span;y=237
    paint(im,'field',x,y,n,fade*ease(k,126,148))
    x+=width('field',n)+20
    paint(im,'zero',x,y,n,fade*ease(k,139,161)*(1-ease(k,437,453)))
    s=ease(k,457,512)
    paint(im,'values',x,y,n,fade*s,cut=(x-20,x-16+(width('values',n)+36)*s))
    label=ease(k,504,525)*(1-ease(k,659,685))
    if label>0:
        paint(im,'A',220,447,72,label,red)
def proof(im,k):
    fade=1-ease(k,1063,1107)
    show=ease(k,751,784)*fade
    glow=ease(k,845,881)*(1-ease(k,954,1003))
    neq=mix(white,mint,glow)
    size=66
    group(im,['left','rel','right','rel'],[19,85,19],size,109,show,[white,white,neq,neq])
    s=66
    keys=['left','mid','add','right','raised']
    w=[width(key,s) for key in keys]
    dx=[18,17,17,10]
    yy=232
    v=ease(k,782,834)
    q=1-ease(k,903,934)
    remove=ease(k,930,959)
    advance=w[3]+dx[3]+w[4]-width('zero',s)
    allwidth=sum(w)+sum(dx)
    x=960-.5*(allwidth-advance*ease(k,907,943)-(w[2]+dx[1]+dx[2]+width('zero',s))*remove)
    for j,name in enumerate(keys):
        alpha=fade*(q if j>2 else 1-remove if j==2 else 1)
        end=960-allwidth*.5+(allwidth+40)*v-23
        paint(im,name,x,yy,s,alpha,(neq if j==3 else white),cut=(0,min(end,2000)))
        if j==3 and glow>0 and q>0:
            a,b=int(x),int(x+w[j])
            b=a+int((b-a)*ease(k,855,880))
            part=im[yy+18:yy+32,a:b]
            if part.size:
                tmp=part.copy()
                cv.line(tmp,(0,6),(b-a,6),(34,20,15),6,cv.LINE_AA)
                cv.line(tmp,(0,6),(b-a,6),mint[::-1],3,cv.LINE_AA)
                cv.addWeighted(tmp,q*glow*fade,part,1-q*glow*fade,0,dst=part)
        if j==3 and q<1:
            paint(im,'zero',x,yy,s,fade*ease(k,922,937)*(1-remove),mint)
        x+=w[j]+(dx[j] if j<4 else 0)
    n=72
    x=960-(width('then',n)+width('parallel',n)+20)/2
    paint(im,'then',x,359,n,fade*ease(k,920,954))
    paint(im,'parallel',x+width('then',n)+20,359,n,fade*ease(k,954,980),mint)
def compose(k,img):
    h=ease(k,75,109)*(1-ease(k,656,708))
    p=ease(k,738,778)*(1-ease(k,1060,1119))
    if p>0 or h>0:
        # Defocus the graduations behind the equations only. The visible field
        # and all clocks stay in focus. Use smooth falloff without a panel.
        view=img[:520]
        blurred=cv.resize(cv.GaussianBlur(cv.resize(view,(480,130),interpolation=cv.INTER_AREA),(23,23),3.8),(W,520),interpolation=cv.INTER_CUBIC)
        limit=464 if p else 365
        z=np.clip((np.arange(520,dtype=np.float32)-limit+125)/125,0.,1.)
        f=(1-z*z*(3-2*z))*max(p,h)
        for start in range(0,520):
            if f[start]==0:break
            cv.addWeighted(view[start],1.-f[start],blurred[start],(.51 if p else .59)*f[start],0.,dst=view[start])
    if 81<k<701:header(img,k)
    if 751<k<1107:proof(img,k)
    return img
if __name__=='__main__':
    folder=d/'preview';folder.mkdir(exist_ok=True)
    for n in sys.argv[1:]:
        k=int(n)
        base=d/'full'/f'{k:04}.png'
        if not base.exists():base=d/'raw'/('0592.png' if 514<=k<=661 else '0100.png')
        img=compose(k,cv.imread(str(base)))
        cv.imwrite(str(folder/f'{k:04}.png'),img)