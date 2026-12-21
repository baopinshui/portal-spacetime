from prepare import *
from kinematics import *
import math, functools
from PIL import ImageDraw, ImageFont
import matplotlib
from functools import lru_cache
cv2.setNumThreads(4)
W,HH=1920,1080
scale=3
# All positions here are paper coordinates in the final overhead composition.
O=np.array([820.,730.])
D=np.array([77.,-56.5])
A=tuple([29,44,50,255])
old=(86,98,99,255)
gold=(215,139,3,255)
blue=(0,135,191,255)
cyan=(0,120,157,255)
cream=(253,249,235,255)
P=np.array([316,72])
size=(1288,936)
fontdir=Path(matplotlib.get_data_path())/'fonts/ttf'
@lru_cache(None)
def font(px,italic=False):
    return ImageFont.truetype(str(fontdir/('STIXGeneralItalic.ttf' if italic else 'STIXGeneral.ttf')),px*scale)
@lru_cache(80)
def glyph(tex,px,style='ink',col=A):
    # Each run keeps the common STIX baseline, including italic h,t,c and upright units.
    items=[(ch,font(px,ch in 'thc')) for ch in tex]
    pad=scale*10
    im=Image.new('RGBA',(round(sum(ft.getlength(ch) for ch,ft in items))+2*pad,px*scale*2+2*pad))
    d=ImageDraw.Draw(im)
    x,y=pad,pad+px*scale
    for ch,ft in items:
        kw=dict(stroke_width=0)
        if style=='light': kw=dict(stroke_width=round(2.1*scale),stroke_fill=(21,49,51,248))
        if style=='meas':kw=dict(stroke_width=round(3*scale),stroke_fill=(250,245,229,245))
        d.text((x,y),ch,font=ft,fill=col,anchor='ls',**kw)
        x+=ft.getlength(ch)
    l,t,r,b=im.getbbox()
    return np.array(im.crop((l,t,r,b))),y-t
def put(dst,src,x,y,alpha=1):
    x,y=round(x),round(y)
    w1,h1=src.shape[1],src.shape[0]
    assert x>=0 and y>=0 and x+w1<=dst.shape[1] and y+h1<=dst.shape[0],(x,y,w1,h1)
    roi=dst[y:y+h1,x:x+w1]
    # Composite over an existing sheet drawing or an RGB image.
    a=src[:,:,3:4].astype(np.float32)*(alpha/255)
    if dst.shape[2]==4:
        b=roi[:,:,3:4].astype(np.float32)/255*(1-a)
        roi[:,:,:3]=np.round((src[:,:,:3]*a+roi[:,:,:3]*b)/np.maximum(a+b,1.e-7)).astype(np.uint8)
        roi[:,:,3]=np.round((a+b)[:,:,0]*255).astype(np.uint8)
    else:roi[:]=np.round(src[:,:,:3]*a+roi*(1-a)).astype(np.uint8)
def xy(p):
    return tuple(np.rint((np.asarray(p)-P)*scale).astype(int))
def label(dst,at,tex,px,color,alpha=1.,style='ink'):
    g,_=glyph(tex,px,style,color)
    a,b=xy(at)
    put(dst,g,a-g.shape[1]*.5,b-g.shape[0]*.5,alpha)
def rgba(color,alpha):
    return (*color[:3],round(255*alpha))
def poly(dst,pts,clr):
    cv2.fillConvexPoly(dst,np.rint((np.array(pts)-P)*scale).astype(np.int32),clr)
def stroke(dst,ps,clr,width):
    pts=np.rint((np.array(ps)-P)*scale).astype(np.int32)
    thick=round(width*scale)
    cv2.polylines(dst,[pts],False,clr,thick)
    for p in [pts[0],pts[-1]]:cv2.circle(dst,tuple(p),thick//2,clr,-1)
def arrow(dst,a,b,color,width,head,half,both=False):
    a,b=np.asarray(a),np.asarray(b)
    d=(b-a)/np.linalg.norm(b-a)
    n=np.array([-d[1],d[0]])
    stroke(dst,[a+(head*.58*d if both else 0),b-head*.58*d],color,width)
    for sign,p in ([(1,b),(-1,a)] if both else [(1,b)]):
        q=p-sign*head*d
        poly(dst,[p,q+half*n,q-half*n],color)
def blank():
    return np.zeros((size[1]*scale,size[0]*scale,4),np.uint8)
@lru_cache(None)
def margins():
    def edge(n):
        dx=(n/2-np.abs(np.arange(n)-n/2))/scale
        return np.round(255*blend(16,55,dx)).astype(np.uint8)
    return np.minimum(edge(size[0]*scale)[None,:],edge(size[1]*scale)[:,None])
def grid(b):
    # Constant lab h and constant lab t.  Use the inverse boost to obtain the screen-space line equations.
    # A metre per horizontal interval, a fifth of a second per vertical interval.
    gam=1/math.sqrt(1-b*b)
    pts=(np.array([[0,0], [0,936],[1288,0],[1288,936]])+P-O)/D
    mask=np.zeros((size[1]*scale,size[0]*scale),np.uint8)
    for a,c,pitch in [(1,b,1.),(b,1,C*.2)]:
        k=gam*(pts[:,0]*a+pts[:,1]*c)/pitch
        n=np.array([a,c])/D
        tangent=np.array([-n[1],n[0]])/np.linalg.norm(n)
        for j in range(math.ceil(min(k)),math.floor(max(k))+1):
            foot=O+n*(pitch*j/gam)/(n@n)
            thick=4 if j%5 else 5
            alpha=48 if j%5 else 56
            cv2.line(mask,xy(foot-1800*tangent),xy(foot+1800*tangent),alpha,thick-1,cv2.LINE_AA)
    dst=np.empty((size[1]*scale,size[0]*scale,4),np.uint8)
    dst[:]=[50,91,105,0]
    dst[:,:,3]=cv2.multiply(mask,margins(),scale=1/255)
    return dst
@lru_cache(None)
def basegrid():
    return grid(0.)
def fixed(dst,prime=0.):
    arrow(dst,O+[-81,0],O+[614,0],A,3.65,23,7.4)
    arrow(dst,O+[0,80],O+[0,-603],A,3.65,23,7.4)
    label(dst,O+[-38,-596],'t',61,A)
    label(dst,O+[650,0],'h',55,A)
    if prime>0:
        label(dst,O+[-20,-615],'′',48,A,prime)
        label(dst,O+[671,-19],'′',48,A,prime)
def reference(dst,b):
    alpha=blend(.066,.172,b)
    if not alpha:return
    clr=rgba(old,alpha)
    # Intersections with a rounded rectangle. Both rays share the origin of the primed frame.
    for direction,extent,name,off,px in [([-b*D[0],D[1]],[423,603],'t',[-29,0],56),
                      ([D[0],-b*D[1]],[613,205],'h',[32,3],50)]:
        d=np.array(direction)
        k=np.sum((d/extent)**8)**(-1/8)
        e=O+k*d
        arrow(dst,O-k*d*.13,e,clr,3.2,22,7)
        label(dst,e+off,name,px,old,alpha)
@lru_cache(None)
def static():
    im=basegrid().copy();fixed(im)
    return im
def plot(f):
    if f<244:return static()
    if f>=556:
        u,b,g,x,y,xb,ub,yb=events(f)
        im=grid(b) if b else basegrid().copy()
        reference(im,b)
    else:im=basegrid().copy()
    prime=blend(556,578,f)*(1-blend(803,825,f))
    fixed(im,prime)
    ends=paths(f)
    for ps,color in zip(ends,[gold,blue]):
        pts=O+D*ps
        if len(pts)>1:stroke(im,pts,color,6.4)
    if f>=556:
        L=O+D*[x,y]
        R=O+D*[xb,y]
        show=blend(556,571,f)*(1-blend(811,832,f))
        if show>0:
            if show<1:
                box=np.s_[xy(L)[1]-70*scale:xy(L)[1]+20*scale,xy(L)[0]-19*scale:xy(R)[0]+19*scale]
                before=im[box].copy()
            # Reserve a narrow paper-colored clearance around the span when crossing an axis.
            a=L+[12,0];z=R-[3,0]
            arrow(im,a,z,cream,8.1,24,13,True)
            arrow(im,a,z,cyan,4.2,20,9.5,True)
            # At high boosts the blue line bends back above the arrow. Follow the open space between strokes at the height of the glyph.
            lm,rm=[O[0]+D[0]*np.interp(y+40/(-D[1]),p[:,1],p[:,0]) for p in ends]
            pt=np.array([.50*(lm+rm),L[1]-32])
            label(im,pt,'Δh',45,cyan,1.,'meas')
            cv2.circle(im,xy(L),round(15*scale),A,-1)
            cv2.circle(im,xy(L),round(12.2*scale),(255,190,31,255),-1)
            if show<1:
                im[box]=cv2.cvtColor(cv2.addWeighted(premul(im[box]),show,premul(before),1-show,0),cv2.COLOR_mRGBA2RGBA)
    return im
def premul(im):
    # Warp alpha and the ink identically, including the faint edges of the serif glyphs.
    rgb=cv2.cvtColor(im,cv2.COLOR_RGBA2mRGBA)
    return rgb
@lru_cache(None)
def tex():
    return premul(static())
@lru_cache(3)
def background(f):
    return np.asarray(Image.open(w/'desk'/f'{f}.png').convert('RGB'))
def compose(bg,fg):
    # Input fg is premultiplied.
    inv=cv2.cvtColor(255-fg[:,:,3],cv2.COLOR_GRAY2RGB)
    return cv2.add(cv2.multiply(bg,inv,scale=1/255),fg[:,:,:3])
@lru_cache(None)
def empty_ink():
    return cv2.resize(tex(),size,interpolation=cv2.INTER_AREA)
def page(f):
    k=min(f,222)
    img=background(k).copy()
    if f<222:
        pts=np.float32(json.loads((w/'desk'/f'{k}.json').read_text()))
        matrix=cv2.getPerspectiveTransform(np.float32([[0,0],[1288*scale,0],[1288*scale,936*scale],[0,936*scale]]),pts*2)
        ink2=cv2.warpPerspective(tex(),matrix,(W*2,HH*2),flags=cv2.INTER_LINEAR)
        img=compose(img,cv2.resize(ink2,(W,HH),interpolation=cv2.INTER_AREA))
    else:
        fg=empty_ink() if f<244 else cv2.resize(premul(plot(f)),size,interpolation=cv2.INTER_AREA)
        sl=np.s_[72:1008,316:1604]
        img[sl]=compose(img[sl],fg)
    return img
def light_value(f):
    t=blend(82,173,f)
    return round(math.exp(math.log(299792458)*(1-t)+math.log(C)*t))
def number_width(f):
    n=len(str(light_value(f)))
    return 27*n+10*((n-1)//3)+4
def speed(img,f):
    opacity=blend(33,53,f)*(1-blend(207,236,f))
    if opacity<=0:return
    c=light_value(f)
    val=f'{c:,}'.replace(',','\u2009')
    color=np.array([255,252,237,255])
    highlight=blend(82,96,f)*(1-blend(177,197,f))
    active=tuple(np.rint(color+(np.array([255,168,65,255])-color)*highlight).astype(int).tolist())
    # Unit and last digit remain stationary. The c glides with the changing digit count.
    def write(text,color,right):
        m,base=glyph(text,51,'light',color)
        new=(round(m.shape[1]/scale),round(m.shape[0]/scale))
        m=cv2.resize(m,new,interpolation=cv2.INTER_AREA)
        put(img,m,right-new[0],248-base/scale,opacity)
        return right-new[0]
    edge=write('m/s',tuple(color.tolist()),1848)-12
    left=write(val,active,edge)
    width=sum(number_width(f-i) for i in range(10))/10
    write('c =',tuple(color.tolist()),edge-11-width*51/54)
@lru_cache(1)
def params():
    return Image.open(w/'params.png').convert('RGBA')
def frame(f):
    img=page(f)
    speed(img,f)
    if f<43:
        old=Image.open(w/'exit'/f'R{f+2:04}.jpg').convert('RGB')
        old.paste(params(),mask=params().getchannel('A'))
        s=round(W*blend(0,43,f))
        img=np.concatenate([np.asarray(old)[:,s:],img[:,:s]],axis=1)
    return img
def sheet(samples,fn,width=540,cols=3,subs=False):
    from math import ceil
    h=round(width*9/16)
    canvas=Image.new('RGB',(width*cols,h*ceil(len(samples)/cols)))
    for j,f in enumerate(samples):
        pic=Image.fromarray(frame(f))
        if subs:
            im=ImageDraw.Draw(pic)
            sub=['当然，在相对论情况下，事情会更加有趣。','从时空图上就可以看出，两个相同固有加速度的物体，','在任意一方的瞬时共动系中，其距离不是定值！'][int(f>=239)+int(f>=556)]
            im.text((960,1010),sub,font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',41),anchor='mm',fill='white',stroke_width=3,stroke_fill='black')
        thumb=pic.resize((width,h),Image.Resampling.LANCZOS)
        ImageDraw.Draw(thumb).text((5,6),str(f),fill=(255,255,255))
        canvas.paste(thumb,(j%cols*width,j//cols*h))
    canvas.save(w/fn,quality=95,subsampling=0)
if __name__=='__main__':
    sheet([22,43,64,100,130,166,193,238,366,547,578,610,644,665,705,728,762,796],'scout.jpg',512,3,True)
    for k in [642,687,751,585]:Image.fromarray(frame(k)).crop((316,72,1604,1008)).save(f'test{k}.png')
