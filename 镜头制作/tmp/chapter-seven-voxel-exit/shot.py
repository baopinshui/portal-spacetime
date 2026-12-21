from pathlib import Path
from functools import lru_cache
import copy, math, os, sys
import numpy as np

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-seven-flip-limit'
sys.path.insert(0,str(prev))
import film
from film import e,prior,base,cross,camcross,unit,axes
start=829
next_start=1216
finish=119105-base
edge=.29
nside=8
step=edge/nside
half=step/2
cap=w/'capture'
def clock(k):
    # Let the observer travel through the gate while the trailing half of the cube is still in it.
    # Integrate a smooth speed envelope; time and speed are continuous at all four joins.
    return k-.998*60*film.ramp(k,cross,cross+2.8)+.848*60*film.ramp(k,1348,1418)
Bpose=film.pose(cross)[1]
outAxes=Bpose@film.glue
p0,bulk,_=film.uniform_body(cross)
def probe(t):return p0+bulk*(t-cross)/60
def camera(k,t):
    if k<=cross:return film.inbound(k)
    eye,old_axes=film.inbound(min(k,camcross))
    if k<=camcross:
        target=np.array([-2.2,.045,(cross-t)*.024])
        front=unit((1-e(k,cross,857))*old_axes[2]+e(k,cross,857)*unit(target-eye))
        return eye,axes(front)
    t0=clock(camcross);b,R,*_=film.motion(t0)
    ex=b+R@film.glue@(eye-film.A)
    f0=unit(np.array([-2.2,.045,(cross-t0)*.024])-eye)
    first=axes(f0)@(R@film.glue).T
    p=probe(t)
    local0=Bpose.T@(ex-probe(t0))
    # Preserve the lens velocity through the portal, then settle beside the cube.
    # The exponential travel integrates the entrance camera's speed to a short finite displacement.
    zride=1.44*.39*(1-math.exp(-(k-camcross)/60/.39))
    shoulder=e(k,camcross,1080)
    off=local0+np.array([-.32*shoulder,.04*shoulder,zride+.32*shoulder])
    eye=p+Bpose@off
    up=unit((1-shoulder*.85)*first[1]+shoulder*.85*np.array([0.,1.,0.]))
    front=unit(p-eye)
    ax=axes(front,up)
    # Leave the center clear for the completed integral while staying close to the subject.
    layout=e(k,camcross,985)*(1-e(k,1138,1236))
    target=p-.27*layout*ax[0]+(.033+.073*layout)*ax[1]
    new=unit(target-eye)
    front=unit((1-e(k,camcross,930))*first[2]+e(k,camcross,930)*new)
    return eye,axes(front,up)

grid=np.indices((nside,nside,nside)).reshape(3,-1).T
rest=(grid+.5-nside/2)*step
rng=np.random.default_rng(41267)
def normrows(x):return x/np.linalg.norm(x,axis=1)[:,None]
noise=normrows(rng.normal(size=rest.shape))*rng.uniform(.027,.071,(len(rest),1))
velocity=noise+rest*.29
velocity-=velocity.mean(axis=0)
life=rng.uniform(.29,.95,len(rest))
# Escape time uses the rear support point of each voxel against the actual rotating B disk.
def clearance(t):
    center=probe(t);b,R,*_=film.motion(t);normal=R[:,2]
    return ((center-b)@normal+rest@(outAxes.T@normal))-half*np.abs(outAxes.T@normal).sum()
lo=np.full(len(rest),cross-16);hi=np.full(len(rest),cross+16)
assert clearance(lo[0]).max()<0 and clearance(hi[0]).min()>0
# Across this short passage the normal changes by <0.03 radians. Newton on the scalar event,
# initialized with the analytic planar crossing. This is done once, off-line.
dt=1e-3
release=cross-clearance(cross)/((clearance(cross+dt)-clearance(cross-dt))/(2*dt))
def signed_events(times):
    return np.array([clearance(t)[i] for i,t in enumerate(times)])
for _ in range(2):
    res=signed_events(release)
    deriv=(signed_events(release+dt)-signed_events(release-dt))/(2*dt)
    release-=res/deriv
assert abs(signed_events(release)).max()<1e-8
def parts(k,t):
    # Newly cleared voxels inherit the bulk velocity; the small random increment belongs to that voxel.
    # At the reveal, the still-coherent portion remains geometrically flush.
    since=np.maximum(0,(t-np.maximum(release,clock(next_start)))/60)
    centers=rest+velocity*since[:,None]
    bounds=half*(1-.035*np.minimum(since/.32,1))
    return centers,bounds,since
# Pack a stackless, escape-index BVH into unused rows of the existing object texture.
# Hierarchy topology is fixed. Sort leaves by spatial Morton key each frame for moving debris.
n=len(rest)
heap=np.arange(1,2*n)
pre=[]
def visit(i):
    j=len(pre);pre.append([i,0])
    if i<n:visit(2*i);visit(2*i+1)
    pre[j][1]=len(pre)
visit(1)
index,esc=np.array(pre).T
def splitbits(x):
    x=(x|(x<<16))&0x030000FF;x=(x|(x<<8))&0x0300F00F
    x=(x|(x<<4))&0x030C30C3;return (x|(x<<2))&0x09249249
def tree(k,t,original):
    centers,sz,age=parts(k,t)
    xyz=((centers-centers.min(0))/np.maximum(np.ptp(centers,axis=0),1e-8)*1023).astype(np.uint32)
    bits=splitbits(xyz)
    order=np.argsort(bits[:,0]|(bits[:,1]<<1)|(bits[:,2]<<2),kind='stable')
    low=np.zeros((2*n,3));high=np.zeros_like(low)
    low[n:]=centers[order]-sz[order,None];high[n:]=centers[order]+sz[order,None]
    m=n
    while m>1:
        low[m//2:m]=np.minimum(low[m:2*m:2],low[m+1:2*m:2])
        high[m//2:m]=np.maximum(high[m:2*m:2],high[m+1:2*m:2]);m//=2
    pack=np.zeros((9+math.ceil(len(index)/6),18,4),np.float32)
    pack[:9]=original
    records=pack[9:].reshape(-1,3,4)[:len(index)]
    records[:,0,:3]=low[index];records[:,0,3]=esc
    records[:,1,:3]=high[index];records[:,1,3]=-1
    leaf=index>=n;ids=order[index[leaf]-n]
    records[leaf,1,3]=ids
    records[leaf,2,:3]=rest[ids]
    # Retained heat is subordinate to the instantaneous peak at the physical gate plane.
    records[leaf,2,3]=np.exp(-age[ids]/life[ids])
    return pack
def make():
    src=prev/'capture';cap.mkdir(exist_ok=True)
    frames=prior.read(src/'frames.json');cfg=prior.read(src/'render.json')
    for tex in cfg['textures']+cfg['cutTextures']:
        f=cap/tex['file']
        if not f.exists():os.link(src/tex['file'],f)
    (cap/'render.json').write_bytes((src/'render.json').read_bytes())
    source=(src/'solid.frag').read_text('utf8')
    i=source.index('void marker(vec3');j=source.index('void shadeObjectHit(',i)
    (cap/'solid.frag').write_text(source[:i]+(w/'voxels.glsl').read_text('utf-8-sig')+'\n'+source[j:],'utf8')
    out=[]
    for k in range(start,finish):
        t=clock(k);ix=round(t)
        row=copy.deepcopy(frames[ix]);u=row['uniforms']
        if k==start:u={**frames[0]['uniforms'],**u};row['uniforms']=u
        eye,ax=camera(k,t);b,R,v,ang,acc=film.motion(t)
        def vec(name,val):u[name]={'kind':'uniform'+str(len(val))+'fv','args':[list(val)]}
        def mat(name,val):u[name]={'kind':'uniformMatrix3fv','args':[False,val.T.flatten().tolist()]}
        vec('uCamQ',eye);mat('uCamRest',ax.T)
        for key,a in zip(('uCamRight','uCamUp','uCamForward'),ax):vec(key,[0,*a])
        mat('filmR',R);vec('filmB',b);vec('filmV',v);vec('filmW',ang);vec('filmA',acc)
        vec('filmOut',probe(t));vec('filmState',[0,0,(cross-t)*.024,(t-cross)/60])
        heat=e(k,1225,1280)*(1-e(k,1492,1560));vec('fractureState',[heat,float(k>=next_start),.38])
        tex=row['textures'][-1];original=np.fromfile(src/tex['file'],np.float32).reshape(9,18,4)
        if k>=next_start:
            data=tree(k,t,original);tex['height']=len(data)
        else:data=original
        tex['file']=f'pack-{k:04}.bin';data.tofile(cap/tex['file'])
        row['textures']=[tex] if k!=start else [r for r in frames[0]['textures'] if r['unit']!=0]+[tex]
        out.append(row)
    prior.write(cap/'frames.json',out)
if __name__=='__main__':make()
