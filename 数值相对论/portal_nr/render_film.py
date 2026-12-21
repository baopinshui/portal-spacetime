"""Frame scheduling, extraction and fp32 camera tetrads for the two v5 films."""
import os,json,sys,time,zlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import render_v5 as rv
from render_v5 import CACHE,cp
import adaptive_io
W,H=1116,1080
ROOT=Path(__file__).resolve().parents[1]/'tmp'/'v5_archive_frames'
ROOT.mkdir(exist_ok=True)
PLAN=json.loads((CACHE/'plan.json').read_text())
KNOTS=np.array([a['tau'] for a in PLAN])
# Allocate more film frames per unit time near the late rapid deformation.
idx=np.arange(len(PLAN))
frame_count=360
schedule=idx+(frame_count-len(PLAN))*(idx/idx[-1])**3
T=np.interp(np.arange(frame_count),schedule,KNOTS)
T[0]=0.
T[-1]=KNOTS[-1]
def waitrow(k):
    start=time.time()
    while True:
        try:entry=rv.ready().get(PLAN[k]['step'])
        except PermissionError:
            if time.time()-start>20:raise
            time.sleep(.1)
            continue
        if entry:return entry
        if time.time()-start>1200:raise TimeoutError(PLAN[k]['step'])
        time.sleep(2)

def loadk(k):
    r=waitrow(k)
    f=rv.load(r)
    if list(f.shape)!=r['shape'] or zlib.crc32(f)!=r['crc32']:raise ValueError('bad cached field')
    return f

def axes(k):
    return [np.array(x) for x in PLAN[k]['axes_xy']]

def extend(u,k):
    for n,(a,b) in enumerate(zip(axes(k-1),axes(k))):
        if np.array_equal(a,b):continue
        u=adaptive_io._insert(u,a,b,n).astype(np.float32,copy=False)
    return np.ascontiguousarray(u)

def sample(q,xy,u,first_z=0):
    # Compact cubic at the camera, using exactly the renderer's coordinate basis.
    if any(v<a[1] or v>=a[-2] for v,a in zip(q,xy)):return np.zeros(20)
    w=[]
    ix=[]
    for a,v in zip(xy,q):
        i=a.searchsorted(v,side='right')-1
        ix.append(slice(i-1,i+3))
        w.append(adaptive_io._weights(a,i,v)[0])
    z=q[2]/(2*np.pi*rv.D/128)-first_z
    j=int(z)
    wz=adaptive_io._weights(np.arange(4),1,1+z-j)[0]
    return np.einsum('i,j,k,ijkl->l',*w,wz,u[ix[0],ix[1],j-1:j+3])
def weights(t,k):
    h=KNOTS[k]-KNOTS[k-1];s=(t-KNOTS[k-1])/h
    return np.array([(1+2*s)*(1-s)**2,s*(1-s)**2*h,s*s*(3-2*s),s*s*(s-1)*h],np.float32)
def filmcam(a,b,xy,eye,coeff,first_z=0,light=False):
    q=rv.view(eye,W,H)[0]
    u=sample(q,xy,a,first_z);v=sample(q,xy,b,first_z)
    perturb=coeff@np.r_[u,v].reshape(4,10)
    g=rv.geometry.metric(*q[:2],rv.D)[0]
    i,j=np.triu_indices(4)
    g[i,j]+=perturb
    g[j,i]=g[i,j]
    return rv.pinhole(eye,W,H,g,light)
def fname(kind,i):
    return ROOT/f'{kind}_{i:04d}.rgbz'
def store(kind,i,rgb,**extra):
    p=fname(kind,i)
    status=np.bincount(rgb[:,:,3].ravel(),minlength=4)
    if status[2:].sum():raise RuntimeError(f'{kind} frame {i} invalid states {status.tolist()}')
    info=dict(index=int(i),tau=float(T[i]),t=float(T[i]*rv.h),status=status.tolist(),**extra)
    raw=rgb[:,:,:3].tobytes()
    info['crc32']=zlib.crc32(raw)
    p.with_suffix('.json').write_text(json.dumps(info))
    tmp=p.with_suffix('.part')
    tmp.write_bytes(zlib.compress(raw,1))
    tmp.replace(p)
def blendmod():
    return cp.RawKernel(r'''
extern "C" __global__ void blend(const float *a,const float *b,float *dst,int n,int z,
  float u,float v,float w,float r,int light){
  int p=blockIdx.x*blockDim.x+threadIdx.x;
  if(p>=n*z)return;
  int i=((p%n)*z+p/n)*20;
  int nc=light?12:8;
  for(int k=0;k<nc;k++){
    int j=(k+4)%10;
    dst[p*nc+k]=k<(light?10:6) ? u*a[i+j]+v*a[i+10+j]+w*b[i+j]+r*b[i+10+j]:0.f;
  }
}''','blend')
def blend(fn,a,b,c,out,light=False):
    n,z=a.shape[0]*a.shape[1],a.shape[2]
    fn(((n*z+255)//256,),(256,),(a,b,out,np.int32(n),np.int32(z),*np.asarray(c,np.float32),np.int32(light)))

def spatial():
    art=rv.source(False,3)
    fn=art.get_function('trace')
    mix=blendmod()
    tic=time.time()
    a0=b0=None;prev=-1
    pool=cp.get_default_memory_pool()
    left=np.searchsorted(KNOTS,T,side='left')
    left[0]=1
    with ThreadPoolExecutor(max_workers=3) as threads:
        io=preload=None
        for k in range(1,len(KNOTS)):
            todo=[i for i in np.flatnonzero(left==k) if not fname('space',i).exists()]
            if not todo:continue
            if prev!=k-1:
                b0=loadk(k-1)
                b=cp.asarray(b0)
            a0=b0
            a=b
            if PLAN[k-1]['axes_xy']!=PLAN[k]['axes_xy']:
                a0=extend(a0,k)
                a=cp.asarray(a0)
            b0=preload.result() if preload is not None and prev==k-1 else loadk(k)
            preload=threads.submit(loadk,k+1) if k+1<len(KNOTS) else None
            b=cp.asarray(b0)
            prev=k
            xy=axes(k)
            x,y=[cp.asarray(ax,dtype=cp.float32) for ax in xy]
            grid=cp.empty((128,len(x),len(y),8),np.float32)
            for i in todo:
                t=T[i];coef=weights(t,k)
                cam=filmcam(a0,b0,xy,0,coef)
                blend(mix,a,b,coef,grid)
                raw=rv.run((grid,x,y),fn,W,H,0,.038,diags=False,cam=cam,quiet=True)
                if io:io.result()
                io=threads.submit(store,'space',i,raw,step=.038)
                print('space',i,k,round(t*rv.h,7),int(np.count_nonzero(raw[...,3])),round(time.time()-tic,1),flush=True)
            del grid,a,a0
            if k%8==0:pool.free_all_blocks()
        if io:io.result()
if __name__=='__main__':spatial()
