"""Offline 2113-step replay. Work in ADM coordinates throughout interpolation."""
from pathlib import Path
import json,sys,time,zlib,re,shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from numba import njit,prange
import render_v5 as rv
from render_v5 import cp,HERE
import adm,adaptive_io,extract72
from extract72 import LOG,WORK,CACHE,D,H as unit
rv.h=unit
rv.D=D
rv.EYES[2]=([.86662684717,2.24882678906,.09095106],*rv.EYES[2][1:])
rv.WORK=WORK
rv.CACHE=CACHE
W,H=1116,1080
ROOT=WORK/'frames_ab'
FAST=HERE.parent/'tmp'/'v72_light_cache'
PLAN=json.loads((LOG/'plan.json').read_text())
KNOTS=np.array([a['tau'] for a in PLAN])
idx=np.arange(len(PLAN))
schedule=idx+(360-len(PLAN))*(idx/idx[-1])**3
T=np.interp(np.arange(360),schedule,KNOTS)
T[-1]=KNOTS[-1]
TRI=np.triu_indices(4)

def source(light=False,static=False,limit=8.55,maxsteps=16000):
    ref=rv.geometry.cuda.replace('double','float')
    ref=re.sub(r'\b(sqrt|sin|cos|sincos|copysign|fabs)\(',r'\1f(',ref)
    head=f'#define LIGHT {int(light)}\n#define ORDER3 1\n#define LIMIT0 {limit:.8f}f\n#define MAX_TRACE {maxsteps}'
    if not static:head+='\n#define V72_ADM 1'
    read=lambda name:(HERE/name).read_text(encoding='utf-8-sig')
    code='\n'.join([head,ref,read('render72_scene.cuh'),read('render72_geo.cu').replace('/*V72_ADM_SOURCE*/',read('render72_adm.cuh'))])
    if light:code+='\n'+read('render72_null.cuh')
    return cp.RawModule(code=code,options=('--std=c++17','--use_fast_math','--extra-device-vectorization'))

@njit(parallel=True,nogil=True,cache=True,error_model='numpy')
def _pack(arr,g):
    for i in prange(arr.shape[0]):
        for j in range(arr.shape[1]):
            xx,xy,yy,zz=g[1,1,i,j],g[1,2,i,j],g[2,2,i,j],g[3,3,i,j]
            a=np.sqrt(xx)
            b0=xy/a
            d2=yy-b0*b0
            for k in range(arr.shape[2]):
                u=arr[i,j,k]
                v=u[10:]
                x=np.sqrt(xx+u[4])
                db=(u[5]-b0*u[4]/(x+a))/x
                b=b0+db
                c=u[6]/x
                Y=u[7]-db*(2*b0+db)
                y=np.sqrt(d2+Y)
                e=(u[8]-b*c)/y
                Z=u[9]-c*c-e*e
                z=np.sqrt(zz+Z)
                p=u[1]/x
                q=(u[2]-b*p)/y
                r=(u[3]-c*p-e*q)/z
                da=p*p+q*q+r*r-u[0]
                j0=.5*v[4]/(x*x)
                j1=v[5]/x-b*j0
                j2=v[6]/x-c*j0
                j3=(.5*v[7]-b*j1)/(y*y)
                j4=(v[8]-c*j1-b*j2)/y-e*j3
                j5=(.5*v[9]-c*j2-e*j4)/(z*z)
                B3=r/z
                B2=(q-e*B3)/y
                B1=(p-b*B2-c*B3)/x
                ds=B1*(2.*v[1]-B1*v[4]-2.*(B2*v[5]+B3*v[6]))+B2*(2.*v[2]-B2*v[7]-2.*B3*v[8])+B3*(2.*v[3]-B3*v[9])
                v[0]=.5*(ds-v[0])/(1+da)
                u[0]=.5*np.log1p(da)
                u[4],u[5],u[6],u[7],u[8],u[9]=.5*np.log1p(u[4]/xx),db,c,.5*np.log1p(Y/d2),e,.5*np.log1p(Z/zz)
                v[4],v[5],v[6],v[7],v[8],v[9]=j0,j1,j2,j3,j4,j5

def pack(k,u,check=False,exterior=False):
    if exterior and PLAN[k]['step']>=638:
        import rim_exterior72
        xy,u=rim_exterior72.augment(PLAN[k],u)
        g=rim_exterior72.reference(xy,D)
    else:
        x,y=axes(k)
        g=rv.geometry.metric(x[:,None],y[None,:],D)[0]
    assert np.max(abs(g[1:3,3]))==0
    if check:
        ix=np.s_[::7,::5,::4]
        want=adm.encode(np.moveaxis(u[ix],-1,0),g[TRI][:,::7,::5,None])
    _pack(u,g)
    if check:
        err=np.max(abs(np.moveaxis(u[ix],-1,0)-want)/(1+abs(want)))
        print('ADM',err,flush=True)
        assert err<1.e-7
    if not np.isfinite(u).all():raise ArithmeticError(k)
    return u

def loadk(k,save=False,check=False):
    rec=PLAN[k]
    path=CACHE/rec['file']
    if path.exists():
        u=extract72.load(rec['step'])
        with path.open('rb') as f:q=extract72.codec._HEAD.unpack(f.read(extract72.codec._HEAD.size))[5:7]
    else:
        # Decode once from the original archive; no second HDD write/read.
        j=rec['step']
        with extract72.io._GridReader(Path(rec['source']),2) as g, ThreadPoolExecutor(4) as pool:
            base=j if j in g._paths else g._steps[-1]
            u=extract72.codec._window(g,base,[j],pool)[j]
            q=g._window.meta['quanta']
        with (LOG/'stream.jsonl').open('a') as f:
            print(json.dumps(dict(step=j,t=rec['tau']*unit,crc32=zlib.crc32(u),shape=list(u.shape))),file=f)
    if save:savecone(k,u,q)
    return pack(k,u,check,exterior=True)

def filmcam(a,b,xy,eye,coeff,first_z=0,light=False,w=W,h=H):
    q=rv.view(eye,w,h)[0]
    u=sample(q,xy,a,first_z);v=sample(q,xy,b,first_z)
    packed=coeff@np.r_[u,v].reshape(4,10)
    g=rv.geometry.metric(*q[:2],D)[0]
    g[TRI]+=adm.decode(packed,g[TRI])
    g[TRI[::-1]]=g[TRI]
    if g[0,0]>=0:raise ArithmeticError('camera not timelike')
    return rv.pinhole(eye,w,h,g,light),float(g[0,0])

@njit(parallel=True,cache=True,nogil=True)
def blendcpu(a,b,c,nc):
    nx,ny,nz,n=a.shape
    out=np.empty((nz,nx,ny,nc),np.float32)
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                for m in range(nc-2):
                    p=(m+4)%10
                    out[k,i,j,m]=a[i,j,k,p]*c[0]+a[i,j,k,p+10]*c[1]+b[i,j,k,p]*c[2]+b[i,j,k,p+10]*c[3]
                out[k,i,j,nc-2]=out[k,i,j,nc-1]=0.
    return out
def axes(k):
    return [np.array(x) for x in PLAN[k]['axes_xy']]

def spatial_axes(k):
    if PLAN[k]['step']>=638:
        import rim_exterior72
        return rim_exterior72.axes(PLAN[k])
    return axes(k)
def extend(u,k,getaxes=axes):
    for n,(a,b) in enumerate(zip(getaxes(k-1),getaxes(k))):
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
def fname(kind,i):
    return ROOT/f'{kind}_{i:04d}.rgbz'
def store(kind,i,rgb,**extra):
    p=fname(kind,i)
    status=np.bincount(rgb[:,:,3].ravel(),minlength=4)
    if status[2:].sum():raise RuntimeError(f'{kind} frame {i} invalid states {status.tolist()}')
    info=dict(index=int(i),tau=float(T[i]),t=float(T[i]*rv.h),status=status.tolist(),palette='cool-A_warm-B',**extra)
    raw=rgb[:,:,:3].tobytes()
    info['crc32']=zlib.crc32(raw)
    p.with_suffix('.json').write_text(json.dumps(info))
    tmp=p.with_suffix('.part')
    tmp.write_bytes(zlib.compress(raw,1))
    tmp.replace(p)
def cone(k):
    # Nested meridional grids. The same angular band is available on both
    # endpoints of an interval, including the entire four-point stencil.
    pad=int(np.ceil(2.5*(KNOTS[-1]-KNOTS[max(k-1,0)])))+5
    return 24-pad,2*pad+2

def cfile(k):
    file=f'cone_{k:04d}.zst'
    return FAST/file if (FAST/file).exists() else WORK/file

def savecone(k,u,q):
    arc=extract72.codec
    p=cfile(k)
    if p.exists():return
    lo,nz=cone(k)
    v=np.ascontiguousarray(u[:,:,lo:lo+nz])
    with ThreadPoolExecutor(3) as pool:out=arc._save_zstd(v,q,pool)
    if shutil.disk_usage(FAST).free>len(out)+1550_000_000:p=FAST/p.name
    tmp=p.with_suffix('.part')
    tmp.write_bytes(out)
    tmp.replace(p)

def last_v8():
    p=LOG.parents[1]/'full_16'/'run.log'
    if not p.exists() or time.time()-p.stat().st_mtime>360:return 0
    with p.open('rb') as f:
        f.seek(max(0,p.stat().st_size-12000))
        text=f.read().decode('utf8','ignore')
    v=re.findall(r'accepted (\d+) ',text)
    if not v or 'reason=' in text[-300:]:return 0
    return int(v[-1])

def release():
    cp.get_default_memory_pool().free_all_blocks()
    cp.get_default_pinned_memory_pool().free_all_blocks()

def space():
    ROOT.mkdir(exist_ok=True,parents=True)
    FAST.mkdir(exist_ok=True,parents=True)
    start=time.time()
    groups=np.maximum(1,np.searchsorted(KNOTS,T))
    step=.025
    prev=-1
    fn=None
    fetch=ThreadPoolExecutor(1)
    future=None
    for k in range(1,len(PLAN)):
        todo=[i for i in np.flatnonzero(groups==k) if not fname('space',i).exists()]
        if not todo and cfile(k-1).exists() and cfile(k).exists():continue
        if (LOG/'reload').exists():
            (LOG/'reload').unlink()
            return 42
        if last_v8()%128>=122:
            print('yield for v8',last_v8(),flush=True)
            return 42
        if prev!=k-1:b=loadk(k-1,True)
        a=extend(b,k,spatial_axes)
        del b
        b=future.result() if future is not None and prev==k-1 else loadk(k,True)
        future=None
        if k+1<len(PLAN) and last_v8()%128<119:
            future=fetch.submit(loadk,k+1,True)
        prev=k
        if not todo:
            del a
            continue
        if last_v8()%128>=122:return 42
        xy=spatial_axes(k)
        if fn is None:
            mod=source()
            fn=mod.get_function('trace')
        x,y=[cp.asarray(z,dtype=cp.float32) for z in xy]
        for i in todo:
            coef=weights(T[i],k)
            cam,g00=filmcam(a,b,xy,0,coef)
            grid=cp.asarray(blendcpu(a,b,coef,8))
            rows=[]
            tick=time.time()
            for offset in range(0,H,180):
                camera=cam.copy()
                camera[16]-=offset
                rows.append(rv.run((grid,x,y),fn,W,min(180,H-offset),0,step,diags=False,cam=camera,quiet=True))
            rgb=np.concatenate(rows)
            del grid
            release()
            store('space',i,rgb,step=step,camera_g00=g00)
            print('space',i,k,round(unit*T[i],7),np.count_nonzero(rgb[...,3]),round(time.time()-tick,2),round(time.time()-start,2),last_v8(),flush=True)
        del x,y,a
        release()
    return 0
if __name__=='__main__':
    sys.exit(space())

