"""Offline rendering of a v5 Cauchy development. Local distances in m, c=1."""
import argparse,json,os,re,time,subprocess
from pathlib import Path
import numpy as np
from solver import cp
import cartesian,geometry
HERE=Path(__file__).resolve().parent
WORK=Path(r'E:\portal_v5_render')
CACHE=WORK/'cache'
FF=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
h=.18/np.pi
D=2/h
# Pinhole projection fit to the supplied cropped viewport (905x876).
EYES=[
 ([1.21397861,2.05495986,.24524470],597.3751,[.19076207,-.00393926,-.98162840],[-.16224453,.98611227,-.0354866]),
 ([.79979909,1.99172543,.06475520],563.0597,[.13010795,.01483167,-.9913889],[-.17527815,.98448418,-.00827479]),
 ([.76479672,1.98458582,.09095106],572.967988,[.14257983,.00591062,-.98976566],[-.17100447,.98509180,-.01875119])]
def view(eye,w,H):
    p,f,r,u=EYES[eye] if isinstance(eye,int) else eye
    r=r/np.linalg.norm(r)
    u=u-np.dot(r,u)*r
    u/=np.linalg.norm(u)
    axes=np.stack([r,u,np.cross(u,r)],1)
    x,y,z,K=cartesian.inverse(0,*(np.array(p)/h),D)
    return np.array([x,y,z]),K,axes,f*w/905
def pinhole(eye,w,H,g=None,light=False):
    q,K,axes,f=view(eye,w,H)
    if g is None:g=geometry.metric(*q[:2],D)[0]
    a=np.zeros(3)
    m=g[1:,1:]
    if light:
        a=-g[0,1:]/np.sqrt(-g[0,0])
        m=m+np.outer(a,a)
    if not np.all(np.linalg.eigvalsh(m)>0.):raise ValueError('invalid camera')
    # Choose an orthonormal frame aligned with Cartesian world axes.
    a0=K.T@m@K
    l=np.linalg.cholesky(a0)
    basis=m@K@np.linalg.inv(l.T)@axes
    return np.r_[q,a,basis.ravel(),400*w/905,H*.5+27.5*w/905,f].astype(np.float32)
def source(light=False,order=3,limit=7200):
    ref=geometry.cuda.replace('double','float')
    ref=re.sub(r'\b(sqrt|sin|cos|sincos|copysign|fabs)\(',r'\1f(',ref)
    code='\n'.join([f'#define LIGHT {int(light)}\n#define ORDER3 {int(order==3)}\n#define MAX_TRACE {int(limit)}',
                    ref,(HERE/'render_scene.cuh').read_text(encoding='utf8'),(HERE/'render_geo.cu').read_text(encoding='utf8')])
    if light:code+='\n'+(HERE/'render_null.cuh').read_text(encoding='utf8')
    return cp.RawModule(code=code,options=('--std=c++17','--use_fast_math','--extra-device-vectorization'))
def ready():
    return {r['step']:r for r in map(json.loads,(CACHE/'manifest.jsonl').read_text().splitlines())}
def load(a):
    p=CACHE/a['file']
    if p.suffix=='.npy':return np.load(p)
    from render_cache import load_frame
    return load_frame(p)
def image(file,rgb):
    H,w=rgb.shape[:2]
    subprocess.run([FF,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{H}','-i','-','-frames:v','1',file],input=rgb[:,:,:3].tobytes(),check=True)

def slicegrid(a):
    t=time.time()
    u=load(a)
    data=cp.asarray(u)
    v=cp.empty((128,*u.shape[:2],8),np.float32)
    repack=cp.RawKernel(r'''
    extern "C" __global__ void pack(const float *src,float *dst,int n){
      int p=blockIdx.x*blockDim.x+threadIdx.x;
      if(p>=n*128)return;
      int i=(p%n)*128+p/n;
      for(int k=0;k<8;k++)dst[p*8+k]=k<6?src[i*20+4+k]:0.f;
    }''','pack')
    repack(((v.size//8+255)//256,),(256,),(data,v,np.int32(u.shape[0]*u.shape[1])))
    cp.cuda.Stream.null.synchronize()
    print('grid',a['step'],v.shape,time.time()-t,flush=True)
    return v,*[cp.asarray(b,dtype=np.float32) for b in a['axes_xy']]

def run(grid,fn,w,H,eye,step,states=None,diags=True,cam=None,out=None,quiet=False,shift=None):
    nil=np.uint64(0)
    if grid is None:t,x,y,nx,ny=nil,nil,nil,0,0
    else:
        t,x,y=grid
        nx,ny=x.size,y.size
    if cam is None:cam=pinhole(eye,w,H)
    cam=cp.asarray(cam)
    if out is None:out=cp.zeros((H,w,4),cp.uint8)
    d=cp.zeros((3,H,w),cp.float32) if diags else nil
    cp.cuda.Stream.null.synchronize()
    start=time.perf_counter()
    fn(((w+15)//16,(H+7)//8),(16,8),(t,x,y,np.int32(nx),np.int32(ny),cam,np.int32(w),np.int32(H),
                         np.float32(step),out,d,nil if states is None else states,nil if shift is None else shift))
    rgb=out.get()
    elapsed=time.perf_counter()-start
    if not quiet:print('trace',w,H,'h',step,round(elapsed,4),np.unique(rgb[...,3],return_counts=True),flush=True)
    if diags:
        d=d.get()
        print('err,steps,s',np.nanpercentile(d,[10,50,90,99,99.99,100],axis=(1,2)).T,flush=True)
    return rgb

def main():
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--width',type=int,default=452)
    p.add_argument('--order',type=int,default=3)
    p.add_argument('--k',type=int,default=-1)
    p.add_argument('--eyes',nargs='+',type=int,default=[0,1,2])
    p.add_argument('--step',type=float,default=.087)
    a=p.parse_args()
    w=a.width;H=round(w*876/905)
    m=source(False,a.order)
    fn=m.get_function('trace')
    print(fn.attributes)
    grid=None if a.k<0 else slicegrid(ready()[a.k])
    for e in a.eyes:
        raw=run(grid,fn,w,H,e,a.step)
        image(WORK/f'{a.tag}_{e}.png',raw)

if __name__=='__main__':main()
