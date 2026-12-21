"""Sample the v6 FP64 checkpoints. Does not advance or write the simulation."""
import gc, sys, json, time, os, io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
CACHE=Path(os.environ['TEMP'])/'portal-v6-equator-1279'
sys.path.insert(0,str(HERE/'logs/full_06/source'))
import solver, geometry, constraints

def sample(frame,tcov,q,ind,base,grad):
    a,b,c=ind
    f=frame[:,a,b,c]
    res=constraints._points(frame,tcov,q.dx,q.dy,q.dz,q.x,q.y,q.D,base,grad,a,b,c,variable=True)
    # K_ij = -alpha Gamma^0_ij. Capture spatial derivatives of the full metric.
    g=base[:,:,a,b]+f[:10][constraints._SLOT]
    inv=np.linalg.inv(g.transpose(2,0,1)).transpose(1,2,0)
    p=np.empty((4,4,4,len(a)))
    p[0]=f[10:][constraints._SLOT]
    for n,r in enumerate((q.x,q.y,q.z)):
        im=list(ind);ip=list(ind)
        im[n]=(ind[n]-1)%len(r); ip[n]=(ind[n]+1)%len(r)
        wt=constraints._weights(r,ind[n]) if n<2 else (.5/q.dz,.5/q.dz)
        d=constraints._d1(wt,frame[(slice(10),*im)],f[:10],frame[(slice(10),*ip)])
        p[n+1]=d[constraints._SLOT]+(grad[n,:,:,a,b].transpose(1,2,0) if n<2 else 0.)
    al=1/np.sqrt(-inv[0,0])
    gamma_inv=np.linalg.inv(g[1:,1:].transpose(2,0,1)).transpose(1,2,0)
    lo=.5*(p.swapaxes(0,1)+p.transpose(2,0,1,3)-p)
    K=-al*np.einsum('an,aijn->ijn',inv[0],lo[:,1:,1:])
    tr=np.einsum('ijn,ijn->n',K,gamma_inv)
    return np.vstack([f,tcov[:,a,b,c],res,tr])

def load(path):
    # One sequential pass over each USB file.
    with np.load(io.BytesIO(path.read_bytes()),allow_pickle=False) as f:
        meta=json.loads(f['__portal_checkpoint__'].tobytes())
        return meta['step'],meta['info'],dict(metric=f['metric'],material=f['material'])

def extract(inp):
    n,old,state=inp
    assert old['restart_phase']=='synchronized' and old['config']['a_m']==.3
    c=solver.Config(**old['config'])
    q=solver.Mesh(c)
    q.info.update(old)
    q.dt=old['next_dt']
    q.adapt(*old['axes_xy'])
    s=solver.Solver(c,state,n,mesh=q,cut=True,causal=True,warn_surface=True)
    s.stage(check=True)
    s._check('slice diagnostics')
    stress=s.T.get()
    buf=s.buf[40:43].get()
    sound=s.buf[47].get()
    del s
    frame=state['metric']
    x,y=q.x,q.y
    i0=np.argmin(abs(x));j0=np.argmin(abs(y))
    assert abs(x[i0])+abs(y[j0])<1e-12
    # Native gravity points, including insertions. Keep one interpolation guard.
    def region(v):
        a=np.flatnonzero(abs(v)<=2.55)
        assert a[0]>1
        return np.arange(a[0]-1,a[-1]+2)
    I,J,Z=region(x),region(y),np.arange(128)
    output=dict(step=n,tau=old['times'][-1],D=q.D,h=old['h_m'],x=x[I],y=y[J])
    base,grad=geometry.metric(x[:,None],y[None,:],q.D)
    for label,idx in [('eq',(I,[j0],Z)),('mid',([i0],J,Z)),('cut',(I,J,[84]))]:
        ii=np.meshgrid(*idx,indexing='ij')
        ind=np.array([i.ravel() for i in ii])
        raw=np.hstack([sample(frame,stress,q,tuple(seg),base,grad) for seg in np.array_split(ind,4,axis=1)])
        assert np.isfinite(raw).all()
        output[label]=raw.reshape((len(raw),*(len(a) for a in idx if len(a)>1)))
    # Retain all vertices of deformed label hexahedra meeting each coordinate plane.
    labels=q.info.get('ale_axes',(q.rx,q.ry))
    m=state['material']
    xyz=m[:3].copy()
    xyz[0]+=np.array(labels[0])[:,None,None]
    xyz[1]+=np.array(labels[1])[None,:,None]
    xyz[2]+=q.z
    material=np.concatenate([xyz,m,np.sqrt(buf[:1]),buf[1:3],np.sqrt(sound)[None]])
    for name,axis,level in [('eq',1,0),('mid',0,0),('cut',2,q.z[84])]:
        ax=xyz[axis]
        others=tuple(i for i in range(4) if i!=axis+1)
        start=np.flatnonzero(ax.min(axis=others)<=level)[-1]
        end=np.flatnonzero(ax.max(axis=others)>=level)[0]
        l=max(0,min(start,end)-1); r=min(ax.shape[axis+1],max(start,end)+2)
        assert ax.min(axis=others)[r-1]>level and ax.max(axis=others)[l]<level
        output['mat_'+name]=material.take(np.arange(l,r),axis=axis+2)
    out=CACHE/f'{n:04d}.npz'
    with out.with_suffix('.part').open('wb') as fp:np.savez(fp,**output)
    out.with_suffix('.part').replace(out)
    print(n,round(float(output['tau']),5),q.shape,round(np.sqrt(buf[0].max()),6),round(out.stat().st_size/1e6,1),'MB',flush=True)

if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    paths={int(p.stem.split('_')[-1]):p for run in ['full_05','full_06']
           for p in Path('E:/portal_nr',run).glob('checkpoint_*.npz')}
    targets=[n for n in dict.fromkeys([0,1279,374,1078,*sorted(paths)]) if not (CACHE/f'{n:04d}.npz').exists()]
    print(CACHE,len(targets),flush=True)
    if targets:
        with ThreadPoolExecutor(max_workers=1) as io_thread:
            job=io_thread.submit(load,paths[targets[0]])
            for j,n in enumerate(targets):
                inp=job.result()
                if j+1<len(targets):job=io_thread.submit(load,paths[targets[j+1]])
                extract(inp)
                del inp
                gc.collect()
                solver.cp.get_default_memory_pool().free_all_blocks()
