"""A cell has a permanent source, two possible places in the title and a home."""
from extract import *
from PIL import ImageFont, Image, ImageDraw
import numpy as np
import cv2, math
from scipy.optimize import linear_sum_assignment
cv2.setNumThreads(2)
N=80
cell=np.array([1920,1080])/N
grid=(np.indices((N,N))[::-1].transpose(1,2,0).reshape(-1,2)+.5-N/2)*cell
glyphs='第八节胡闹广相传送门'
size=640
start=123652
stop=123919
def smooth(x):
    u=np.clip(x,0,1)
    return u*u*(3.-2.*u)
def ease(a,b,t):
    return smooth((t-a)/(b-a))
def shape(ch):
    head=ch in glyphs[:3]
    m,n,w,h=(6,10,116,108.75) if head else (8,14,304,299.25)
    face=ImageFont.truetype(str(Path(os.environ['LOCALAPPDATA'])/'Microsoft/Windows/Fonts/MiSansVF.ttf'),630)
    face.set_variation_by_axes([565 if head else 700])
    canvas=Image.new('L',(900,960))
    ImageDraw.Draw(canvas).text((70,0),ch,font=face,fill=255,stroke_width=0 if head else 3)
    crop=canvas.crop(canvas.getbbox())
    bounds=(int(600*crop.width/max(crop.size)),int(600*crop.height/max(crop.size)))
    im=Image.new('L',(size,size))
    im.paste(crop.resize(bounds,Image.Resampling.LANCZOS),((size-bounds[0])//2,(size-bounds[1])//2))
    mask=np.uint8(np.array(im)>127)
    d=(cv2.distanceTransform(mask,cv2.DIST_L2,5)-cv2.distanceTransform(1-mask,cv2.DIST_L2,5))
    d=(d-np.sign(d)*.5)*(w/size)
    curves,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    strips=[]
    for contour in curves:
        pts=cv2.approxPolyDP(contour,1.05,True).reshape(-1,2)
        if len(pts)<3: continue
        p=((pts+.5)/size-.5)*[w,h]
        delta=np.roll(p,-1,0)-p
        normal=delta[:,::-1]*[1,-1]
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        xy=np.stack([p,np.roll(p,-1,0)],axis=1)[:,[0,1,1,1,0,0]]
        z=np.tile(np.array([0,0,1,1,1,0])[None,:,None],(len(pts),1,1))
        strips.append(np.concatenate([xy,z,normal[:,None,:].repeat(6,axis=1)],axis=2).reshape(-1,5))
    panels=[]
    for y in range(n):
        for x in range(m):
            sl=mask[y*size//n:(y+1)*size//n,x*size//m:(x+1)*size//m]
            if not sl.max():continue
            panels.append([(x+.5)/m-.5,(y+.5)/n-.5,1/m,1/n,sl.mean()])
    return d,np.vstack(strips).astype('f4'),np.array(panels),np.array([w,h])
objects=[shape(ch) for ch in glyphs]
dims=np.array([o[3] for o in objects])
def center(g,new):
    if g<3: return np.array([(g-1)*161.,-234.])
    i=g-3 if g<=6 else g-5
    return np.array([(i-(2 if new else 1.5))*308.,47.])
def positions(ids,new):
    res=[]
    for g in ids:
        rows=objects[g][2]
        xy=center(g,new)+dims[g]*rows[:,:2]
        res.append(np.column_stack([xy,np.full(len(rows),g),rows]))
    return np.vstack(res)
def choreograph():
    rng=np.random.default_rng(83937)
    front0=positions(range(5),False)
    front1=positions(range(5),True)
    a=positions([5,6],False)
    b=positions([7,8,9],True)
    err=(a[:,None,:2]+[134,0]-b[None,:,:2]+rng.normal(0,59,(len(a),1,2)))
    cost=np.linalg.norm(err,axis=2)+np.abs(a[:,None,-1]-b[None,:,-1])*36
    ii,jj=linear_sum_assignment(cost)
    assert len(ii)==len(a)
    ext=np.setdiff1d(np.arange(len(b)),jj)
    src=np.vstack([front0,a[ii],b[ext]])
    end=np.vstack([front1,b[jj],b[ext]])
    role=np.repeat([0,1,2,3],[sum(front0[:,2]<3),sum(front0[:,2]>=3),len(a),len(ext)])
    count=len(role)
    # Separate irregular catchment areas above/below the two groups for a legible return.
    seed=src[:,:2]*[1.03,1.28]
    seed[:,1]+=45
    r=rng.uniform(-1,1,(count,9))
    seed+=r[:,:2]*[161,203]
    seed[role==0,1]=src[role==0,1]*1.03+r[role==0,1]*170
    seed[role==0,0]+=r[role==0,7]*139
    seed[role==3,0]+=68
    seed=np.clip(seed,[-855,-470],[855,470])
    cost=np.square(seed[:,None,:]-grid[None,:,:]).sum(axis=2)
    # Avoid clumps where many panels leave together. Every projected title pixel
    # can draw on the central timeline or on the surrounding archive.
    penalty=rng.random((N,N))
    cost+=np.where(penalty.ravel()<.33,0.,1.e6)
    ii,home=linear_sum_assignment(cost)
    source=np.linspace(0,(122740-3400-4000-300)//3,N*N,dtype=int)
    rng.shuffle(source)
    return src,end,role,home,r,source
src,dest,role,home,r,source=choreograph()
base=np.zeros((N*N,16),np.float32)
base[:,:2]=grid
base[:,2:4]=cell
base[:,4]=1
base[:,5]=source
base[:,6]=-1
def scale(k):
    return np.exp(np.log(4)*(1-ease(-141,-13,k)+ease(252,304,k)))
def progress(k):
    # Each travelling panel eases into the camera plane. Left pair stays rigid at the change.
    rise=ease(-1+5*r[:,2]+abs(src[:,0])*.007,30+5*r[:,3]+abs(src[:,0])*.007,k)
    swap=ease(87+3*r[:,4],120+3*r[:,5],k)
    swap[role==1]=ease(88,121,k)
    swap[role==0]=0
    rise[role==3]=swap[role==3]
    back=ease(220+5*r[:,6]-4*abs(dest[:,0])/760.,255+5*r[:,7],k)
    return rise,swap,back
def animate(k):
    out=base.copy()
    rise,swap,back=progress(k)
    travel=rise*(1-back)
    land=smooth((travel-.58)/.42)
    flip=np.where(role==2,np.sin(np.pi*swap),0.)
    which=(swap>.5)[:,None]
    front=np.where(which,dest,src)
    t=out[home]
    xy=src[:,:2]+(dest[:,:2]-src[:,:2])*swap[:,None]
    arc=4*travel*(1-travel)
    pos=grid[home]+(xy-grid[home])*travel[:,None]+arc[:,None]*r[:,4:6]*[39,36]+flip[:,None]*r[:,6:8]*[54,101]
    t[:,:2]=pos
    g=front[:,2].astype(int)
    target=dims[g]*front[:,5:7]
    t[:,2:4]=cell+(target-cell)*travel[:,None]
    t[:,2:4]*=(1+arc*.21+flip*.18)[:,None]
    t[:,4]=1-travel*(.34+.027*(g>=3))-(arc*r[:,2]*.15+flip*(.07+.16*r[:,3]))
    t[:,6]=front[:,2]
    t[:,7:11]=front[:,3:7]
    t[:,11]=land*(1-smooth(flip*1.4))
    strength=ease(-11+5*r[:,2]+abs(src[:,0])*.008,7+5*r[:,3],k)
    strength[role==3]=ease(85+3*r[role==3,4],99+3*r[role==3,5],k)
    strength*=(1-ease(.55,1,back))
    t[:,12]=strength
    t[:,13]=arc*r[:,0]*.88+flip*r[:,2]*1.16
    t[:,14]=arc*r[:,1]*.69+flip*r[:,1]*.79
    t[:,15]=arc*r[:,7]*.19+flip*r[:,4]*.46
    out[home]=t
    return out
def depth(k,g):
    hold=ease(24,42,k)*(1-ease(214,230,k))
    if 5<=g<=6: hold*=1-ease(82,94,k)
    if g>6:hold*=ease(113,127,k)
    return hold
def locate(k,g):
    return center(g,False)+(center(g,True)-center(g,False))*ease(88,121,k)
if __name__=='__main__':
    print(len(home),np.bincount(role),np.bincount(src[:,2].astype(int)))
    print([o[1].shape for o in objects])
