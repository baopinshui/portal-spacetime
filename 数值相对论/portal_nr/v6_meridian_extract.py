"""Full meridian from the actual collar and the two Cartesian vacuum sheets."""
import io,os,gc,json,time
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from v6_slice_extract import solver, geometry, constraints, sample
import exterior
CACHE=Path(os.environ['TEMP'])/'portal-v6-meridian-1279'
STEPS={int(p.stem.split('_')[-1]):p for run in ['full_05','full_06']
       for p in Path('E:/portal_nr',run).glob('checkpoint_*.npz')}
ANGLE=84*np.pi/64
# Coordinates of the Cartesian sampling lattice in units of h.
U=np.arange(-96,97)*.2
V=np.arange(-52,53)*.2
def read(p):
    with np.load(io.BytesIO(p.read_bytes()),allow_pickle=False) as file:
        meta=json.loads(file['__portal_checkpoint__'].tobytes())
        return meta['step'],meta['info'],{k:file[k] for k in file.files if k!='__portal_checkpoint__'}

def batches(frame,stress,q,ind,base,grad):
    return np.hstack([sample(frame,stress,q,tuple(seg),base,grad)
        for seg in np.array_split(ind,(ind.shape[1]+4095)//4096,axis=1)])

def external(ex,q):
    # Interpolate only physical cells across the disk. The halo fill has
    # already exchanged sheets on Z=0. Keep the two limits at the cut separate.
    sheet,zi,ri=np.indices((2,len(V),len(U)))
    uv=U[ri]; zv=V[zi]*(1-2*sheet)
    xyz=np.stack((uv*np.cos(ANGLE),uv*np.sin(ANGLE),zv),axis=-1)
    shape=uv.shape
    d=np.hypot(abs(uv)-q.D,zv)
    result=np.zeros((39,*shape))
    if ex is None:return result
    take=d>=ex.layers[0].l.spec['cut']-0.35
    for patch in reversed(ex.layers):
        l=patch.l
        # Pick a parent block using the sheet of the requested point.
        # On the lower sheet use its negative-Z limit exactly on the disk.
        pos=xyz[take].copy()
        sh=sheet[take]
        pos[(pos[:,2]==0)&(sh==1),2]=-1.e-12
        owner=l.lookup(sh,pos)
        ok=owner>=0
        if not ok.any():continue
        where=np.flatnonzero(take)[ok]
        owner=owner[ok]
        local=xyz.reshape(-1,3)[where]/l.h-l.keys[owner,1:]*l.n-.5
        a=np.floor(local).astype(int)
        frac=local-a
        a+=2
        off=np.array(list(np.ndindex(2,2,2)))
        ids=owner[:,None]*l.w**3+(a[:,None,:]+off[None,:,:])@np.array([l.w**2,l.w,1])
        weights=np.prod(np.where(off[None,:,:]==0,1-frac[:,None,:],frac[:,None,:]),axis=2)
        nodes,lookup=np.unique(ids.ravel(),return_inverse=True)
        # The halo is two cells thick so each sampled neighbor has an entire stencil.
        frame=patch.u.get().reshape(20,-1,l.w,l.w)
        ind=np.array(np.unravel_index(nodes,frame.shape[1:]))
        assert np.min(ind%l.w)>=1 and np.max(ind%l.w)<l.w-1
        # Offset dummy x so the diagnostic applies no reference matter subtraction.
        f=SimpleNamespace(dx=l.h,dy=l.h,dz=l.h,D=q.D,
            x=3.+np.arange(frame.shape[1])*l.h,y=np.arange(l.w)*l.h,z=np.arange(l.w)*l.h)
        base=np.broadcast_to(np.diag([-1.,1.,1.,1.])[:,:,None,None],(4,4,*frame.shape[1:3]))
        grad=np.broadcast_to(0.,(2,*base.shape))
        raw=batches(frame,np.broadcast_to(0.,frame[:10].shape),f,ind,base,grad)
        result.reshape(39,-1)[:,where]=np.einsum('ink,nk->in',raw[:,lookup.reshape(ids.shape)],weights)
        take.ravel()[where]=False
    assert not take.any() and np.isfinite(result).all()
    return result

def extract(inp):
    n,old,state=inp
    assert old['restart_phase']=='synchronized' and old['config']['a_m']==.3
    c=solver.Config(**old['config'])
    q=solver.Mesh(c)
    q.info.update(old);q.dt=old['next_dt']
    q.adapt(*old['axes_xy'])
    s=solver.Solver(c,state,n,mesh=q,cut=True,causal=True,warn_surface=True)
    ex=exterior.Exterior(s,old['atlas'],state['exterior']) if 'atlas' in old else None
    s.stage(check=True);s._check('meridian diagnostics')
    stress=s.T.get()
    buf=s.buf[40:43].get();sound=s.buf[47].get()
    outer=external(ex,q)
    del s,ex
    x,y=q.x,q.y
    frame=state['metric']
    output=dict(step=n,tau=old['times'][-1],D=q.D,h=old['h_m'],x=x[1:-1],y=y[1:-1],
         exterior=outer.astype(np.float32),has_atlas='atlas' in old,cart_u=U,cart_v=V)
    base,grad=geometry.metric(x[:,None],y[None,:],q.D)
    labels=q.info.get('ale_axes',(q.rx,q.ry))
    m=state['material']
    xyz=m[:3].copy()
    xyz[0]+=np.array(labels[0])[:,None,None]
    xyz[1]+=np.array(labels[1])[None,:,None]
    xyz[2]+=q.z
    material=np.concatenate([xyz,np.sqrt(buf[:1]),buf[1:3],np.sqrt(sound)[None]])
    for k in [20,84]:
        idx=np.indices((len(x)-2,len(y)-2)).reshape(2,-1)+1
        ind=np.vstack((idx,np.full(idx.shape[1],k)))
        raw=batches(frame,stress,q,ind,base,grad)
        assert np.isfinite(raw).all()
        output[f'cut{k}']=raw.reshape(len(raw),len(x)-2,len(y)-2)
        slab=material[...,k-2:k+3].copy()
        slab[2]-=q.z[k]
        assert slab[2,...,0].max()<0<slab[2,...,-1].min()
        output[f'mat{k}']=slab
    out=CACHE/f'{n:04d}.npz'
    with out.with_suffix('.part').open('wb') as fp:np.savez(fp,**output)
    out.with_suffix('.part').replace(out)
    print(n,round(float(output['tau']),5),q.shape,float(abs(outer[0]).max()),round(out.stat().st_size/1e6,1),'MB',flush=True)

if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    targets=[n for n in dict.fromkeys([0,1279,534,1078,374,*sorted(STEPS)]) if not (CACHE/f'{n:04d}.npz').exists()]
    print(CACHE,len(targets),flush=True)
    if targets:
        with ThreadPoolExecutor(max_workers=1) as io_thread:
            job=io_thread.submit(read,STEPS[targets[0]])
            for j,n in enumerate(targets):
                inp=job.result()
                if j+1<len(targets):job=io_thread.submit(read,STEPS[targets[j+1]])
                extract(inp)
                del inp
                gc.collect()
                solver.cp.get_default_memory_pool().free_all_blocks()
