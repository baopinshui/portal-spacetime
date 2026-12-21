"""Bounded restart experiment. Exercise production.evolve, store diagnostics only.

The diagnostic sink is private to this tool. No checkpoint is generated.
Use production.py for a continuous spacetime and any restartable run.
"""
import argparse, json
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import patch
import numpy as np
if __package__:
    from . import production as pr, constraints, geometry
else:
    import production as pr, constraints, geometry


def patch_residual(f,stress,info):
    """Same 27 v6 coordinates near the earlier clock event on either mesh."""
    x,y=map(np.asarray,info['axes_xy'])
    _,dx,dy,dz=info['spacing']
    xs=dx*np.arange(3)
    ys=dy*np.array([-33.5,-33.,-32.5])
    ix,iy=(np.abs(a[:,None]-b).argmin(0) for a,b in ((x,xs),(y,ys)))
    if (f.shape[-1]!=128 or not np.allclose(x[ix],xs) or not np.allclose(y[iy],ys)):
        return None
    i,j,k=(a.ravel() for a in np.meshgrid(ix,iy,np.arange(83,86),indexing='ij'))
    r,s=constraints._points(f,stress,dx,dy,dz,x,y,info['D'],
            *geometry.metric(x[:,None],y[None,:],info['D']),i,j,k,True,with_source=True)
    nr=np.linalg.norm(r[4:])/np.sqrt(27)
    ns=np.linalg.norm(s)/np.sqrt(27)
    return dict(norm=float(nr),source=float(ns),ratio=float(nr/ns) if ns else None)


def experiment(path,log,stop,steps,planes,batch,every,amount,check,lapse_driver=None,gravity_cfl=None,max_dt=None,volume_jump=None,
               v8=False,gh_damping=None,constraint_gain=None,ko_strength=None):
    data=pr.load_checkpoint(path)
    first,prev,_state=data
    del _state
    c,p=pr.Config(**prev['config']),pr.Policy(**prev['policy'])
    if first<0 or prev['restart_phase']!='synchronized' or not 0<steps<=1000:
        raise ValueError('bounded synchronized restart required')
    diagnose=pr.Solver.diagnostics
    prepare=pr.control.prepare
    def clocks(local,d,resume=False):
        s=local.s
        prepare(local,d,resume)
        if v8:d.update(halo_bins=s.heads[s.mesh.gn:s.mesh.gn+4].get().tolist(),cached_adm_nodes=s.pack_size)
        margin=s.buf[42].get()/s.buf[56].get()
        i=int(margin.argmin())
        k=tuple(map(int,np.unravel_index(i,margin.shape)))
        d.update(min_normal_margin=float(margin[k]),fastest=list(k))
        if margin.shape[-1]==128 and margin.shape[1]==65:
            d['witness_margin']=float(margin[1,34,0,84])
    def audited(s,f,*args,**kwargs):
        d=diagnose(s,f,*args,**kwargs)
        d['old_site']=patch_residual(f,s.T.get(),s.mesh.info)
        return d

    class Sink:
        def __init__(self,output,first,count,**kwargs):
            self.last=first+count
            self.every=32
            self.bytes=0
            # The full-frame capacity preflight refers to the simulation
            # volume. Only a small diagnostics stream goes beside the code.
            self.root=path.parent
            self.budget=1<<62
            self.reserve=200<<30
            self.pipeline_stats=dict(drain_s=0)
        def __enter__(self):
            self.file=log.open('x',encoding='utf8')
            return self
        def __exit__(self,*_):
            self.file.close()
        def segment(self,info,cursor,count):
            return nullcontext(self)
        def room(self,need):return True
        def stop_before_grid(self,*_):pass
        def abort(self,*_,reason):
            self.last=self.saved
            print('probe stop',self.last,reason,flush=True)
        def submit(self,j,frame,material,outer,d,info,finish):
            if frame.shape[-1]==128:
                x,y=map(np.asarray,info['axes_xy'])
                a,b=np.argmin(abs(x-np.pi/64)),np.argmin(abs(y+32.5*np.pi/64))
                g=geometry.metric(x[a:a+1],y[b:b+1],info['D'])[0][:,:,0].copy()
                upper=np.triu_indices(4)
                g[upper]+=frame[:10,a,b,84]
                g[(upper[1],upper[0])]=g[upper]
                d.update(hot_gup00=float(np.linalg.inv(g)[0,0]),
                         hot_min_eig=float(np.linalg.eigvalsh(g[1:,1:])[0]))
            self.saved=j
            if finish:self.last=j
            row=dict(step=j,t=info['h_m']*pr.time_at(info,j),diagnostics=d)
            if j==info['clock']['step']:
                row.update(rim=info['rim'],projection=info['projection'])
                if 'slicing' in info:row.update(slicing=info['slicing'])
            print(json.dumps(row),file=self.file,flush=True)
    pending=[data]
    del data
    with patch.object(pr,'AdaptiveArchive',Sink),patch.object(pr.Solver,'diagnostics',audited),\
            patch.object(pr.control,'prepare',clocks):
        return pr.evolve(c,p,log.parent,steps,stop_t=stop,restart=pending.pop(),
                         v7=True,adaptive_time=True,face_batch=batch,rim_planes=planes,volume_jump=volume_jump,
                         v8=v8,gh_damping=gh_damping,constraint_gain=constraint_gain,ko_strength=ko_strength,
                         project_every=every,project_amount=amount,pipeline=True,
                         lapse_driver=lapse_driver,gravity_cfl=gravity_cfl,max_dt=max_dt,
                         warn_surface=True,check_every=check,window=1,raw=False,stride=3)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('path',type=Path)
    cli.add_argument('log',type=Path)
    cli.add_argument('--stop',type=float,default=1.294)
    cli.add_argument('--steps',type=int,default=96)
    cli.add_argument('--planes',type=int)
    cli.add_argument('--batch',type=int,default=8)
    cli.add_argument('--volume-jump',type=float)
    cli.add_argument('--every',type=int,default=4)
    cli.add_argument('--amount',type=float,default=.5)
    cli.add_argument('--check',type=int,default=8)
    cli.add_argument('--lapse-driver',nargs=2,type=float)
    cli.add_argument('--gravity-cfl',type=float)
    cli.add_argument('--max-dt',type=float)
    cli.add_argument('--v8',action='store_true')
    cli.add_argument('--gh-damping',type=float)
    cli.add_argument('--constraint-gain',type=float)
    cli.add_argument('--ko-strength',type=float)
    experiment(**vars(cli.parse_args()))
