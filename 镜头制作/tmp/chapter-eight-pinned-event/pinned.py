from pathlib import Path
import sys
work=Path(__file__).resolve().parent
original=work.parent/'chapter-eight-comoving-desk'
sys.path.insert(0,str(original))
from drawing import *
from encode import encode,proof,cuts
start,stop=129026,129303
former=cuts[-1][2]
name='第八节_瞬时共动系与距离变化_黄点固定.mp4'
anchor=O+D*np.array([offset,u0])
def lattice(b,g,org):
    # Inverse Lorentz transform of the translated page. Grid lines hold original h or t constant.
    corners=(np.array([[0,0], [0,936],[1288,0],[1288,936]])+P-org)/D
    mask=np.zeros((size[1]*scale,size[0]*scale),np.uint8)
    for a,c,pitch in [(1,b,1.),(b,1,C*.2)]:
        k=g*(corners[:,0]*a+corners[:,1]*c)/pitch
        n=np.array([a,c])/D
        tangent=np.array([-n[1],n[0]])/np.linalg.norm(n)
        for j in range(math.ceil(min(k)),math.floor(max(k))+1):
            foot=org+n*(pitch*j/g)/(n@n)
            thick=4 if j%5 else 5
            alpha=48 if j%5 else 56
            cv2.line(mask,xy(foot-1800*tangent),xy(foot+1800*tangent),alpha,thick-1,cv2.LINE_AA)
    dst=np.empty((size[1]*scale,size[0]*scale,4),np.uint8)
    dst[:]=[50,91,105,0]
    dst[:,:,3]=mask
    return dst

def axes(im,org,b,prime):
    ox,oy=org
    # Move the origin and extend rays into the newly exposed part of the sheet.
    xlen=614-.5*(ox-850+math.hypot(ox-850,16)-4)
    ylen=603+(oy-O[1])*.86
    opacity=blend(.066,.172,b)
    if opacity>0:
        clr=rgba(old,opacity)
        for direction,extent,symbol,off,px in [
            ([-b*D[0],D[1]],[ox-397,ylen],'t',[-29,0],56),
            ([D[0],-b*D[1]],[xlen,205],'h',[32,3],50)]:
            d=np.array(direction)
            mag=np.sum((d/extent)**8)**(-1/8)
            tip=org+mag*d
            arrow(im,org-mag*d*.13,tip,clr,3.2,22,7)
            if tip[1]<972:label(im,tip+off,symbol,px,old,opacity*(1-blend(937,972,tip[1])))
    if oy<1008:
        arrow(im,org+[-81,0],org+[xlen,0],A,3.65,23,7.4)
        if oy<975:
            opacity=1-blend(940,975,oy)
            label(im,org+[xlen+36,0],'h',55,A,opacity)
            if prime>0:label(im,org+[xlen+57,-19],'′',48,A,prime*opacity)
    arrow(im,org+[0,80],org+[0,-ylen],A,3.65,23,7.4)
    label(im,org+[-38,7-ylen],'t',61,A)
    if prime>0:label(im,org+[-20,-12-ylen],'′',48,A,prime)

def measure(im,f,ends,x,y,xb,org):
    L=anchor
    R=anchor+D*[xb-x,0]
    show=blend(556,571,f)*(1-blend(811,832,f))
    if show<=0:return
    if show<1:
        box=np.s_[xy(L)[1]-70*scale:xy(L)[1]+20*scale,xy(L)[0]-19*scale:xy(R)[0]+19*scale]
        before=im[box].copy()
    a=L+[12,0];z=R-[3,0]
    arrow(im,a,z,cream,8.1,24,13,True)
    arrow(im,a,z,cyan,4.2,20,9.5,True)
    lm,rm=[org[0]+D[0]*np.interp(y+40/(-D[1]),p[:,1],p[:,0]) for p in ends]
    pt=np.array([.50*(lm+rm),L[1]-32])
    label(im,pt,'Δh',45,cyan,1.,'meas')
    cv2.circle(im,xy(L),round(15*scale),A,-1)
    cv2.circle(im,xy(L),round(12.2*scale),(255,190,31,255),-1)
    if show<1:
        im[box]=cv2.cvtColor(cv2.addWeighted(premul(im[box]),show,premul(before),1-show,0),cv2.COLOR_mRGBA2RGBA)

def pinned(k):
    f=556+k
    u,b,g,x,y,xb,ub,yb=events(f)
    org=anchor-D*[x,y]
    im=lattice(b,g,org)
    prime=blend(556,578,f)*(1-blend(803,825,f))
    axes(im,org,b,prime)
    ends=paths(f)
    for ps,color in zip(ends,(gold,blue)):
        # Reveal the already stationary future of each body as the diagram scrolls.
        e=.45*(u-u0)
        if e>0:ps=np.vstack((ps,ps[-1]+g*e*np.array([-b,1.])))
        stroke(im,org+D*ps,color,6.4)
    measure(im,f,ends,x,y,xb,org)
    im[:,:,3]=cv2.multiply(im[:,:,3],margins(),scale=1/255)
    img=background(222).copy()
    sl=np.s_[72:1008,316:1604]
    fg=cv2.resize(premul(im),size,interpolation=cv2.INTER_AREA)
    img[sl]=compose(img[sl],fg)
    return img


def render():
    path=work/name
    with encode(path) as stream:
        for k in range(stop-start):
            img=pinned(k)
            stream.write(memoryview(img))
            if k%90==0:print('rendered',k,flush=True)
    proof(path,stop-start)
if __name__=='__main__':render()
