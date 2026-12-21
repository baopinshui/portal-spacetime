"""Camera and independent solid blocks. Scene units are pixels on the wall plane."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'chapter-eight-rings/lib'))
sys.path.insert(0,str(here.parent/'chapter-eight-title'))
import film as edit
import numpy as np, cv2
import moderngl as gl
import subprocess as sp
from itertools import product
from functools import lru_cache
from scipy.spatial.transform import Rotation
from contextlib import contextmanager
from time import perf_counter
ff=edit.ff
size=(1920,1080)
cuts=edit.edits
base=edit.media/edit.bg
program=edit.w/'大字标题_PR全段.mp4'
next1=edit.media/'第七节_无限下落_桌面叠化上下门.mp4'
next2=edit.media/'第七节_无限下落_引力演示小窗.mov'
anchor=edit.title
inFrame=anchor-14
impact=10
stamp=36
def still(k,file=base,alpha=False):
    return next(edit.decode(file,k,size=size,n=1,alpha=alpha))
def save(file,img,small=0):
    if small:img=cv2.resize(img,(small,round(small*9/16)),interpolation=cv2.INTER_AREA)
    cv2.imencode(Path(file).suffix,img,[cv2.IMWRITE_JPEG_QUALITY,95])[1].tofile(here/file)
def smooth(a,b,x):return edit.ease(a,b,x)
def oldGain(k):return .42-.14*smooth(-4,18,k)
def release(k):return smooth(-4,7,k)
def wallFrame(pic,k):
    exposure=1.-.58*(1.-release(k))
    return cv2.convertScaleAbs(pic,alpha=exposure/oldGain(k))
@lru_cache(None)
def first_frame():
    p=still(58,next1).copy()
    edit.overlay(p,still(33,next2,True),True)
    return p
def backdrop(k):
    # Focus returns only when the title has cleared. Both layers of the next shot remain stationary.
    if k<=277:return held()
    return focus(smooth(277,382,k))
def focus(a):
    ref=first_frame()
    radius=47.*(1.-a)**1.7
    if radius<.18:return ref
    n=max(1,int(radius/3.5))
    if n>1:
        img=cv2.resize(ref,(1920//n,1080//n),interpolation=cv2.INTER_AREA)
        img=cv2.GaussianBlur(img,(0,0),radius/n)
        img=cv2.resize(img,size,interpolation=cv2.INTER_CUBIC)
    else:img=cv2.GaussianBlur(ref,(0,0),radius)
    return img
@lru_cache(None)
def held():return focus(0.)
def mesh():
    # A short chamfer catches the key light along all twelve edges.
    vectors=[]
    axes=np.eye(3)
    def face(pts,n):
        n=n/np.linalg.norm(n)
        for j in range(1,len(pts)-1):
            for a,b in [pts[0],pts[j],pts[j+1]]:vectors.append([*a,*b,*n])
    for i in range(3):
        j=(i+1)%3;l=(i+2)%3
        for s in [-1,1]:
            q=s*axes[i]
            corners=[q+x*axes[j]+y*axes[l] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            face([(p,q-p) for p in corners],q)
        for s,t in product([-1,1],repeat=2):
            m=s*axes[i];n=t*axes[j];u=axes[l]
            a=m+n-u;b=m+n+u
            face([(a,m-a),(a,n-a),(b,n-b),(b,m-b)],m+n)
    for signs in product([-1.,1.],repeat=3):
        a=np.array(signs)
        face([(a,a[i]*axes[i]-a) for i in range(3)],a)
    return np.array(vectors,'f4')
def grid():
    z,cx,cy=edit.camera(anchor)
    w,h=np.array(size)*z
    locs=[]
    for v in range(-9,11):
        for u in range(-12,8):
            left=960+w*(1.018*u-cx-.5)
            top=540+h*(1.018*v-cy-.5)
            locs.append((round(left),round(top),round(left+w),round(top+h)))
    locs=np.array(locs)
    assert locs.min()==0 and tuple(locs.max(axis=0)[-2:])==size
    return locs
class Breakout:
    focal=1230.
    depth=42.
    def __init__(self,seed=712):
        rnd=np.random.default_rng(seed)
        self.cells=grid()
        xy=(self.cells[:,:2]+self.cells[:,2:])*.5-[960.,540.]
        self.centre=np.c_[xy,np.full(len(xy),-self.depth/2)]
        self.half=np.c_[(self.cells[:,2:]-self.cells[:,:2])*.5,np.full(len(xy),self.depth/2)]
        # Positive z points at the camera. The impulse centre is behind all the back faces.
        self.origin=np.array([0.,0.,-330.])
        rays=self.centre-self.origin
        dist=np.linalg.norm(rays,axis=-1)
        u=rays/dist[:,None]
        speed=1970*(dist.min()/dist)**.21 * rnd.uniform(.83,1.18,len(xy))
        self.velocity=(u+rnd.normal(0,.039,rays.shape))*speed[:,None]
        self.delay=(dist-dist.min())/10800.
        self.omega=rnd.uniform(-1,1,rays.shape)*[6.,6.3,3.9]+np.c_[u[:,1],-u[:,0],u[:,1]*0.]*1.9
        # Near the axis the push hits closer to the centre of the back face.
        # A smaller lever arm there lets the last few screens stay in view.
        radial=np.linalg.norm(xy,axis=1)
        self.omega[:,:2]*=(.26+.74*(1-np.exp(-np.square(radial/245.))))[:,None]
        self.g=np.array([0.,440.,0.])
        self.packed=np.zeros((400,20),np.float32)
        self.packed[:,3:6]=self.half
        self.packed[:,6:10]=self.cells
    def state(self,k):
        t=np.maximum((k-impact)/60.-self.delay,0.)[:,None]
        at=self.centre+self.velocity*t+.5*self.g*t*t
        R=Rotation.from_rotvec(t*self.omega).as_matrix()
        self.packed[:,:3]=at
        self.packed[:,10:19]=R.transpose(0,2,1).reshape(400,9)
        self.packed[:,19]=np.minimum(1.,t[:,0]*8.)
        return self.packed
if __name__=='__main__':
    br=Breakout()
    print('geometry',mesh().shape,br.cells[[0,209,-1]])
    print('flight')
    for k in range(10,86,5):
        p=br.state(k)[:,:3]
        radius=(1-p[:,2:]/br.focal)*[960.,540.]
        onscreen=(np.abs(p[:,:2])<radius+90).all(1)&(p[:,2]<br.focal+70)
        print(k,onscreen.sum(),np.where(onscreen)[0][:4])
