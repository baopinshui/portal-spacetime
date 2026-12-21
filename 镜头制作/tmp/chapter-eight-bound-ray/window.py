from path_model import *
sys.path.insert(0,str(w.parent/'chapter-eight-size'))
import diagram as art
import cv2 as cv
from PIL import Image
from functools import lru_cache
cv.setNumThreads(3)
gold,blue,ink,teal,red=art.gold,art.blue,art.ink,art.teal,art.red
line,circle,path,pt,tint=art.line,art.circle,art.path,art.pt,art.tint
H,W=756,1440
left,top=(1920-W)//2,141
frame=3
# Same 1288 x 936 sheet, ray-traced from above in chapter 8.
desk=art.desk
paper=desk[76:1004,320:1600].copy()
z0=.754
paperUnit=178.
z1=235./paperUnit
cDesk=np.array([960.,540.])
cWindow=np.array([W/2,H/2])
tip=np.array([W*.5,418.])
def rotation(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,s],[-s,c]])
def affine(m,b):return np.c_[m,b]
class View:
    def __init__(self,k):
        self.k=k
        self.t=t=fade(k,561,628)
        self.q=q=position(k)
        self.n=lap(q)
        self.u=u_of(q)
        self.center=point(self.n,self.u)
        self.anchor=anchor=mix(cWindow+(self.center-[D/2,0])*z0*paperUnit,tip,t)
        z=z0*(z1/z0)**t
        self.scale=z*paperUnit
        self.r=rotation(t*theta)
        self.mat=z*self.r
        self.b=anchor-self.mat@(cDesk+paperUnit*(self.center-[D/2,0]))
    def xy(self,p):return self.anchor+self.scale*(self.r@(p-self.center))
    def place(self,n,u):return self.xy(point(n,u))
    def base(self):
        if self.t==0:return staticDesk.copy()
        if self.k<=follow:return cv.warpAffine(desk,affine(self.mat,self.b),(W,H),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
        # The close-up unfolds the paper across the identified mouths.
        # Continue its unmarked paper texture in ray-parallel coordinates.
        shift=self.scale*math.hypot(1,slope)*D*(self.q-qlo)
        # Keep the desk illumination steady while the surface passes the lens.
        sliding=cv.warpAffine(paper,affine(closeMat,closeB-[shift,0]),(W,H),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
        return cv.addWeighted(sliding,.13,stable,.87,0)
staticDesk=cv.warpAffine(desk,affine(np.eye(2)*z0,cWindow-z0*cDesk),(W,H),flags=cv.INTER_LANCZOS4)
close=View(follow)
closeMat=close.mat
closeB=close.b+closeMat@np.array([320,76])
stable=cv.warpAffine(paper,affine(closeMat,closeB),(W,H),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
def overlay(im,amt,fn):
    if amt<=0:return
    if amt>=1:fn(im);return
    dup=im.copy()
    fn(dup)
    cv.addWeighted(dup,amt,im,1-amt,0,dst=im)
def poly(im,pts,c):
    cv.fillConvexPoly(im,np.int32(np.rint(np.array(pts)*16)),c,cv.LINE_AA,4)
def receiver(im,p,d,size):
    # Identical construction to chapter 6's triangular camera glyph.
    s=np.array([-d[1],d[0]])
    def shape(points,col):poly(im,[p+size*(s*x-d*y) for x,y in points],col)
    shape([(0,0),(-.21,.18),(.21,.18)],(14,18,20))
    shape([(0,.04),(-.143,.155),(.143,.155)],(250,237,199))
def head(im,p,d,size,col):
    s=np.array([-d[1],d[0]])
    poly(im,[p,p-size*d+.44*size*s,p-size*d-.44*size*s],col)
def ring(im,p,r,col,th=2):
    cv.circle(im,pt(p),round(r*16),col,th,cv.LINE_AA,4)
def gate(im,p,axis,r,col,width):
    if r<=.5:return
    line(im,p-axis*r,p+axis*r,col,width)
def tick(im,p,col,k):
    if not 0<=k<22:return
    u=k/22
    circle(im,p,7*(1-u**2),col)
    ring(im,p,8+14*(1-(1-u)**2),tint(col,art.paper,u**1.3),2)
def overview(im,v):
    k,n=v.k,v.n
    run=v.r@np.array([math.cos(theta),math.sin(theta)])
    vertical=v.r[:,1]
    Wgate=round(8+3*v.t)
    for end,col in enumerate([gold,blue]):
        radius=R*K**end*fade(k,22+4*end,66+4*end)
        gate(im,v.xy([D*end,0]),vertical,radius*v.scale,col,Wgate)
    def rest(img):
        if k>=r0:
            for j in range(n+1):
                lo=v.u if j==n else 0
                hi=receive if j==0 else 1
                a,b=v.place(j,lo),v.place(j,hi)
                if j==0:b-=run*26
                if (b-a)@run<2:continue
                col=ink if j==0 else tint(ink,teal,min(1,.18*j))
                if j==n and n>0:col=tint(teal,col,fade(.28-lo,0,.28))
                # All arrowheads point forward, including during backward construction.
                line(img,a,b,col,3 if j<3 else 2)
                ax=[.62,.29,.47,.64,.8,.91][j]
                l=23 if j<=1 else (17 if j==2 else 13)
                if lo<ax:
                    head(img,v.place(j,ax),run,l*min(1,(ax-lo)*30),col)
        for j,kick in enumerate([196,284,362,431,495]):
            tick(img,v.place(j,0),gold,k-kick+2)
            tick(img,v.place(j+1,1),blue,k-kick)
        overlay(img,fade(k,42,77),lambda z:receiver(z,v.place(0,receive),run,144.))
    overlay(im,1-fade(k,557,609),rest)
    if k>=r0:
        p=v.anchor
        if k<r1:
            if n!=0 or v.u<receive-.042:
                circle(im,p,6.3,teal)
        else:
            def finaltrace(img):
                line(img,p,v.place(n,1),teal,2)
                head(img,v.place(n,.91),run,13,teal)
            overlay(im,fade(k,r1,r1+11)*(1-fade(k,583,615)),finaltrace)
            circle(im,p,6.3,teal)
@lru_cache(None)
def mask(tex,px):
    a=art.glyph(tex,px)
    b=cv.resize(a,(round(a.shape[1]/3),round(a.shape[0]/3)),interpolation=cv.INTER_AREA)
    x,y,bw,h=cv.boundingRect(b)
    return b[y:y+h,x:x+bw].copy()
def stamp(img,paperBefore,tex,px,x,y,col,amt):
    if amt<=0:return
    g=mask(tex,px)
    h,b=g.shape
    i=round(x-b/2);j=round(y-h/2)
    # Restore the actual paper in a feathered halo around individual glyphs.
    extra=20
    dst=img[j-extra:j+h+extra,i-extra:i+b+extra]
    src=paperBefore[j-extra:j+h+extra,i-extra:i+b+extra]
    assert dst.shape[:2]==(h+extra*2,b+extra*2)
    sub=dst[extra:-extra,extra:-extra]
    if cv.norm(src,dst,cv.NORM_INF)>0:
        f=halo(tex,px)[:,:,None]*amt
        dst[:]=np.uint8(dst*(1-f)+src*f+.5)
    fac=np.float32(g[:,:,None])*(amt/255.)
    sub[:]=np.uint8(sub*(1-fac)+np.float32(col)*fac+.5)
@lru_cache(None)
def halo(tex,px):
    z=cv.copyMakeBorder(mask(tex,px),20,20,20,20,cv.BORDER_CONSTANT)
    m=cv.dilate(z,cv.getStructuringElement(cv.MORPH_ELLIPSE,(25,25)))
    return cv.GaussianBlur(m,(17,17),4).astype('f')/255
def equations(im,paperBefore,k,v,pulse):
    n=v.n
    if k<594:return
    value=2**n
    # Local orthonormal axes, x parallel to the photon. Show contravariant
    # momentum, in units of the energy received by the camera divided by c.
    a=fade(k,610,645)
    b=fade(k,594,626)
    eq=r'p^\mu = \frac{h\nu_{\rm cam}}{c}\,\left(%d,\ %d,\ 0,\ 0\right)'%(value,value)
    freq=r'\nu = %d\,\nu_{\rm cam}'%value if n else r'\nu = \nu_{\rm cam}'
    stamp(im,paperBefore,eq,67,v.anchor[0],v.anchor[1]-168,tint(ink,red,.77*pulse),a)
    stamp(im,paperBefore,freq,62,v.anchor[0],v.anchor[1]+128,red,b)
def tracking(im,v):
    k,n,u=v.k,v.n,v.u
    travel=v.scale*D*math.hypot(1,slope)
    leftX,rightX=tip[0]-u*travel,tip[0]+(1-u)*travel
    p=v.anchor
    axis=v.r[:,1]
    fresh=im.copy()
    # At the same event, the head lies first on B and then on A. Its
    # screen position and tangent are invariant under the chart change.
    if k>=628:
        for x,end,col in [(leftX,0,gold),(rightX,1,blue)]:
            if not -75<x<W+75:continue
            h=point(n,end)[1]
            gate(im,np.array([x,tip[1]])-axis*h*v.scale,axis,R*K**end*v.scale,col,11)
    d=v.r@np.array([math.cos(theta),math.sin(theta)])
    trace=fade(k,607,630)
    main=tint(teal,red,(1.-n/N)**1.1)
    if n==0:
        recv=p+[(receive-u)*travel+33.3,0]
        receiver(im,recv,d,185.)
    # A short trail straddles the identified face when the head emerges.
    if trace:
        def beam(img):
            L=310.*trace
            tail=p-d*L
            rgb=im[round(tail[1]),round(tail[0])].tolist()
            for i in range(60):
                a=i/60
                line(img,tail+d*L*a,tail+d*L*(a+1/60),tint(rgb,main,a**.84),5)
            head(img,p,d,30,main)
        overlay(im,trace,beam)
    hits=[670,727,783,840,897]
    pulse=max([fade(k,h-1,h+1)*(1-fade(k,h+3,h+24)) for h in hits])
    for h in hits:
        if h<=k<h+17:
            ring(im,tip,11+19*fade(k,h,h+17),tint(red,art.paper,fade(k,h+4,h+17)),3)
    if 628<=k<635:
        circle(im,p,6*(1-fade(k,627,635)),teal)
    equations(im,fresh,k,v,pulse)
def render(k):
    v=View(k)
    img=v.base()
    if k<628:overview(img,v)
    if k>=594:tracking(img,v)
    return img
def tests():
    keys=[45,100,157,222,312,405,530,581,610,630,657,670,702,755,805,840,895,905,936,954]
    thumbs=[]
    for k in keys:
        a=render(k)
        cv.imwrite('%04d.png'%k,a[:,:,::-1])
        thumbs.append(cv.resize(a,(510,268),interpolation=cv.INTER_AREA))
    cv.imwrite('scout.jpg',np.vstack([np.hstack(thumbs[j:j+3]) for j in range(0,len(thumbs)-2,3)])[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,96])
if __name__=='__main__':tests()
