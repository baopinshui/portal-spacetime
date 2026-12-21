"""Build the spacetime replay volume from the four unmodified single-mouth archives."""
import os,sys,time,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from numba import njit,prange
import adaptive_io as io, render_cache as cache, rim_exterior72 as ext,render72
H=.6/np.pi
D=2/H
def plan(root):
    paths={}
    for b in ('05','06','17','18'):
        for d in sorted((root/f'full_{b}').glob('segment_*')):
            pts={j['step']:j['tau'] for j in map(json.loads,(d/'steps.jsonl').read_text().splitlines())}
            k=int(d.name.split('_')[-1])
            paths={i:t for i,t in paths.items() if i<k}
            for p in sorted(d.glob('metric*.g4c')):
                _,i,n=p.stem.split('_')
                if int(i) in pts:paths[int(i)]=(pts[int(i)],str(d),int(i))
            if b=='18' and max(pts)==1817:paths[1817]=(pts[1817],str(d),1816)
    keys=np.array(sorted(paths))
    requested=np.r_[np.arange(0,512,48),np.arange(512,864,32),np.arange(864,1152,20),
        np.arange(1152,1408,16),np.arange(1408,1700,20),np.arange(1700,1792,20),1792,1808,1816,1817,630,640,952,1024]
    steps=np.unique(keys[np.argmin(abs(keys[:,None]-requested),axis=0)])
    assert steps[0]==0 and steps[-1]==1817
    return [(int(k),*paths[k]) for k in steps]

def axes():
    a=np.r_[np.arange(1,22)*np.pi/32,2.19,2.34,2.52,2.72,2.94,3.18,3.45,3.75,4.08,4.44,4.82,5.22,5.64,6.06,6.48,6.90,7.35,7.8,8.25,8.7,9.15,9.6]
    b=np.r_[a,10.05,10.5,10.95,11.4]
    return np.r_[-a[::-1],0.,a],np.r_[-b[::-1],0.,b]

def weights(x,q):
    i=np.searchsorted(x,q,side='right')-1
    ok=(i>=1)&(i<len(x)-2)
    i=np.where(ok,i,1)
    l=x[i]-x[i-1];h=x[i+1]-x[i];r=x[i+2]-x[i+1]
    t=np.where(ok,(q-x[i])/h,0.)
    a=t*(1-t);b=a*(1-t);c=a*t
    A=-h*h/(l*(l+h));B=l/(l+h);C=-r/(r+h);E=h*h/(r*(r+h))
    y=t*t*(3-2*t)
    return i-1,(np.array([b*A,1-y-(A+B)*b-c*C,y+b*B+c*(C+E),-c*E]).T*ok[:,None]).astype('f')

@njit(parallel=True,cache=True)
def sample(u,ix,wx,iy,wy):
    result=np.zeros((len(ix),len(iy),128,20),np.float32)
    for i in prange(len(ix)):
        for j in range(len(iy)):
            for a in range(4):
                for b in range(4):
                    wt=wx[i,a]*wy[j,b]
                    if wt==0.:continue
                    for k in range(128):
                        for d in range(20):
                            result[i,j,k,d]+=wt*u[ix[i]+a,iy[j]+b,k,d]
    return result

def extract(w,entries=None):
    out=w/'adm'
    out.mkdir(exist_ok=True)
    schedule=plan(w.parent)
    (w/'plan.json').write_text(json.dumps(schedule,indent=1))
    x,y=axes()
    print(len(schedule),len(x),len(y),'GiB',len(schedule)*len(x)*len(y)*128*40/2**30,flush=True)
    with ThreadPoolExecutor(5) as pool:
        for step,tau,d,base in schedule:
            p=out/f'{step:04d}.npy'
            if p.exists() or (entries and step not in entries):continue
            t=time.monotonic()
            with io._GridReader(Path(d),2) as g:
                assert g.info['h_m']==H and g.shape[-1]==128
                assert abs(io.time_at(g.info,step)-tau)<1.e-10
                u=cache._window(g,base,[step],pool)[step]
                rec=dict(axes_xy=g.info['axes_xy'],step=step,D=D,source=d,shape=list(u.shape),original_adm=bool(g.info.get('adm_transfer')))
            r=time.monotonic()
            xy,u=ext.augment(rec,u)
            b=ext.reference(xy,D)
            render72._pack(u,b)
            v=sample(u,*weights(xy[0],x),*weights(xy[1],y))
            del u
            if not np.isfinite(v).all():raise ArithmeticError(('invalid packed metric',step,np.count_nonzero(~np.isfinite(v))))
            high=np.max(np.abs(v.reshape(-1,20)),0)
            with p.with_suffix('.tmp').open('wb') as f:np.save(f,v)
            p.with_suffix('.tmp').replace(p)
            print(step,round(tau,7),round(r-t,2),round(time.monotonic()-t,2),float(high[:10].max()),float(high[10:].max()),flush=True)
            del v

if __name__=='__main__':extract(Path(os.environ['W']),set(map(int,sys.argv[1:])))
